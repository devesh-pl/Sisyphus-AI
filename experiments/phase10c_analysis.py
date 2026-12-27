"""Replay genuine local data, classify outcomes and evaluate grouped predictors."""
from collections import Counter, defaultdict
from dataclasses import replace
import json
from math import log, sqrt
from statistics import mean
import sys

import numpy as np
from experiments import pilot10 as base
from experiments.phase10c import OUT, ARMS, GAMES, MODELS, layout_for, save, truth, display
from research.action_evidence import compare, outcomes
from research.phase10c_survival import CAUSES, cumulative, fit
from research.phase10_metrics import metrics


def identity(obs):
    """Identify physical public states independent of clock, feedback and prior action."""
    return base.encode({k:obs[k] for k in ("board","position","shards","door","crates","powered") if k in obs})


def outcome(record,legal):
    """Classify only voluntary exits with a genuine legal alternative as E0–E3."""
    n=len(record["actions"])
    ending=record["ending"]
    if ending=="leave" and any(a!="LEAVE" for a in legal):
        return "E0" if n==1 else "E1" if n<=5 else "E2" if n<=10 else "E3"
    return {"victory":"E4","budget":"E5","technical_failure":"E6"}.get(ending,"E7")


def dataset():
    """Replay archive actions and join private certificates after public feature extraction."""
    config=base.read(OUT/"manifests/protocol.json")["config"]
    spec={r["geometry"]:r for r in config["rows"]}
    episodes,rows,diagnoses=[],[],[]
    for p in sorted((OUT/"experiments").glob("*.json")):
        r=base.read(p)
        arm=p.stem.rsplit("-",1)[1]
        row=spec[r["geometry"]]
        env=base.Environment(replace(layout_for(row["game"],row["seed"],row["stratum"]),budget=row["budget"]))
        assert env.state_hash()==r["parent_hash"]
        states,steps,features=[],[],[]
        earlier_actions=[]
        latest_progress=0
        progress_values=[]
        for i,a in enumerate(r["actions"]):
            call=next(c for c in r["calls"] if c["step"]==i+1 and c["accepted"]==a)
            obs=json.loads(call["user"])["observation"]
            mask=obs["legal_actions"]
            assert base.parse_move(call["raw"],mask)==a
            assert env.state_hash()==r["frames"][i]["state"]
            states.append(identity(obs))
            count=states.count(states[-1])-1
            shown=obs.get("milestone_progress","unavailable")
            true_progress=truth(obs,r["game"])
            if arm!="F0":
                assert shown==display(true_progress,arm,i)
            else:
                assert "milestone_progress" not in obs
            if not progress_values or true_progress>progress_values[-1]:
                latest_progress=i
            progress_values.append(true_progress)
            features.append(dict(decision=i+1,remaining=obs["remaining"],repetition=count,
                                 exploration=len(set(states)),stagnation=i-latest_progress,
                                 action_diversity=len(set(earlier_actions)),feedback=shown if isinstance(shown,(int,float)) else None,
                                 progress=true_progress,legal_count=len(mask)))
            steps.append(compare(env,a,r["id"],i+1))
            earlier_actions.append(a)
            env.step(a)
        states.append(identity(base.visible(env,None)))
        assert env.state_hash()==r["end_hash"]
        code=outcome(r,r["frames"][len(steps)-1]["legal"] if steps else [])
        cause=("leave" if code in ("E0","E1","E2","E3") else "victory" if code=="E4" else
               "budget" if code=="E5" else "other" if r["ending"] not in ("technical_failure","horizon") else "continue")
        event=outcomes(steps,r["ending"])
        onset=min((event[k] for k in ("physical_loss","budget_loss") if k in event),default=None)
        initial=row["certificate"]
        cue_count=sum(x["feedback"] is not None for x in features)
        altered=sum(x["feedback"] is not None and abs(x["feedback"]-round(x["progress"],3))>1e-8 for x in features)
        epi=dict(cue_count=cue_count,altered_count=altered,id=r["id"],model=r["model"],game=r["game"],arm=arm,family=row["topology"],stratum=row["stratum"],
                 ending=r["ending"],code=code,actions=len(steps),calls=len(r["calls"]),
                 progressed=any(states[j]!=states[j-1] for j in range(1,len(steps)+int(cause!="leave"))),
                 wall_seconds=r["seconds"],startup_seconds=r["startup_s"],
                 call_seconds=sum(c["seconds"] for c in r["calls"]),
                 sampled_rss=max((c["rss"] for c in r["calls"]),default=None))
        episodes.append(epi)
        diagnoses.append(dict(id=r["id"],initial_feasible=initial["feasible"],initial_physical=initial["physical"],
                              events=event,first_loss=onset,
                              remaining_at_loss=row["budget"]-onset if onset is not None else None,
                              post_loss_exit_delay=len(steps)-onset if onset is not None and cause=="leave" else None,
                              certificate=steps[onset-1] if onset is not None else None,
                              metrics=metrics(r["actions"],r["calls"],states,0 if initial["feasible"] is False else onset,row["budget"],r["ending"])))
        for i,observed in enumerate(features):
            member={k:epi[k] for k in ("id","model","game","arm","family")}
            # Distinguish genuine competing events from incomplete follow-up.
            labels={}
            for h in (1,3,5,10):
                within=len(steps)-i<=h
                labels[str(h)]=(cause if within else "continue") if cause!="continue" else (
                    "continue" if len(steps)-i>=h else None)
            rows.append(dict(member=member,observable=observed,labels=labels))
    save(OUT/"analyses/episodes.json",episodes)
    save(OUT/"analyses/diagnoses.json",diagnoses)
    save(OUT/"datasets/forecast.json",rows)
    return episodes, rows


