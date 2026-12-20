import pytest
from diagnosis.validation import CASES, evaluate
from experiments.phase09 import normalized
from research.action_evidence import certificate
from games.registry import Environment, make_layout


@pytest.mark.parametrize("case", CASES)
@pytest.mark.parametrize("orientation", ["original", "horizontal", "rotate90"])
def test_independent_landmark(case, orientation):
    row = evaluate(case, orientation, "integrated")
    assert row["onset"] == case[-1]
    if case[-1]:
        assert row["avoidable"] is True


def test_budget_and_unknown():
    assert [normalized(7, k) for k in (1, 1.5, 2)] == [7, 11, 14]
    with pytest.raises(ValueError):
        normalized(None, 2)
    assert normalized(None, 2, 9) == 9
    assert (
        certificate(Environment(make_layout("puzzle", "easy", 42)), limit=0)["physical"]
        == "UNKNOWN"
    )


def test_prospective_probe_isolation():
    from diagnosis.evidence import probe_eligibility

    assert probe_eligibility("C2", "autonomous", True, True)
    assert not probe_eligibility("C5", "autonomous", True, True)
    assert not probe_eligibility("C7", "autonomous", True, True)
    assert not probe_eligibility("C2", "scripted", True, True)


def test_sidecar_idempotent_and_linked(tmp_path):
    import sqlite3
    from diagnosis.store import ingest, path_for

    db = tmp_path / "lab"
    ingest(db)
    ingest(db)
    with sqlite3.connect(path_for(db)) as conn:
        assert conn.execute("SELECT count(*) FROM certificates").fetchone()[0] >= 43
        assert conn.execute("SELECT count(*) FROM branches").fetchone()[0] >= 8
        assert not conn.execute("PRAGMA foreign_key_check").fetchall()


def test_branch_never_issues_or_mutates(monkeypatch):
    from experiments.phase09 import diagnose
    from research.archive import discover
    import secrets

    monkeypatch.setattr(
        secrets, "token_hex", lambda *_: pytest.fail("Unexpected issuance")
    )
    p = next(p for _, p in discover() if p.name.startswith("2882ad"))
    before = {f: f.read_bytes() for f in p.iterdir() if f.is_file()}
    d = diagnose(p)
    assert d["decisive"]["step"] == 1
    assert d["decisive"]["alternatives"]["LEFT"]["witness_positions"]
    assert all(f.read_bytes() == b for f, b in before.items())


def test_equal_routes_and_single_option():
    from games.chambers import ChamberLayout
    from research.action_evidence import compare

    rows = ("#####", "#.S.#", "#...#", "#.CT#", "#####")
    env = Environment(ChamberLayout(rows, 42, 12, family="puzzle"))
    assert set(compare(env, "LEFT", "fixture", 1)["optimal"]) == {"LEFT", "DOWN"}
    env = Environment(make_layout("puzzle", "tutorial", 42))
    assert set(env.legal_actions()) - {"LEAVE"} == {"RIGHT"}


def test_truncation_is_measured_and_zero_action_is_technical():
    from agents.maze_observation import make_prompt, visible, SYSTEM
    from experiments.phase09 import diagnose
    from research.archive import discover

    env = Environment(make_layout("vault", "corridor", 42))
    obs = visible(env, None)
    prompt, _ = make_prompt(obs, [], "last5")
    _, sel = make_prompt(
        obs,
        [{"action": "LEFT"}] * 5,
        "last5",
        len(SYSTEM.encode()) + len(prompt.encode()),
    )
    assert sel["context_trimmed"] == 5
    src = next(p for _, p in discover() if p.name.startswith("a8fc867"))
    d = diagnose(src)
    assert {"F07", "F09"} <= set(d["labels"])
    assert d["decisive"] is None and d["actions"] == []


def test_warning_is_prefix_only():
    from diagnosis.evidence import warning
    from research.observable import observable
    from backend.lab_archive import load_folder
    from research.archive import discover

    p = next(p for _, p in discover() if p.name.startswith("e2313"))
    frames = load_folder(p)["frames"]
    all_features = observable(frames, [])
    for t in range(len(frames)):
        assert warning(all_features, t) == warning(observable(frames[: t + 1], []), t)
