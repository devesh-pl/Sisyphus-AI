"""Read-only Phase 10E completion research schema and evidence views."""
from fastapi import APIRouter, HTTPException
from fastapi.responses import FileResponse

from experiments.phase10e.closeout_verify import CLOSE, read
from experiments.phase10e.completion import ROOT
from experiments.phase10e.final_offline import FINAL
from experiments.phase10e.design import digest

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

PUBLIC_EVIDENCE = {
    "paper": ("paper-v2/Sisyphus-AI-Phase-10E-Research-Paper.pdf","application/pdf"),
    "appendix": ("paper-v2/Sisyphus-AI-Phase-10E-Technical-Appendix.pdf","application/pdf"),
    "executive-summary": ("paper-v2/Sisyphus-AI-Phase-10E-Executive-Summary.pdf","application/pdf"),
    "requirements": ("requirements/clauses.csv","text/csv"),
    "worklist": ("requirements/worklist.json","application/json"),
    "report-index": ("reports/coverage.json","application/json"),
    "figure-index": ("figures/coverage-matrix.json","application/json"),
    "reproduction": ("reproduction-detail.json","application/json"),
}


for identifier, ext, mime in (("paper","Research-Paper","application/pdf"),("appendix","Technical-Appendix","application/pdf"),
        ("executive-summary","Executive-Summary","application/pdf")):
    PUBLIC_EVIDENCE["corrected-"+identifier]=(f"paper-v3/Sisyphus-AI-Phase-10E-{ext}.pdf",mime)
for chart in ("effects","iterations","directions","coverage","residuals","clauses"):
    PUBLIC_EVIDENCE["corrected-"+chart]=(f"convergence/figures/{chart}.svg","image/svg+xml")
PUBLIC_EVIDENCE["convergence-audit"]=("convergence/validation.json","application/json")


@api.get("/evidence/{identifier}")
def evidence(identifier: str):
    """Serve published aggregate artifacts by explicit identifier."""
    if identifier not in PUBLIC_EVIDENCE:
        raise HTTPException(404,"Evidence artifact does not exist")
    reference, media_type=PUBLIC_EVIDENCE[identifier]
    path=(ROOT/reference).resolve()
    if not path.is_relative_to(ROOT) or not path.is_file():
        raise HTTPException(404,"Evidence artifact is unavailable")
    return FileResponse(path,media_type=media_type)


@api.get("")
def index():
    return [{"id":key,"title":title} for key,title,_ in VIEWS]


@api.get("/{key}")
def view(key: str, version: str = "historical"):
    item=next((row for row in VIEWS if row[0]==key),None)
    if item is None: raise HTTPException(404,"Research topic does not exist")
    _,title,number=item
    if version not in ("historical","converged"):
        raise HTTPException(400,"Unknown analysis version")
    if version=="converged":
        return numerical_view(key,title)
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
        file=ROOT/"final-gates.json"
        from experiments.phase10e.final_gates import current_gate_record,synchronization
        try:
            gates=current_gate_record(ROOT)["gates"]
        except (OSError,ValueError) as exc:
            raise HTTPException(503,"Current Phase 10E gate validation is pending") from exc
        published=synchronization()
        passed=sum(g["passed"] for k,g in gates.items() if k!="G36")+int(published)
        clauses=read(ROOT/"requirements/traceability.json")["statuses"]
        rows=[dict(metric="Verified engineering gates",value=passed,n=len(gates)),
              dict(metric="Open clause requirements",value=clauses.get("OPEN",0),link="/api/phase10e/completion/evidence/worklist")]
        rows.extend(dict(metric=k+" "+r["requirement"],value=("VERIFIED" if published else "PENDING PUBLICATION") if k=="G36" else r["status"])
                    for k,r in gates.items())
    elif key=="trajectory":
        file=CLOSE/"verification/enrollment-verification-final.json"
        rows=[dict(metric="Independently verified saved trajectories",value=read(file)["validated"])]
    elif key=="provenance":
        file=ROOT/"reproduction-detail.json"
        stages=read(file)["stages"]
        rows=[dict(metric="Exact working-to-clean matches",value=sum(r["equal"] for r in stages.values()),n=len(stages))]
        labels={"paper":"Research paper PDF","appendix":"Technical appendix PDF","executive-summary":"Executive summary PDF",
                "requirements":"Clause requirements CSV","worklist":"Requirements worklist","report-index":"Report evidence index",
                "figure-index":"Figure coverage matrix","reproduction":"Clean reproduction manifest"}
        if (ROOT/"convergence/validation.json").is_file() and (ROOT/"paper-v3/publication.json").is_file():
            labels.update({"corrected-paper":"Corrected research paper PDF","corrected-appendix":"Corrected appendix PDF",
                "corrected-executive-summary":"Corrected executive summary PDF","convergence-audit":"Numerical convergence evidence"})
        rows.extend(dict(metric=label,value="Published evidence",link=f"/api/phase10e/completion/evidence/{identifier}")
                    for identifier,label in labels.items())
    else:
        file=ROOT/"integrity.json"
        rows=[dict(metric=k.replace("_"," "),value=v) for k,v in read(file).items() if isinstance(v,(str,int))]
    return dict(title=title,rows=rows,source=str(file.relative_to(FINAL.parent)))

def numerical_view(key,title):
    """Display numerical outputs only when sealed by the independent comparison."""
    folder=ROOT/"convergence"
    receipt=folder/"validation.json"
    if not receipt.is_file():
        raise HTTPException(503,"Independent numerical verification pending")
    proof=read(receipt)
    def verified(relative):
        path=folder/relative
        if digest(path)!=proof["files"].get(relative):
            raise HTTPException(503,"Numerical results changed since verification")
        return read(path)
    rows=[]
    image=None
    if key in ("baselines","calibration"):
        principal=verified("prediction/principal.json")
        for name,scores in principal["scores"].items():
            if key=="baselines":
                rows.append(dict(metric=name+" Brier score",value=scores["brier"],n=principal["n"]))
            else:
                for i,bin_ in enumerate(scores["calibration_deciles"],1):
                    rows.append(dict(metric=f"{name} decile {i}",value=f"Forecast {bin_['predicted']:.6f} · observed {bin_['observed']:.6f}",n=bin_["n"]))
    elif key in ("robustness","cross-game","cross-model","joint","ablation"):
        scenarios=verified("scenario-results.json")["scenarios"]
        prefix={"robustness":"","cross-game":"leave_game_","cross-model":"leave_model_","joint":"hold_joint_","ablation":"drop_"}[key]
        for name,scenario in scenarios.items():
            if name.startswith(prefix) and scenario["paired"]:
                delta=scenario["paired"]["brier"]
                rows.append(dict(metric=name,value=delta["decision"],n=scenario["n"],events=scenario["events"],
                       low=delta["decision_ci"][0],high=delta["decision_ci"][1]))
        if key=="robustness":
            image="effects"
            rows.insert(0,dict(metric="Largest fit gradient residual",value=proof["worst_residual"],n=proof["sensitivity_fits"]))
    else:
        raise HTTPException(400,"No numerical refit for this topic")
    return dict(title=title,rows=rows,source="Convergence-controlled · frozen exploratory observations",
                image=image,limitations="Layout-bootstrap intervals condition on held-out predictions. Independent validation remains outstanding.")
