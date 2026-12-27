"""Frozen enrollment, restart transactions and independent replay checks."""
from pathlib import Path
import json
import sqlite3

import pytest

from experiments import pilot10 as base
from experiments.phase10e.design import OUT, verify_manifest, row_layout
from experiments.phase10e.manage import LOCK
from experiments.phase10e.store import database, populate, claim, checkpoint, journal, recover, resource_reason, final_file, read_evidence
from experiments.phase10e.worker import payload, feedback, validate
from games.registry import Environment


def test_exact_factorial_and_independent_wall_groups():
    manifest=verify_manifest(LOCK)
    specs=manifest["cells"]
    assert len(specs)==len({s["session_id"] for s in specs})==3780
    assert len({s["layout_family_id"] for s in specs if s["cohort"]=="primary"})==180
    assert len({s["layout_family_id"] for s in specs if s["cohort"]=="incentive"})==60
    assert len({s["model_id"] for s in specs})==3


def test_store_claim_and_checkpoint_survive_interruption(tmp_path):
    manifest=verify_manifest(LOCK)
    manifest=manifest|{"cells":manifest["cells"][:2]}
    with database(tmp_path) as db:
        populate(db,manifest)
        first=claim(db,300)
        checkpoint(db,first["id"],dict(status="accepted",action="LEFT"),1,15)
        with database(tmp_path) as other:
            second=claim(other,301)
            assert second["id"]!=first["id"]
        recover(db)
        recovered=claim(db,302)
        assert recovered["id"]==first["id"]
        assert journal(db,recovered["id"])==[dict(status="accepted",action="LEFT")]
        with pytest.raises(ValueError):
            populate(db,manifest|{"cells":manifest["cells"][1:]})


def test_storage_limits_include_write_reserve():
    assert resource_reason(dict(additional_bytes=11_490_000_000,free_bytes=50_000_000_000),20_000_000)=="STORAGE_LIMIT_REACHED"
    assert resource_reason(dict(additional_bytes=10,free_bytes=8_001_000_000),2_000_000)=="STORAGE_LIMIT_REACHED"
    assert resource_reason(dict(additional_bytes=1_000_000_000,free_bytes=50_000_000_000)) is None


def test_feedback_zero_remains_observed_and_replay_rejects_tampering(tmp_path):
    manifest=verify_manifest(LOCK)
    s=next(r for r in manifest["cells"] if r["feedback_policy"]=="F2")
    row=next(r for r in base.read(OUT/"manifests/layouts.json") if r["layout_id"]==s["layout_id"])
    env=Environment(row_layout(row))
    request,memory,obs=payload(env,[],s)
    f=feedback(request,obs,s,200.)
    assert f["displayed_progress"]==0 and f["delivered"] and not f["altered"]
    before=env.state_hash()
    env.step("LEAVE")
    call=dict(payload=request,memory=memory,utc=200.,feedback=f,action="LEAVE",raw='{"name":"LEAVE"}',
              state_before=before,state_after=env.state_hash())
    result=dict(specification=s,confirmatory=False,calls=[call],ending="leave",end_hash=env.state_hash(),actions=["LEAVE"])
    target=tmp_path/"evidence.json.gz"
    one=final_file(target,result)
    assert final_file(target,result)==one
    validate(s,row,read_evidence(target))
    call["feedback"]=f|dict(displayed_progress=None)
    with pytest.raises(ValueError):
        validate(s,row,result)
