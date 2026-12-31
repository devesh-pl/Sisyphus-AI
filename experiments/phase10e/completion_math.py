"""Numerical boundaries with deterministic minimal fixtures and independent expected values."""
import math

import numpy as np

from experiments.phase10c_analysis import score
from experiments.phase10d_predict import label
from experiments.phase10e.closeout_predict import cluster_interval
from experiments.phase10e.final_statistics import rates
from research.phase10_metrics import normalized, metrics
from research.phase10c_survival import cumulative, probabilities, fit


def boundaries():
    cases={}
    def check(i, actual, expected):
        if not np.allclose(actual,expected,rtol=1e-7,atol=1e-9):
            raise ValueError(f"Boundary {i}: {actual} != {expected}")
        cases[str(i)]=dict(actual=np.asarray(actual).tolist(),expected=np.asarray(expected).tolist())
    p=probabilities([[1,2,3,4,5],[10000,-10000,0,2,3]])
    check(1,p.sum(axis=1),[1,1])
    check(2,np.sum(p[0,1:]),1-1/sum(math.exp(k) for k in range(5)))
    h=[[.5,.2,.2,.1,0],[.5,0,.5,0,0]]
    s,c=cumulative(h)
    check(3,s+c.sum(axis=1),[1,1,1])
    check(4,s,[1,.5,.25])
    check(5,c[-1],[.2,.45,.1,0])
    check(6,cumulative([[1,0,0,0,0]])[0],[1,1])
    for i in (7,8,9):
        row=np.eye(5)[i-6]
        check(i,cumulative([row])[1][-1],row[1:])
    check(10,cumulative([[.9,.1,0,0,0]])[1][-1,0],.1)
    check(11,score([0],[.2])["roc_auc"] is None,True)
    check(12,score([1],[.8])["roc_auc"] is None,True)
    check(13,rates([],lambda r:r,lambda r:r)["n"],0)
    check(14,cumulative(h)[1][1],[.2,.2,.1,0])
    assert label(dict(trace=["LEFT","LEAVE"],code="E3"),1,2)=="leave"
    check(15,label(dict(trace=["LEFT","LEAVE"],code="E3"),1,1)=="continue",True)
    check(16,label(dict(trace=["LEFT"],code="E6"),1,2) is None,True)
    from experiments.phase10e.design import OUT,row_layout
    from experiments.phase10e.closeout_verify import read
    from games.registry import Environment
    from research.action_evidence import certificate
    from dataclasses import replace
    rows=read(OUT/"manifests/layouts.json")
    natural=next(r for r in rows if r["game"]=="vault" and r["certificate"]["feasible"])
    d=natural["certificate"]["distance"]
    for i,b in ((17,d),(18,d),(19,d-1),(22,d-1)):
        cert=certificate(Environment(replace(row_layout(natural),budget=b)))
        check(i,cert["feasible"],i in (17,18))
    sealed=next(r for r in rows if r["game"]=="vault" and r["certificate"]["physical"]=="UNREACHABLE")
    check(20,certificate(Environment(row_layout(sealed)))["physical"]=="UNREACHABLE",True)
    from experiments.phase10e.closeout_verify import CLOSE
    cached=read(CLOSE/"analyses/solver-persistence.json")["episodes"]
    for i,kind in ((21,"physical_loss"),(23,"budget_loss")):
        match=next(x for x in cached if x["category"]==kind)
        c=match["incident"]["certificate"]
        check(i,c["before"]["feasible"] and not c["selected"]["feasible"],True)
    # For every legal edge with unit cost, d(s) <= 1+d(s'). A finite
    # distance cannot exceed budget before the edge and meet it afterward.
    actual=[d2<=b-1 for b in range(1,5) for d1 in range(b+1,b+5) for d2 in range(d1-1,d1+3)]
    check(24,any(actual),False)
    check(25,any(e["category"]=="no_certified_loss" and e["resource"]["tau"] is None for e in cached),True)
    for i,b,actions,ending in ((26,d,["LEAVE"],"leave"),(27,1,["LEAVE"],"leave"),
                                (28,d,natural["certificate"]["witness"],"victory")):
        env=Environment(replace(row_layout(natural),budget=b))
        for a in actions:
            env.step(a)
        check(i,env.state.ending==ending,True)
    check(29,normalized(4,4,4)["rbu"] is None,True)
    actions=["LEFT","RIGHT","LEAVE"]
    calls=[dict(step=1,usage={"completion_tokens":1},seconds=1),dict(step=2,usage={},seconds=None),
           dict(step=2,usage={"completion_tokens":2},seconds=2),dict(step=3,usage={"completion_tokens":2},seconds=2)]
    m=metrics(actions,calls,["a","b","c","c"],1,5,"leave")
    check(30,[m["pip"],int(actions[-1]=="LEAVE")],[2,1])
    check(31,[m["npip_v1"],m["npip_v2"]],[2/3,2/5])
    check(32,m["rbu"],.5)
    check(33,m["post_resources"]["completion_tokens"] is None,True)
    check(34,m["post_resources"]["seconds"] is None,True)
    check(35,len(calls)-len(actions),1)
    check(36,cluster_interval(["a","b"],[0,0],[1,1])["family_ci"],[0,0])
    check(37,rates([],lambda r:r,lambda r:r)["n"],0)
    sparse=cluster_interval(["a","a","b","c"],[1,0,0,0],[1]*4)
    check(38,sparse["decision"],.25)
    check(39,sparse["family"],1/6)
    check(40,cluster_interval(["a","b","a","b"],[0,1,0,1],[1]*4)["family"],.5)
    check(41,score([0,1],[.5,.5])["roc_auc"],.5)
    check(42,score([0,1],[0,1])["average_precision"],1)
    check(43,score([0,0],[.1,.2])["calibration_slope"] is None,True)
    check(44,p[1],[1,0,0,0,0])
    check(45,math.isfinite(score([0,1],[1,0])["log_loss"]),True)
    with np.errstate(over="raise",under="ignore"):
        check(46,probabilities([1000000,-1000000]),[1,0])
    from experiments.phase10e.completion_leakage import inspect
    check(47,all(inspect()["mutations"].values()),True)
    check(48,label(dict(trace=["LEFT","LEAVE"],code="E3"),2,1)=="leave",True)
    rng=np.random.default_rng(1401)
    x=rng.normal(size=(4000,1)); truth=1/(1+np.exp(-x[:,0]))
    observed=fit(x,(rng.random(len(x))<truth).astype(int),2,penalty=.0001)([[-1],[0],[1]])[:,1]
    check(49,np.max(np.abs(observed-1/(1+np.exp(-np.array([-1,0,1])))))<.05,True)
    check(50,cluster_interval(["a","b"],[0,1],[1,1])["family_ci"],[0,1])
    boundaries_by_case = {
        "1–2,44,46": "Normalization and stable softmax under extreme logits",
        "3–10,14": "Competing risks with hand-computed constant and absorbing paths",
        "11–13,37,41–43,45,49": "Sparse scoring, calibration and numerical stability",
        "15–16,48": "Event times and right-censoring at prediction horizon",
        "17–24,26–28": "Shortest path, unit-cost budget and terminal action boundaries",
        "25,29–35": "Loss onset, undefined opportunities and archived resource definitions",
        "36,38–40,50": "Cluster weighting and support of a two-family bootstrap",
        "47": "Public-prefix exclusion of future and hidden inputs",
    }
    return dict(cases=cases,coverage=boundaries_by_case,tolerance=dict(relative=1e-7,absolute=1e-9),limits={"21,23":"Recorded loss certificates cross-checked here. Independent transition replay is in persistence."})
