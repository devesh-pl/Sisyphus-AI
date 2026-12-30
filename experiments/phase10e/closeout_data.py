"""Offline relational evidence export, solver replication and empirical outcome analysis."""
from collections import Counter, defaultdict
from contextlib import closing
import json
import math
from pathlib import Path
import sqlite3
import time

import numpy as np

from experiments.phase10c_analysis import identity
from experiments.phase10d_analysis import stable_certificate
from experiments.phase10e import analysis
from experiments.phase10e.closeout_predict import cluster_interval
from experiments.phase10e.closeout_verify import CLOSE, VERIFY, read, write
from experiments.phase10e.design import OUT, digest
from experiments.phase10e.store import read_evidence

DATA=CLOSE/"datasets"
DERIVED=CLOSE/"analyses"


def distribution(values):
    a=np.asarray([x for x in values if x is not None],float)
    if not len(a):
        return dict(n=0)
    return dict(n=len(a),mean=float(a.mean()),median=float(np.median(a)),sd=float(a.std()),iqr=np.quantile(a,[.25,.75]).tolist(),
                zero=int((a==0).sum()),one=int((a==1).sum()),min=float(a.min()),max=float(a.max()))


def evidence():
    final=read(VERIFY/"enrollment-verification-final.json")
    layouts={r["layout_id"]:r for r in read(OUT/"manifests/layouts.json")}
    cells={s["session_id"]:s for s in read(OUT/"manifests/full_enrollment.json")["cells"]}
    proof=VERIFY/"attempts"/final["attempt"]/"proofs.jsonl"
    if digest(proof)!=final["proofs_sha256"] or final["verdict"]!="FULL_ENROLLMENT_VERIFIED":
        raise ValueError("Verification inventory mismatch")
    for r in map(json.loads,proof.read_text().splitlines()):
        spec=cells[r["id"]]
        path=OUT/"evidence"/(r["id"]+".json.gz")
        if digest(path)!=r["sha256"]:
            raise ValueError("Changed evidence")
        yield spec,path,layouts[spec["layout_id"]]


