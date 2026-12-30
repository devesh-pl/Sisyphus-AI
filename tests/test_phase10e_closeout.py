"""Closed-cohort integrity, time separation, inference isolation and numerical boundaries."""
import gzip
import json
import sqlite3
import time

import numpy as np
import pytest

from experiments.phase10e import closeout_verify as cv
from experiments.phase10e.closeout_collect import Collector, allowed
from experiments.phase10e.closeout_data import persistence
from experiments.phase10e.closeout_predict import cluster_interval
from experiments.phase10e.design import digest
from experiments.phase10e.store import read_evidence
from experiments.phase10d_analysis import prospective
from experiments.phase10d_predict import encode, label
from experiments.phase10c_analysis import score
from research.phase10c_survival import cumulative, fit


@pytest.fixture
def closed(tmp_path,monkeypatch):
    """Two real raw records in a disposable offline store with an expired collection grant."""
    m=cv.read(cv.LOCK)
    selected=m["cells"][:2]
    root=tmp_path/"outputs"
    run=root/"checkpoints"
    run.mkdir(parents=True)
    cv.write(root/"manifests/layouts.json",cv.read(cv.OUT/"manifests/layouts.json"))
    lock=root/"manifests/full_enrollment.json"
    cv.write(lock,m|dict(cells=selected))
    (root/"evidence").mkdir()
    with sqlite3.connect(run/"execution.sqlite") as db:
        db.execute("create table cells(id,specification,result,sha256,state,actions)")
        db.execute("create table events(kind)")
        for s in selected:
            rel="evidence/"+s["session_id"]+".json.gz"
            p=root/rel
            p.write_bytes((cv.OUT/rel).read_bytes())
            v=read_evidence(p)
            db.execute("insert into cells values(?,?,?,?,?,?)",(s["session_id"],json.dumps(s),rel,digest(p),"VALIDATED",len(v["actions"])))
            db.executemany("insert into events values(?)",[(kind,) for _ in v["calls"] for kind in ("REQUEST_DISPATCHED","REQUEST_RESOLVED")])
    for k,v in dict(OUT=root,RUN=run,LOCK=lock,VERIFY=root/"closeout/verification",verify_manifest=cv.read).items():
        monkeypatch.setattr(cv,k,v)
    return root


def test_expiry_partial_resume_and_preservation(closed):
    assert cv.read(cv.LOCK)["protocol"]["deadline"]<time.time()
    good=cv.verify()
    assert good["validated"]==2 and good["verdict"]=="FULL_ENROLLMENT_VERIFIED"
    path=cv.VERIFY/"enrollment-verification-final.json"
    sha=digest(path)
    partial=cv.verify(deadline=0)
    assert partial["validated"]==0 and len(partial["pending"])==2 and digest(path)==sha
    resumed=cv.verify(resume=True)
    assert resumed["validated"]==2 and resumed["attempt"]!=good["attempt"]


@pytest.mark.parametrize("defect",["missing","digest","extra","duplicate"])
def test_evidence_defect(closed,defect):
    files=sorted((closed/"evidence").glob("*"))
    if defect=="missing":
        files[0].unlink()
    elif defect=="digest":
        files[0].write_bytes(b"damaged")
    elif defect=="extra":
        (files[0].parent/"unexpected.json.gz").write_bytes(files[0].read_bytes())
    else:
        files[1].unlink()
        files[1].hardlink_to(files[0])
    assert cv.verify()["verdict"]=="PARTIAL"


@pytest.mark.parametrize("job",[{"category":"primary"},{"category":"incentive"},{"category":"representation","history_valid":True},
                                {"category":"landmark","status":"EARLY_END"},{"category":"landmark","status":"INAPPLICABLE"}])
def test_inference_exclusions(job):
    assert not allowed(job)
    engine=Collector({"cell":job},{"allow":["landmark","representation"]})
    with pytest.raises(PermissionError):
        engine.request("cell",0,{},lambda _:None)


def test_eligible_landmark_requires_current_authorization():
    engine=Collector({},dict(deadline=time.time()-1))
    with pytest.raises(InterruptedError):
        engine.guard()
    assert allowed(dict(category="landmark",status="ELIGIBLE"))


def test_persistence_leave_and_zero_opportunity():
    row=dict(actions=["LEFT","LEAVE"],n=2,budget=4)
    p=persistence(row,[],1)
    assert (p["post_actions"],p["post_gameplay"],p["post_leave"],p["gameplay_rbu"])==(1,0,1,0)
    assert persistence(row|dict(budget=2),[],2)["rbu"] is None


def test_cluster_weighting():
    result=cluster_interval(["a","a","b"],[0,0,1],[1,1,1])
    assert result["decision"]==pytest.approx(1/3)
    assert result["family"]==.5


def test_rare_events_and_competing_risks():
    assert score([0,0],[.1,.2])["roc_auc"] is None
    assert score([0,1],[.2,.2])["average_precision"]==.5
    s,i=cumulative([[.7,.1,.1,.1,0],[0,0,1,0,0]])
    assert np.allclose(s+i.sum(1),1) and np.allclose(i[-1],[.1,.8,.1,0])
    rng=np.random.default_rng(1401)
    x=rng.normal(size=(4000,1))
    p=1/(1+np.exp(-x[:,0]))
    y=(rng.random(len(x))<p).astype(int)
    predicted=fit(x,y,2,penalty=.0001)([[-1],[0],[1]])[:,1]
    assert np.max(np.abs(predicted-1/(1+np.exp(-np.array([-1,0,1])))))<.05


def test_prefix_invariance_and_nested_design():
    p=next((cv.OUT/"evidence").glob("*.json.gz"))
    v=read_evidence(p)
    o=json.loads(v["calls"][0]["payload"]["messages"][1]["content"])["observation"]
    x=prospective([],o,[],[],v["specification"]["budget"])
    e={"trace":v["actions"].copy(),"model":"A","game":"B","code":"E5"}
    vocab=dict(model=["A"],game=["B"],interaction=[("A","B")])
    r=dict(episode=e,features=x)
    b7=encode(r,7,vocab)
    b8=encode(r,8,vocab)
    e["trace"]=["LEAVE"]
    assert b8==encode(r,8,vocab) and b8[:len(b7)]==b7
    assert x["decision"]==1 and x["remaining"]==x["initial_budget"]
