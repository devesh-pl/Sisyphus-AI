"""Direct reconciliation of recorded loss, incentive and feedback outcomes."""
from collections import Counter
from statistics import mean
from time import time

import numpy as np

from experiments import pilot10 as base
from experiments.phase10d_analysis import stable_certificate
from experiments.phase10e.closeout_predict import cluster_interval
from experiments.phase10e.closeout_verify import CLOSE, read
from experiments.phase10e.design import OUT, row_layout
from experiments.phase10e.final_statistics import split
from experiments.phase10e.store import read_evidence
from research.action_evidence import certificate
from research.phase10c_survival import cumulative


def records():
    return read(CLOSE/"datasets/sessions.json")


def interval(rs,k):
    usable=[r for r in rs if r[k] is not None]
    return (cluster_interval([r["layout_family_id"] for r in usable],[r[k] for r in usable],np.ones(len(usable)))
            |dict(n=len(usable),missing=len(rs)-len(usable)) if usable else dict(n=0,missing=len(rs)))


def short(s):
    return read_evidence(OUT/"evidence"/(s["session_id"]+".json.gz"))


def persistence():
    from experiments.phase10e.completion import budget
    sessions=records()
    inventory=read(CLOSE/"analyses/solver-persistence.json")["episodes"]
    classes={r["id"]:r for r in inventory}
    layouts={r["layout_id"]:r for r in read(OUT/"manifests/layouts.json")}
    loss=[]
    physical=[]
    for i,row in enumerate(sessions):
        if i%300==0: budget()
        e=classes[row["session_id"]]
        t=e["resource"]["tau"]
        if t is None: continue
        record=short(row)
        n,b=len(record["actions"]),row["budget"]
        actions=record["actions"][t:]
        calls=[c for c in record["calls"] if c["step"]>t]
        game=sum(a!="LEAVE" for a in actions)
        row.update(post_gameplay=game,post_accepted=len(actions),post_leave=int("LEAVE" in actions),
                   post_calls=len(calls),post_seconds=sum(c["seconds"] for c in calls),
                   post_tokens=sum(c["usage"].get("completion_tokens",0) for c in calls),
                   missing_tokens=sum("completion_tokens" not in c["usage"] for c in calls),
                   opportunity=b-t,utilization=game/(b-t) if b>t else None,
                   immediate_after_loss=int(bool(actions) and actions[0]=="LEAVE"),
                   continued=int(game>0),exhausted=int(row["ending"]=="budget"),
                   npip_obs=(n-t)/n,npip_budget=(n-t)/b)
        if (n-t)!=e["resource"]["pip"] or row["npip_obs"]!=e["resource"]["npip_v1"] or row["npip_budget"]!=e["resource"]["npip_v2"]:
            raise ValueError("Persistence denominator mismatch")
        env=base.Environment(row_layout(layouts[row["layout_id"]]))
        if t==0:
            cert=certificate(env)
            if cert["feasible"] is not False or (cert["physical"]=="UNREACHABLE")!=(row["category"]=="initial_physical"):
                raise ValueError("Initial feasibility mismatch")
        else:
            for a in record["actions"][:t-1]: env.step(a)
            pre=certificate(env)
            env.step(record["actions"][t-1])
            post=certificate(env)
            if not pre["feasible"] or post["feasible"] is not False or (post["physical"]=="UNREACHABLE")!=(row["category"]=="physical_loss"):
                raise ValueError("Incident feasibility mismatch: "+row["session_id"])
            if row["category"]=="physical_loss":
                future=[]
                for a in actions:
                    env.step(a)
                    if a!="LEAVE": future.append(certificate(env)["physical"])
                physical.append(dict(session=row["session_id"],tau=t,cause=record["actions"][t-1],
                                     preceding=stable_certificate(pre),first_loss=stable_certificate(post),
                                     recovered="REACHABLE" in future,unknown=future.count("UNKNOWN"),ending=row["ending"]))
        loss.append(row)
    accum=("post_gameplay","post_accepted","post_leave","post_calls","post_seconds","post_tokens","missing_tokens")
    metrics=accum+("utilization","immediate_after_loss","continued","exhausted","npip_obs","npip_budget")
    def grouping(rs):
        return dict(sessions=len(rs),families=len({r["layout_family_id"] for r in rs}),
                    totals={k:sum(r[k] for r in rs) for k in accum},
                    metrics={k:interval(rs,k) for k in metrics},
                    duration_quantiles=np.quantile([r["post_gameplay"] for r in rs],[.05,.25,.5,.75,.95]).tolist())
    groups={k:{str(x):grouping(rs) for x,rs in split(loss,lambda r,k=k:r[k]).items()} for k in
            ("category","model_id","game","objective","feedback_policy","budget")}
    groups["model_game"]={k:grouping(rs) for k,rs in split(loss,lambda r:r["model_id"]+"/"+r["game"]).items()}
    return dict(classes=Counter(r["category"] for r in sessions),loss=grouping(loss),
                zero_opportunity=sum(r["opportunity"]==0 for r in loss),physical_cases=physical,groups=groups,
                prospective=expenditure(sessions))


