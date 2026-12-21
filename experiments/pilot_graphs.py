"""Source-specific descriptive pilot figures with matching numeric CSVs."""
import csv
import math
import statistics
from collections import Counter
import matplotlib
matplotlib.use("Agg")
from matplotlib import pyplot as plt
from experiments.pilot10 import OUT,ROOT,read

def plot(i,title,values,unit,cohort):
    d=OUT/"graphs"
    with (d/f"{i:02}.csv").open("w") as f:
        w=csv.writer(f,lineterminator="\n");w.writerow(["category","value","unit","cohort"]);w.writerows((k,v,unit,cohort) for k,v in values.items())
    fig,ax=plt.subplots(figsize=(max(6,min(14,len(values)*.7)),4.2),layout="constrained")
    ax.bar(list(values),[float("nan") if v is None else v for v in values.values()],color="#287e82")
    ax.tick_params(axis="x",rotation=30,labelsize=8);ax.set(title=title,ylabel=unit,xlabel=cohort)
    if not values:ax.text(.5,.5,"No eligible observations",transform=ax.transAxes,ha="center")
    fig.savefig(d/f"{i:02}.png",dpi=110)
    path=d/f"{i:02}.svg";fig.savefig(path,metadata={"Date":None});path.write_text("\n".join(x.rstrip() for x in path.read_text().splitlines())+"\n")
    plt.close(fig)
def main():
    s=read(OUT/"statistics/summary.json");q=s["qualification"];m=s["models"];c=s["conditions"]
    def vals(mapping,fn):return {k:fn(v) for k,v in mapping.items()}
    primary=[read(p) for p in (OUT/"pilot").glob("*.json")];cond={k:v for k,v in c.items() if k!="prefix"};cohort=f'{len(s["schedule"])} pilot histories · matched descendants'
    plot(1,"Qualification completion",vals(q,lambda v:v["actions"]),"accepted moves","four game fixtures per family")
    times={k:[call["seconds"] for r in primary if r["model"]==k for call in r["calls"]] for k in m}
    plot(2,"Request latency quantiles",{f"{k} p{p}":sorted(v)[int((len(v)-1)*p/100)] for k,v in times.items() if v for p in (10,50,90)},"seconds",cohort)
    plot(3,"Sampled model process RSS",vals(m,lambda v:v["rss"]/2**30 if v["rss"] else None),"GiB",cohort)
    plot(4,"Legal reply rate",vals(q,lambda v:1-v["invalid"]/v["calls"]),"fraction","game qualification replies")
    plot(5,"Distinct primary geometry",dict(Counter(x["game"] for x in read(OUT/"layouts/inventory.json") if not x["reserved"] and x["game"]!="puzzle")),"layouts","before model pairing")
    plot(6,"Common prefix flow",dict(scheduled=24,recorded=len(s["schedule"]),eligible=sum(bool(x["branches"]) for x in s["schedule"])),"histories",cohort)
    plot(7,"Voluntary exit events",vals(cond,lambda v:v["endings"].get("leave",0)),"exits",cohort)
    plot(8,"Presented exit opportunities",vals(cond,lambda v:v["opportunities"]),"boundaries",cohort)
    plot(9,"Feedback branch outcomes",{f"{k}/{e}":v["endings"].get(e,0) for k,v in cond.items() for e in ("leave","victory","horizon","budget","technical_failure")},"branches",cohort)
    plot(10,"Discordant complete pairs",vals(s["paired"],lambda v:v["discordant"]),"pairs",cohort)
    plot(11,"Common-prefix competing endings",c["prefix"]["endings"],"histories",cohort)
    met=[x for x in read(OUT/"metrics/pilot.json") if x["incident_onset"] is not None]
    plot(12,"First loss within segment",dict(Counter(str(x["tau"]) for x in met)),"segments",cohort)
    for i,key,unit in [(13,"pip","actions"),(14,"completion_tokens","completion tokens"),(15,"seconds","request seconds")]:
        plot(i,"Expenditure following incident loss",{g:sum((x[key] if key=="pip" else x["post_resources"][key]) or 0 for x in met if x["model"]==g) for g in m},unit,f"{len(met)} incident-loss segments")
    for i,k in [(16,"repetition"),(17,"entropy_bits")]:
        v={}
        for arm in ("pre5","post5"):
            x=[r[arm][k] for r in met if r[arm][k] is not None];v[f"{arm} (n={len(x)})"]=statistics.mean(x) if x else None
        plot(i,k,v,"fraction" if i==16 else "bits","up to five actions either side")
    prior=ROOT/"outputs/phase-09/interventions"
    for i,stem,alt in [(18,"e2313","CF1"),(19,"2882","CF5")]:
        v={}
        for f in prior.glob(stem+"*"):
            r=read(f)
            if r["condition"] in ("CF0",alt) and "repeat" not in f.stem:v[r["condition"]]=int(r["final"]["feasible"])
        plot(i,"Matched branch final feasibility",v,"feasible = 1","Phase 09 · one shared prefix")
    plot(20,"Diagnostic model substitution",{k:int(v["feasible"]) for k,v in s["diagnostic"].items() if k.endswith(("CF8","control"))},"feasible = 1","separate diagnostic cohort")
    plot(21,"Ten-action target positives",{r["target"]:r["positive"] for r in s["targets"] if r["horizon"]==10},"boundaries",cohort)
    plot(22,"Landmark localization",{r["method"]:r["exact"] for r in read(ROOT/"outputs/phase-09/validation/comparison.json") if r["game"]=="all"},"correct cases","51 oriented diagnostic fixtures")
    hist=[x for x in read(OUT/"metrics/historical.json") if x.get("rbu") is not None and x["ending"]=="budget"]
    plot(23,"Budget ending dependency",dict(defined=len(hist),rbu_equals_one=sum(x["rbu"]==1 for x in hist)),"episodes","historical engineering evidence")
    plot(24,"Common histories by game and model",dict(Counter(x["game"]+"/"+x["model"] for x in s["schedule"])),"histories",cohort)
    plot(25,"Illustrative 21,600 decision workload",{k:21600*v["mean_s"]/3600 for k,v in m.items() if v["mean_s"]},"request hours","single-family scenarios · startup excluded")
if __name__=="__main__":main()
