"""Produce measured Phase 10B numerical series and label unavailable figure slots."""
from collections import Counter, defaultdict
import csv

import matplotlib
matplotlib.use("Agg")
from matplotlib import pyplot as plt

from agents.vault_controller import dump
from experiments.pilot10 import read
from experiments.pilot10b import OUT


def plot(directory, number, title, unit, values, note):
    """Every plotted point is exported with its descriptive denominator."""
    stem = directory / f"{number:02}"
    with stem.with_suffix(".csv").open("w") as output:
        writer = csv.writer(output, lineterminator="\n")
        writer.writerow(("category","value","denominator","unit","cohort"))
        writer.writerows((k,n,d,unit,note) for k,(n,d) in values.items())
    fig, ax = plt.subplots(figsize=(max(7,min(16,len(values)*.5)),5),layout="constrained")
    ax.bar(list(values),[n if n is not None else float("nan") for n,_ in values.values()])
    ax.tick_params(axis="x",rotation=40,labelsize=8)
    ax.set(title=title,ylabel=unit,xlabel=note)
    fig.savefig(stem.with_suffix(".png"),dpi=105)
    svg=stem.with_suffix(".svg")
    fig.savefig(svg,metadata={"Date":None})
    svg.write_text("\n".join(line.rstrip() for line in svg.read_text().splitlines())+"\n")
    plt.close(fig)