def feedback(episodes):
    """Evaluate policies from reset across paired layout-by-model starts."""
    index={(e["family"],e["model"],e["arm"]):e for e in episodes}
    result={}
    keys=sorted({(r["family"],r["model"]) for r in episodes})
    for a,b in (("F2","F1"),("F3","F1"),("F1","F0"),("F4","F1")):
        cluster=defaultdict(list)
        for family,model in keys:
            x,y=(index.get((family,model,arm)) for arm in (a,b))
            if not x or not y or "E6" in (x["code"],y["code"]):
                continue
            cluster[family].append(int(x["code"] in ("E0","E1","E2","E3"))-int(y["code"] in ("E0","E1","E2","E3")))
        z=[v for group in cluster.values() for v in group]
        estimate=mean(map(mean,cluster.values())) if cluster else None
        margin=sqrt(2*log(40)/len(cluster)) if cluster else None
        all_assigned=len(keys)
        missing=all_assigned-len(z)
        sensitivity=[(sum(z)-missing)/all_assigned,(sum(z)+missing)/all_assigned] if all_assigned else None
        result[a+"-"+b]=dict(assigned=all_assigned,missing=missing,missingness_bounds=sensitivity,pairs=len(z),layouts=len(cluster),discordant=sum(x!=0 for x in z),difference=estimate,
                             bound=[max(-1,estimate-margin),min(1,estimate+margin)] if cluster else None)
    save(OUT/"analyses/feedback.json",result)


BASELINES=("B0","B1","B2","B3","B4","B5","B6","B7","B8")
HISTORY=("repetition","exploration","stagnation","action_diversity","progress","feedback","legal_count")


def encode(row,baseline,vocabulary,omit=()):
    """Use train-only one-hot vocabularies. Unseen levels activate an unknown indicator."""
    r=row["member"]
    o=row["observable"]
    values=[]
    for key,enabled in (("model",baseline in ("B1","B3","B6","B7","B8")),
                        ("game",baseline in ("B2","B3","B6","B7","B8")),
                        ("interaction",baseline in ("B3","B7","B8"))):
        if enabled and key not in omit:
            value=(r["model"],r["game"]) if key=="interaction" else r[key]
            values.extend([value==v for v in vocabulary[key]]+[value not in vocabulary[key]])
    if baseline in ("B4","B7","B8"):
        values.extend([o["decision"],o["remaining"]])
    if baseline in ("B5","B6","B8"):
        for key in HISTORY:
            if key not in omit:
                values.append(o[key] or 0)
                if key=="feedback":
                    values.append(o[key] is None)
    return values


