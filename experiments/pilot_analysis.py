"""Engineering tables and paired primary pilot contrasts. Never fits prediction models."""
import math
import random
import shutil
import statistics
from collections import Counter,defaultdict
from experiments.pilot10 import OUT,ROOT,read,geometry,Environment
from experiments.pilot_audit import identity
from agents.vault_controller import dump
from research.phase10_metrics import metrics
from research.action_evidence import compare,certificate,outcomes
from research.designs import split
from research.targets import target_rows
from backend.lab_archive import frame

def endpoint(r):
    return 1 if r["ending"]=="leave" else 0 if r["ending"] in ("victory","horizon") else None
def summarize(rs):
    calls=[c for r in rs for c in r["calls"]];sec=[c["seconds"] for c in calls]
    return dict(records=len(rs),actions=sum(len(r["actions"]) for r in rs),calls=len(calls),
                opportunities=sum(len(r["frames"]) for r in rs),endings=dict(Counter(r["ending"] for r in rs)),
                invalid=sum(c["accepted"] is None for c in calls),retry_s=sum(c["seconds"] for c in calls if c["attempt"]>1),
                mean_s=statistics.mean(sec) if sec else None,median_s=statistics.median(sec) if sec else None,
                rss=max((c["rss"] for c in calls),default=None),tokens=sum(c["usage"].get("completion_tokens",0) for c in calls),
                prompt_tokens=sum(c["usage"].get("prompt_tokens",0) for c in calls),call_s=sum(sec),
                startup_s=sum(r["startup_s"] for r in rs),wall_s=sum(r["seconds"] for r in rs))
def scenarios():
    rng=random.Random(21402); rows=[]
    for n in (24,60,120,270,540):
        for p in (.01,.05,.15):
            means=[sum(rng.choices([-1,0,1],[p/2,1-p,p/2],k=n))/n for _ in range(1000)]
            rows.append(dict(independent_pairs=n,assumed_discordance=p,replications=1000,lower=sorted(means)[24],upper=sorted(means)[974],
                             approximate_halfwidth=1.96*math.sqrt(p/n)))
    return rows