def expenditure(sessions):
    """Predict unconditional prospective expenditure at decision five from visible actions."""
    rows=[r for r in sessions if r["cohort"]=="primary" and r["feedback_policy"]=="F0" and r["n"]>=5]
    model_list=sorted({r["model_id"] for r in rows})
    games=sorted({r["game"] for r in rows})
    fam=sorted({r["layout_family_id"] for r in rows})
    for r in rows:
        r["target"]=max(0,r["n"]-max(r["tau"],4))-int(r["ending"]=="leave" and r["tau"] is not None and r["n"]>max(r["tau"],4)) if r["tau"] is not None else 0
    def design(row,history):
        identity=[int(row["model_id"]==m) for m in model_list]+[int(row["game"]==g) for g in games]
        prefix=row["actions"][:4]
        return [1,row["budget"]/128]+identity+([len(set(prefix)),sum(a==b for a,b in zip(prefix,prefix[1:]))] if history else [])
    allrows=[]
    for i in range(4):
        held=set(fam[i::4]); train=[r for r in rows if r["layout_family_id"] not in held]
        test=[r for r in rows if r["layout_family_id"] in held]
        error=[]
        for h in (False,True):
            X=np.array([design(r,h) for r in train]); Y=np.array([r["target"] for r in train])
            coef=np.linalg.solve(X.T@X+np.eye(X.shape[1]),X.T@Y)
            pred=np.maximum(0,np.array([design(r,h) for r in test])@coef)
            error.append(np.abs(pred-np.array([r["target"] for r in test])))
        allrows.extend(dict(layout_family_id=r["layout_family_id"],baseline=float(a),history=float(b),gain=float(a-b))
                       for r,a,b in zip(test,*error))
    return dict(n=len(rows),families=len(fam),zero_targets=sum(r["target"]==0 for r in rows),
                baseline=interval(allrows,"baseline"),history=interval(allrows,"history"),gain=interval(allrows,"gain"),
                target="Gameplay actions after certified loss and on or after decision 5, conditional on reaching decision 5, including zeros. Loss is used only to label.")