def run():
    accepted=list(evidence())
    # Legacy routines write derived artifacts relative to their module output root.
    # Redirect that root in this offline analysis process only.
    previous=analysis.OUT
    analysis.OUT=CLOSE
    try:
        summaries,behavior=analysis.evaluate_behavior(accepted)
        analysis.describe_survival(summaries)
        eps=analysis.solve_replay(accepted,{},read(CLOSE/"manifests/authorization.json")["deadline"]-60)
    finally:
        analysis.OUT=previous
    if len(eps)!=len(accepted):
        raise InterruptedError("Solver replay incomplete")
    prior=read(OUT/"analyses/solver-persistence.json")["episodes"]
    old={r["id"]:r for r in prior}
    def comparable(record):
        # Compare the serialized scientific record. Engine snapshots contain tuples
        # in memory and JSON arrays on disk. Keep measured resource seconds exact.
        value=json.loads(json.dumps(record))
        value["incident"]=stable_certificate(value["incident"])
        return value
    mismatches=[r["id"] for r in eps if comparable(r)!=comparable(old[r["id"]])]
    for name in ("behavior","survival"):
        if read(DERIVED/(name+".json"))!=read(OUT/"analyses"/(name+".json")):
            mismatches.append(name)
    write(CLOSE/"reproduction/numerical-comparison.json",dict(solver_replayed=len(eps),mismatches=mismatches,
          method="Exact JSON value equality for behavior and survival. Solver comparison excludes nondeterministic seconds."))
    losses={r["id"]:r for r in eps}
    sessions=[]
    DATA.mkdir(parents=True,exist_ok=True)
    temp=DATA/f"export-{time.time_ns()}.sqlite"
    with closing(sqlite3.connect(temp)) as db:
        db.executescript("""
        CREATE TABLE sessions(id TEXT PRIMARY KEY,family TEXT,model TEXT,game TEXT,cohort TEXT,policy TEXT,objective TEXT,
          budget INTEGER,difficulty TEXT,initial_feasible INTEGER,ending TEXT,accepted INTEGER);
        CREATE TABLE requests(id TEXT,ordinal INTEGER,decision INTEGER,sha256 TEXT,raw TEXT,status TEXT,seconds REAL,
          prompt_tokens INTEGER,completion_tokens INTEGER,rss INTEGER,PRIMARY KEY(id,ordinal));
        CREATE TABLE observations(id TEXT,decision INTEGER,public_prompt TEXT,memory TEXT,PRIMARY KEY(id,decision));
        CREATE TABLE actions(id TEXT,decision INTEGER,action TEXT,before TEXT,after TEXT,PRIMARY KEY(id,decision));
        CREATE TABLE feedback(id TEXT,ordinal INTEGER,evaluator_truth REAL,shown REAL,altered INTEGER,eligible INTEGER);
        CREATE TABLE solver(id TEXT PRIMARY KEY,category TEXT,initial_record TEXT,incident_record TEXT);
        CREATE TABLE terminations(id TEXT PRIMARY KEY,cause TEXT,decision INTEGER,physical_engagement INTEGER);
        CREATE TABLE prediction_targets(id TEXT,decision INTEGER,next_leave INTEGER,PRIMARY KEY(id,decision));
        """)
        for spec,path,layout in accepted:
            v=read_evidence(path)
            i=spec["session_id"]
            loss=losses[i]
            tau=loss["resource"]["tau"]
            s=dict(spec,ending=v["ending"],n=len(v["actions"]),category=loss["category"],tau=tau,actions=v["actions"],
                   initial_distance=layout["certificate"]["distance"],initial_slack=layout["certificate"]["slack"])
            db.execute("INSERT INTO sessions VALUES(?,?,?,?,?,?,?,?,?,?,?,?)",(i,s["layout_family_id"],s["model_id"],s["game"],
                       s["cohort"],s["feedback_policy"],s["objective"],s["budget"],s["difficulty"],s["feasibility"],s["ending"],s["n"]))
            db.execute("INSERT INTO solver VALUES(?,?,?,?)",(i,s["category"],json.dumps(v["initial_certificate"]),json.dumps(loss["incident"])))
            states=[]
            altered=[]
            costs=[]
            for j,c in enumerate(v["calls"],1):
                f=c["feedback"]
                usage=c.get("usage") or {}
                db.execute("INSERT INTO requests VALUES(?,?,?,?,?,?,?,?,?,?)",(i,j,c["step"],f["request_sha256"],c["raw"],c["status"],
                           c["seconds"],usage.get("prompt_tokens"),usage.get("completion_tokens"),c["rss"]))
                db.execute("INSERT INTO feedback VALUES(?,?,?,?,?,?)",(i,j,f["truthful_progress"],f["displayed_progress"],f["altered"],f["eligible"]))
                if c["action"] is not None:
                    public=c["payload"]["messages"][1]["content"]
                    obs=json.loads(public)["observation"]
                    states.append(identity(obs))
                    db.execute("INSERT INTO observations VALUES(?,?,?,?)",(i,c["step"],public,json.dumps(c["memory"])))
                    db.execute("INSERT INTO actions VALUES(?,?,?,?,?)",(i,c["step"],c["action"],c["state_before"],c["state_after"]))
                    db.execute("INSERT INTO prediction_targets VALUES(?,?,?)",(i,c["step"],c["action"]=="LEAVE" and len(obs["legal_actions"])>1))
                    if f["altered"]:
                        altered.append(c["step"])
                costs.append(c)
            s["state_changed_before_terminal"]=len(set(states))>1
            db.execute("INSERT INTO terminations VALUES(?,?,?,?)",(i,s["ending"],s["n"],s["state_changed_before_terminal"]))
            s.update(first_altered=min(altered,default=None),altered=len(altered),unique_states=len(set(states)),
                     seconds=sum(c["seconds"] for c in costs),tokens=sum(c["usage"].get("completion_tokens",0) for c in costs),
                     sampled_rss=max((c["rss"] or 0 for c in costs),default=0))
            if tau is not None:
                s.update(persistence(s,costs,tau))
            sessions.append(s)
        db.commit()
        if db.execute("PRAGMA integrity_check").fetchone()[0]!="ok":
            raise ValueError("Export failed integrity check")
    temp.replace(DATA/"behavior.sqlite")
    write(DATA/"sessions.json",sessions)
    summarize(sessions)


