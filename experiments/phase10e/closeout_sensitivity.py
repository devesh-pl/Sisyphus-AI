"""Prospective sensitivity and resource forecasts on disjoint layout families."""
from collections import Counter,defaultdict
import json
import math
import numpy as np

from experiments.phase10c_analysis import score
from experiments.phase10d_analysis import stable_certificate
from experiments.phase10e.closeout_data import DATA,DERIVED,distribution
from experiments.phase10e.closeout_predict import PRED, SEED, cluster_interval, evaluate, samples, uncertainty
from experiments.phase10e.closeout_verify import CLOSE,read,write
from experiments.phase10e.design import OUT
from experiments.phase10e.store import read_evidence


def run():
    s=read(DATA/"sessions.json")
    neutral={r["session_id"]:r for r in s if r["cohort"]=="primary" and r["feedback_policy"]=="F0"}
    original=read(OUT/"analyses/prediction.json")["folds"]
    records={}
    comparisons={}
    for path in sorted(PRED.glob("engaged-1-*.json.gz")):
        name=path.name.removeprefix("engaged-1-").removesuffix(".json.gz")
        v=read_evidence(path)
        old=name.replace("-","/")
        if old in original and "B8" in original[old] and "B8" in v["summary"]["scores"]:
            comparisons[old]=max(abs(original[old][k][m]-v["summary"]["scores"][k][m]) for k in ("B7","B8") for m in ("brier","log_loss"))
        if name.split("-")[-1].isdigit():
            records.setdefault(name.rsplit("-",1)[0],[]).extend(v["records"])
    stats={}
    for name,rows in records.items():
        if name=="ablation" or not rows:continue
        stats[name]=dict(n=len(rows),events=sum(r["y"] for r in rows),differences=uncertainty(rows))
    out=records["layout"]
    base={(r["id"],r["decision"]):r for r in out}
    ablation={}
    rows=records["ablation"]
    for key in (k for k in rows[0] if k.startswith("omit_")):
        merged=[r|{"B7":r[key],"B8":base[r["id"],r["decision"]]["B8"]} for r in rows]
        sc=score([r["y"] for r in rows],[r[key] for r in rows])
        ablation[key]=dict(differences=uncertainty(merged),metrics=sc)
    write(PRED/"sensitivity.json",dict(refitted=stats,ablations=ablation,historical_max_abs_errors=comparisons))
    rare={}
    for k in ("B0","B7","B8"):
        y=np.array([r["y"] for r in out])
        p=np.array([r[k] for r in out])
        threshold=np.array([1/(1+1) for _ in out])
        scores=score(y,p)
        baseline=read(PRED/"principal.json")["scores"]["B0"]["brier"]
        rare[k]=dict(skill=1-scores["brier"]/baseline,threshold=.5,positives=int(y.sum()),predicted_positive=int((p>=threshold).sum()),
                     false_negative_rate=float(((p<threshold)&(y==1)).sum()/y.sum()),false_positive_rate=float(((p>=threshold)&(y==0)).sum()/(y==0).sum()))
    write(PRED/"rare-events.json",rare)
    # A second, pre-seeded grouped partition quantifies sensitivity to refitting.
    data=[r for r in samples() if r["features"]["decision"]>1]
    f=sorted({r["episode"]["family"] for r in data})
    np.random.default_rng(SEED+1).shuffle(f)
    alternate=[]
    for idx in range(4):
        held=set(f[idx::4])
        tr=[r for r in data if r["episode"]["family"] not in held]
        te=[r for r in data if r["episode"]["family"] in held]
        _,pred=evaluate("alternate-"+str(idx),tr,te,1,[("B7",7,None),("B8",8,None)])
        alternate.extend(pred)
    write(PRED/"grouped-refit.json",dict(seed=SEED+1,n=len(alternate),estimates=uncertainty(alternate)))
    persist(s)
    extra(s)


