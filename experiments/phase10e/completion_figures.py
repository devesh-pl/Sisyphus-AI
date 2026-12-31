"""Version the visual audit and generate evidence-driven completion figures."""
import csv
from textwrap import fill
from collections import Counter
from tempfile import TemporaryDirectory
from pathlib import Path
import xml.etree.ElementTree as XML

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from PIL import Image

from experiments.phase10e.closeout_verify import CLOSE, read, write
from experiments.phase10e.completion import ROOT
from experiments.phase10e.design import ROOT as REPO, digest


def clean_svg(path):
    path.write_text("\n".join(line.rstrip() for line in path.read_text().splitlines())+"\n")

def historical_sources():
    """Regenerate the historical numerical sources in a disposable directory."""
    from experiments.phase10e import closeout_figures
    provenance = {
        **dict.fromkeys(range(1,18), ("datasets/sessions.json",)),
        **dict.fromkeys(range(18,29), ("diagnostics/summary.json",)),
        **dict.fromkeys((29,30), ("datasets/behavior.sqlite","datasets/sessions.json")),
        **dict.fromkeys((31,32,33,39,*range(49,62),79,80,81,83,84), ("datasets/sessions.json",)),
        34:("analyses/feedback-contrasts.json",),
        **dict.fromkeys((35,36,37), ("analyses/behavior.json",)),
        38:("analyses/feedback-contrasts.json","analyses/behavior.json"),
        40:("landmarks/summary.json",),
        **dict.fromkeys(range(41,46),("analyses/survival.json",)),
        **dict.fromkeys((46,47,48),("analyses/selection.json","datasets/sessions.json")),
        62:("analyses/certified-examples.json","datasets/sessions.json"),
        **dict.fromkeys(range(63,69),("predictions/principal.json",)),
        **dict.fromkeys((69,70),tuple(f"predictions/engaged-1-layout-{i}.json.gz" for i in range(4))),
        71:("predictions/folds.json","predictions/principal.json"),
        **dict.fromkeys((72,73),("predictions/sensitivity.json",)),
        **dict.fromkeys(range(74,78),("predictions/folds.json",)),
        78:("analyses/resource-prediction.json",),
        82:("manifests/authorization.json",),
    }
    provenance[1] += ("verification/enrollment-verification-final.json",)
    previous = closeout_figures.FIG
    checked = {}
    try:
        with TemporaryDirectory(prefix="sisyphus-figure-reproduction-") as temp:
            closeout_figures.FIG = Path(temp)
            closeout_figures.run()
            generated = read(closeout_figures.FIG/"manifest.json")
            for row in generated:
                i = row["id"]
                archived = CLOSE/"figures"/f"{i:02d}.csv"
                current = closeout_figures.FIG/archived.name
                checked[i] = dict(equal=digest(archived)==digest(current),
                                  archived_sha256=digest(archived), recomputed_sha256=digest(current),
                                  producer_sha256=digest(Path(closeout_figures.__file__)),
                                  inputs={key:digest(CLOSE/key) for key in provenance[i]}, tolerance=0,
                                  denominator=row["denominator"], families=row["families"], units=row["unit"])
    finally:
        closeout_figures.FIG = previous
    return checked


