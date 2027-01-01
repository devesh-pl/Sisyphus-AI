"""Frozen-family prediction, fixed-prediction uncertainty and separate grouped refits."""
from collections import defaultdict
import hashlib
import json
import time

import numpy as np

from experiments.phase10c_analysis import score, outcome
from experiments.phase10d_analysis import prospective
from experiments.phase10d_predict import HISTORY, encode, label
from experiments.phase10e.closeout_verify import CLOSE, VERIFY, read, write
from experiments.phase10e.design import OUT, digest
from experiments.phase10e.store import final_file, read_evidence
from research.phase10c_survival import CAUSES, fit

PRED=CLOSE/"predictions"
SEED=100510
FOLDS=4


def samples():
    """Create one pre-decision record, keeping endpoint fields outside the feature map."""
    result=[]
    final=read(VERIFY/"enrollment-verification-final.json")
    for line in (VERIFY/"attempts"/final["attempt"]/"proofs.jsonl").read_text().splitlines():
        proof=json.loads(line)
        if proof["cohort"]!="primary" or not proof["id"].endswith("-O0-F0"):
            continue
        p=OUT/"evidence"/(proof["id"]+".json.gz")
        if digest(p)!=proof["sha256"]:
            raise ValueError("Evidence changed")
        v=read_evidence(p)
        s=v["specification"]
        calls=[c for c in v["calls"] if c["action"] is not None]
        end=json.loads(calls[-1]["payload"]["messages"][1]["content"])["observation"]
        e=s|dict(trace=v["actions"],code=outcome(v,end["legal_actions"]),model=s["model_id"],family=s["layout_family_id"])
        prior=[]
        actions=[]
        for c in calls:
            prompt=json.loads(c["payload"]["messages"][1]["content"])
            obs=prompt["observation"]
            x=prospective(prior,obs,actions,prompt["history"],s["budget"])
            result.append(dict(episode=e,features=x))
            actions.append(c["action"])
            prior.append(obs)
    return result


def cluster_interval(groups,total,counts):
    """Paired percentile intervals conditional on predictions, cluster resampling with replacement."""
    _,indices=np.unique(groups,return_inverse=True)
    mass=np.bincount(indices,weights=counts)
    sums=np.bincount(indices,weights=total)
    draws=np.random.default_rng(SEED).integers(0,len(mass),(10000,len(mass)))
    weighted=sums[draws].sum(1)/mass[draws].sum(1)
    equal=(sums/mass)[draws].mean(1)
    return dict(decision=float(sums.sum()/mass.sum()),decision_ci=np.quantile(weighted,[.025,.975]).tolist(),
                family=float((sums/mass).mean()),family_ci=np.quantile(equal,[.025,.975]).tolist(),families=len(mass))


def loss(y,p):
    p=np.clip(p,1e-12,1-1e-12)
    return (p-y)**2,-y*np.log(p)-(1-y)*np.log1p(-p)


def evaluate(name,train,test,h,tags,deadline=None, estimator=None):
    ys=[CAUSES.index(label(r["episode"],r["features"]["decision"],h)) for r in train]
    target=np.array([label(r["episode"],r["features"]["decision"],h)=="leave" for r in test],dtype=int)
    groups={r["episode"]["family"] for r in train}
    held={r["episode"]["family"] for r in test}
    if not name.startswith("model_matched") and groups & held:
        raise ValueError("Layout family leakage")
    events={r["episode"]["family"] for r,y in zip(train,ys) if y==1}
    out=dict(train=len(train),test=len(test),train_families=len(groups),test_families=len(held),overlap=len(held&groups),
             positive=int(target.sum()),positive_train_families=len(events),scores={})
    records=[dict(id=r["episode"]["session_id"],family=r["episode"]["family"],model=r["episode"]["model"],
                  game=r["episode"]["game"],decision=r["features"]["decision"],fold=name,y=int(y)) for r,y in zip(test,target)]
    if not len(test) or len(events)<3 or len({r["episode"]["family"] for r,y in zip(train,ys) if y!=1})<3:
        return out|dict(status="INSUFFICIENT_SUPPORT"),[]
    vocab={k:sorted({r["episode"][k] for r in train}) for k in ("model","game")}
    vocab["interaction"]=sorted({(r["episode"]["model"],r["episode"]["game"]) for r in train})
    if deadline is None:
        deadline=read(CLOSE/"manifests/authorization.json")["deadline"]
    for tag,b,omit in tags:
        if time.time()>=deadline-60:
            raise InterruptedError("Closeout deadline")
        if b==0:
            p=np.full(len(test),ys.count(1)/len(ys))
        else:
            def feature(r):
                return encode(r,b,vocab,omit)
            features=[feature(r) for r in train]
            held_features=[feature(r) for r in test]
            if estimator is None:
                f=fit(features,ys,len(CAUSES))
                p=f(held_features)[:,1]
            else:
                p,diagnostic=estimator(np.asarray(features,float),np.asarray(ys),np.asarray(held_features,float),.03,1)
                if not diagnostic["converged"]:
                    raise ValueError(f"Unconverged baseline {name}/{tag}")
                out.setdefault("fit_diagnostics",{})[tag]=diagnostic
        out["scores"][tag]=score(target,p)
        for rec,prob in zip(records,p):
            rec[tag]=float(prob)
    return out|dict(status="SINGLE_CLASS_TEST" if len(set(target))<2 else "EXPLORATORY"),records


