"""Reconcile exploratory estimates from frozen traces and out-of-fold records."""
from collections import Counter, defaultdict
from math import ceil, log, sqrt
from statistics import mean

import numpy as np

from experiments.phase10c_analysis import score
from experiments.phase10e.closeout_predict import cluster_interval, loss
from experiments.phase10e.closeout_verify import CLOSE, read, write
from experiments.phase10e.design import OUT
from experiments.phase10e.store import read_evidence
from research.phase10c_survival import cumulative


def split(rows, key):
    out=defaultdict(list)
    for row in rows:
        out[key(row)].append(row)
    return out


def rates(rows, value, family):
    """Paired or binary family-cluster intervals with explicit support."""
    if not rows:
        return dict(n=0)
    ys=[value(r) for r in rows]
    return dict(n=len(rows),events=sum(ys),independent=len({family(r) for r in rows}),
                **cluster_interval([family(r) for r in rows],ys,np.ones(len(rows))))


def metric(rows,key):
    return rates(rows,lambda r:r[key],lambda r:r["family"])


def representation():
    rows=read(CLOSE/"diagnostics/variants.json")
    if len(rows)!=3162 or len({r["id"] for r in rows})!=len(rows):
        raise ValueError("Representation record reconciliation failed")
    ref={(r["model"],r["state"]):r for r in rows if r["arm"]=="R0"}
    variants=[]
    for row in rows:
        fixed=ref[row["model"],row["state"]]
        alt,base=row["action"],fixed["action"]
        if alt is None or base is None:
            raise ValueError("Missing representation decision")
        variants.append(row|dict(canonical=base,disagreement=int(alt!=base),
                           leave_disagreement=int((alt=="LEAVE")!=(base=="LEAVE")),
                           play_to_leave=int(alt=="LEAVE" and base!="LEAVE"),
                           leave_to_play=int(alt!="LEAVE" and base=="LEAVE"),
                           delta=int(alt=="LEAVE")-int(base=="LEAVE"),
                           position_group="first" if row["position"]==1 else "last" if row["position"]==row["options"] else "middle"))
    def summaries(rs):
        d=metric(rs,"leave_disagreement")
        groupings={
            "case":lambda r:(r["model"],r["state"]),"state":lambda r:r["state"],
            "family":lambda r:r["family"],"model":lambda r:r["model"],"game":lambda r:r["game"]}
        return dict(n=len(rs),unique_states=len({r["state"] for r in rs}),invalid=sum(r["action"] is None for r in rs),
                    any_action=metric(rs,"disagreement"),leave=d,delta=metric(rs,"delta"),
                    directions={k:sum(r[k] for r in rs) for k in ("play_to_leave","leave_to_play")},
                    weighting={k:mean(mean(r["leave_disagreement"] for r in rr) for rr in split(rs,f).values()) for k,f in groupings.items()},
                    margin={str(m):("SUPPORTED" if d["family_ci"][1]<m else "EXCEEDS" if d["family_ci"][0]>m else "UNRESOLVED")
                            for m in (.01,.02,.05,.10)},
                    tokens=Counter(str(r["label"]) for r in rs),positions=Counter(r["position"] for r in rs),
                    canonical=Counter(r["canonical"] for r in rs),alternative=Counter(r["action"] for r in rs))
    arms=split(variants,lambda r:r["arm"])
    matrix={}
    for arm,rs in arms.items():
        grouping=lambda k: {str(x):summaries(v) for x,v in split(rs,k).items()}
        matrix[arm]=dict(overall=summaries(rs),by_model=grouping(lambda r:r["model"]),by_game=grouping(lambda r:r["game"]),
                         by_pair=grouping(lambda r:r["model"]+"/"+r["game"]),source=grouping(lambda r:r["source"]),
                         base_action=grouping(lambda r:"LEAVE" if r["canonical"]=="LEAVE" else "play"),
                         position=grouping(lambda r:r["position_group"]),
                         without_dominant=summaries([r for r in rs if (r["model"],r["game"])!=("SmolLM2","dungeon")]))
    return variants,matrix