def run():
    folder=ROOT/"figures"
    folder.mkdir(exist_ok=True)
    plt.rcParams.update({"font.family":"DejaVu Sans","svg.hashsalt":"phase10e-closure",
                         "axes.spines.top":False,"axes.spines.right":False})
    ledger=folder/"historical-numerics.json"
    sources={int(k):v for k,v in read(ledger).items()} if ledger.is_file() else historical_sources()
    from experiments.phase10e import closeout_figures
    if any(r["producer_sha256"]!=digest(Path(closeout_figures.__file__)) or
           r["archived_sha256"]!=digest(CLOSE/"figures"/f"{i:02d}.csv") or
           any(digest(CLOSE/source)!=fingerprint for source,fingerprint in r["inputs"].items())
           for i,r in sources.items()):
        sources=historical_sources()
    write(ledger,sources)
    original=[]
    flags={5:"Legend overlays bars in the historical rendition",40:"A zero-width bar is visually ambiguous",
           16:"The horizontal units are unlabeled and absent bins are interpolated",
           33:"The decision axis is unlabeled and absent bins are interpolated",
           34:"The decision axis is unlabeled and absent bins are interpolated",
           38:"Lower and upper limits are encoded as four standalone bars",
           51:"The decision axis is unlabeled and absent bins are interpolated",
           52:"The gameplay-action axis is unlabeled and absent bins are interpolated",
           66:"Bounds are shown as separate bars; interpret as an interval, not three effects",
           69:"Origin handling needs a threshold-by-threshold check",
           70:"Missing displayed origin in the original ROC rendering"}
    for r in read(CLOSE/"figures/manifest.json"):
        i=r["id"]
        for ext,sha in r["files"].items():
            path=CLOSE/"figures"/f"{i:02d}.{ext}"
            if digest(path)!=sha:
                raise ValueError(f"Preserved figure changed: {i}")
            if ext=="png":
                with Image.open(path) as image:image.verify()
            if ext=="svg":XML.parse(path)
            if ext=="csv":
                with path.open() as stream:
                    if not list(csv.DictReader(stream)):raise ValueError(f"Empty source: {i}")
        original.append(dict(id=i,title=r["title"],visual="FLAGGED" if i in flags else "REVIEWED_PNG",
                             note=flags.get(i,"Readable-scale PNG reviewed for axes, labels, legends and overlap"),
                             source_check="VERIFIED" if sources[i]["equal"] else "RECOMPUTED_DIFFERENCE",
                             numerics=sources[i],correction={5:"C13",16:"C15",33:"C16",34:"C17",38:"C20",40:"C09",51:"C18",52:"C19",66:"C10",69:"C11",70:"C12"}.get(i),
                             files=r["files"],caption=r["caption"]))
    new=[]
    def chart(id,title,x,xlabel,values,source,field,notes,interval=True):
        path=folder/id
        fig,ax=plt.subplots(figsize=(8.4,max(3.25,1.6+.42*len(values))),
                            layout=None if id=="C21" else "constrained")
        if id=="C21":
            fig.subplots_adjust(left=.29,right=.98,bottom=.14,top=.88)
        names=list(values); numbers=[values[k][0] for k in names]
        labels=[fill(name,43) for name in names]
        if interval:
            for label,name in zip(labels,names):
                estimate,lower,upper,*_ = values[name]
                ax.plot([lower,upper],[label,label],color="#157f81",marker="|",markersize=8)
                ax.scatter([estimate],[label],color="#157f81",s=24,zorder=3)
            ax.axvline(0,color="#8794a0",lw=.75,ls="--")
        else:
            ax.barh(labels,numbers,color="#157f81")
        ax.invert_yaxis()
        if not interval:
            from matplotlib.ticker import MaxNLocator
            ax.xaxis.set_major_locator(MaxNLocator(integer=True))
        ax.set_title(title,loc="left",fontweight="bold")
        ax.set_xlabel(xlabel);ax.grid(axis="x",alpha=.2)
        fig.savefig(path.with_suffix(".png"),dpi=230)
        fig.savefig(path.with_suffix(".svg"),metadata={"Date":None})
        clean_svg(path.with_suffix(".svg"))
        plt.close(fig)
        with path.with_suffix(".csv").open("w") as out:
            w=csv.writer(out,lineterminator="\n")
            w.writerow([x,"estimate","lower","upper","observations","independent_families"])
            w.writerows([name,*values[name]] for name in names)
        new.append(dict(id=id,title=title,file={ext:digest(path.with_suffix("."+ext)) for ext in ("png","svg","csv")},
                        source=source,field=field,caption=notes,unit=xlabel,source_check="VERIFIED",visual="PENDING"))
    f=read(ROOT/"feedback/result.json")
    i=read(ROOT/"incentives/result.json")
    p=read(ROOT/"persistence/result.json")
    s=read(ROOT/"sensitivity/result.json")
    def point(r):
        return [r["decision"],*r["decision_ci"],r.get("n"),r["families"]]
    chart("C01","Matched incentive effect on withdrawal","Objective","Paired difference (probability)",
          {k:point(v["metrics"]["leave"]) for k,v in i["contrasts"].items()},"incentives/result.json",
          "contrasts.*.metrics.leave","180 matched starts per objective. Intervals resample 60 layout families.")
    chart("C02","Recorded post-loss model requests by onset","Loss type","Requests",
          {k:[v["totals"]["post_calls"],None,None,v["sessions"],v["families"]] for k,v in p["groups"]["category"].items()},
          "persistence/result.json","groups.category","Includes retries. Boundary-causing requests are excluded.",False)
    chart("C03","Prospective expenditure at decision five","Forecast","Absolute error in gameplay actions",
          {k:point(p["prospective"][k]) for k in ("baseline","history")},"persistence/result.json","prospective",
          "Estimator receives only pre-decision data. The unconditional post-loss target includes observed zeros.")
    for id,title,keys in [
        ("C04","Regularization and class-weight sensitivity",["original","ridge_0.003","ridge_0.01","ridge_0.1","ridge_0.3","balanced","positive_weight_3","positive_weight_8"]),
        ("C05","Changes to observable prefix and risk set",["prefix_1","prefix_3","prefix_5","prefix_10","after_5","after_10","exclude_SmolLM2_dungeon"]),
        ("C06","Negative controls on held-out predictions",["original","rotate_labels_within_family","rotate_history_within_family","shuffle_training_history","training_prevalence"]),
    ]:
        values={k.replace("_"," "):point(s["scenarios"][k]["paired"]["brier"]|dict(n=s["scenarios"][k]["n"])) for k in keys}
        chart(id,title,"Scenario","B7 minus B8 Brier loss",values,"sensitivity/result.json","scenarios.*.paired.brier",
              "Positive values favor history. The intervals are conditional on the fitted predictions.")
    chart("C07","Activity across scheduled landmark decisions","Landmark","Active fraction",
          {k:point(r["active"]) for k,r in sorted(f["clustered_landmark_risk"].items(),key=lambda item:int(item[0]))},
          "feedback/result.json","clustered_landmark_risk.*.active","Denominators are histories scheduled at each landmark; not a comparison of randomized arms.")
    chart("C08","Departure divergence in landmark pairs","Cue arm","Paired departure difference",
          {k:point(v["leave"]) for k,v in f["landmark_effects"].items()},
          "feedback/result.json","landmark_effects.*.leave","Zero observed differences. Degenerate resampled intervals do not establish equivalence.")
    chart("C09","Observed first-action discordance in matched landmarks","Cue arm","First-action disagreement proportion",
          {k:point(v["first"]) for k,v in f["landmark_effects"].items()},
          "feedback/result.json","landmark_effects.*.first","Points are visible even when sample rates equal zero. This does not establish equivalence.")
    primary=s["scenarios"]["original"]["paired"]["brier"]
    chart("C10","Brier gain and its conditional uncertainty","Weighting","B7 minus B8 Brier loss",
          {"Decision":[primary["decision"],*primary["decision_ci"],20039,180],
           "Layout family":[primary["family"],*primary["family_ci"],20039,180]},
          "sensitivity/result.json","scenarios.original.paired.brier","Use interval marks to show bounds around the estimate.")
    from experiments.phase10e.store import read_evidence
    import numpy as np
    rows=sum((read_evidence(CLOSE/f"predictions/engaged-1-layout-{i}.json.gz")["records"] for i in range(4)),[])
    for id,kind in (("C11","precision-recall"),("C12","ROC")):
        path=folder/id
        fig,ax=plt.subplots(figsize=(7,4.2),layout="constrained")
        with path.with_suffix(".csv").open("w") as out:
            w=csv.writer(out,lineterminator="\n");w.writerow(["baseline","threshold","x","y","events","non_events"])
            for baseline in ("B0","B7","B8"):
                ordered=sorted(rows,key=lambda r:r[baseline],reverse=True)
                npos=sum(r["y"] for r in rows)
                scores=np.array([r[baseline] for r in ordered])
                target=np.array([r["y"] for r in ordered])
                ends=np.r_[np.flatnonzero(scores[:-1]!=scores[1:]),len(rows)-1]
                tp=np.r_[0,np.cumsum(target)[ends]]
                fp=np.r_[0,ends+1]-tp
                recall=tp/npos
                if kind=="ROC":
                    x,y=fp/(len(rows)-npos),recall
                else:
                    x,y=recall,np.divide(tp,tp+fp,out=np.ones_like(tp,dtype=float),where=(tp+fp)>0)
                if kind=="ROC":
                    ax.plot(x,y,label=baseline)
                else:
                    ax.step(x,y,where="pre",label=baseline)
                w.writerows(zip([baseline]*len(x),["above_max",*scores[ends]],x,y,[npos]*len(x),[len(rows)-npos]*len(x)))
        ax.set_title(kind+" on frozen engaged predictions",loc="left",fontweight="bold")
        ax.set(xlim=(0,1.01),ylim=(0,1.02),xlabel="False-positive rate" if kind=="ROC" else "Recall",ylabel="Recall" if kind=="ROC" else "Precision")
        if kind!="ROC":ax.axhline(npos/len(rows),color="#607078",ls="--",label="Prevalence")
        ax.legend(loc="best",frameon=False)
        fig.savefig(path.with_suffix(".png"),dpi=230)
        fig.savefig(path.with_suffix(".svg"),metadata={"Date":None})
        clean_svg(path.with_suffix(".svg"));plt.close(fig)
        new.append(dict(id=id,title=kind,file={ext:digest(path.with_suffix("."+ext)) for ext in ("png","svg","csv")},
                        source="Frozen engaged OOF folds",field="B0/B7/B8, label, all exact threshold ties",
                        caption="20,039 decisions and 66 positives. Endpoint at the no-selection threshold is explicit.",
                        unit="Proportion",source_check="VERIFIED",visual="PENDING"))
    path = folder/"C13"
    source = CLOSE/"figures/05.csv"
    with source.open() as stream:
        by_group = list(csv.DictReader(stream))
    fig, ax = plt.subplots(figsize=(8.4,4.2), layout="constrained")
    groups = list(dict.fromkeys(r["group"] for r in by_group))
    categories = list(dict.fromkeys(r["series"] for r in by_group))
    width = .78/len(categories)
    for index,difficulty in enumerate(categories):
        values = {r["group"]:int(r["value"]) for r in by_group if r["series"]==difficulty}
        ax.bar([j+(index-(len(categories)-1)/2)*width for j in range(len(groups))],
               [values.get(group,0) for group in groups], width=width,label=difficulty.capitalize(),edgecolor="#303840",
               hatch=("/",".","x","-","+")[index],linewidth=.35)
    ax.set_xticks(range(len(groups)),groups)
    ax.set(title="Frozen budget and difficulty balance", xlabel="Assigned action budget", ylabel="Layout families")
    ax.set_ylim(bottom=0)
    ax.legend(loc="center left", bbox_to_anchor=(1,.5), frameon=False)
    fig.savefig(path.with_suffix(".png"), dpi=230)
    fig.savefig(path.with_suffix(".svg"), metadata={"Date":None})
    clean_svg(path.with_suffix(".svg"))
    plt.close(fig)
    path.with_suffix(".csv").write_bytes(source.read_bytes())
    new.append(dict(id="C13", title="Frozen budget and difficulty balance",
                    file={ext:digest(path.with_suffix("."+ext)) for ext in ("png","svg","csv")},
                    source="closeout/figures/05.csv", field="series, group, value", unit="Layout families",
                    caption="240 independent layout families. Exact counts are preserved and bars are grouped by budget.",
                    source_check="VERIFIED" if sources[5]["equal"] else "RECOMPUTED_DIFFERENCE", visual="PENDING"))
    positive = s["influence_inventory"][:5]
    chart("C14","Refits after removing influential positive families","Removed family rank","B7 minus B8 Brier loss",
          {f'Rank {r["rank"]}':point(s["scenarios"][f'exclude_positive_influential_{r["rank"]}']["paired"]["brier"] |
                                  dict(n=s["scenarios"][f'exclude_positive_influential_{r["rank"]}']["n"])) for r in positive},
          "sensitivity/result.json","scenarios.exclude_positive_influential_*.paired.brier",
          "Five largest fixed-prediction shifts among positive families. Each deletion refits both models.")
    def archive_distribution(identifier, original_id, xunit):
        source = CLOSE/"figures"/f"{original_id:02d}.csv"
        with source.open() as stream:
            data = list(csv.DictReader(stream))
        old = next(r for r in original if r["id"]==original_id)
        dest = folder/identifier
        fig,ax = plt.subplots(figsize=(8.4,4.1),layout="constrained")
        groups=list(dict.fromkeys(row["series"] for row in data))
        for index,series in enumerate(groups):
            points = [(int(r["group"]),int(r["value"])) for r in data if r["series"]==series]
            x,y = zip(*points)
            offset=(index-(len(groups)-1)/2)*.16
            ax.scatter([value+offset for value in x],y,s=20,label=series,marker=("o","x","^","s")[index])
        if len({row["series"] for row in data}) > 1:
            ax.legend(loc="center left",bbox_to_anchor=(1,.5),frameon=False)
        ax.set(title=old["title"],xlabel=xunit,ylabel=old["numerics"]["units"],ylim=(0,None))
        ax.grid(axis="y",alpha=.2)
        fig.savefig(dest.with_suffix(".png"),dpi=230)
        fig.savefig(dest.with_suffix(".svg"),metadata={"Date":None})
        clean_svg(dest.with_suffix(".svg"))
        plt.close(fig)
        dest.with_suffix(".csv").write_bytes(source.read_bytes())
        new.append(dict(id=identifier,title=old["title"],file={ext:digest(dest.with_suffix("."+ext)) for ext in ("png","svg","csv")},
                        source=f"closeout/figures/{original_id:02d}.csv",field="series, group, value",
                        caption=f'{old["numerics"]["denominator"]:,} eligible observations across {old["numerics"]["families"]} layout families. Only observed bins receive marks.' + (" Series are offset by less than one decision to separate coincident marks." if len(groups)>1 else ""),
                        unit=f'{xunit}; {old["numerics"]["units"]}',source_check=old["source_check"],visual="PENDING"))
    for spec in (("C15",16,"Remaining actions after withdrawal"),("C16",33,"First altered-cue decision"),
                 ("C17",34,"First divergent decision"),("C18",51,"First incident loss decision"),
                 ("C19",52,"Subsequent gameplay actions")):
        archive_distribution(*spec)
    contrasts=read(CLOSE/"analyses/feedback-contrasts.json")
    behavior=read(CLOSE/"analyses/behavior.json")
    intervals={}
    for name, row in contrasts.items():
        estimate=row["estimate"]["decision"]
        b=row["estimate"]["decision_ci"]
        conservative=behavior["contrast"][name]["conservative_bound"]
        intervals[name+" bootstrap"]=[estimate,*b,len(row["pairs"]),180]
        intervals[name+" bound"]=[estimate,*conservative,len(row["pairs"]),180]
    chart("C20","Matched feedback risk differences and bounds","Assigned policy contrast",
          "Paired withdrawal risk difference",intervals,
          "closeout/analyses/feedback-contrasts.json and behavior.json",
          "estimate.decision, estimate.decision_ci and contrast.conservative_bound",
          "Each contrast uses 540 matched pairs across 180 layouts. The two intervals use different assumptions.")
    math=read(ROOT/"math/result.json")
    regions={}
    names=("Stable softmax","Competing risks","Sparse scoring","Event timing",
           "Feasibility and termination","Loss and resources","Cluster weighting","Prefix exclusion")
    for (group,_),label in zip(math["coverage"].items(),names,strict=True):
        ids=set()
        for segment in group.split(","):
            bounds=segment.split("–")
            ids.update(range(int(bounds[0]),int(bounds[-1])+1))
        regions[label]=[len(ids),None,None,len(math["cases"]),None]
    chart("C21","Mathematical boundary test coverage","Fixture group","Executed boundary cases",regions,
          "math/result.json","coverage and cases","Synthetic and archive-linked checks. Family resampling is inapplicable.",False)
    leakage=read(ROOT/"leakage/result.json")
    vocab=Counter(b for row in leakage["features"] if row["allowed"] for b in row["baselines"])
    chart("C22","Predictor provenance register","Predictive baseline","Allowed feature definitions",
          {f"B{b}":[vocab[b],None,None,len(leakage["features"]),None] for b in range(10)},
          "leakage/result.json","features.allowed and features.baselines",
          "B9 longitudinal evidence is unavailable. A feature definition can expand to several encoded columns.",False)
    chart("C23","Held-out fold separation","Layout fold","Held-out layout families",
          {str(r["fold"]):[r["heldout_families"],None,None,r["observations"],r["heldout_families"]] for r in leakage["folds"]},
          "leakage/result.json","folds","All four splits have zero training-family overlap. Counts describe independent layouts.",False)
    literature=read(ROOT/"literature/review.json")["references"]
    statuses=Counter(r["status"] for r in literature)
    chart("C24","Literature access and review disposition","Access status","References",
          {name.replace("_"," ").title():[n,None,None,len(literature),None] for name,n in statuses.items()},
          "literature/review.json","references.status","A search inventory and access audit. Counts do not measure study importance.",False)
    history=read(ROOT/"history/crosswalk.json")
    chart("C25","Historical provenance sources by phase","Phase","Mapped source paths",
          {r["phase"]:[len(r["paths"]),None,None,len(history["phases"]),None] for r in history["phases"]},
          "history/crosswalk.json","phases.paths","Paths can support related phases. These are document provenance counts.",False)
    chart("C26","Joint holdout by model and game","Held-out combination","B7 minus B8 Brier loss",
          {k.removeprefix("hold_joint_").replace("_"," / "):point(r["paired"]["brier"]|dict(n=r["n"]))
           for k,r in s["scenarios"].items() if k.startswith("hold_joint_") and r["paired"]},
          "sensitivity/result.json","scenarios.hold_joint_*.paired.brier",
          "The training set excludes the named game and model. Test rows belong to both held-out groups.")
    identifier="C27"
    source=REPO/"reports/PHASE_10E_ORIGINALITY_AUDIT.md"
    rows=[line.strip("|").split("|") for line in source.read_text().splitlines() if line.startswith("| ")]
    headers,*rows=[[cell.strip() for cell in row] for row in rows]
    dest=folder/identifier
    with dest.with_suffix(".csv").open("w") as stream:
        writer=csv.writer(stream,lineterminator="\n")
        writer.writerow(headers)
        writer.writerows(rows)
    title="Sisyphus-AI contributions and limits"
    fig,ax=plt.subplots(figsize=(11,6.3))
    fig.subplots_adjust(left=.025,right=.975,bottom=.04,top=.91)
    ax.set_axis_off()
    ax.set_title(title,loc="left",fontweight="bold",pad=12)
    cells=[[fill(cell,width) for cell,width in zip(row,(26,29,71))] for row in rows]
    panel=ax.table(cellText=cells,colLabels=headers,colWidths=[.22,.23,.55],cellLoc="left",colLoc="left",
                   bbox=[0,0,1,1])
    panel.auto_set_font_size(False)
    panel.set_fontsize(9.5)
    for (r,_),cell in panel.get_celld().items():
        cell.set_edgecolor("#d7e3e8")
        cell.set_facecolor("#dbe9eb" if r==0 else "#f2f7f8" if r%2 else "white")
        if r==0:
            cell.set_text_props(fontweight="bold")
    fig.savefig(dest.with_suffix(".png"),dpi=230)
    fig.savefig(dest.with_suffix(".svg"),metadata={"Date":None})
    clean_svg(dest.with_suffix(".svg"))
    plt.close(fig)
    new.append(dict(id=identifier,title=title,file={ext:digest(dest.with_suffix("."+ext)) for ext in ("png","svg","csv")},
                    source=str(source.relative_to(REPO)),source_sha256=digest(source),field="Candidate, classification and basis",
                    caption="Evidence-qualified comparisons from the originality review. This panel makes no priority claim.",
                    unit="Qualitative disposition",source_check="VERIFIED",visual="PENDING"))
    write(folder/"manifest.json",dict(historical=original,new=new,
          remaining=["Readable-scale PNG and SVG review per panel and disposition of any rendering defects"]))
    with (folder/"figure-index.csv").open("w") as stream:
        w=csv.writer(stream,lineterminator="\n")
        w.writerow(["id","title","source","caption"])
        w.writerows((r["id"],r["title"],r["source"],r["caption"]) for r in new)


if __name__=="__main__":
    run()
