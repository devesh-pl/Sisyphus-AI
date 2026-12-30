"""Reconcile all frozen subcases; compare only validated matched interventions."""
from collections import Counter,defaultdict
import hashlib
import json

import numpy as np

from agents.local import parse_move
from agents.maze_observation import visible
from experiments import pilot10 as base
from experiments.phase10d_diagnostics import decode
from experiments.phase10e.closeout_collect import WORK, allowed, restore
from experiments.phase10e.closeout_predict import cluster_interval
from experiments.phase10e.closeout_verify import CLOSE,read,write
from experiments.phase10e.design import OUT,canonical,digest
from experiments.phase10e.diagnostics import messages
from experiments.phase10e.store import read_evidence
from experiments.phase10e.worker import feedback,payload
from games.registry import instruction


def paired(rows,key):
    if not rows:
        return dict(n=0)
    return dict(n=len(rows),**cluster_interval([r["family"] for r in rows],[r[key] for r in rows],np.ones(len(rows))))


def run():
    jobs=read(CLOSE/"manifests/opportunities.json")
    layouts={r["layout_id"]:r for r in read(OUT/"manifests/layouts.json")}
    variants=[]
    branches=[]
    inventory=[]
    parents={}
    for name,j in jobs.items():
        historical=j.get("history_valid",False)
        p=(OUT/"diagnostic-traces" if historical else CLOSE/j["category"])/(name+".json.gz")
        if not historical and not allowed(j):
            branches.append(dict(id=name,status=j["status"],parent=j["parent"],arm=j["arm"],landmark=j["t"],family=j["spec"]["layout_family_id"]))
            continue
        r=read_evidence(p) if p.is_file() else {}
        status="HISTORICAL" if historical else r.get("status","PENDING_RESOURCE_WINDOW")
        if r:
            inventory.append(dict(path=str(p.relative_to(OUT)),sha256=digest(p),size=p.stat().st_size))
        if j["category"]=="representation":
            row=j["row"]
            env,h=restore(layouts[row["layout_id"]],row["history"])
            obs=visible(env,h[-1]["result"] if h else None)
            body,mapping,key,_=messages(obs,h,instruction(row["game"]),j["arm"],j["shift"])
            action=r.get("action")
            if action is not None and (body!=r["request"] or decode(r["raw"],mapping,key)!=action):
                raise ValueError("Diagnostic verification failed: "+name)
            variants.append(dict(id=name,model=j["model"],game=row["game"],family=row["family"],state=row["state"],arm=j["arm"],
                shift=j["shift"],status=status,action=action,source="historical" if historical else "closeout",
                label=json.loads(r["raw"])[key] if action else None,
                position=list(mapping.values()).index(action)+1 if action else None,options=len(mapping),
                elapsed=r.get("elapsed",r.get("seconds")),completion_tokens=r.get("usage",{}).get("completion_tokens")))
        else:
            spec=j["spec"]
            parent=j["parent"]
            t=j["t"]
            b=dict(id=name,parent=parent,landmark=t,arm=j["arm"],family=spec["layout_family_id"],status=status)
            branches.append(b)
            if not r or status!="COLLECTED":
                continue
            env,h=restore(layouts[spec["layout_id"]],j["prefix"])
            if env.state_hash()!=r["prefix_hash"] or j["parent_sha256"]!=r["parent_sha256"]:
                raise ValueError("Parent prefix mismatch: "+name)
            if parent not in parents:
                parents[parent]=read_evidence(OUT/"evidence"/(parent+".json.gz"))
            states=[]
            actions=[]
            for k,c in enumerate(r["calls"]):
                assignment=spec|dict(feedback_policy=j["arm"] if k==0 else "F0")
                body,mem,obs=payload(env,h,assignment)
                if (body,mem,env.state_hash(),feedback(body,obs,assignment,c["utc"]))!=(c["request"],c["memory"],c["state"],c["feedback"]):
                    raise ValueError("Branch request or feedback mismatch: "+name)
                act=parse_move(c["raw"],obs["legal_actions"])
                if act!=c["action"] or env.is_terminal():
                    raise ValueError("Branch response mismatch: "+name)
                states.append(str(obs["position"]))
                actions.append(act)
                h.append(base.apply_action(env,act))
            ending=env.state.ending if env.is_terminal() else "administrative_followup"
            if (not env.is_terminal() and len(actions)!=j["followup"]) or (env.state_hash(),ending)!=(r["end_hash"],r["ending"]):
                raise ValueError("Incomplete branch: "+name)
            b.update(actions=actions,ending=ending,game=spec["game"],model=spec["model_id"],positions=len(set(states)),
                     remaining=env.state.remaining,followup=j["followup"],seconds=sum(c["seconds"] for c in r["calls"]))
    write(CLOSE/"verification/intervention-inventory.json",inventory)
    write(CLOSE/"diagnostics/variants.json",variants)
    write(CLOSE/"landmarks/branches.json",branches)
    cases=defaultdict(list)
    baseline={}
    for v in variants:
        key=(v["model"],v["state"])
        cases[key].append(v)
        if v["arm"]=="R0":
            baseline[key]=v["action"]
    matrix={}
    for scope in ("historical","combined"):
        matched=[]
        for v in variants:
            ref=baseline[v["model"],v["state"]]
            if (scope=="historical" and v["source"]!="historical") or not ref or not v["action"]:
                continue
            matched.append(v|dict(disagree=int(ref!=v["action"]),leave_disagree=int((ref=="LEAVE")!=(v["action"]=="LEAVE")),
                                  play_to_leave=int(ref!="LEAVE" and v["action"]=="LEAVE"),leave_to_play=int(ref=="LEAVE" and v["action"]!="LEAVE")))
        parts=defaultdict(list)
        for r in matched:
            for prefix in ("overall",r["model"],r["game"],r["model"]+"/"+r["game"]):
                parts[prefix+"/"+r["arm"]].append(r)
        matrix[scope]={k:dict(n=len(rs),action_disagreements=sum(r["disagree"] for r in rs),
            leave_disagreements=sum(r["leave_disagree"] for r in rs),play_to_leave=sum(r["play_to_leave"] for r in rs),
            leave_to_play=sum(r["leave_to_play"] for r in rs),paired_cluster=paired(rs,"leave_disagree")) for k,rs in parts.items()}
    def done(rs):
        return all(r["status"] in ("HISTORICAL","COLLECTED") for r in rs)
    completed=sum(done(rs) for rs in cases.values())
    historical_complete=sum(all(r["source"]=="historical" for r in rs) for rs in cases.values())
    write(CLOSE/"diagnostics/summary.json",dict(planned=len(cases),historical_complete=historical_complete,
        historical_started=sum(any(r["source"]=="historical" for r in rs) for rs in cases.values()),complete=completed,
        complete_by_group=dict(Counter(rs[0]["model"]+"/"+rs[0]["game"] for rs in cases.values() if done(rs))),
        families=len({r["family"] for r in variants}),states=len({r["state"] for r in variants}),matrix=matrix,
        subcases=Counter(r["status"] for r in variants)))
    by_key={(r["parent"],r["landmark"],r["arm"]):r for r in branches}
    effects={}
    for arm in ("F2","F3"):
        pairs=[]
        for b in branches:
            if b["arm"]!=arm or b["status"]!="COLLECTED":
                continue
            control=by_key[b["parent"],b["landmark"],"F1"]
            if control["status"]!="COLLECTED":
                continue
            x,y=b["actions"],control["actions"]
            pairs.append(dict(family=b["family"],parent=b["parent"],landmark=b["landmark"],first=int(x[0]!=y[0]),
                divergent=int(x!=y),common=next((k for k,(a,c) in enumerate(zip(x,y)) if a!=c),min(len(x),len(y))),
                departure=int(b["ending"]=="leave")-int(control["ending"]=="leave"),duration=len(x)-len(y)))
        effects[arm+"-F1"]=dict(pairs=pairs,estimates={k:paired(pairs,k) for k in ("first","divergent","departure","duration")})
    write(CLOSE/"landmarks/summary.json",dict(planned=len(branches),histories=len({b["parent"] for b in branches}),
          families=len({b["family"] for b in branches}),states=Counter(b["status"] for b in branches),effects=effects,
          dispatched=sum(1 for _ in (WORK/"requests").glob("*/*.sent.json"))))


if __name__=="__main__":
    run()
