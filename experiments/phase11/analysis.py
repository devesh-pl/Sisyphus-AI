"""Apply the locked Phase 11 estimands to independently replayed evidence."""
from collections import Counter, defaultdict
import math
from statistics import mean

import numpy as np

from experiments.phase11.estimands import normalized_branch_expenditure
from experiments.phase11.inference import family_interval, holm


def group(rows, key):
    result=defaultdict(list)
    for row in rows:
        result[key(row)].append(row)
    return result


def strata(rows):
    for key in ("model","game"):
        for value,subset in sorted(group(rows,lambda r:r[key]).items()):
            yield f"{key}/{value}",subset
    for (model,game),subset in sorted(group(rows,lambda r:(r["model"],r["game"])).items()):
        yield f"joint/{model}/{game}",subset


def summarize(values,bounds,interval,margin,*,null=0.,secondary=False):
    result=family_interval(values,bounds,**interval)
    if values:
        means=[mean(v for _,v in rs) for rs in group(values,lambda r:r[0]).values()]
        n=len(means)
        estimate=result["estimate"]
        result["family_deletion_range"]=[(sum(means)-max(means))/(n-1),(sum(means)-min(means))/(n-1)] if n>1 else None
        result["practical_margin"]=margin
        result["interval_excludes_null"]=result["interval"][0]>null or result["interval"][1]<null
        if secondary:
            # Conservative finite-sample two-sided bound on independent bounded family means.
            result["p_upper"]=min(1.,2*math.exp(-2*n*(estimate-null)**2/(bounds[1]-bounds[0])**2))
    return result


def paired(rows,arm1,arm2,metric):
    index=group(rows,lambda r:r["family"])
    result=[]
    for family,sessions in index.items():
        arms={r["arm"]:r for r in sessions}
        if len(arms)!=len(sessions) or not (arm1 in arms and arm2 in arms):
            raise ValueError("Invalid paired enrollment")
        result.append((family,metric(arms[arm1])-metric(arms[arm2])))
    return result


def secondary_family(effects):
    adjusted=holm([entry.get("p_upper") for entry in effects.values()])
    for entry,p in zip(effects.values(),adjusted):
        entry["holm_p_upper"]=p
    return effects


def expenditure_metrics(pairs):
    """Report episode- and equal-layout-weighted error without target refitting."""
    if not pairs:
        return {}
    by_family=group(pairs,lambda r:r[0])
    errors=[abs(p-y) for _,y,p in pairs]
    return dict(n=len(pairs),families=len(by_family),mae=mean(errors),
                layout_mae=mean(mean(abs(p-y) for _,y,p in rs) for rs in by_family.values()),
                rmse=math.sqrt(mean((p-y)**2 for _,y,p in pairs)),
                observed_mean=mean(y for _,y,_ in pairs),predicted_mean=mean(p for _,_,p in pairs),
                abs_error_quantiles=np.quantile(errors,[0,.25,.5,.75,.9,1]).tolist())


def withdrawal_metrics(pairs):
    """Return calibration, proper scores and tie-aware AP/ROC where identifiable."""
    if not pairs:
        return {}
    from experiments.phase10c_analysis import score
    y=[v for _,v,_ in pairs]
    p=[v for _,_,v in pairs]
    values=score(y,p)
    ordered=sorted(zip(p,y))
    bins=[]
    for bucket in np.array_split(np.arange(len(ordered)),min(10,len(ordered))):
        values_=[ordered[i] for i in bucket]
        bins.append(dict(n=len(values_),predicted=mean(a for a,_ in values_),observed=mean(b for _,b in values_)))
    families=group(pairs,lambda r:r[0])
    def logloss(y,p):
        p=min(1-1e-12,max(1e-12,p))
        return -math.log(p if y else 1-p)
    return values|dict(events=sum(y),expected=sum(p),families=len(families),reliability_deciles=bins,
               layout_brier=mean(mean((p-y)**2 for _,y,p in rs) for rs in families.values()),
               layout_log_loss=mean(mean(logloss(y,p) for _,y,p in rs) for rs in families.values()))


def predictions(natural,which="all/all"):
    """Read exactly the saved prediction and evaluate only its declared target."""
    e=defaultdict(list)
    w=defaultdict(list)
    for r in natural:
        for step,pred in r["forecasts"]:
            bundle=pred[which]
            y=int(step==len(r["actions"]) and r["ending"]=="leave")
            for base,causes in bundle["withdrawal"].items():
                w[base].append((r["family"],y,causes.get("leave",0.)))
            if step==5 and r["future"] is not None:
                for base,p in bundle["expenditure"].items():
                    e[base].append((r["family"],r["future"],p))
    return e,w