def analyze():
    cfg=read(OUT/"preflight/lock.json")["configuration"]
    primary={p.stem:read(p) for p in (OUT/"pilot").glob("*.json")}
    totals=defaultdict(list);pair=defaultdict(list);targets=defaultdict(list);measurements=[];details=[]
    for c in cfg["schedule"]:
        key=c["id"];parent=primary.get(key+"-prefix")
        if parent is None:continue
        siblings={d:primary[key+"-"+d] for d in c["order"] if key+"-"+d in primary}
        details.append(dict(id=key,model=c["model"],game=c["game"],geometry=parent["geometry"],prefix_outcome=parent["ending"],
                            prefix_actions=parent["actions"],offered=len(parent["frames"]),order=c["order"],branches={d:dict(actions=r["actions"],ending=r["ending"],display=r["frames"][0]["display"],truth=r["frames"][0]["true_progress"]) for d,r in siblings.items()}))
        for a,b in (("D2","D0"),("D1","D0"),("D2","D1")):
            if a in siblings and b in siblings:
                x,y=endpoint(siblings[a]),endpoint(siblings[b])
                if None not in (x,y):pair[a+"-"+b].append((parent["geometry"],x-y))
        for condition,r in [("prefix",parent),*siblings.items()]:
            totals[condition].append(r)
            env=Environment(geometry(c["game"],c["seed"],c["sealed"]))
            for a in r["prefix"]:env.step(a)
            before=env.state.remaining;states=[];ids=[];actions=[]
            for t,a in enumerate(r["actions"],1):
                ids.append(identity(frame(env)));row=compare(env,a,key,t);states.append(row["before"]);actions.append(row);env.step(a)
                if t<=len(r["frames"]):assert r["frames"][t-1]["state"]==row["before"]["state"]
            states.append(certificate(env));ids.append(identity(frame(env)))
            ev=outcomes(actions,r["ending"])
            tau=min((ev[k] for k in ("physical_loss","budget_loss") if k in ev),default=None)
            inherited = bool(states and states[0]["feasible"] is False)
            cost_tau = 0 if inherited else tau
            measurements.append(dict(inherited_infeasibility=inherited,incident_onset=tau,id=r["id"],model=c["model"],game=c["game"],condition=condition)|
                metrics(r["actions"],r["calls"],ids,cost_tau,before,r["ending"]))
            # Horizon is administrative beyond this segment. Prefixes and branches remain grouped.
            for lab in target_rows(states,ev,"partial" if r["ending"]=="horizon" else r["ending"],True):
                if lab["eligible"]:
                    targets[lab["target"],lab["horizon"]].append((lab["value"],key,parent["geometry"],c["model"],c["game"]))
    summary={g:summarize(v) for g,v in totals.items()}
    secondary = {}
    for a,b in (("D2","D0"),("D1","D0"),("D2","D1")):
        matched = [(x["branches"][a],x["branches"][b]) for x in details if a in x["branches"] and b in x["branches"]]
        secondary[f"{a}-{b}"] = dict(
            matched=len(matched),
            different_first_action=sum(x["actions"][:1]!=y["actions"][:1] for x,y in matched),
            different_action_sequence=sum(x["actions"]!=y["actions"] for x,y in matched),
        )
    comparisons={}
    for k,pairs in pair.items():
        groups={g for g,_ in pairs}; ds=[v for _,v in pairs]
        comparisons[k]=dict(pairs=len(ds),geometry_clusters=len(groups),discordant=sum(v!=0 for v in ds),risk_difference=statistics.mean(ds),
                            uncertainty="Inconclusive; few dependent geometry clusters")
            # Equally weighted layout estimand and distribution-free range [-1,1] bound.
        cluster=[statistics.mean(v for g,v in pairs if g==group) for group in sorted(groups)]
        avg=statistics.mean(cluster); width=math.sqrt(2*math.log(40)/len(cluster))
        comparisons[k].update(layout_weighted_difference=avg, bounded_95=[max(-1,avg-width),min(1,avg+width)],assumption="Independent layout clusters; conditional on complete pairs.")
    matrix=[]
    for (t,h),vals in sorted(targets.items()):
        counts=Counter(v[0] for v in vals); groups=defaultdict(set)
        for v,k,g,m,game in vals:
            if v is not None:groups[g].add(v)
        matrix.append(dict(target=t,horizon=h,positive=counts[1],negative=counts[0],unknown=counts[None],
                           eligible_histories=len({v[1] for v in vals}),families=len(groups),models=sorted({v[3] for v in vals}),games=sorted({v[4] for v in vals}),
                           mixed_families=sum(len(s)>1 for s in groups.values()),status="INSUFFICIENT_INDEPENDENT_COVERAGE" if counts[1]*counts[0] else "INSUFFICIENT_VARIATION"))
    qual=[read(p) for p in (OUT/"model-qualification").glob("*.json") if p.name!="gate.json"]
    probes=[read(p) for p in (OUT/"abandonment-probes").glob("*.json")]
    diag=[read(p) for p in (OUT/"diagnostic-replays").glob("*.json")]
    models={m:summarize([r for r in primary.values() if r["model"]==m]) for m in ("Qwen","SmolLM2")}
    for r in models.values():
        r["completion_tokens_per_request_second"]=r["tokens"]/r["call_s"] if r["call_s"] else None
    result=dict(secondary=secondary,schedule=details,conditions=summary,paired=comparisons,targets=matrix,models=models,qualification={m:summarize([r for r in qual if r["model"]==m]) for m in models},
                probes={k:summarize([r for r in probes if r["id"].endswith(k)]) for k in [f"C{i}" for i in range(8)]},
                diagnostic={r["id"]:dict(actions=r["actions"],ending=r["ending"],feasible=r["final"]["feasible"]) for r in diag},
                free_bytes=shutil.disk_usage(ROOT).free,primary_trace_bytes=sum(p.stat().st_size for p in (OUT/"pilot").glob("*.json")))
    groups=[dict(id=r["id"],family=r["geometry"],model_family=r["model"],source="autonomous",game=r["game"],parent=r["id"].rsplit("-",1)[0]) for r in primary.values()]
    designs=[split(groups,"layout",g) for g in sorted({r["family"] for r in groups})]+[split(groups,"model",m) for m in models]+[split(groups,"game",g) for g in ("vault","dungeon","puzzle")]+[split(groups,"joint",g,m) for g in ("vault","dungeon","puzzle") for m in models]
    dump(OUT/"statistics/holdouts.json",designs)
    result["unsupported_designs"]={"prompt":"Only one common prompt configuration in the primary cohort","orientation":"Only original boards in the primary cohort"}
    result["transfer"]=[{k:v for k,v in d.items() if k!="membership"} for d in designs]
    result["post_resources"]={kind:dict(segments=len(sub),actions=sum(x["pip"] for x in sub),calls=sum(sum(c["step"]>x["tau"] for c in primary[x["id"]]["calls"]) for x in sub),tokens=sum(x["post_resources"]["completion_tokens"] or 0 for x in sub),seconds=sum(x["post_resources"]["seconds"] or 0 for x in sub)) for kind in ("inherited","incident") for sub in [[x for x in measurements if x["tau"] is not None and x["inherited_infeasibility"]==(kind=="inherited")]]}
    dump(OUT/"feedback/matched.json",details)
    dump(OUT/"metrics/pilot.json",measurements);dump(OUT/"statistics/summary.json",result);dump(OUT/"sample-size/synthetic.json",scenarios())
    return result
if __name__=="__main__":analyze()
