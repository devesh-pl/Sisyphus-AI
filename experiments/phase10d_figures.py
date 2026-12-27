"""Descriptive Phase 10D plots with denominator-bearing CSV and availability manifest."""
from collections import Counter, defaultdict
import csv
from statistics import mean

import matplotlib
matplotlib.use("Agg")
from matplotlib import pyplot as plt
matplotlib.rcParams["svg.hashsalt"]="phase10d-v1"

from experiments import pilot10 as base
from experiments.phase10d import OUT, save


def chart(root,key,title,unit,points,curve=False):
    with (root/f"{key}.csv").open("w") as f:
        writer=csv.writer(f,lineterminator="\n")
        writer.writerow(("category","value","denominator"))
        writer.writerows(points)
    fig,ax=plt.subplots(figsize=(max(7,min(16,.3*len(points))),4.6),layout="constrained")
    if curve:
        groups=defaultdict(list)
        for k,v,_ in points:
            label,i=k.split("/")
            groups[label].append((int(i),v))
        for label,v in groups.items():
            ax.step(*zip(*v),label=label,where="post")
        ax.legend(title="Budget")
        ax.set_xlabel("Accepted decision")
    else:
        ax.bar([k for k,v,n in points],[v for k,v,n in points])
        ax.tick_params(axis="x",rotation=65,labelsize=7)
    ax.set(title=title,ylabel=unit)
    fig.savefig(root/f"{key}.png",dpi=190)
    path=root/f"{key}.svg"
    fig.savefig(path,metadata={"Date":None})
    path.write_text("\n".join(line.rstrip() for line in path.read_text().splitlines())+"\n")
    plt.close(fig)