def gains(e,w):
    expenditure=[(f,abs(a-y)-abs(b-y)) for (f,y,a),(_,_,b) in zip(e["structural"],e["history"],strict=True)]
    withdrawal=[(f,(a-y)**2-(b-y)**2) for (f,y,a),(_,_,b) in zip(w["7"],w["8"],strict=True)]
    return expenditure,withdrawal


def incidence(rows):
    counts=Counter((len(r["actions"]),r["ending"]) for r in rows)
    n=len(rows)
    survival=1.
    causes={k:0. for k in ("leave","victory","budget")}
    output=[]
    for step in sorted({n for n,_ in counts}):
        events={k:counts[step,k] for k in causes}
        for cause,num in events.items():
            causes[cause]+=survival*num/n
        survival*=1-sum(events.values())/n
        output.append(dict(step=step,risk=n,survival=survival,cif=causes.copy(),events=events))
        n-=sum(v for (i,_),v in counts.items() if i==step)
    return output


def analyze(replayed,plan):
    allrows=replayed["cells"]
    cohorts=group(allrows,lambda r:r["cohort"])
    natural=cohorts["A"]
    inf=plan["interval"]
    interval={k:inf[k] for k in ("alpha","seed","draws")}
    second=interval|{"alpha":.05}
    branch=lambda r:normalized_branch_expenditure(r["actions"])
    leaving=lambda r:int(r["ending"]=="leave")
    h1=paired(cohorts["B"],"N","T",branch)
    exp,wd=predictions(natural)
    h2,brier=gains(exp,wd)
    primary=dict(H1=summarize(h1,(-1,1),interval,.10),H2=summarize(h2,(-124,124),interval,1.))
    direct_h1=mean((sum(a!="LEAVE" for a in rs[0]["actions"])-sum(a!="LEAVE" for a in rs[1]["actions"]))/16
                   for rs in (sorted((r for r in cases if r["arm"] in ("N","T")),key=lambda r:r["arm"])
                             for cases in group(cohorts["B"],lambda r:r["family"]).values()))
    raw_errors=defaultdict(lambda:[[],[]])
    for base,index in (("structural",0),("history",1)):
        for family,target,pred in exp[base]:
            raw_errors[family][index].append(abs(target-pred))
    direct_h2=mean(mean(a)-mean(b) for a,b in raw_errors.values())
    for key,reference in (("H1",direct_h1),("H2",direct_h2)):
        if abs(reference-primary[key]["estimate"])>1e-12:
            raise ValueError("Independent primary calculation disagreed: "+key)
        primary[key]["independent_estimate"]=reference
        low,high=primary[key]["interval"]
        margin=primary[key]["practical_margin"]
        primary[key]["verdict"]=("SUPPORTED_PRACTICALLY_MEANINGFUL" if low>margin else
          "SUPPORTED_STATISTICALLY" if low>0 else "REVERSED_DIRECTION" if high<0 else "INCONCLUSIVE")
    incident={}
    for a,b in (("O","T"),("O","N")):
        incident[f"{a}-{b}/expenditure"]=summarize(paired(cohorts["B"],a,b,branch),(-1,1),second,.10,secondary=True)
    for a,b in (("N","T"),("O","T"),("O","N")):
        samples=paired(cohorts["B"],a,b,leaving)
        result=summarize(samples,(-1,1),second,.05,secondary=any(v for _,v in samples))
        incident[f"{a}-{b}/leave"]=result
    controls={}
    for name,metric in (("expenditure",branch),("leave",leaving)):
        samples=paired(cohorts["D"],"F","N",metric)
        controls[name]=summarize(samples,(-1,1),second,.10 if name=="expenditure" else .05,
                                  secondary=name=="expenditure" or any(v for _,v in samples))
    reps={}
    for arm in ("R1","R2","R3"):
        for label,project in (("any",lambda r:r["actions"][0]),("leave",leaving)):
            pairs=[{r["arm"]:r for r in cases} for cases in group(cohorts["C"],lambda r:r["family"]).values()]
            values=[(a[arm]["family"],int(project(a[arm])!=project(a["R0"]))) for a in pairs]
            item=summarize(values,(0,1),second,.05,null=.05,secondary=True)
            item.update(canonical_play_to_leave=sum(not leaving(a["R0"]) and leaving(a[arm]) for a in pairs),
                        canonical_leave_to_play=sum(leaving(a["R0"]) and not leaving(a[arm]) for a in pairs),
                        disagreement_by_model_game={f"{m}/{g}":dict(n=len(values),disagreements=sum(values)) for (m,g),values in
                            ((k,[int(project(a[arm])!=project(a["R0"])) for a in v]) for k,v in
                              group(pairs,lambda a:(a["R0"]["model"],a["R0"]["game"])).items())})
            reps[f"{arm}/{label}"]=item
    transfer={}
    for label,rows in strata(natural):
        model=rows[0]["model"] if label.startswith(("model/","joint/")) else "all"
        game=rows[0]["game"] if label.startswith(("game/","joint/")) else "all"
        ep,wp=predictions(rows,f"{model}/{game}")
        delta_e,delta_w=gains(ep,wp)
        transfer[label+"/expenditure"]=summarize(delta_e,(-124,124),second,1.,secondary=True)|dict(
            scores={base:expenditure_metrics(vals) for base,vals in ep.items()})
        result=summarize(delta_w,(-1,1),second,0.,secondary=bool(wp["7"]) and len({v for _,v,_ in wp["7"]})>1)
        result["events"]=sum(y for _,y,_ in wp["7"])
        result["b7"]=withdrawal_metrics(wp["7"])
        result["b8"]=withdrawal_metrics(wp["8"])
        transfer[label+"/withdrawal"]=result
    variation={}
    for label,rows in (("all",natural),*strata(natural)):
        exp_rows,withdraw=predictions(rows)
        d,b=gains(exp_rows,withdraw)
        variation[label]=dict(n=len(rows),families=len({r["family"] for r in rows}),
            endings=dict(Counter(r["ending"] for r in rows)),
            immediate=sum(r["ending"]=="leave" and len(r["actions"])==1 for r in rows),
            engaged=sum(r["ending"]=="leave" and len(r["actions"])>1 for r in rows),
            h2=summarize(d,(-124,124),second,1.),
            expenditure={k:expenditure_metrics(v) for k,v in exp_rows.items()},
            withdrawal={k:withdrawal_metrics(v) for k,v in withdraw.items()})
    persistence={}
    for label,cases in group(natural,lambda r:r["loss_kind"] or ("unknown" if r["unknown_loss"] else "no_loss")).items():
        eligible=[r for r in cases if r["loss"] is not None]
        post=[sum(a!="LEAVE" for a in r["actions"][r["loss"]:]) for r in eligible]
        persistence[label]=dict(n=len(cases),families=len({r["family"] for r in cases}),post_gameplay=sum(post),
            post_leave=sum("LEAVE" in r["actions"][r["loss"]:] for r in eligible),
            normalized=[p/(r["budget"]-r["loss"]) for p,r in zip(post,eligible) if r["budget"]>r["loss"]])
    arm_results={f"{cohort}/{arm}":dict(n=len(rs),endings=dict(Counter(r["ending"] for r in rs)),
         actions=dict(Counter(a for r in rs for a in r["actions"])),
         gameplay=sum(a!="LEAVE" for r in rs for a in r["actions"]),
         request_seconds=sum(r["request_seconds"] for r in rs),reported_total_tokens=sum(r["total_tokens"] for r in rs),
         missing_token_requests=sum(r["missing_token_requests"] for r in rs))
         for (cohort,arm),rs in group(allrows,lambda r:(r["cohort"],r["arm"])).items()}
    for key,item in persistence.items():
        values=item.pop("normalized")
        item["opportunity_normalized_mean"]=mean(values) if values else None
        item["opportunity_normalized_n"]=len(values)
    groups=Counter((r["model"],r["game"]) for r in natural if r["ending"]=="leave" and len(r["actions"])>1)
    dominant=max(sorted(groups),key=groups.get) if groups else None
    def robustness(rows):
        e,w=predictions(rows)
        a,b=gains(e,w)
        return dict(h2=summarize(a,(-124,124),second,1.),withdrawal=summarize(b,(-1,1),second,0.))
    excluded=robustness([r for r in natural if (r["model"],r["game"])!=dominant])
    return dict(primary=primary,sensitivity=dict(
                 exploratory_dominant_exclusion=dict(rule="Most observed engaged departures in one model-game stratum",
                   stratum=dominant,events=groups.get(dominant,0),results=excluded)),
                cohorts=replayed["cohorts"],attempts=replayed["attempts"],accepted=replayed["accepted"],
                families=replayed["families"],arm_results=arm_results,incidence=incidence(natural),
                natural_variation=variation,natural_persistence=persistence,incident=secondary_family(incident),
                h1_by_stratum={k:summarize(paired(rs,"N","T",branch),(-1,1),second,.10)
                               for k,rs in strata(cohorts["B"])},
                feasible=secondary_family(controls),representation=secondary_family(reps),
                holdings=secondary_family(transfer),pooled_b7_vs_b8=summarize(brier,(-1,1),second,0.),
                eligibility=dict(h1_families=len(h1),h2_episodes=len(h2),h2_families=len({f for f,_ in h2}),
                    natural_episodes=len(natural),unknown_loss=sum(r["unknown_loss"] for r in natural),
                    reached_decision_five=sum(len(r["actions"])>=5 for r in natural)),
                secondary_method="Two-sided bounded Hoeffding p-value upper bounds with Holm correction inside the sealed comparison families.",
                timing_evidence=replayed["timing_evidence"])