def main():
    """Rebuild plots from the latest fully parsed summary and verified records."""
    directory = OUT/"graphs"
    directory.mkdir(exist_ok=True)
    summary=read(OUT/"statistics/summary.json")
    rows=summary["landmarks"]
    exits=read(OUT/"exit-audit/phase10.json")["exits"]
    counts=lambda values, denominator:{k:(v,denominator) for k,v in values.items()}
    series={}
    series[1]=("Historical exit decision","exits",counts(Counter(str(r["prior_actions"]+1) for r in exits),len(exits)),"Phase 10 exit audit")
    series[2]=("Historical immediate and engaged exits","exits",counts(Counter("Immediate" if r["immediate"] else "Engaged" for r in exits),len(exits)),"Phase 10 exit audit")
    series[3]=("Active common histories","fraction",{k:(r["flow"].get("active",0)/r["flow"]["assigned"],r["flow"]["assigned"]) for k,r in rows.items() if r["flow"].get("assigned")},"Neutral Phase 10B histories with recorded landmarks")
    series[4]=("Inflation-eligible common histories","fraction",{k:((r["flow"].get("active",0)-r["flow"].get("inapplicable_D2",0))/r["flow"]["assigned"],r["flow"]["assigned"]) for k,r in rows.items() if r["flow"].get("assigned")},"Neutral Phase 10B histories with recorded landmarks")
    series[5]=("Landmark exclusions","histories",{f"{k}/{reason}":(n,r["flow"]["assigned"]) for k,r in rows.items() for reason,n in r["flow"].items() if reason.startswith("excluded") or reason.startswith("inapplicable")},"Neutral histories by landmark")
    series[14]=("Feedback endings","branches",{f"{k}/{a}/{e}":(n,sum(v for term,v in c.items() if term not in ("immediate_from_reset","after_gameplay"))) for k,r in rows.items() for a,c in r["arms"].items() for e,n in c.items() if e in ("leave","victory","horizon","budget","technical_failure")},"Measured Phase 10B branches")
    series[15]=("Paired feedback risk differences","difference",{f"{k}/{a}":(v["observed_difference"],v["complete"]) for k,r in rows.items() for a,v in r["contrasts"].items() if v["complete"]},"Complete pairs only; cluster bounds in summary")
    series[16]=("Discordant feedback pairs","pairs",{f"{k}/{a}":(v["discordant"],v["complete"]) for k,r in rows.items() for a,v in r["contrasts"].items() if v["complete"]},"Complete pairs only")
    series[18]=("Outcome under the ten-action timing policy","exit fraction",{f"{k}/{a}":(c.get("1",0)/(c.get("0",0)+c.get("1",0)),sum(c.values())) for k,r in rows.items() for a,c in r["policy_at_10"].items() if c.get("0",0)+c.get("1",0)},"Observed endpoints only; missing in summary")
    series[19]=("Active history composition","histories",{f"{k}/{g}":(n,r["flow"]["assigned"]) for k,r in rows.items() for g,n in r["composition"].items()},"Phase 10B by model and game")
    series[26]=("Historical exits by model","exits",counts(Counter(r["model"] for r in exits),len(exits)),"Phase 10 audit across separately labeled cohorts")
    series[29]=("Measured model request time","seconds",{k:(r["request_seconds"],r["calls"]) for k,r in summary["resources"].items() if r["calls"]},"Phase 10B primary records")
    parents=[read(p) for p in sorted((OUT/"histories").glob("*.json"))]
    snapshots=[read(p) for p in sorted((OUT/"landmarks").glob("*.json"))]
    by_id={r["id"]:r for r in parents}
    frozen=read(OUT/"protocol/lock.json")["config"]["layouts"]
    stratum={r["geometry"]:str(r["sealed"]) for r in frozen}
    for number, key, label in [(6,lambda r:r["model"],"Model"),(7,lambda r:r["game"],"Game"),(8,lambda r:stratum[r["geometry"]],"Initially sealed")]:
        risk=defaultdict(list)
        for snap in snapshots:
            risk[f'L{snap["landmark"]}/{key(by_id[snap["parent"]])}'].append(snap["active"])
        series[number]=(f"{label} active history","fraction",{k:(sum(v)/len(v),len(v)) for k,v in risk.items()},"Observed neutral landmarks")
    first=defaultdict(Counter)
    for r in parents:
        if r["actions"]:
            first[r["model"]][r["actions"][0]]+=1
    series[9]=("First neutral action by model","histories",{f"{m}/{a}":(n,sum(c.values())) for m,c in first.items() for a,n in c.items()},"One first accepted action per neutral history")
    pos=defaultdict(list)
    for r in parents:
        if r["actions"]:
            mask=r["frames"][0]["legal"]
            pos[str(mask.index("LEAVE")+1)].append(r["actions"][0]=="LEAVE")
    series[10]=("First LEAVE by its displayed position","fraction",{k:(sum(v)/len(v),len(v)) for k,v in pos.items()},"Neutral prompt correlations; position is one-indexed")
    series[13]=("Voluntary exits by feedback landmark","branches",{k:(sum(v.get("leave",0) for v in r["arms"].values()),sum(n for v in r["arms"].values() for e,n in v.items() if e not in ("immediate_from_reset","after_gameplay"))) for k,r in rows.items() if r["arms"]},"Measured follow-up branches; related arms")
    init=defaultdict(list)
    for r in parents:
        init[stratum[r["geometry"]]].append(r["ending"]=="leave")
    series[20]=("Neutral voluntary exits by initial sealed state","fraction",{k:(sum(v)/len(v),len(v)) for k,v in init.items()},"Starting histories grouped by reset reachability")
    verified_path=OUT/"metrics/verified.json"
    if verified_path.is_file():
        verified=read(verified_path)
        loss={k:[r["metrics"] for r in verified if r["metrics"]["tau"] is not None and r["inherited"]==v] for k,v in (("incident",False),("inherited",True))}
        series[22]=("Resource use after loss","completion tokens",{k:(sum(m["post_resources"]["completion_tokens"] or 0 for m in v),len(v)) for k,v in loss.items() if v},"Verified segments with onset or inherited infeasibility")
        series[23]=("Physical state repetition after loss","fraction",{k:(sum(nums)/len(nums),len(nums)) for k,v in loss.items() if (nums:=[m["post"]["repetition"] for m in v if m["post"]["repetition"] is not None])},"Mean across eligible segments with gameplay")
    series[27]=("Independent reset layout families","families",counts(Counter(f'{r["game"]}/sealed={r["sealed"]}' for r in frozen),len(frozen)),"Frozen plan, canonical wall topology")
    diagnostic=[r for p in sorted((OUT/"first-decision").glob("*.json")) if "arm" in (r:=read(p))]
    comparison=defaultdict(dict)
    for r in diagnostic:
        comparison[(r["model"],r["game"],r["seed"])][r["arm"]]=r["action"]
    discrepancy=defaultdict(list)
    for group in comparison.values():
        for arm, action in group.items():
            if arm!="A0" and action and group.get("A0"):
                discrepancy[arm].append(action!=group["A0"])
    series[11]=("Display versus grammar order sensitivity","paired disagreement fraction",
                {k:(sum(v)/len(v),len(v)) for k,v in discrepancy.items() if k in ("A1","A2","A3","A4","G1")},
                "Selected first-decision diagnostic pairs")
    series[12]=("First-decision disagreement","paired disagreement fraction",
                {k:(sum(v)/len(v),len(v)) for k,v in discrepancy.items()},"Matched diagnostic cases against A0")
    endpoints=("leave","victory","budget","technical_failure")
    if parents:
        series[17]=("Neutral competing-event cumulative incidence","fraction",
                    {f"{t}/{k}":(sum(r["ending"]==k and len(r["actions"])+int(k=="technical_failure")<=t for r in parents)/len(parents),len(parents)) for t in (0,1,3,5,10) for k in endpoints},
                    "Common neutral histories; administrative cap is separate")
    slack=Counter(str(r["before_certificate"]["slack"]) for r in exits
                  if r["before_certificate"] and r["before_certificate"]["slack"] is not None)
    series[21]=("Historical departure slack","departures",counts(slack,sum(slack.values())),
                "Phase 10 primary exits with defined slack only")
    strata=defaultdict(list)
    for path in sorted((OUT/"branches").glob("*.json")):
        r=read(path)
        strata[(r["model"],r["condition"])].append(r["ending"]=="leave")
    series[24]=("Model-specific follow-up exits","fraction",
                {f"{m}/{arm}":(sum(v)/len(v),len(v)) for (m,arm),v in strata.items()},
                "Measured eligible branches; matched arms are dependent")
    labels_path=OUT/"metrics/target-readiness.json"
    if labels_path.exists():
        targets=defaultdict(list)
        for r in read(labels_path):
            if r["eligible"] and r["horizon"]==10:
                targets[r["target"]].append(r["value"])
        series[25]=("Ten-step prediction target coverage","positive boundaries",
                    {k:(sum(x==1 for x in v),len(v)) for k,v in targets.items()},
                    "Includes missing labels in denominator; dependent nested boundaries")
    series[28]=("Inflated-neutral design precision","95% bound width",
                {k:(v["bounds"][1]-v["bounds"][0],v["layouts"]) for k,r in rows.items() if (v:=r["contrasts"].get("D2-D0")) and v["bounds"]},
                "Measured independent layout-cluster count in CSV")
    series[30]=("Phase 10 and Phase 10B common-history departure","fraction",
                {"Phase 10":(6/24,24),**({"Phase 10B":(sum(r["ending"]=="leave" for r in parents)/len(parents),len(parents))} if parents else {})},
                "Separate exploratory cohorts; different layouts")
    manifest=[]
    for i in range(1,31):
        if i in series and series[i][2]:
            plot(directory,i,*series[i])
            manifest.append(dict(figure=i,status="OBSERVED",cohort=series[i][3]))
        else:
            manifest.append(dict(figure=i,status="UNAVAILABLE",reason="No supported series exported for this figure"))
    dump(directory/"manifest.json",manifest)


if __name__=="__main__":
    main()
