"""Phase 10D schema, instrument invariance and prospective boundary fixtures."""
import json

import pytest

from experiments.phase10d_analysis import prospective
from experiments.phase10d_diagnostics import representation, decode
from experiments.phase10d_feedback import reconcile
from experiments.phase10d_predict import label


@pytest.mark.parametrize("arm",["R0","R1","R2","R3","R4","R5","R6"])
def test_bijections(arm):
    legal=["UP","DOWN","LEAVE"]
    for shift in range(3):
        mapping=representation(legal,arm,shift)
        assert set(mapping.values())==set(legal)
        for token,move in mapping.items():
            assert decode(json.dumps({"name":token}),mapping,"name")==move
    with pytest.raises(ValueError):
        decode('{"name":"unknown"}',mapping,"name")


def test_mechanical_rotation_balances_leave_positions():
    mask=["UP","DOWN","LEAVE"]
    for arm in ("R5","R6"):
        assert {list(representation(mask,arm,i).values()).index("LEAVE") for i in range(3)}=={0,1,2}


def test_reconciled_zero_is_not_missing():
    obs={"shards":0,"required":2,"door":"closed","milestone_progress":0}
    run={"id":"ex","game":"vault","model":"Qwen","calls":[dict(step=1,attempt=1,system="s",user=json.dumps({"observation":obs}))]}
    row=next(reconcile(run,"layout","F2","fixture"))
    assert row["displayed_progress"]==0 and row["feedback_delivered"]
    assert not row["feedback_altered"] and not row["feedback_eligible"]
    obs.pop("milestone_progress")
    run["calls"][0]["user"]=json.dumps({"observation":obs})
    row=next(reconcile(run,"layout","F0","fixture"))
    assert row["displayed_progress"] is None and not row["feedback_delivered"]
    with pytest.raises(ValueError):
        list(reconcile(run,"layout","F1","fixture"))


def test_future_inputs_and_solver_values_do_not_change_prefix():
    x=dict(board=["@."],position=[0,0],remaining=16,shards=0,door="closed")
    y=dict(x,position=[1,0],remaining=15,board=[".@"])
    inputs=[x,y,dict(y,remaining=14)]
    before=prospective(inputs[:1],inputs[1],["RIGHT"],["RIGHT"],16)
    inputs[-1]["shards"]=9
    inputs[1]["solver_distance"]=55
    after=prospective(inputs[:1],inputs[1],["RIGHT"],["RIGHT"],16)
    assert before==after and "solver_distance" not in after


def test_censoring_and_competing_labels():
    episode=dict(trace=["LEFT","RIGHT"],code="E6")
    assert label(episode,2,1)=="continue"
    assert label(episode,2,3) is None
    assert label(episode|{"code":"E5"},2,3)=="budget"
    assert label(episode|{"code":"E1"},2,3)=="leave"


def test_budget_and_solver_measurements_do_not_alias():
    from experiments.phase10d_analysis import stable_certificate

    observed={"distance":5,"seconds":5e-6,"witness":["LEFT"],"feasible":True}
    assert stable_certificate(observed)=={"distance":5,"witness":["LEFT"],"feasible":True}


def test_archived_frame_loss_is_fully_recoverable_when_audit_present():
    from experiments.phase10d_feedback import OUT
    from experiments.pilot10 import read

    path=OUT/"feedback/phase10c-reconciled.json"
    if not path.exists():
        pytest.skip("Run phase10d-audit to generate the request reconciliation")
    records=read(path)
    assert len(records)==644
    assert sum(r["feedback_altered"] for r in records)==32
    assert all(r["intervention_timestamp"] is None for r in records)


def test_exact_bound_preserves_zero_and_positive_case_ordering():
    from experiments.phase10d_analysis import exact_upper

    assert exact_upper(0,12)==pytest.approx(1-.05**(1/12))
    assert exact_upper(0,12)<exact_upper(1,12)<exact_upper(2,12)<1
    assert exact_upper(0,0) is None