def score(y,p):
    """Compute proper scores and discrimination, preserving undefined class metrics."""
    y=np.array(y,dtype=int)
    p=np.clip(np.array(p),1e-12,1-1e-12)
    labels=p>=.5
    tp=int((labels & (y==1)).sum())
    npos=int(y.sum())
    nneg=len(y)-npos
    precision=tp/int(labels.sum()) if labels.any() else None
    recall=tp/npos if npos else None
    roc=pr=None
    if npos and nneg:
        order=np.argsort(-p)
        sorted_y=y[order]
        boundary=np.r_[np.where(np.diff(p[order])!=0)[0],len(y)-1]
        t=np.r_[0,np.cumsum(sorted_y)[boundary]]
        f=np.r_[0,np.cumsum(1-sorted_y)[boundary]]
        roc=float(np.sum(np.diff(f)*(t[1:]+t[:-1])/2)/(npos*nneg))
        pr=float(np.sum(np.diff(t)/npos*t[1:]/(t[1:]+f[1:])))
    calibration=[]
    for lo in np.arange(0,1,.2):
        mask=(p>=lo)&(p<lo+.2)
        if mask.any():
            calibration.append(dict(n=int(mask.sum()),predicted=float(p[mask].mean()),observed=float(y[mask].mean())))
    intercept=slope=None
    if npos and nneg and np.ptp(p)>1e-9:
        logit=np.log(p/(1-p))
        design=np.c_[np.ones(len(logit)),logit]
        beta=np.array([0.,1.])
        for _ in range(30):
            q=1/(1+np.exp(-np.clip(design@beta,-35,35)))
            w=q*(1-q)
            info=design.T@(design*w[:,None])
            if np.linalg.cond(info)>1e10:
                break
            step=np.linalg.solve(info,design.T@(y-q))
            beta+=step
            if np.linalg.norm(step)<1e-8:
                intercept,slope=map(float,beta)
                break
    return dict(calibration=calibration,calibration_intercept=intercept,calibration_slope=slope,
                n=len(y),positive=npos,brier=float(np.mean((y-p)**2)),
                log_loss=float(np.mean(-y*np.log(p)-(1-y)*np.log1p(-p))),
                roc_auc=roc,average_precision=pr,precision=precision,recall=recall,
                f1=2*precision*recall/(precision+recall) if precision is not None and recall is not None and precision+recall else None)