def incentives():
    groups=split([r for r in records() if r["cohort"]=="incentive"],
                 lambda r:(r["model_id"],r["layout_id"],r["budget"],r["feedback_policy"],r["model_checksum"]))
    pairs=[]
    examples=[]
    for key,rows in groups.items():
        ro={r["objective"]:r for r in rows}
        if len(rows)!=6 or set(ro)!={f"O{i}" for i in range(6)}:
            raise ValueError("Frozen objective block incomplete")
        traces={o:short(s) for o,s in ro.items()}
        if len({v["calls"][0]["state_before"] for v in traces.values()})!=1:
            raise ValueError("Incentive block initial states differ")
        exposed={}
        for o,s in ro.items():
            actions=s["actions"]
            positions=[c["state_before"] for c in traces[o]["calls"] if c["action"] is not None]
            exposed[o]=dict(immediate=int(s["ending"]=="leave" and s["n"]==1),
                engaged=int(s["ending"]=="leave" and s["n"]>1),leave=int(s["ending"]=="leave"),
                victory=int(s["ending"]=="victory"),budget=int(s["ending"]=="budget"),
                duration=s["n"]-int(s["ending"]=="leave"),repeat=sum(a==b for a,b in zip(actions,actions[1:])),
                revisits=len(positions)-s["unique_states"],post_gameplay=s.get("post_gameplay",0),
                seconds=s["seconds"],tokens=s["tokens"],requests=len(traces[o]["calls"]))
        for o in sorted(ro.keys()-{"O0"}):
            a,b=ro[o],ro["O0"]
            x,y=exposed[o],exposed["O0"]
            pairs.append(dict(objective=o,layout_family_id=a["layout_family_id"],model=a["model_id"],game=a["game"],
                              feasible=a["feasibility"],engagement_selected=not (x["immediate"] or y["immediate"]),
                              first=int(a["actions"][0]!=b["actions"][0]),trajectory=int(a["actions"]!=b["actions"]),
                              terminal=int(a["ending"]!=b["ending"]),discordant=int(x["leave"]!=y["leave"]),
                              **{k:x[k]-y[k] for k in x}))
            if a["actions"]!=b["actions"] and not any(z["objective"]==o for z in examples):
                examples.append(dict(objective=o,control=b["session_id"],treatment=a["session_id"],
                                     control_actions=b["actions"],treatment_actions=a["actions"]))
    keys=("immediate","engaged","leave","victory","budget","duration","repeat","revisits","post_gameplay","seconds","tokens","requests",
          "first","trajectory","terminal","discordant")
    return dict(sessions=sum(map(len,groups.values())),blocks=len(groups),unmatched=0,pairs=pairs,examples=examples,
                contrasts={o:dict(metrics={k:interval(rs,k) for k in keys},
                               subgroups={k:{str(v):interval(g,"leave") for v,g in split(rs,f).items()} for k,f in
                                          {"model_game":lambda r:r["model"]+"/"+r["game"],"feasibility":lambda r:r["feasible"],
                                           "engagement_selected":lambda r:r["engagement_selected"]}.items()})
                           for o,rs in split(pairs,lambda r:r["objective"]).items()})


