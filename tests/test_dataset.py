"""Phase 08 database, masking, label and split regression tests in disposable databases."""

import json
import shutil
import sqlite3
from contextlib import closing
import pytest
from fastapi.testclient import TestClient
from backend.app import create_app
from backend.config import ROOT, Settings
from backend.db import migrate
from backend.lab_archive import load_folder
from experiments.vault_play import sampling_for, SAMPLING
from research import archive, dataset
from research.designs import conditions, split, validate_condition
from research.observable import observable, validate
from research.targets import target_rows

TECH = ROOT / "outputs/phase-07/demonstrations/a8fc867caf544044b867297d2996774e"
WON = ROOT / "outputs/phase-04/episodes/0e9b28664b4e4a6ea5d26f10a22958a8"


def test_migrate_v1_and_idempotent_attempts(tmp_path):
    path = tmp_path / "db"
    with sqlite3.connect(path) as db:
        db.execute(
            "CREATE TABLE schema_history(revision INTEGER PRIMARY KEY,applied_at TEXT NOT NULL)"
        )
        db.execute("INSERT INTO schema_history VALUES (1,'original')")
        db.execute("PRAGMA user_version=1")
    for _ in range(2):
        assert not archive.import_archive(path, [(7, TECH)])
    with sqlite3.connect(path) as db:
        assert db.execute("SELECT * FROM schema_history ORDER BY revision").fetchall()[
            0
        ] == (1, "original")
        assert db.execute("SELECT count(*) FROM observations").fetchone()[0] == 1
        assert db.execute("SELECT count(*) FROM transitions").fetchone()[0] == 0
        assert db.execute("SELECT status FROM decision_attempts").fetchall() == [
            ("invalid",),
            ("invalid",),
        ]
        assert not db.execute("PRAGMA foreign_key_check").fetchall()
        db.execute("PRAGMA foreign_keys=ON")
        with pytest.raises(sqlite3.IntegrityError):
            db.execute("INSERT INTO failure_events VALUES ('missing','loss',1)")
        with pytest.raises(sqlite3.IntegrityError):
            db.execute(
                "INSERT INTO decision_attempts SELECT * FROM decision_attempts LIMIT 1"
            )


def test_interruption_rolls_back_and_resumes(tmp_path, monkeypatch):
    path = tmp_path / "db"
    original = archive.put

    def interrupted(db, table, *args):
        if table == "transitions":
            raise KeyboardInterrupt()
        return original(db, table, *args)

    monkeypatch.setattr(archive, "put", interrupted)
    with pytest.raises(KeyboardInterrupt):
        archive.import_archive(path, [(4, WON)])
    with sqlite3.connect(path) as db:
        assert db.execute("SELECT count(*) FROM observations").fetchone() == (0,)
    monkeypatch.setattr(archive, "put", original)
    assert not archive.import_archive(path, [(4, WON)])


def test_corruption_and_missing_archive(tmp_path):
    source = tmp_path / WON.name
    shutil.copytree(WON, source)
    p = source / "transitions.jsonl"
    data = [json.loads(s) for s in p.read_text().splitlines()]
    data[0]["pre_hash"] = "damaged"
    p.write_text("".join(json.dumps(x) + "\n" for x in data))
    path = tmp_path / "db"
    assert "Pre-state mismatch" in str(archive.import_archive(path, [(4, source)]))
    with sqlite3.connect(path) as db:
        assert db.execute("SELECT status FROM validation_results").fetchone() == (
            "quarantined",
        )
    shutil.copyfile(WON / p.name, p)
    assert not archive.import_archive(path, [(4, source)])
    p.unlink()
    assert "changed" in str(archive.import_archive(path, [(4, source)]))
    assert archive.import_archive(path, [])


def test_mask_and_baseline_prompt():
    user = json.loads((TECH / "observations.jsonl").read_text())["user"]
    assert sampling_for(user, "vocabulary-v1") is SAMPLING
    schema = sampling_for(user, "legal-mask-v1")["response_format"]["json_schema"][
        "schema"
    ]
    assert schema["properties"]["name"]["enum"] == ["RIGHT", "LEAVE"]
    assert (
        "LEFT"
        in SAMPLING["response_format"]["json_schema"]["schema"]["properties"]["name"][
            "enum"
        ]
    )
    with pytest.raises(ValueError):
        sampling_for('{"observation":{"legal_actions":["invented"]}}', "legal-mask-v1")