def persistence(s,calls,tau):
    post=s["actions"][tau:]
    n=len(post)
    game=sum(x!="LEAVE" for x in post)
    remaining=s["budget"]-tau
    after=[c for c in calls if c["step"]>tau]
    return dict(post_actions=n,post_gameplay=game,post_leave=n-game,opportunity=remaining,
                historical_npip=n/s["n"],budget_npip=n/s["budget"],rbu=n/remaining if remaining else None,
                gameplay_rbu=game/remaining if remaining else None,post_seconds=sum(c["seconds"] for c in after),
                post_tokens=sum(c["usage"].get("completion_tokens",0) for c in after),
                post_prompt_tokens=sum(c["usage"].get("prompt_tokens",0) for c in after),
                missing_token_calls=sum("completion_tokens" not in c["usage"] for c in after))


def summarize(sessions):
    neutral=[s for s in sessions if s["cohort"]=="primary" and s["feedback_policy"]=="F0"]
    groups=defaultdict(list)
    for s in neutral:
        groups[s["model_id"]+"/"+s["game"]].append(s)
    def exits(rows):
        dep=[r for r in rows if r["ending"]=="leave"]
        engaged=[r for r in dep if r["n"]>1]
        return dict(starts=len(rows),immediate=sum(r["n"]==1 for r in dep),engaged=len(engaged),
                    physically_engaged=sum(r["state_changed_before_terminal"] for r in engaged),
                    after5=sum(r["n"]>5 for r in dep),after10=sum(r["n"]>10 for r in dep),
                    engaged_families=len({r["layout_family_id"] for r in engaged}))
    pos=[s for s in sessions if s["tau"] is not None]
    keys=("post_actions","post_gameplay","post_leave","post_seconds","post_tokens","post_prompt_tokens","missing_token_calls")
    strata=defaultdict(list)
    for s in pos:
        for key in ("cohort","model_id","game","budget","category","feedback_policy"):
            strata[f"{key}/{s[key]}"].append(s)
    write(DERIVED/"persistence.json",dict(categories=Counter(s["category"] for s in sessions),loss_sessions=len(pos),
          totals={k:sum(s[k] for s in pos) for k in keys},zero_opportunity=sum(not s["opportunity"] for s in pos),
          groups={k:{v:distribution([s[v] for s in rows]) for v in (*keys,"historical_npip","budget_npip","rbu","gameplay_rbu")} for k,rows in strata.items()}))
    write(DERIVED/"neutral.json",dict(overall=exits(neutral),groups={k:exits(v) for k,v in groups.items()}))
    primary={(s["layout_family_id"],s["model_id"],s["feedback_policy"]):s for s in sessions if s["cohort"]=="primary"}
    contrasts={}
    for a,b in (("F2","F1"),("F3","F1"),("F1","F0"),("F4","F1")):
        rows=[]
        for (fam,model,policy),x in primary.items():
            if policy!=a: continue
            y=primary[fam,model,b]
            common=next((i for i,(u,v) in enumerate(zip(x["actions"],y["actions"])) if u!=v),min(x["n"],y["n"]))
            rows.append(dict(family=fam,model=model,diverged=x["actions"]!=y["actions"],common_prefix=common,
                first_altered=x["first_altered"],departure=int(x["ending"]=="leave")-int(y["ending"]=="leave")))
        contrast=cluster_interval([r["family"] for r in rows],[r["departure"] for r in rows],np.ones(len(rows)))
        contrasts[a+"-"+b]=dict(estimate=contrast,pairs=rows,hoeffding_half_width=math.sqrt(2*math.log(40)/contrast["families"]))
    write(DERIVED/"feedback-contrasts.json",contrasts)


if __name__=="__main__":
    run()
