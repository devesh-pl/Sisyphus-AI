"""Grouped, risk-set-specific B0–B8 evaluation with explicit unsupported folds."""
from collections import defaultdict
from statistics import mean

import numpy as np

from experiments import pilot10 as base
from experiments.phase10c_analysis import score
from experiments.phase10d import OUT, save
from research.phase10c_survival import CAUSES, fit, cumulative

HISTORY=(
    "repeated_action_fraction","last_action_run","state_revisits","exploration","diversity",
    "entropy","backtracks","stagnation","progress_shards","recent_shard_change",
    "consumed_fraction","displayed","displayed_count","since_display",
)


def label(episode, decision, horizon):
    """A verified competing event is a known outcome; unobserved time remains missing."""
    last=len(episode["trace"])
    if decision+horizon-1<last:
        return "continue"
    return {
        "E0":"leave","E1":"leave","E2":"leave","E3":"leave","E4":"victory","E5":"budget",
    }.get(episode["code"],"continue" if last>=decision+horizon-1 else None)


def encode(row,baseline,vocab,omit=None):
    values=[]
    e,x=row["episode"],row["features"]
    for key,level,enabled in (
        ("model",e["model"],baseline in (1,3,6,7,8)),
        ("game",e["game"],baseline in (2,3,6,7,8)),
        ("interaction",(e["model"],e["game"]),baseline in (3,7,8)),
    ):
        if enabled and key!=omit:
            values.extend([level==v for v in vocab[key]]+[level not in vocab[key]])
    if baseline in (4,7,8) and omit!="budget":
        values.extend([x["decision"],x["initial_budget"],x["remaining"]])
    if baseline in (5,6,8):
        for key in HISTORY:
            if omit==key:
                continue
            v=x[key]
            values.append(v if v is not None else 0.)
            if key in ("displayed","since_display"):
                values.append(v is None)
    return values


def folds(episodes):
    """Freeze ordinary topology folds and separate matched/unmatched model transfer."""
    families=sorted({e["family"] for e in episodes})
    config=base.read(OUT/"manifests/protocol.json")["config"]
    roster=config["digests"]
    locked_families=sorted(r["topology"] for r in config["rows"] if r["partition"]=="primary")
    reserve=set(locked_families[::2])
    for i in range(3):
        held=set(locked_families[i::3])
        yield f"V1-{i}",lambda e,h=held:e["family"] not in h,lambda e,h=held:e["family"] in h
    for m in roster:
        yield f"V2-{m}",lambda e,m=m:e["model"]!=m,lambda e,m=m:e["model"]==m
        yield f"V3-{m}",lambda e,m=m:e["model"]!=m and e["family"] not in reserve,lambda e,m=m:e["model"]==m and e["family"] in reserve
    for g in ("vault","dungeon","puzzle"):
        yield f"V4-{g}",lambda e,g=g:e["game"]!=g,lambda e,g=g:e["game"]==g
        for m in roster:
            yield f"V5-{g}-{m}",lambda e,g=g,m=m:e["game"]!=g and e["model"]!=m,lambda e,g=g,m=m:e["game"]==g and e["model"]==m


def evaluate():
    episodes=base.read(OUT/"datasets/enrollment.json")
    primary={e["id"]:e for e in episodes if e["partition"]=="primary" and e["policy"]=="F0"}
    features=base.read(OUT/"datasets/prospective.json")
    rows=[dict(episode=primary[r["id"]],features=r["features"]) for r in features if r["id"] in primary]
    result={}
    for risk in ("reset","engaged"):
        for h in (1,3,5,10):
            reliable=[r|{"label":v} for r in rows if (r["features"]["decision"]==1)==(risk=="reset")
                      and (v:=label(r["episode"],r["features"]["decision"],h)) is not None]
            for name,istrain,istest in folds(list(primary.values())):
                train=[r for r in reliable if istrain(r["episode"])]
                test=[r for r in reliable if istest(r["episode"])]
                group=lambda rs:{r["episode"]["family"] for r in rs}
                positive=lambda rs:group([r for r in rs if r["label"]=="leave"])
                negative=lambda rs:group([r for r in rs if r["label"]!="leave"])
                overlap=len(group(train)&group(test))
                if overlap and not name.startswith("V2"):
                    raise ValueError("Group leakage")
                record=dict(train=len(train),test=len(test),train_positive_families=len(positive(train)),
                            test_positive_families=len(positive(test)),train_negative_families=len(negative(train)),
                            train_layouts=len(group(train)),test_layouts=len(group(test)),overlap=overlap)
                result[f"{risk}/{h}/{name}"]=record
                if not train or not test:
                    record["status"]="EMPTY"
                    continue
                if min(len(positive(train)),len(negative(train)))<3:
                    record["status"]="INSUFFICIENT_TRAINING_EVENTS"
                    continue
                record["status"]="ESTIMABLE" if positive(test) and negative(test) else "SINGLE_CLASS_TEST"
                models=sorted({r["episode"]["model"] for r in train})
                games=sorted({r["episode"]["game"] for r in train})
                vocab=dict(model=models,game=games,interaction=sorted({(r["episode"]["model"],r["episode"]["game"]) for r in train}))
                ys=[int(r["label"]=="leave") for r in test]
                multi=[CAUSES.index(r["label"]) for r in train]
                record["B0"]=score(ys,[multi.count(1)/len(multi)]*len(ys))
                fitted={}
                versions=[(str(b),b,None) for b in range(1,9)]
                if risk=="engaged" and h==1:
                    versions.extend((f"8-without-{k}",8,k) for k in (*HISTORY,"model","game","budget","interaction"))
                for tag,b,omit in versions:
                    model=fit([encode(r,b,vocab,omit) for r in train],multi,len(CAUSES))
                    p=model([encode(r,b,vocab,omit) for r in test])[:,1]
                    fitted[tag]=p
                    record[f"B{tag}"]=score(ys,p)
                gains=defaultdict(list)
                for r,y,p7,p8 in zip(test,ys,fitted["7"],fitted["8"]):
                    gains[r["episode"]["family"]].append((p7-y)**2-(p8-y)**2)
                g=np.array([mean(v) for v in gains.values()])
                record["layout_brier_gain"]=float(g.mean())
                record["layout_interval"]=list(map(float,np.quantile(np.random.default_rng(28).choice(g,(2000,len(g))).mean(1),[.025,.975]))) if len(g)>1 and len(set(g))>1 else None
    save(OUT/"predictions/results.json",result)
    neutral=list(primary.values())
    survival={}
    for budget in (16,32,64,128):
        selected=[r for r in neutral if r["budget"]==budget]
        if not selected:
            continue
        rows=[]
        risks=[]
        for step in range(1,budget+1):
            at=sum(len(r["trace"])>=step or r["ending"]=="technical_failure" and len(r["trace"])+1==step for r in selected)
            causes=[sum(r["ending"]==tag and len(r["trace"])+int(tag=="technical_failure")==step for r in selected)
                    for tag in ("leave","victory","budget","technical_failure")]
            risks.append(at)
            rows.append([1-sum(causes)/at,*[v/at for v in causes]] if at else [1,0,0,0,0])
        s,c=cumulative(rows)
        survival[str(budget)]=dict(started=len(selected),at_risk=risks,hazards=rows,survival=s.tolist(),incidence=c.tolist())
    save(OUT/"analyses/survival.json",survival)


if __name__=="__main__":
    evaluate()
