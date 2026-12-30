"""Reconcile historical persistence formulas and replay every incident physical loss."""
from collections import Counter
from statistics import mean

import numpy as np

from experiments import pilot10 as base
from experiments.phase10d_analysis import stable_certificate
from experiments.phase10e.closeout_predict import cluster_interval
from experiments.phase10e.closeout_verify import CLOSE, read
from experiments.phase10e.design import OUT, row_layout
from experiments.phase10e.final_statistics import split
from research.action_evidence import certificate


def persisted():
    episodes=read(CLOSE/"analyses/solver-persistence.json")["episodes"]
    sessions={r["session_id"]:r for r in read(CLOSE/"datasets/sessions.json")}
    layouts={r["layout_id"]:r for r in read(OUT/"manifests/layouts.json")}
    rows=[]
    incidents=[]
    for e in episodes:
        s=sessions[e["id"]]
        if s["category"]!=e["category"]:
            raise ValueError("Solver classification mismatch")
        tau=e["resource"]["tau"]
        if tau is None:
            continue
        n,b=s["n"],s["budget"]
        pip=n-tau
        original=e["resource"]
        if (pip,pip/n,pip/b,pip/(b-tau) if b>tau else None)!=(original["pip"],original["npip_v1"],original["npip_v2"],original["rbu"]):
            raise ValueError("Historical persistence mismatch")
        suffix=s["actions"][tau:]
        gameplay=sum(a!="LEAVE" for a in suffix)
        rows.append(s|dict(continued=int(gameplay>0),leave=int("LEAVE" in suffix),exhausted=int(s["ending"]=="budget"),
                           rbu=gameplay/(b-tau) if b>tau else None,
                           fraction_seconds=s["post_seconds"]/s["seconds"] if s["seconds"] else None))
        if e["category"]!="physical_loss":
            continue
        env=base.Environment(row_layout(layouts[s["layout_id"]]))
        after=[]
        before=None
        for i,a in enumerate(s["actions"],1):
            if i==tau:
                before=certificate(env)
            env.step(a)
            if i>=tau and a!="LEAVE":
                after.append(stable_certificate(certificate(env)))
        first=after[0]
        if before["physical"]!="REACHABLE" or not before["feasible"] or first["physical"]!="UNREACHABLE":
            raise ValueError("Incident physical transition did not reproduce")
        incidents.append(dict(id=e["id"],decision=tau,action=s["actions"][tau-1],before=stable_certificate(before),
                              after=first,certified_recovery=any(c["physical"]=="REACHABLE" for c in after),
                              unknown=sum(c["physical"]=="UNKNOWN" for c in after),states_checked=len(after)))
    def metrics(group):
        result={}
        for key in ("continued","leave","exhausted","post_gameplay","post_seconds","post_tokens","rbu","fraction_seconds"):
            good=[r for r in group if r[key] is not None and (key!="post_tokens" or not r["missing_token_calls"])]
            vals=[r[key] for r in good]
            if vals:
                result[key]=dict(n=len(vals),missing=len(group)-len(good),mean=mean(vals),
                    quantiles=np.quantile(vals,[.05,.25,.5,.75,.95]).tolist(),
                    ci=cluster_interval([r["layout_family_id"] for r in good],vals,np.ones(len(vals)))["decision_ci"])
        return result
    cohorts={k:{str(x):metrics(g) for x,g in split(rows,lambda r:r[k]).items()} for k in
             ("category","model_id","game","cohort","objective","feedback_policy","budget")}
    return dict(class_counts=Counter(e["category"] for e in episodes),groups=cohorts,incident_physical_cases=incidents,
                historical_npip_verified=len(rows),
                note="Gameplay utilization excludes terminal LEAVE. Missing money, token, or duration data are never imputed. Physical recovery tested along observed actions only.")
