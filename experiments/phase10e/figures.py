"""Bounded post-collection plots, with explicit unsupported slots."""
import csv
from collections import Counter
import time

from experiments.phase10e.design import OUT, save


def render(behavior,episodes,diagnoses,deadline):
    import matplotlib
    matplotlib.use("Agg")
    matplotlib.rcParams["svg.hashsalt"]="phase10e"
    from matplotlib import pyplot as plt
    folder=OUT/"figures"
    folder.mkdir(exist_ok=True)
    series={
        "terminal-outcomes":("All validated behavioral endings","sessions",behavior["outcomes"]),
        "neutral-withdrawals":("Neutral withdrawal by engagement","episodes",{
            "Immediate":behavior["neutral_immediate"],"Engaged":behavior["neutral_engaged_exit"]}),
        "policy-divergence":("Matched full-policy trajectory divergence","matched pairs",{
            k:v["divergent_sequences"] for k,v in behavior["contrast"].items()}),
        "altered-by-policy":("Altered cue opportunities by policy","observed cues",{
            arm:sum(r["altered"] for r in episodes if r["feedback_policy"]==arm) for arm in ("F2","F3")}),
        "solver-loss":("Feasibility diagnosis","replayed sessions",Counter(r["category"] for r in diagnoses)),
        "model-coverage":("Validated behavioral coverage","sessions",Counter(r["model_id"] for r in episodes)),
        "objective-coverage":("Validated incentive coverage","sessions",Counter(r["objective"] for r in episodes if r["cohort"]=="incentive")),
    }
    files=[]
    for key,(title,unit,values) in series.items():
        if not values or time.time()>=deadline-8:
            files.append(dict(id=key,status="UNAVAILABLE",reason="No supported data or analysis deadline"))
            continue
        fig,ax=plt.subplots(figsize=(8,4.2),layout="constrained")
        ax.bar(list(values),list(values.values()),color="#337b79")
        ax.tick_params(axis="x",rotation=25)
        ax.set(title=title,ylabel=unit)
        fig.savefig(folder/f"{key}.png",dpi=170)
        fig.savefig(folder/f"{key}.svg",metadata={"Date":None})
        plt.close(fig)
        with (folder/f"{key}.csv").open("w") as file:
            writer=csv.writer(file,lineterminator="\n")
            writer.writerow(("stratum","value","unit"))
            writer.writerows((k,v,unit) for k,v in values.items())
        files.append(dict(id=key,status="MEASURED",title=title,denominator=len(episodes),
                          limitation="Exploratory validated subset; policy siblings share topology."))
    save(folder/"manifest.json",files)