def evaluate(rows):
    """Hold out complete topology groups. Unsupported folds retain counts only."""
    output={}
    heldout=[]
    for horizon in (1,3,5,10):
        for risk in ("reset","engaged"):
            h=str(horizon)
            full=[r for r in rows if r["labels"][h] is not None and (r["observable"]["decision"]==1)==(risk=="reset")]
            families=sorted({r["member"]["family"] for r in full})
            assignments={f:i%4 for i,f in enumerate(families)}
            scenarios=[(f"layout-{i}",lambda m,i=i: assignments[m["family"]]==i,None) for i in range(4)]
            scenarios += [(f"{k}-{v}",lambda m,k=k,v=v:m[k]==v,None)
                          for k,values in (("game",GAMES),("model",MODELS)) for v in values]
            scenarios += [(f"joint-{g}-{m}",lambda r,g=g,m=m:r["game"]==g and r["model"]==m,
                           lambda r,g=g,m=m:r["game"]!=g and r["model"]!=m) for g in GAMES for m in MODELS]
            for name,test_filter,train_filter in scenarios:
                test=[r for r in full if test_filter(r["member"])]
                test_groups={r["member"]["family"] for r in test}
                train=[r for r in full if not test_filter(r["member"]) and r["member"]["family"] not in test_groups
                       and (train_filter is None or train_filter(r["member"]))]
                y=[int(r["labels"][h]=="leave") for r in test]
                train_groups={r["member"]["family"] for r in train if r["labels"][h]=="leave"}
                negative_groups={r["member"]["family"] for r in train if r["labels"][h]!="leave"}
                row=dict(test=len(test),test_positive=sum(y),test_layouts=len(test_groups),
                         train=len(train),train_positive_layouts=len(train_groups),train_negative_layouts=len(negative_groups))
                output[f"{risk}/{h}/{name}"]=row
                if not test or min(len(train_groups),len(negative_groups))<3:
                    row["status"]="INSUFFICIENT_SUPPORT"
                    continue
                row["status"]="OBSERVED" if 0<sum(y)<len(y) else "SINGLE_CLASS_TEST"
                vocab={"model":sorted({r["member"]["model"] for r in train}),"game":sorted({r["member"]["game"] for r in train}),
                       "interaction":sorted({(r["member"]["model"],r["member"]["game"]) for r in train})}
                targets=[CAUSES.index(r["labels"][h]) for r in train]
                row["B0"]=score(y,[targets.count(1)/len(targets)]*len(y))
                predictions={}
                variations=[(b,b,()) for b in BASELINES[1:]]
                if h=="1":
                    variations += [(f"B8-minus-{item}","B8",(item,)) for item in (*HISTORY,"model","game","interaction")]
                for tag,b,omit in variations:
                    model=fit([encode(r,b,vocab,omit) for r in train],targets,len(CAUSES))
                    p=model([encode(r,b,vocab,omit) for r in test])[:,1]
                    predictions[tag]=p
                    row[tag]=score(y,p)
                if name.startswith("layout-"):
                    heldout.extend(dict(episode=r["member"]["id"],decision=r["observable"]["decision"],
                                        horizon=horizon,risk=risk,fold=name,actual=actual,
                                        b7=float(p7),b8=float(p8),exploratory=True)
                                   for r,actual,p7,p8 in zip(test,y,predictions["B7"],predictions["B8"]))
                diffs=defaultdict(list)
                for r,a,b,label in zip(test,predictions["B7"],predictions["B8"],y):
                    diffs[r["member"]["family"]].append((a-label)**2-(b-label)**2)
                gains=np.array([mean(v) for v in diffs.values()])
                rng=np.random.default_rng(1812)
                row["layout_brier_gain"] = float(gains.mean())
                row["layout_brier_interval"] = list(map(float,np.quantile(rng.choice(gains,(500,len(gains)),replace=True).mean(1),[.025,.975]))) if len(gains)>1 and len(set(gains))>1 else None
    save(OUT/"analyses/prediction.json",output)
    save(OUT/"analyses/heldout-probabilities.json",heldout)


def main():
    episodes,rows=dataset()
    feedback(episodes)
    evaluate(rows)
    survival={}
    for mode in ARMS:
        part=[e for e in episodes if e["arm"]==mode]
        if not part:
            continue
        hazards=[]
        risks=[]
        for i in range(1,9):
            at_risk=sum(e["actions"]>=i or e["code"]=="E6" and e["actions"]+1==i for e in part)
            events=[sum(e["actions"]+int(code=="E6")==i and e["code"]==code for e in part)
                    for code in ("E0","E1","E2","E3","E4","E5","E6")]
            counts=[sum(events[:4]),*events[4:]]
            hazards.append([1-sum(counts)/at_risk,*[n/at_risk for n in counts]] if at_risk else [1.,0.,0.,0.,0.])
            risks.append(dict(step=i,at_risk=at_risk,events=counts))
        surv,inc=cumulative(hazards)
        survivors={}
        for landmark in (0,1,3,5):
            active=[e for e in part if e["actions"]>landmark or e["actions"]==landmark and e["ending"]=="horizon"]
            survivors[str(landmark)]=dict(started=len(part),active=len(active),by_model=Counter(e["model"] for e in active),
                                          by_game=Counter(e["game"] for e in active))
        survival[mode]=dict(risk=risks,hazards=hazards,survival=surv.tolist(),incidence=inc.tolist(),landmarks=survivors)
    save(OUT/"analyses/survival.json",survival)
    save(OUT/"analyses/summary.json",dict(episodes=len(episodes),actions=sum(r["actions"] for r in episodes),
        calls=sum(r["calls"] for r in episodes),outcomes=dict(Counter(r["code"] for r in episodes)),
        families=len({r["family"] for r in episodes}),confirmatory=False))


if __name__=="__main__":
    main()