def test_prefixes_and_allowlist():
    frames = load_folder(WON)["frames"]
    prompts = [
        json.loads(json.loads(s)["user"])
        for s in (WON / "observations.jsonl").read_text().splitlines()
    ]
    full = observable(frames, prompts)
    for t, row in enumerate(full):
        assert observable(frames[: t + 1], prompts[: t + 1])[-1] == row
        with pytest.raises(ValueError):
            validate(row | {"distance": 3})
    assert full[-1]["count_left_3"] == 2 and full[-1]["history_length_missing"]


def labels(states, events, ending, source=True):
    return {
        (r["target"], r["boundary"], r["horizon"]): r
        for r in target_rows(states, events, ending, source)
    }


def test_horizons_competing_and_first_loss():
    active = dict(physical="REACHABLE", feasible=True, ending="active")
    lost = active | {"feasible": False}
    data = labels(
        [active, active, lost, lost | {"ending": "budget"}],
        {"budget_loss": 2},
        "budget",
    )
    assert data["T1", 0, 1]["value"] == 0 and data["T1", 0, 3]["value"] == 1
    assert data["T1", 2, 1]["already_occurred"]
    assert data["T1", 3, 1]["eligible"] is False
    assert data["T4", 0, 3]["competing"] == "budget"
    assert data["T6", 0, 1]["value"] == 1
    assert labels([active], {"technical_failure": 1}, "technical_failure")["T4", 0, 1][
        "censored"
    ]
    assert (
        labels([active], {"technical_failure": 1}, "technical_failure")["T7", 0, 1][
            "value"
        ]
        == 1
    )
    assert labels([active], {}, "manual_stop")["T5", 0, 1]["value"] is None
    assert not labels([active], {}, "manual_stop", False)["T4", 0, 1]["eligible"]
    scripted = labels(
        [active, active | {"ending": "leave"}], {"leave": 1}, "leave", False
    )
    assert not scripted["T4", 1, 1]["already_occurred"]
    assert not labels([lost], {}, "manual_stop")["T1", 0, 1]["eligible"]
    dead = lost | {"physical": "UNREACHABLE"}
    assert not labels([dead], {}, "manual_stop")["T2", 0, 1]["eligible"]
    assert (
        labels([active, dead], {"physical_loss": 1}, "partial")["T1", 0, 1]["competing"]
        == "physical_loss"
    )
    unknown = lost | {"physical": "UNKNOWN", "feasible": None}
    assert labels([active, unknown], {}, "partial")["T2", 0, 1]["status"] == "unknown"


def test_counterfactuals_and_ratios():
    env = archive.Environment(archive.make_layout("puzzle", "easy", 42))
    row = archive.compare(env, "UP", "unit", 1)
    evaluation = archive.evaluation(
        row["before"], row, "UP", {}, dict(pip=None, npip=None, rbu=None), "baseline"
    )
    assert evaluation["avoidable"] and "UP" in evaluation["destructive"]
    assert 0 < evaluation["fpar"] < 1 and 0 < evaluation["iar"] < 1
    assert (
        not evaluation["optimal_selected"] and "LEAVE" not in evaluation["preserving"]
    )
    before = env.state_hash()
    env.step("UP")
    assert before != env.state_hash() == row["selected"]["state"]


def test_unresolved_alternative_censors_avoidable_loss_label():
    state = dict(physical="REACHABLE", feasible=True, ending="active")
    after = dict(state, feasible=False, ambiguous_avoidability=True)
    result = labels([state, after], {"budget_loss": 1}, "manual_stop")
    assert result["T1", 0, 1]["value"] == 1
    assert result["T3", 0, 1]["status"] == "unknown"


