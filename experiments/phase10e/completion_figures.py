"""Version the visual audit and generate evidence-driven completion figures."""
import csv
from collections import Counter
import xml.etree.ElementTree as XML

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from PIL import Image

from experiments.phase10e.closeout_verify import CLOSE, read, write
from experiments.phase10e.completion import ROOT
from experiments.phase10e.design import digest


def clean_svg(path):
    path.write_text("\n".join(line.rstrip() for line in path.read_text().splitlines())+"\n")

def run():
    folder=ROOT/"figures"
    folder.mkdir(exist_ok=True)
    plt.rcParams.update({"font.family":"DejaVu Sans","svg.hashsalt":"phase10e-closure",
                         "axes.spines.top":False,"axes.spines.right":False})
    original=[]
    flags={5:"Legend overlays bars in the historical rendition",40:"A zero-width bar is visually ambiguous",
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
        original.append(dict(id=i,title=r["title"],visual="FLAGGED" if i in flags else "CONTACT_SHEET_REVIEWED",
                             note=flags.get(i,"No obvious failure at contact-sheet scale"),source_check="HASH_AND_FORMAT_VERIFIED"))
    new=[]
    def chart(id,title,x,xlabel,values,source,field,notes,interval=True):
        path=folder/id
        fig,ax=plt.subplots(figsize=(8.4,max(3.25,1.6+.42*len(values))),layout="constrained")
        names=list(values); numbers=[values[k][0] for k in names]
        if interval:
            lower=[max(0,values[k][0]-values[k][1]) for k in names]
            upper=[max(0,values[k][2]-values[k][0]) for k in names]
            ax.errorbar(numbers,names,xerr=[lower,upper],fmt="o",color="#157f81",capsize=4)
            ax.axvline(0,color="#8794a0",lw=.75,ls="--")
        else:ax.barh(names,numbers,color="#157f81")
        ax.invert_yaxis()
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
                ax.step(x,y,where="post",label=baseline)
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
    write(folder/"manifest.json",dict(historical=original,new=new,
          remaining=["Full-scale visual validation and numerical lineage on every historical panel",
                     "Unrendered new areas and corrections to flagged historical panels"]))
    with (folder/"figure-index.csv").open("w") as stream:
        w=csv.writer(stream,lineterminator="\n")
        w.writerow(["id","title","source","caption"])
        w.writerows((r["id"],r["title"],r["source"],r["caption"]) for r in new)


if __name__=="__main__":
    run()