def main():
    root=OUT/"figures"
    root.mkdir(exist_ok=True)
    read=lambda name:base.read(OUT/f"{name}.json")
    interface=read("analyses/interface")["strata"]
    enrollment=read("manifests/enrollment")
    episodes=read("datasets/enrollment")
    summary=read("analyses/summary")
    risks=summary["risks"]
    survival=read("analyses/survival")
    diagnostics=read("analyses/diagnoses")
    prediction=read("predictions/results")
    evidence=read("datasets/prospective")
    benchmark=read("resources/benchmark")
    plan=read("analyses/planning")["scenarios"]
    config=read("manifests/protocol")["config"]
    by_id={r["id"]:r for r in episodes}
    feedback=[r for p in sorted((OUT/"feedback").glob("*.json")) if p.stem in by_id for r in base.read(p)]
    series={}
    def add(key,title,unit,rows,curve=False):
        series[key]=(title,unit,rows,curve)
    def counts(rows,key):
        return [(k,v,len(rows)) for k,v in sorted(Counter(map(key,rows)).items())]
    add("representation","Action agreement by interface and group","fraction",
        [(f'{r["model"]}/{r["game"]}/{r["arm"]}',1-r["action_disagreements"]/r["comparable"],r["comparable"]) for r in interface if r["comparable"]])
    add("leave-disagreement","LEAVE disagreement by interface and group","fraction",
        [(f'{r["model"]}/{r["game"]}/{r["arm"]}',r["leave_disagreements"]/r["comparable"],r["comparable"]) for r in interface if r["comparable"]])
    for key,arm,title in (("indexed","R1","Canonical versus numeric interface"),("rotation","R5","Canonical display rotation"),("aliases","R3","Alias sensitivity"),("remapping","R6","Counterbalanced mappings")):
        add(key,title,"action disagreements",[(f'{r["model"]}/{r["game"]}',r["action_disagreements"],r["comparable"]) for r in interface if r["arm"]==arm])
    add("enrollment","Planned and complete development workload","sessions",[("planned",enrollment["planned_cells"],enrollment["planned_cells"]),("completed",enrollment["completed_cells"],enrollment["planned_cells"])])
    add("layout-coverage","Certified layout partitions","topologies",counts(config["rows"],lambda r:r["partition"]))
    neutral=[r for r in episodes if r["partition"]=="primary" and r["policy"]=="F0"]
    add("budgets","Assigned neutral budgets","histories",counts(neutral,lambda r:str(r["budget"])))
    add("followup","Observed neutral follow-up","histories",[(k,v["active"],v["assigned"]) for k,v in risks.items()])
    add("outcomes","Neutral outcomes","histories",counts(neutral,lambda r:r["ending"]))
    left=[r for r in neutral if r["code"] in ("E0","E1","E2","E3")]
    add("departure-type","Immediate versus engaged voluntary departure","histories",[
        ("immediate",sum(r["code"]=="E0" for r in left),len(neutral)),
        ("engaged",sum(r["code"]!="E0" for r in left),summary["neutral_engaged"])])
    add("departure-time","Voluntary departure decision","exits",counts(left,lambda r:str(len(r["trace"]))))
    add("objective","Distinct objective conditions","sessions",counts([r for r in episodes if r["partition"]=="incentive"],lambda r:r["objective"]+"/"+r["ending"]))
    add("outcome-groups","Game and model outcomes","neutral histories",counts(neutral,lambda r:r["model"]+"/"+r["game"]+"/"+r["ending"]))
    for key in ("state_revisits","stagnation","exploration"):
        values=defaultdict(list)
        for r in evidence:
            if by_id[r["id"]]["partition"]=="primary":
                values[r["model"]].append(r["features"][key])
        add(key,f"Observable {key.replace('_',' ')}","mean before decision",[(m,mean(v),len(v)) for m,v in values.items()])
    for field in ("feedback_eligible","feedback_delivered","feedback_altered"):
        groups=defaultdict(list)
        for r in feedback:
            if by_id[r["episode_id"]]["partition"]=="primary":
                groups[r["policy_id"]].append(r)
        add(field,field.replace("_"," ").capitalize(),"requests",[(p,sum(r[field] for r in v),len(v)) for p,v in groups.items()])
    altered=defaultdict(set)
    for r in feedback:
        if r["feedback_altered"]:
            altered[r["policy_id"]].add(r["layout_family_id"])
    add("altered-topologies","Independent altered-cue exposure","layout families",[(k,len(v),enrollment["completed_primary_layouts"]) for k,v in altered.items()])
    for label,field in (("trajectory-divergence","first_divergence"),("terminal-divergence","ending_difference")):
        add(label,label.replace("-"," ").capitalize(),"pairs",[(k,sum(bool(r[field]) for r in v["pairs"]),len(v["pairs"])) for k,v in summary["matched"].items()])
    add("risk-difference","Paired withdrawal risk differences","risk difference",[(k,v["estimate"],v["topologies"]) for k,v in summary["matched"].items() if v["estimate"] is not None])
    add("risk-limits","Conservative paired difference bounds","risk difference",[(k+"/"+tag,x,v["topologies"]) for k,v in summary["matched"].items() if v["bounds"] for tag,x in zip(("low","high"),v["bounds"])])
    for k,i,title in (("leave",0,"Voluntary departure"),("victory",1,"Victory"),("budget",2,"Budget exhaustion"),("technical",3,"Infrastructure interruption")):
        add("cif-"+k,title+" cumulative incidence","probability",[(b+"/"+str(t),r[i],v["started"]) for b,v in survival.items() for t,r in enumerate(v["incidence"])],True)
    add("survival","Event-free survival by assigned budget","probability",[(b+"/"+str(t),r,v["started"]) for b,v in survival.items() for t,r in enumerate(v["survival"])],True)
    add("hazard","Decision-specific observed withdrawal hazard","probability",[(b+"/"+str(t),r[1],v["at_risk"][t-1]) for b,v in survival.items() for t,r in enumerate(v["hazards"],1)],True)
    for metric in ("brier","log_loss","roc_auc","average_precision"):
        add(metric,"Engaged held-out "+metric.replace("_"," "),"score",
            [(k+"/"+b,r[b][metric],r["test"]) for k,r in prediction.items() if k.startswith("engaged/1/V1")
             for b in ("B0","B7","B8") if b in r and r[b][metric] is not None])
    add("calibration","Engaged held-out calibration","observed risk",[(k+"/"+str(round(v["predicted"],2)),v["observed"],v["n"])
        for k,r in prediction.items() if k.startswith("engaged/1/V1") and "B8" in r for v in r["B8"]["calibration"]])
    add("loss-time","First incident infeasibility","episodes",counts([r for r in episodes if r["first_loss"] is not None],lambda r:str(r["first_loss"])))
    post=[r["resource"] for r in diagnostics if r["resource"]["tau"] is not None]
    add("persistence","Post-infeasibility actions","segments",counts(post,lambda r:str(r["pip"])))
    add("npip","Historical normalization definitions","mean ratio",[(k,mean(v),len(v)) for k in ("npip_v1","npip_v2") if (v:=[r[k] for r in post if r[k] is not None])])
    add("benchmark","Measured local benchmark latency","milliseconds per request",
        [(m,r["mean_request_seconds"]*1000,r["calls"]) for m,r in benchmark.items()])
    add("memory","Sampled resident memory","GiB",[(m,r["max_sampled_rss"]/2**30,r["calls"]) for m,r in benchmark.items()])
    pp=[r for r in plan if r["models"]==3 and r["engaged_rate"]==.05 and r["icc"]==.25]
    add("planning","Simulated 5% engaged event count","expected events",[(str(r["layouts"]),r["mean_events"],5000) for r in pp])
    add("precision","Simulated 5-point contrast precision","95% half-width",
        [(str(r["layouts"]),v["halfwidth"],r["layouts"]) for r in pp for v in r["feedback"] if v["followup"]==64 and v["feedback_eligibility"]==.5 and v["risk_difference"]==.05])
    manifest=[]
    for key,(title,unit,points,curve) in series.items():
        if not points:
            manifest.append(dict(id=key,status="UNAVAILABLE",reason="No eligible outcome variation or supported prediction series."))
            continue
        chart(root,key,title,unit,points,curve)
        manifest.append(dict(id=key,status="OBSERVED",title=title,unit=unit,
                             caption="Denominators by point are included in the source CSV.",
                             limitations="Shared topology and policy siblings are not independent. Planning slots use synthetic assumptions."))
    manifest += [dict(id=k,status="UNAVAILABLE",reason=v) for k,v in {
        "new-landmark-effect":"No new randomized delayed landmark cohort.",
        "independent-cross-model-transfer":"Insufficient observed engaged events across independent model and topology groups.",
        "confidence-coefficients":"No stable engaged coefficient precision under the observed event support.",
        "learning-curve":"No adequately supported nested training-size evaluation.",
        "thermal-and-swap":"No verified event-aligned thermal or total-system memory telemetry.",
    }.items()]
    save(root/"manifest.json",manifest)


if __name__=="__main__":
    main()
