"""Read-only Phase 10E completion research schema and evidence views."""
from fastapi import APIRouter, HTTPException

from experiments.phase10e.closeout_verify import CLOSE, read
from experiments.phase10e.completion import ROOT
from experiments.phase10e.final_offline import FINAL

api=APIRouter(prefix="/api/phase10e/completion")

# Explicit mappings keep the evaluator scoped to reviewed derived artifacts.
VIEWS=(
 ("overview","Phase 10E overview",1),("enrollment","Enrollment and verification",4),("outcomes","Experimental outcomes",8),
 ("variation","Behavioral variation",13),("withdrawal","Immediate and engaged withdrawal",10),("model","Model comparison",2),
 ("game","Game comparison",3),("representation","Representation sensitivity",18),("validity","Measurement validity",19),
 ("exposure","Feedback exposure",30),("policy","Complete-policy effects",37),("landmarks","Landmark effects",40),
 ("survival","Survivorship and competing risks",41),("feasibility","Solver-certified feasibility",49),
 ("persistence","Persistence after infeasibility",52),("expenditure","Computational expenditure",84),
 ("incentives","Matched incentive comparisons",None),("failure","Failure diagnosis",62),
 ("baselines","Prediction baselines",63),("robustness","B7 versus B8 robustness",None),
 ("calibration","Calibration",68),("ablation","Feature ablation",72),("cross-game","Cross-game transfer",74),
 ("cross-model","Cross-model transfer",75),("joint","Joint transfer",77),("resource","Resource prediction",78),
 ("mathematics","Mathematical validation",None),("atlas","Research figure atlas",None),
 ("literature","Literature and novelty",None),("readiness","Scientific readiness",None),
 ("trajectory","Saved trajectory and decision inspection",None),("provenance","Reproducibility and evidence provenance",None),
)


@api.get("")
def index():
    return [{"id":key,"title":title} for key,title,_ in VIEWS]


@api.get("/{key}")
def view(key: str):
    item=next((row for row in VIEWS if row[0]==key),None)
    if item is None: raise HTTPException(404,"Research topic does not exist")
    _,title,number=item
    atlas=read(CLOSE/"figures/manifest.json")
    if number is not None:
        figure=next(r for r in atlas if r["id"]==number)
        rows=[{"metric":"Observation denominator","value":figure["denominator"]},
              {"metric":"Independent layout families","value":figure["families"]},
              {"metric":"Caption","value":figure["caption"]}]
        return dict(title=title,figure=number,rows=rows,source=f"Closeout figure {number:02d}")
    if key=="incentives":
        file=ROOT/"incentives/result.json"
        rows=[dict(metric=arm,value=v["metrics"]["leave"]["decision"],low=v["metrics"]["leave"]["decision_ci"][0],
                   high=v["metrics"]["leave"]["decision_ci"][1],n=v["metrics"]["leave"]["n"])
              for arm,v in read(file)["contrasts"].items()]
    elif key=="mathematics":
        file=ROOT/"math/result.json"
        rows=[dict(metric=f"Boundary {k}",value=v["actual"],expected=v["expected"]) for k,v in read(file)["cases"].items()]
    elif key=="robustness":
        file=ROOT/"sensitivity/result.json"
        rows=[dict(metric=name,value=v["paired"]["brier"]["decision"],
                   low=v["paired"]["brier"]["decision_ci"][0],high=v["paired"]["brier"]["decision_ci"][1],
                   n=v["n"],events=v["events"])
              for name,v in read(file)["scenarios"].items() if v["paired"]]
    elif key=="atlas":
        file=ROOT/"figures/manifest.json"
        current=read(file)
        rows=[dict(metric=r["title"],value=r["denominator"],figure=r["id"]) for r in atlas]
        rows.extend(dict(metric=r["title"],value=r["id"]+" · "+r["visual"]) for r in current["new"])
    elif key=="literature":
        file=ROOT/"literature/review.json"
        rows=[dict(metric=r["title"],value=r["status"],link=r["url"]) for r in read(file)["references"]]
    elif key=="readiness":
        file=ROOT/"final-gates.json" if (ROOT/"final-gates.json").is_file() else FINAL/"gates/final-gates.json"
        rows=[dict(metric=k+" "+r["requirement"],value=r["status"]) for k,r in read(file)["gates"].items()]
    elif key=="trajectory":
        file=CLOSE/"verification/enrollment-verification-final.json"
        rows=[dict(metric="Independently verified saved trajectories",value=read(file)["validated"])]
    else:
        file=ROOT/"integrity.json"
        rows=[dict(metric=k.replace("_"," "),value=v) for k,v in read(file).items() if isinstance(v,(str,int))]
    return dict(title=title,rows=rows,source=str(file.relative_to(FINAL.parent)))