def uncertainty(rows):
    """Use held-out scores only. Stratified differences use the same paired records."""
    ys=np.array([r["y"] for r in rows])
    groups=[r["family"] for r in rows]
    l7=loss(ys,np.array([r["B7"] for r in rows]))
    l8=loss(ys,np.array([r["B8"] for r in rows]))
    result={}
    for name,x,y in zip(("brier","log_loss"),l7,l8):
        delta=x-y
        _,epi=np.unique([r["id"] for r in rows],return_inverse=True)
        result[name]=cluster_interval(groups,delta,np.ones(len(rows)))|dict(
            episode=float((np.bincount(epi,weights=delta)/np.bincount(epi)).mean()),relative=float(delta.mean()/x.mean()))
    return result


def run(force=False, *, destination=None, estimator=None, deadline=None, guard=lambda: None):
    destination = PRED if destination is None else destination
    data=samples()
    families=sorted(r["layout_family_id"] for r in read(OUT/"manifests/layouts.json") if r["partition"]=="primary")
    idx={k:i for i,k in enumerate(families)}
    full=[(f"B{i}",i,None) for i in range(9)]
    pair=full[-2:]
    selected=[]
    for risk,h in [("engaged",1),("reset",1),("engaged",3),("engaged",5),("engaged",10)]:
        eligible=[r for r in data if (r["features"]["decision"]==1)==(risk=="reset")]
        for i in range(FOLDS):
            test=lambda r,i=i:idx[r["episode"]["family"]]%FOLDS==i
            selected.append((risk,h,f"layout-{i}",[r for r in eligible if not test(r)],[r for r in eligible if test(r)],full if h==1 else pair))
    engaged=[r for r in data if r["features"]["decision"]>1]
    def subset(f):
        return [r for r in engaged if f(r["episode"])]
    for g in ("vault","dungeon","puzzle"):
        selected.append(("engaged",1,"game-"+g,subset(lambda e:e["game"]!=g),subset(lambda e:e["game"]==g),full))
    for m in ("Qwen","SmolLM2","Granite"):
        for independent in (False,True):
            selected.append(("engaged",1,("model_independent-" if independent else "model_matched-")+m,
                 subset(lambda e:e["model"]!=m and (not independent or idx[e["family"]]%2==1)),
                 subset(lambda e:e["model"]==m and (not independent or idx[e["family"]]%2==0)),full))
        for g in ("vault","dungeon","puzzle"):
            selected.append(("engaged",1,"joint-"+g+"-"+m,subset(lambda e:e["model"]!=m and e["game"]!=g),
                             subset(lambda e:e["model"]==m and e["game"]==g),pair))
    for key,keep in dict(without_dominant=lambda e:(e["model"],e["game"])!=("SmolLM2","dungeon"),
                         without_smol=lambda e:e["model"]!="SmolLM2",without_dungeon=lambda e:e["game"]!="dungeon",
                         feasible=lambda e:e["feasibility"],without_sealed=lambda e:e["difficulty"]!="sealed",
                         without_tight=lambda e:e["difficulty"]!="tight").items():
        rs=subset(keep)
        for i in range(4):
            selected.append(("engaged",1,key+"-"+str(i),[r for r in rs if idx[r["episode"]["family"]]%4!=i],
                             [r for r in rs if idx[r["episode"]["family"]]%4==i],pair))
    for i in range(4):
        tr=[r for r in engaged if idx[r["episode"]["family"]]%4!=i]
        te=[r for r in engaged if idx[r["episode"]["family"]]%4==i]
        selected.append(("engaged",1,"ablation-"+str(i),tr,te,[(f"omit_{k}",8,k) for k in (*HISTORY,"interaction","model","game","budget")]))
    for risk,h,name,tr,te,tags in selected:
        guard()
        path=destination/f"{risk}-{h}-{name}.json.gz"
        if path.exists() and not force:
            continue
        summary,records=evaluate(name,tr,te,h,tags,deadline,estimator)
        final_file(path,dict(summary=summary,records=records))
        if name=="layout-3" and h==1 and risk=="engaged":
            summarize(destination)
    summarize(destination)


def summarize(destination=None):
    destination=PRED if destination is None else destination
    rows=[]
    for i in range(4):
        rows+=read_evidence(destination/f"engaged-1-layout-{i}.json.gz")["records"]
    y=np.array([r["y"] for r in rows])
    metrics={}
    for b in range(9):
        k=f"B{b}"
        p=np.array([r[k] for r in rows])
        ordered=np.argsort(p,kind="stable")
        bins=[dict(n=len(s),events=int(y[s].sum()),predicted=float(p[s].mean()),observed=float(y[s].mean())) for s in np.array_split(ordered,10)]
        metrics[k]=score(y,p)|dict(calibration_deciles=bins,observed_expected=float(y.sum()/p.sum()))
    by_group={}
    for field in ("model","game","fold"):
        for val in sorted({r[field] for r in rows}):
            rr=[r for r in rows if r[field]==val]
            by_group[field+"/"+val]=uncertainty(rr)
    write(destination/"principal.json",dict(n=len(y),events=int(y.sum()),prevalence=float(y.mean()),scores=metrics,
         uncertainty=uncertainty(rows),by_group=by_group,bootstrap_draws=10000,seed=SEED,B9="UNIDENTIFIABLE_SINGLE_INTERFACE"))
    others={}
    for path in sorted(destination.glob("*.json.gz")):
        val=read_evidence(path)
        others[path.stem]=val["summary"]
    write(destination/"folds.json",others)


if __name__=="__main__":
    import sys
    run("--force" in sys.argv)
