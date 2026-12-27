"""Export descriptive measured series, with unavailable slots documented explicitly."""
from collections import Counter, defaultdict
import csv
from statistics import mean

import matplotlib
matplotlib.use("Agg")
from matplotlib import pyplot as plt

from experiments import pilot10 as base
from experiments.phase10c import OUT, save


def main():
    root=OUT/"figures"
    root.mkdir(exist_ok=True)
    get=lambda name:base.read(OUT/f"analyses/{name}.json")
    e=get("episodes")
    d=get("diagnoses")
    s=get("survival")
    feedback=get("feedback")
    prediction=get("prediction")
    features=base.read(OUT/"datasets/forecast.json")
    sims=get("design")["scenarios"]
    series={}
    exited=lambda r:r["code"] in ("E0","E1","E2","E3")
    def series_counts(n,title,field,rows,unit="episodes"):
        values=Counter(str(field(r)) for r in rows)
        series[n]=(title,unit,[(k,v,len(rows)) for k,v in sorted(values.items())])
    def risks(n,title,key,rows):
        groups=defaultdict(list)
        for r in rows:
            groups[key(r)].append(exited(r))
        series[n]=(title,"exit fraction",[(k,mean(v),len(v)) for k,v in sorted(groups.items())])
    series_counts(1,"Outcome classes",lambda x:x["code"],e)
    risks(2,"Model and game departure incidence",lambda x:x["model"]+"/"+x["game"],e)
    series_counts(3,"Immediate and engaged departure",lambda x:"Immediate" if x["code"]=="E0" else "After engagement",[r for r in e if exited(r)])
    series_counts(4,"Decision at departure",lambda x:x["actions"],[r for r in e if exited(r)])
    risks(5,"Departure by layout stratum",lambda x:x["stratum"],e)
    series[6]=("Observable feature averages","observed value",[(k,mean(v),len(v)) for k in ("repetition","stagnation","exploration","remaining","progress") if (v:=[r["observable"][k] for r in features])])
    for i,key in enumerate(("repetition","stagnation","exploration","remaining"),7):
        groups=defaultdict(list)
        for r in features:
            label=r["labels"]["1"]
            if label is not None:
                groups[str(r["observable"][key])].append(label=="leave")
        series[i]=(f"Next-step LEAVE and {key}","observed rate",[(k,mean(v),len(v)) for k,v in sorted(groups.items(),key=lambda x:int(x[0]))])
    for i,name in ((11,"Event-free survival"),(12,"Departure cumulative incidence"),(13,"Victory cumulative incidence"),(14,"Budget cumulative incidence"),(15,"Decision-specific departure hazard")):
        points=[]
        for arm,value in s.items():
            y=value["survival"] if i==11 else [r[i-12] for r in value["incidence"]] if i<15 else [r[1] for r in value["hazards"]]
            points.extend((f"{arm}/{j+(i==15)}",v,value["landmarks"]["0"]["started"] if i!=15 else value["risk"][j]["at_risk"]) for j,v in enumerate(y))
        series[i]=(name,"fraction",points)
    series[16]=("Active at landmark","active histories",[(f"{arm}/{j}",x["active"],x["started"]) for arm,v in s.items() for j,x in v["landmarks"].items()])
    series_counts(17,"Observable progress-cue opportunities",lambda r:r["member"]["arm"],[r for r in features if r["observable"]["feedback"] is not None],"boundaries")
    series[18]=("Game composition at landmark","active histories",[(f"{arm}/{j}/{k}",n,x["active"]) for arm,v in s.items() for j,x in v["landmarks"].items() for k,n in x["by_game"].items()])
    series[19]=("Model composition at landmark","active histories",[(f"{arm}/{j}/{k}",n,x["active"]) for arm,v in s.items() for j,x in v["landmarks"].items() for k,n in x["by_model"].items()])
    series[20]=("F0 selection from reset to L5","active histories",[(f"{j}/{k}",n,x["started"]) for j,x in s.get("F0",{}).get("landmarks",{}).items() for k,n in x["by_model"].items()])
    risks(21,"Whole-policy departure incidence",lambda x:x["arm"],e)
    series[22]=("Matched policy risk differences","difference",[(k,r["difference"],r["pairs"]) for k,r in feedback.items() if r["difference"] is not None])
    series[23]=("Matched layout-level confidence limits","difference",[(k+"/"+side,v,r["layouts"]) for k,r in feedback.items() if r["bound"] for side,v in zip(("lower","upper"),r["bound"])])
    risks(24,"Policy departure by model",lambda x:x["model"]+"/"+x["arm"],e)
    risks(25,"Policy departure by game",lambda x:x["game"]+"/"+x["arm"],e)
    series[27]=("Discordant matched policies","pairs",[(k,r["discordant"],r["pairs"]) for k,r in feedback.items()])
    series[28]=("Accepted duration by policy","decisions",[(a,mean(v),len(v)) for a in s if (v:=[r["actions"] for r in e if r["arm"]==a])])
    folds=[(k,v) for k,v in prediction.items() if k.startswith("engaged/1/layout-") and "B8" in v]
    for i,metric in ((29,"brier"),(30,"log_loss"),(31,"average_precision"),(32,"roc_auc")):
        series[i]=(f"Held-out {metric.replace('_',' ')}","score",[(k+"/"+b,v[b][metric],v["test"]) for k,v in folds for b in ("B0","B7","B8") if v[b][metric] is not None])
    series[33]=("B8 calibration bins","observed rate",[(k+"/"+str(round(b["predicted"],3)),b["observed"],b["n"]) for k,v in folds for b in v["B8"]["calibration"]])
    series[34]=("Observed and mean predicted abandonment","risk",[(k+"/"+tag,vv,v["test"]) for k,v in folds for tag,vv in (("observed",v["test_positive"]/v["test"]),("predicted",sum(b["predicted"]*b["n"] for b in v["B8"]["calibration"])/v["test"]))])
    series[35]=("B8 across forecast horizons","Brier",[(k,v["B8"]["brier"],v["test"]) for k,v in prediction.items() if "B8" in v and k.startswith("engaged/") and "/layout-" in k])
    series[36]=("Single feature-group removal","Brier difference",[(k+"/"+b,vv["brier"]-v["B8"]["brier"],v["test"]) for k,v in folds for b,vv in v.items() if b.startswith("B8-minus-")])
    for i,tag in ((39,"/game-"),(40,"/model-"),(41,"/joint-")):
        series[i]=("Transfer folds with estimable predictions","Brier",[(k,v["B8"]["brier"],v["test"]) for k,v in prediction.items() if "B8" in v and tag in k and k.startswith("engaged/1/")])
    series_counts(43,"Certified loss categories",lambda r:"Incident" if r["first_loss"] is not None else "Initially infeasible" if not r["initial_feasible"] else "No loss",d)
    series_counts(44,"First incident loss by decision",lambda r:r["first_loss"],[r for r in d if r["first_loss"] is not None],"segments")
    post=[r["metrics"] for r in d if r["metrics"]["tau"] is not None]
    series_counts(45,"Actions after incident loss",lambda r:r["pip"],post,"segments")
    series[46]=("NPIP definitions","mean ratio",[(k,mean(v),len(v)) for k in ("npip_v1","npip_v2") if (v:=[r[k] for r in post if r[k] is not None])])
    lookup={r["id"]:r["initial_feasible"] for r in d}
    risks(47,"Initial feasibility and departure",lambda x:str(lookup[x["id"]]),e)
    selected=[r for r in sims if r["models"]==3 and r["post_exit_rate"]==.05 and r["icc"]==.05 and r["eligible"]==.35 and r["risk_difference"]==.1]
    series[48]=("Synthetic event-count planning","expected events",[(str(r["layouts"]),r["expected_events"],30) for r in selected])
    series[49]=("Synthetic precision sensitivity","approximate interval width",[(str(r["layouts"]),r["normal_95_width"],r["layouts"]) for r in selected])
    series[50]=("Sampled server resident memory","GiB",[(m,max(r["sampled_rss"] or 0 for r in e if r["model"]==m)/2**30,sum(r["model"]==m for r in e)) for m in sorted({r["model"] for r in e})])
    manifest=[]
    for i in range(1,51):
        if i not in series or not series[i][2]:
            manifest.append(dict(figure=i,status="UNAVAILABLE",reason={26:"Whole-policy interventions start at reset; delayed timing was not randomized in this phase.",37:"No defensible coefficient uncertainty with sparse event and group support.",38:"No independent learning-curve sample was allocated.",42:"Dominant-group exclusion has inadequate event support."}.get(i,"No supported held-out prediction series or endpoint variation.")))
            continue
        title,unit,data=series[i]
        stem=root/f"{i:02}"
        with stem.with_suffix(".csv").open("w") as file:
            writer=csv.writer(file,lineterminator="\n")
            writer.writerow(("category","value","denominator"))
            writer.writerows(data)
        fig,ax=plt.subplots(figsize=(max(7,min(18,len(data)*.35)),4.8),layout="constrained")
        if 11<=i<=15:
            groups=defaultdict(list)
            for k,v,_ in data:
                group,t=k.split("/")
                groups[group].append((int(t),v))
            for group,points in groups.items():
                ax.step(*zip(*points),label=group,where="post")
            ax.legend()
            ax.set_xlabel("Decision")
        else:
            ax.bar([p[0] for p in data],[p[1] for p in data])
            ax.tick_params(axis="x",rotation=65,labelsize=7)
        ax.set(title=title,ylabel=unit)
        fig.savefig(stem.with_suffix(".png"),dpi=200)
        svg=stem.with_suffix(".svg")
        fig.savefig(svg,metadata={"Date":None})
        svg.write_text("\n".join(x.rstrip() for x in svg.read_text().splitlines())+"\n")
        plt.close(fig)
        manifest.append(dict(figure=i,status="OBSERVED",title=title,unit=unit,caption=title,
                             interpretation="Descriptive series with point denominators in its CSV.",
                             limitations="Exploratory observations share layout families. Slots 48–49 simulate assumptions."))
    save(root/"manifest.json",manifest)


if __name__=="__main__":
    main()
