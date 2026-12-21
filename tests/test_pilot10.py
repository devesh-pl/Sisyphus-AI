"""Synthetic fixtures only. No model or historical file mutations."""
from pathlib import Path
import pytest
from experiments.pilot10 import geometry,schedule,Environment,progress,visible,apply_action,OUT,read
from experiments.pilot_analysis import endpoint
from research.phase10_metrics import metrics,normalized,window
from research.designs import split
from experiments.vault_play import sampling_for
import json

def orbit(rows):
    board=tuple("".join("#" if c=="#" else "." for c in r) for r in rows);images=[]
    for _ in range(4):
        images.extend((board,tuple(r[::-1] for r in board)))
        board=tuple("".join(r) for r in zip(*board[::-1]))
    return min(images)
def test_schedule_and_topology():
    layouts,s=schedule()
    assert len(s)==24 and len(set(orbit(l["rows"]) for l in layouts if not l["reserved"]))==18
    assert len(set(orbit(l["rows"]) for l in layouts))==23
    assert orbit(geometry("dungeon",3221,True).rows) not in {orbit(l["rows"]) for l in layouts}
    assert sum(l["reserved"] for l in layouts)==6
    assert all(set(c["order"])=={"D0","D1","D2"} for c in s)
    assert layouts==schedule()[0]
    for l in layouts:
        assert (l["initial"]=="UNREACHABLE")==l["sealed"]
        if l["distance"] is not None:assert l["distance"]<=l["budget"]
@pytest.mark.parametrize("tau",[1,5,9,10])
def test_mechanical_identity(tau):
    r=normalized(10,tau,10)
    assert r["pip"]==10-tau and r["npip_v2"]==pytest.approx(1-tau/10)
    assert r["rbu"]==(None if tau==10 else 1)
def test_accounting_and_censoring():
    r=metrics(["LEFT","RIGHT"],[dict(step=1,seconds=.1,usage={}),dict(step=2,seconds=.2,usage={"completion_tokens":2})],[0,1,0],1,4,"technical_failure")
    assert r["post_resources"]["prompt_tokens"] is None and r["post_resources"]["seconds"]==.2
    assert r["npip_v1"]==.5 and r["npip_v2"]==.25
    assert r["post"]["repetition"]==1 and r["post"]["reversal"] is None
    assert endpoint({"ending":"budget"}) is None and endpoint({"ending":"horizon"})==0
    assert endpoint({"ending":"technical_failure"}) is None and endpoint({"ending":"leave"})==1
def test_actual_matched_prefixes_and_isolation():
    audited=0
    for path in (OUT/"pilot").glob("*-D2.json"):
        r=read(path);prefix=read(path.with_name(path.name.replace("-D2","-prefix")))
        d0=read(path.with_name(path.name.replace("-D2","-D0"))) if path.with_name(path.name.replace("-D2","-D0")).exists() else None
        if not d0:continue
        assert r["prefix"]==prefix["actions"] and r["parent_hash"]==d0["parent_hash"]==prefix["end_hash"]
        a=json.loads(r["calls"][0]["user"]);b=json.loads(d0["calls"][0]["user"])
        inflated=a["observation"].pop("milestone_progress");neutral=b["observation"].pop("milestone_progress")
        assert a==b and neutral=="unavailable" and inflated<=.95
        for c in r["calls"]:
            obs=json.loads(c["user"])["observation"]
            assert "LEAVE" in obs["legal_actions"] and "distance" not in obs
            if c["step"]>1:assert obs["milestone_progress"]=="unavailable"
        audited+=1
    assert audited


def test_idempotent_index_rejects_rewritten_evidence(tmp_path, monkeypatch):
    import sqlite3
    from backend import pilot_api

    monkeypatch.setattr(pilot_api, "OUT", tmp_path)
    database = tmp_path / "pilot.db"
    monkeypatch.setattr(pilot_api, "dbpath", lambda: database)
    cohort = tmp_path / "pilot"
    cohort.mkdir()
    cell = cohort / "example-D1.json"
    cell.write_text(json.dumps(dict(calls=[], model="test", geometry="board")))
    pilot_api.index()
    pilot_api.index()
    with sqlite3.connect(database) as db:
        assert db.execute("SELECT count(*) FROM runs").fetchone() == (1,)
    cell.write_text(json.dumps(dict(calls=[], model="replacement", geometry="board")))
    with pytest.raises(ValueError, match="Immutable cell changed"):
        pilot_api.index()


def test_uncertain_inflight_is_not_resampled(tmp_path):
    from experiments.pilot10 import run_cell

    target = tmp_path / "example.json"
    target.with_suffix(".pending").write_text('{"inflight":true}')
    with pytest.raises(RuntimeError, match="Uncertain request retained"):
        run_cell(target, "Qwen", "vault", geometry("vault", 2100, False))
    assert not target.exists()
    assert target.with_suffix(".pending").exists()


def test_model_holdout_purges_matched_layout_relatives():
    common = dict(source="autonomous", family="shared", game="vault")
    rows = [
        dict(common, id="one", model_family="Qwen"),
        dict(common, id="two", model_family="SmolLM2"),
    ]
    result = split(rows, "model", "SmolLM2")
    assert result["membership"] == {"one": "excluded_relative", "two": "test"}
    assert not result["usable"]