def persist(sessions):
    """At certified boundaries, use only information observable before future expenditure."""
    rows=[r for r in sessions if r["tau"] is not None and r["opportunity"]>0]
    groups=sorted({r["layout_family_id"] for r in rows})
    out={}
    for target in ("post_gameplay","gameplay_rbu","post_seconds","post_tokens"):
        def known(r):
            return target!="post_tokens" or not r["missing_token_calls"]
        usable=[r for r in rows if known(r)]
        fits={}
        for variant in ("remaining","identity","identity_remaining","history","combined"):
            prediction=[]
            for i in range(4):
                hold=set(groups[i::4])
                tr=[r for r in usable if r["layout_family_id"] not in hold]
                te=[r for r in usable if r["layout_family_id"] in hold]
                def x(r):
                    xs=[]
                    if variant in ("remaining","combined","identity_remaining"):
                        xs.append(r["opportunity"])
                    if variant in ("identity","combined","identity_remaining"):
                        for k in ("model_id","game"):
                            xs += [int(r[k]==t) for t in sorted({q[k] for q in tr})]
                    if variant in ("history","combined"):
                        prefix=r["actions"][:r["tau"]]
                        xs += [len(prefix),len(set(prefix)),sum(a==b for a,b in zip(prefix,prefix[1:]))]
                    return xs
                xx=np.array([x(r) for r in tr]);mu=xx.mean(0);sd=xx.std(0);sd[sd<1e-8]=1
                def standard(v):return np.c_[np.ones(len(v)),(v-mu)/sd]
                X=standard(xx);y=np.array([r[target] for r in tr])
                ridge=np.eye(X.shape[1])*.01;ridge[0,0]=0
                beta=np.linalg.solve(X.T@X+ridge,X.T@y)
                yp=standard(np.array([x(r) for r in te]))@beta
                prediction.extend((r["layout_family_id"],r[target],max(0,float(p))) for r,p in zip(te,yp))
            actual=np.array([a for _,a,_ in prediction]);pred=np.array([p for _,_,p in prediction])
            if target=="gameplay_rbu":pred=pred.clip(0,1)
            err=pred-actual
            fits[variant]=dict(n=len(actual),mae=float(np.abs(err).mean()),rmse=float(np.sqrt(np.mean(err**2))),
                 mae_ci=cluster_interval([k for k,_,_ in prediction],np.abs(err),np.ones(len(err)))["decision_ci"],
                 mean_observed=float(actual.mean()),mean_predicted=float(pred.mean()))
        out[target]=dict(distribution=distribution([r[target] for r in usable]),estimates=fits)
    write(DERIVED/"resource-prediction.json",dict(setting="Evaluator-selected certified boundary; features limited to public identity, clock and executed prefix.",
         zero_opportunity_excluded=sum(r.get("opportunity")==0 for r in sessions),families=len(groups),targets=out,
         unrestricted_agent_observable="An unobserved future loss boundary cannot be used at prediction time. Ordinary risk-set resource forecasting requires a separate target."))


def extra(s):
    rows=[r for r in s if r["cohort"]=="primary" and r["feedback_policy"]=="F0"]
    sel=[]
    for t in (0,1,2,3,5,8,10,16,24,32,48,64,96,128):
        horizon=[r for r in rows if r["budget"]>t]
        active=[r for r in horizon if r["n"]>t]
        sel.append(dict(t=t,starts=len(rows),applicable=len(horizon),active=len(active),
                        previous=Counter(("immediate" if r["n"]==1 else "engaged") if r["ending"]=="leave" else r["ending"] for r in horizon if r["n"]<=t),
                        composition={k:dict(Counter(str(r[k]) for r in active)) for k in ("model_id","game","budget","difficulty","feasibility")}))
    write(DERIVED/"selection.json",sel)
    eps=read(DERIVED/"solver-persistence.json")["episodes"]
    first={}
    for e in sorted(eps,key=lambda r:r["id"]):
        normalized=e|dict(incident=stable_certificate(e["incident"]))
        first.setdefault(e["category"],normalized)
    write(DERIVED/"certified-examples.json",dict(rule="Lexicographically first session identifier in each reproduced solver category",examples=first))


if __name__=="__main__":
    run()