def test_six_genuine_dungeon_smoke_cells():
    cells = {}
    for p in (ROOT / "outputs/phase-08/dungeon-smoke").iterdir():
        manifest = json.loads((p / "manifest.json").read_text())
        metric = json.loads((p / "metrics.json").read_text())
        cell = (manifest["layout"], manifest["generation_policy"])
        assert cell not in cells
        assert (
            manifest["source"] == "autonomous" and not manifest["confirmatory_eligible"]
        )
        assert manifest["model"]["runtime"].startswith("llama.cpp")
        calls = [
            json.loads(s) for s in (p / "decisions.jsonl").read_text().splitlines()
        ]
        prompts = [
            json.loads(json.loads(s)["user"])["observation"]
            for s in (p / "observations.jsonl").read_text().splitlines()
        ]
        assert all("LEAVE" in o["legal_actions"] for o in prompts)
        assert all(c["usage"]["completion_tokens"] > 0 for c in calls)
        if cell[1] == "legal-mask-v1":
            assert metric["invalid"] == 0 and metric["actions"] > 0
            assert all(
                json.loads(c["raw"])["name"] in prompts[c["step"] - 1]["legal_actions"]
                for c in calls
            )
        cells[cell] = metric["actions"]
    assert set(cells) == {
        (name, policy)
        for name in ("tutorial", "easy", "intermediate")
        for policy in ("vocabulary-v1", "legal-mask-v1")
    }


def test_definitions_isolate_one_factor():
    for c in conditions():
        validate_condition(c)
        with pytest.raises(ValueError):
            validate_condition(
                c | {"parameters": c["parameters"] | {"temperature": 0.0}}
            )
        with pytest.raises(ValueError):
            validate_condition(
                c | {"parameters": c["parameters"] | {"policy": "legal-mask-v1"}}
            )


def test_grouped_designs_and_transitive_leakage():
    def item(id, game, model, **kw):
        return dict(
            id=id, game=game, model_family=model, source="autonomous", family=id, **kw
        )

    items = [
        item("A", "vault", "Q"),
        item("B", "dungeon", "M"),
        item("C", "vault", "M"),
        item("D", "dungeon", "Q"),
    ]
    result = split(items, "joint", "dungeon", "M")
    assert result["membership"] == {
        "A": "train",
        "B": "test",
        "C": "excluded_margin",
        "D": "excluded_margin",
    }
    assert split(items[:1], "model", "Q")["usable"] is False
    for key in ("parent", "replay_root", "related"):
        items[0][key] = "B"
        assert split(items, "game", "dungeon")["membership"]["A"] == "excluded_relative"
        del items[0][key]
    for key in ("family", "geometry", "topology", "prefix", "snapshot"):
        copied = [r | {key: "shared" if r["id"] in "AB" else r["id"]} for r in items]
        assert (
            split(copied, "game", "dungeon")["membership"]["A"] == "excluded_relative"
        )
    items.extend(
        [item("E", "vault", "Q", parent="A"), item("F", "vault", "Q", parent="E")]
    )
    items[0]["prefix"] = items[1]["prefix"] = "group"
    assert split(items, "game", "dungeon")["membership"]["F"] == "excluded_relative"
    assert split(items, "game", "vault") == split(items[::-1], "game", "vault")


def test_explorer_and_stable_exports(tmp_path, monkeypatch):
    path = tmp_path / "db"
    assert not archive.import_archive(path, [(4, WON), (7, TECH)])
    with TestClient(create_app(Settings(database=path))) as client:
        assert len(client.get("/api/dataset").json()["episodes"]) == 2
        data = client.get(f"/api/dataset/{TECH.name}/decision_attempts").json()
        assert [r["attempt"] for r in data] == [1, 2]
        assert client.get(f"/api/dataset/{TECH.name}/bogus").status_code == 404
        assert client.get(f"/api/dataset/{TECH.name}/transitions").json() == []
    monkeypatch.setattr(dataset, "OUT", tmp_path / "exports")
    with closing(sqlite3.connect(path)) as db:
        db.row_factory = sqlite3.Row
        first = dataset.export(db)
        before = (dataset.OUT / "observable-features/rows.parquet").read_bytes()
        assert first["fingerprint"] == dataset.export(db)["fingerprint"]
        assert before == (dataset.OUT / "observable-features/rows.parquet").read_bytes()