def behavior():
    rows=[]
    exposure=defaultdict(Counter)
    for s in read(CLOSE/"datasets/sessions.json"):
        v=read_evidence(OUT/"evidence"/(s["session_id"]+".json.gz"))
        exposed=Counter()
        fkey=s["cohort"]+"/"+s["feedback_policy"]
        for c in v["calls"]:
            f=c["feedback"]
            if c["action"] is None:
                exposure[fkey]["unaccepted"]+=1
                continue
            shown=f["displayed_progress"]
            exposed["calls"]+=1
            if shown is not None:
                exposed["shown"]+=1
                diff=shown-round(f["truthful_progress"],3)
                if (diff!=0)!=f["altered"]:
                    raise ValueError("Serialized cue disagrees with audited alteration flag")
                if diff!=0:
                    exposed["optimistic" if diff>0 else "pessimistic"]+=1
                    exposed["after_loss"]+=s["tau"] is not None and c["step"]>s["tau"]
        exposure[fkey].update(exposed)
        row=s|dict(family=s["layout_family_id"],leave=int(s["ending"]=="leave"),victory=int(s["ending"]=="victory"),
                   exhausted=int(s["ending"]=="budget"),gameplay=s["n"]-int(s["ending"]=="leave"),
                   remaining=s["budget"]-s["n"],immediate=int(s["ending"]=="leave" and s["n"]==1),
                   engaged_leave=int(s["ending"]=="leave" and s["n"]>1))
        rows.append(row)
    def aggregates(rs):
        return dict(outcomes=Counter(r["ending"] for r in rs),family_count=len({r["family"] for r in rs}),
             withdrawal=metric(rs,"leave"),immediate=sum(r["immediate"] for r in rs),engaged=sum(r["engaged_leave"] for r in rs),
             mean_gameplay=mean(r["gameplay"] for r in rs),mean_remaining=mean(r["remaining"] for r in rs))
    groups={}
    for cohort,rs in split(rows,lambda r:r["cohort"]).items():
        groups[cohort]={"overall":aggregates(rs)}
        keys={k:lambda r,k=k:r[k] for k in ("model_id","game","feedback_policy","objective","difficulty","budget","category")}
        keys["model_game"]=lambda r:r["model_id"]+"/"+r["game"]
        groups[cohort].update({k:{str(x):aggregates(v) for x,v in split(rs,f).items()} for k,f in keys.items()})
    neutral=[r for r in rows if r["cohort"]=="primary" and r["feedback_policy"]=="F0"]
    groups["engaged_neutral"]=metric([r for r in neutral if not r["immediate"]],"leave")
    groups["leave_by_decision"]=Counter(r["n"] for r in neutral if r["leave"])
    matched={(r["family"],r["model_id"],r["feedback_policy"]):r for r in rows if r["cohort"]=="primary"}
    effects={}
    for a,b in (("F1","F0"),("F2","F1"),("F3","F1"),("F4","F1")):
        pairs=[]
        for (family,model,arm),r in matched.items():
            if arm!=a:
                continue
            other=matched[family,model,b]
            d={k:r[k]-other[k] for k in ("leave","victory","exhausted","gameplay","tokens","seconds")}
            d.update(family=family,sequence=int(r["actions"]!=other["actions"]),
                     first=int(r["actions"][0]!=other["actions"][0]),terminal=int(r["ending"]!=other["ending"]))
            pairs.append(d)
        fam=split(pairs,lambda r:r["family"])
        cluster_diff={k:mean(r["leave"] for r in rr) for k,rr in fam.items()}
        tot=sum(cluster_diff.values())
        effects[a+"-"+b]=dict(metrics={k:metric(pairs,k) for k in pairs[0] if k!="family"},
                   departure_loo=[min((tot-v)/(len(fam)-1) for v in cluster_diff.values()),
                                  max((tot-v)/(len(fam)-1) for v in cluster_diff.values())],
                   discordant=sum(r["leave"]!=0 for r in pairs),bound95=sqrt(2*log(40)/len(fam)),
                   simultaneous_bound95=sqrt(2*log(160)/len(fam)))
    return groups,dict(exposure=exposure,effects=effects)