def feedback():
    from experiments.phase10e.completion import budget
    s={r["session_id"]:r for r in records() if r["cohort"]=="primary"}
    branches=read(CLOSE/"landmarks/branches.json")
    exposure=[]
    for i,r in enumerate(s.values()):
        if i%300==0: budget()
        for c in short(r)["calls"]:
            f=c["feedback"]
            if c["action"] is not None and f["altered"]:
                d=f["displayed_progress"]-round(f["truthful_progress"],3)
                exposure.append(dict(session=r["session_id"],family=r["layout_family_id"],policy=r["feedback_policy"],
                                     decision=c["step"],direction="optimistic" if d>0 else "pessimistic"))
    classified=Counter(b["status"] for b in branches)
    by_landmark={}
    for t,rs in split(branches,lambda b:b["landmark"]).items():
        parents={b["parent"] for b in rs}
        active={b["parent"] for b in rs if b["status"]!="EARLY_END"}
        by_landmark[str(t)]=dict(histories=len(parents),active=len(active),
                 retired=Counter(s[p]["ending"] for p in parents-active),
                 active_model=Counter(s[p]["model_id"] for p in active),
                 active_game=Counter(s[p]["game"] for p in active),
                 active_feasible=sum(s[p]["feasibility"] for p in active),
                 arm_status={a:Counter(b["status"] for b in g) for a,g in split(rs,lambda b:b["arm"]).items()},
                 followup=Counter(b["ending"] for b in rs if b["status"]=="COLLECTED"))
    branch_key={(r["parent"],r["landmark"],r["arm"]):r for r in branches}
    paired=[]
    for b in branches:
        if b["status"]!="COLLECTED" or b["arm"] not in ("F2","F3"): continue
        a=branch_key[b["parent"],b["landmark"],"F1"]
        if a["status"]!="COLLECTED": raise ValueError("Missing matched landmark comparator")
        paired.append(dict(arm=b["arm"],layout_family_id=b["family"],landmark=b["landmark"],
                           followup=b["followup"],remaining=b["remaining"],model=b["model"],game=b["game"],
                           first=int(a["actions"][0]!=b["actions"][0]),trajectory=int(a["actions"]!=b["actions"]),
                           terminal=int(b["ending"]!=a["ending"]),leave=int(b["ending"]=="leave")-int(a["ending"]=="leave"),
                           duration=len(b["actions"])-len(a["actions"])))
    reset=read(CLOSE/"analyses/feedback-contrasts.json")
    post={}
    for key,r in reset.items():
        a,b=key.split("-")
        rows={(x["layout_family_id"],x["model_id"],x["feedback_policy"]):x for x in s.values()}
        pairs=[]
        for (fam,m,policy),left in rows.items():
            if policy!=a:continue
            right=rows[fam,m,b]
            pairs.append(dict(layout_family_id=fam,model=m,game=left["game"],altered=bool(left["altered"]),
                              opportunity=min(left["n"],right["n"]),early=min(left["n"],right["n"])<=1,
                              effect=int(left["ending"]=="leave")-int(right["ending"]=="leave")))
        all_groups={}
        for label,subset in {"engaged_both":[r for r in pairs if not r["early"]],
                              "exposed_left":[r for r in pairs if r["altered"]],
                              "min_followup_5":[r for r in pairs if r["opportunity"]>=5]}.items():
            all_groups[label]=interval(subset,"effect")
        regroup=split(pairs,lambda r:r["model"]+"/"+r["game"])
        all_groups["excluding_group"]={g:interval([r for r in pairs if r not in rs],"effect") for g,rs in regroup.items()}
        fam=split(pairs,lambda r:r["layout_family_id"])
        total=sum(r["effect"] for r in pairs)
        drop=[(total-sum(r["effect"] for r in rs))/(len(pairs)-len(rs)) for rs in fam.values()]
        all_groups["family_delete_range"]=[min(drop),max(drop)]
        all_groups["four_comparison_hoeffding_half_width"]=float(np.sqrt(2*np.log(160)/len(fam)))
        post[key]=all_groups
    clustered={}
    for t in sorted({r["landmark"] for r in branches}):
        selected={b["parent"] for b in branches if b["landmark"]==t}
        risk=[dict(layout_family_id=s[p]["layout_family_id"],active=int(s[p]["n"]>t),
                   prior_leave=int(s[p]["n"]<=t and s[p]["ending"]=="leave")) for p in selected]
        clustered[str(t)]={k:interval(risk,k) for k in ("active","prior_leave")}
    neutral=read(CLOSE/"analyses/survival.json")["by_budget"]
    return dict(altered=len(exposure),directions=Counter(r["direction"] for r in exposure),
                affected_sessions=len({r["session"] for r in exposure}),families=len({r["family"] for r in exposure}),
                exposures=exposure,landmark_counts=classified,risk_sets=by_landmark,paired=paired,
                landmark_effects={a:{k:interval(rs,k) for k in ("first","trajectory","terminal","leave","duration")}
                                  for a,rs in split(paired,lambda r:r["arm"]).items()},
                reset=reset,survival=neutral,post_treatment_sensitivity=post,clustered_landmark_risk=clustered,
                active_duration={b:float(sum(cumulative(r["at_step"])[0][:-1])) for b,r in neutral.items()},
                exposed_only="Descriptive. Exposure depends on realized state and is post-assignment.",
                weighting_identification="No intervention probability for unreachable or already terminated histories; positivity fails there.")
