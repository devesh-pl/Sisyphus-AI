"""Guard against accidental model access from final analysis."""
import subprocess
import sys

from experiments.phase10e.final_offline import deny_runtime


def test_offline_guard_denies_socket_and_process_starts():
    source = """
import socket, subprocess, sys
from experiments.phase10e.final_offline import deny_runtime
sys.addaudithook(deny_runtime)
with socket.socket() as conn:
    for action in (lambda: conn.connect(('127.0.0.1', 1)), lambda: subprocess.run(['/usr/bin/true'])):
        try:
            action()
        except PermissionError:
            continue
        raise AssertionError("Forbidden call was allowed")
"""
    subprocess.run([sys.executable, "-c", source], check=True)


def test_guard_allows_ordinary_json_reads():
    deny_runtime("open",("record.json","r",0))


import numpy as np
import pytest

from experiments.phase10c_analysis import score
from experiments.phase10d_predict import label
from experiments.phase10e.closeout_predict import cluster_interval
from research.phase10_metrics import metrics
from research.phase10c_survival import cumulative, probabilities


@pytest.mark.parametrize(("hazards","expected_s","expected_ci"), [
    ([[1,0,0,0,0]], [1,1], [0,0,0,0]),
    ([[0,1,0,0,0]], [1,0], [1,0,0,0]),
    ([[0,0,1,0,0]], [1,0], [0,1,0,0]),
    ([[0,0,0,1,0]], [1,0], [0,0,1,0]),
    ([[.5,.25,0,.25,0],[.5,0,.5,0,0]], [1,.5,.25],[.25,.25,.25,0]),
])
def test_exact_competing_events(hazards, expected_s, expected_ci):
    s,incidence=cumulative(hazards)
    np.testing.assert_allclose(s,expected_s)
    np.testing.assert_allclose(incidence[-1],expected_ci)
    np.testing.assert_allclose(s+incidence.sum(1),1)


@pytest.mark.parametrize("row",[[.9,.2,0,0,0],[1.1,-.1,0,0,0],[np.nan,0,0,0,0],[0,0,0,0,0]])
def test_invalid_hazards_rejected(row):
    with pytest.raises(ValueError):
        cumulative([row])


def test_extreme_and_constant_predictions():
    p=probabilities([[100000,-100000,1],[-100000,-100000,-100000]])
    np.testing.assert_allclose(p[0],[1,0,0])
    np.testing.assert_allclose(p[1],[1/3]*3)
    perfect=score([1,0],[1,0])
    assert perfect["roc_auc"]==1 and np.isfinite(perfect["log_loss"])
    const=score([1,0],[.5,.5])
    assert const["roc_auc"]==.5 and const["calibration_slope"] is None


def test_npip_and_missing_telemetry():
    actions=["LEFT","RIGHT","LEAVE"]
    calls=[dict(step=1,usage={"completion_tokens":3},seconds=1),dict(step=2,usage={},seconds=None),
           dict(step=3,usage={"completion_tokens":2},seconds=.5)]
    r=metrics(actions,calls,["a","b","a","a"],1,5,"leave")
    assert r["npip_v1"]==pytest.approx(2/3) and r["npip_v2"]==.4 and r["rbu"]==.5
    assert r["post_resources"]["completion_tokens"] is None
    assert r["post_resources"]["seconds"] is None


def test_identical_pairs_and_sparse_discordance():
    ids=["A","A","B","C"]
    a=cluster_interval(ids,[0,0,0,0],[1]*4)
    assert a["family_ci"]==[0,0]
    b=cluster_interval(ids,[1,0,0,0],[1]*4)
    assert b["decision"]==.25 and b["family"]==pytest.approx(1/6)
    assert b["family_ci"][0]==0


def test_horizon_uses_last_available_action_and_unknown_truncation():
    e={"trace":["LEFT","LEFT","LEAVE"],"code":"E3"}
    assert label(e,2,1)=="continue" and label(e,2,2)=="leave"
    assert label(e|{"code":"E4"},3,1)=="victory"
    assert label(e|{"code":"E6"},3,2) is None