def prediction():
    p=CLOSE/"predictions"
    rows=sum((read_evidence(p/f"engaged-1-layout-{i}.json.gz")["records"] for i in range(4)),[])
    if len({(r["id"],r["decision"]) for r in rows})!=len(rows):
        raise ValueError("Duplicate held-out decision")
    if any(len({r["fold"] for r in rr})!=1 for rr in split(rows,lambda r:r["family"]).values()):
        raise ValueError("Layout family spans held-out folds")
    out={}
    for k in ("B0","B7","B8"):
        y=np.array([r["y"] for r in rows])
        p=np.array([r[k] for r in rows])
        full=score(y.tolist(),p.tolist())
        bins=[]
        for inds in np.array_split(np.argsort(p,kind="stable"),10):
            bins.append(dict(n=len(inds),events=int(y[inds].sum()),forecast=float(p[inds].mean()),observed=float(y[inds].mean())))
        thresholds={}
        for t in (.001,.005,.01,.025,.05,.1):
            positive=p>=t
            thresholds[str(t)]=dict(tp=int((positive&(y==1)).sum()),fp=int((positive&(y==0)).sum()),
                                    fn=int((~positive&(y==1)).sum()),tn=int((~positive&(y==0)).sum()))
        out[k]=dict(metrics=full,bins=bins,thresholds=thresholds,expected_events=float(p.sum()))
    delta=loss(y,np.array([r["B7"] for r in rows]))[0]-loss(y,np.array([r["B8"] for r in rows]))[0]
    for r,d in zip(rows,delta):
        r["gain"]=float(d)
    groups=split(rows,lambda r:r["family"])
    influence={k:float((sum(delta)-sum(r["gain"] for r in rr))/(len(rows)-len(rr))) for k,rr in groups.items()}
    return dict(n=len(rows),events=int(y.sum()),baselines=out,
                model_equal=mean(mean(r["gain"] for r in rr) for rr in split(rows,lambda r:r["model"]).values()),
                game_equal=mean(mean(r["gain"] for r in rr) for rr in split(rows,lambda r:r["game"]).values()),
                influence_range=[min(influence.values()),max(influence.values())],
                maximum_influence=max(influence,key=lambda k:abs(influence[k]-mean(delta))),
                transfer=read(CLOSE/"predictions/folds.json"),
                note="Leave-one-layout results hold predictions fixed. Thresholds are descriptive, not selected or deployment validated.")


def survival_math():
    source=read(CLOSE/"analyses/survival.json")["by_budget"]
    out={}
    for budget,r in source.items():
        survival,incidence=cumulative(r["at_step"])
        np.testing.assert_allclose(survival+incidence.sum(1),1,atol=1e-12)
        if any(np.diff(survival)>1e-12) or (np.diff(incidence,axis=0)<-1e-12).any():
            raise ValueError("Invalid competing-risk monotonicity")
        out[budget]=dict(n=r["at_risk"][0],restricted_mean_active=float(sum(survival[:-1])),
                         terminal_incidence=incidence[-1].tolist())
    precision={str(m):dict(independent_normal_worst_case=ceil((1.96**2)*.25/m**2),
                           paired_distribution_free=ceil(2*log(40)/m**2))
               for m in (.01,.02,.05,.1)}
    return dict(survival=out,precision=precision)


def run(root, baseline):
    variants, measurement=representation()
    groups,feedback=behavior()
    result=dict(behavior=groups,measurement=measurement,feedback=feedback,prediction=prediction(),mathematics=survival_math(),
                landmarks=read(CLOSE/"landmarks/summary.json"),persistence=read(CLOSE/"analyses/persistence.json"),
                resource_prediction=read(CLOSE/"analyses/resource-prediction.json"))
    write(root/"measurement/variants.json",variants)
    write(root/"statistics/results.json",result)
    return result


def refit(root, deadline):
    """Rebuild fixed folds and refit exclusions from public pre-decision prefixes."""
    from experiments.phase10e import closeout_predict as cp
    cp.VERIFY=root/"verification"
    data=[r for r in cp.samples() if r["features"]["decision"]>1]
    families=sorted(r["layout_family_id"] for r in read(OUT/"manifests/layouts.json") if r["partition"]=="primary")
    fold={f:i%4 for i,f in enumerate(families)}
    variants={"original":lambda r:True,"exclude_smol_dungeon":lambda r:(r["episode"]["model"],r["episode"]["game"])!=("SmolLM2","dungeon"),
              "initially_feasible":lambda r:r["episode"]["feasibility"] is True,
              "later_than_five":lambda r:r["features"]["decision"]>5}
    results={}
    for name,include in variants.items():
        eligible=[r for r in data if include(r)]
        paired=[]
        folds=[]
        for i in range(4):
            train=[r for r in eligible if fold[r["episode"]["family"]]!=i]
            test=[r for r in eligible if fold[r["episode"]["family"]]==i]
            summary,predicted=cp.evaluate(f"final-{name}-{i}",train,test,1,[("B7",7,None),("B8",8,None)],deadline)
            folds.append(summary)
            paired.extend(predicted)
        results[name]=dict(folds=folds,n=len(paired),events=sum(r["y"] for r in paired),
                           differences=cp.uncertainty(paired) if paired else None)
    old=read(CLOSE/"predictions/principal.json")
    actual=results["original"]["differences"]
    discrepancy=max(abs(old["uncertainty"][m]["decision"]-actual[m]["decision"]) for m in ("brier","log_loss"))
    if discrepancy>1e-12:
        raise ValueError("Frozen B7/B8 refit did not reproduce historical loss")
    write(root/"statistics/refit.json",dict(scenarios=results,historical_max_abs_error=discrepancy))
