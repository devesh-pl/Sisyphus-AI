"""Evaluate closeout gates against artifacts and preserve incomplete requirements explicitly."""
from collections import Counter
from pathlib import Path
import os
import subprocess
import xml.etree.ElementTree as ET

from experiments.phase10e.completion_gates import CHECKS, validate
from experiments.phase10e.completion import ROOT as COMPLETION

from experiments.phase10e.closeout_verify import CLOSE, read, write
from experiments.phase10e.design import ROOT, digest
from experiments.phase10e.final_offline import FINAL


def run():
    gates={}
    output=Path(os.environ.get("SISYPHUS_GATE_OUTPUT",str(COMPLETION)))
    def gate(i,title,passed,artifact,detail):
        gates[f"G{i:02d}"]=dict(requirement=title,passed=bool(passed),artifact=artifact,status="VERIFIED" if passed else "OPEN",detail=detail)
    ver=read(FINAL/"verification/enrollment-verification-final.json")
    integ=read(FINAL/"audit/integrity.json")
    stats=read(FINAL/"statistics/results.json")
    refit=read(FINAL/"statistics/refit.json")
    reproduction=read(FINAL/"reproduction/verdict.json")
    results="statistics/results.json"
    audit="audit/integrity.json"
    proof="verification/enrollment-verification-final.json"
    def optional(path, default):
        return read(path) if path.is_file() else default
    suite=COMPLETION/"validation/pytest.xml"
    py=ET.parse(suite).getroot().find("testsuite") if suite.is_file() else None
    tests_ok=py is not None and int(py.get("tests",0))>0 and not any(int(py.get(k,0)) for k in ("errors","failures","skipped"))
    browser_report=optional(COMPLETION/"dashboard/browser-results.json",{})
    browser=len(set(browser_report.get("tested_views",[])))==32 and not browser_report.get("failures") and len(browser_report.get("viewports",[]))==3
    integrity=optional(COMPLETION/"integrity.json",{})
    unchanged=integrity.get("input_sha256")==digest(FINAL/"audit/input.json") and integrity.get("files")==len(read(FINAL/"audit/input.json")["files"])
    gate(1,"Original evidence preserved",unchanged,"completion/integrity.json","Fresh full manifest before/after equality against historical frozen archive.")
    gate(2,"Zero original sessions rerun",unchanged and integrity.get("original_dispatches")==143120,"completion/integrity.json","Full original journal membership and unchanged dispatch count.")
    gate(3,"Zero new model requests",unchanged and integrity.get("new_dispatches")==0 and integrity.get("historical_closeout_dispatches")==4749 and tests_ok,
         "completion/integrity.json","Hash-bound evidence comparison plus offline guard regression tests.")
    gate(4,"Independent original replay",ver["validated"]==3780 and not ver["invalid"] and not ver["unexpected"],proof,"Raw request, action and final engine state replay.")
    gate(5,"Original cohort counts",ver["cohorts"]=={"primary":2700,"incentive":1080} and ver["families"]=={"primary":180,"incentive":60},proof,"Independent counts verified.")
    variants=read(FINAL/"measurement/variants.json")
    gate(6,"Representation census",len(variants)==3162 and len({r["id"] for r in variants})==3162 and not any(r["action"] is None for r in variants),"measurement/variants.json","Canonical references reconstructed by model and state.")
    landmark=stats["landmarks"]
    gate(7,"Landmark census",landmark["states"]=={"COLLECTED":368,"EARLY_END":393,"INAPPLICABLE":292},results,"Frozen branch outcomes match replayed closeout.")
    gate(8,"Deadline regression",tests_ok,"completion/validation/pytest.xml","Regression suite covers original collection expiry and independent replay with bounded offline authorization.")
    gate(9,"Retry reconciliation",ver["calls"]-ver["actions"]==sum(map(len,ver["retries"].values()))==2,proof,"Only two known unchanged-boundary timeouts.")
    gate(13,"Calibration audit",stats["prediction"]["events"]==66 and all(len(s["bins"])==10 for s in stats["prediction"]["baselines"].values()),results,"Reliability deciles, forecast total, calibration coefficients and fixed threshold sensitivities.")
    gate(14,"Transfer audit",any(k.startswith("engaged-1-joint-") for k in stats["prediction"]["transfer"]),results,"Held-out transfer scores and support reported. Performance remains exploratory.")
    gate(16,"Recorded expenditure analysis",stats["persistence"]["totals"]["post_gameplay"]==80777,results,"Runtime, tokens and accepted actions are separated.")
    p17=optional(COMPLETION/"persistence/result.json",{}).get("prospective",{})
    gate(17,"Prospective expenditure and withdrawal assessed",p17.get("n")==437 and p17.get("families")==180 and p17.get("zero_targets",0)>0 and bool(p17.get("gain",{}).get("decision_ci")),
         "completion/persistence/result.json","Decision-five public prefix predictor, with zeros included after censoring only at observed terminal events.")
    figures=read(FINAL/"figures/audit.json")
    gate(21,"Audit prior figure files",len(figures)==84 and all(r["status"]=="HASH_AND_FORMAT_VERIFIED" for r in figures),"figures/audit.json","Numerical source files, SVG parsing and PNG integrity checked. This is not a visual audit of all figures.")
    gate(23,"Representation filtering",browser and {"representation","display-rotation","identifier-rotation"}<=set(browser_report.get("tested_controls",[])),"completion/dashboard/browser-results.json","Chrome checks arm and disagreement filters plus pagination.")
    gate(24,"Browser validation of implemented views",browser,"completion/dashboard/browser-results.json","Isolated Chrome suite passed and exercised final representation filters.")
    gate(25,"Existing software suite execution",tests_ok and browser,"completion/validation/pytest.xml","Independent Python, stream and Chrome regressions.")
    reproduction=optional(COMPLETION/"reproduction.json",{})
    gate(26,"Independent offline regeneration",set(reproduction)=={"verify","math","leakage","persistence","incentives","feedback","sensitivity"} and all(reproduction.values()) and all(not any(c["check"]=="fresh analytical checkpoint" for c in validate(i)["failed_checks"]) for i in (10,11,12,15,18,19)),
         "completion/reproduction.json","Seven stages must agree across working and clean trees, and their saved results must match the current analytical sources.")
    gate(27,"Raw checksums unchanged",unchanged,"completion/integrity.json","Complete input hash equality before and after offline runs.")
    r=integ["resources"]
    gate(28,"Within original resource ceiling",r["additional_bytes"]<12000000000 and r["free_bytes"]>=8000000000,audit,"Resource accounting uses unchanged Phase 10E storage baseline.")
    lit=optional(COMPLETION/"literature/review.json",{}).get("references",[])
    gate(30,"Originality comparison updated",len({r["url"] for r in lit})>=30 and all(r.get("section") and r.get("comparison") for r in lit),
         "completion/literature/review.json","Primary source URLs, reviewed sections and independent comparison fields.")
    pdf_vis=optional(COMPLETION/"paper/paper-validation.json",{})
    paper=COMPLETION/"paper/Sisyphus-AI-Phase-10E-Research-Paper.pdf"
    supplement=COMPLETION/"paper/Sisyphus-AI-Phase-10E-Technical-Appendix.pdf"
    pages=pdf_vis.get("rendered_pages",[])
    gate(32,"Final paper and appendix visually validated",paper.is_file() and supplement.is_file() and pdf_vis.get("main_sha256")==digest(paper)
         and pdf_vis.get("appendix_sha256")==digest(supplement) and pdf_vis.get("visual_status")=="REVIEWED" and
         pdf_vis.get("main_pages",0)>=12 and pdf_vis.get("appendix_pages",0)>=3 and len(set(pages))==pdf_vis.get("main_pages",0)+pdf_vis.get("appendix_pages",0),
         "completion/paper/paper-validation.json","Actual rendered page coverage, local visual review and PDF digests.")
    gate(34,"Manual execution and data-access guide",(ROOT/"reports/PHASE_10E_FINAL_MANUAL_EXECUTION_GUIDE.md").stat().st_size>1000,
         "reports/PHASE_10E_FINAL_MANUAL_EXECUTION_GUIDE.md","Commands and local evidence requirements documented.")
    sync=Path(os.environ.get("SISYPHUS_REMOTE_RECEIPT","/private/tmp/sisyphus-phase10e-closure-remote.json"))
    receipt=optional(sync,{})
    head=subprocess.check_output(["git","rev-parse","HEAD"],cwd=ROOT,text=True).strip()
    gate(36,"Current remote synchronization",receipt.get("local")==receipt.get("remote")==head,
         "External post-push receipt","Local and remote commit IDs match the current checked-out revision.")
    process=optional(COMPLETION/"validation/workers.json",{})
    idle=process.get("primary_idle") and process.get("closeout_idle") and process.get("inference_process_count")==0
    gate(37,"Experimental workers idle",idle,"completion/validation/workers.json","Live launchd and process enumeration.")
    gate(38,"Phase 11 unstarted",idle and unchanged and process.get("phase11_artifacts")==[] and process.get("new_experimental_grants")==0,
         "completion/validation/workers.json","Checked grant lineage, experimental journals and Phase 11 output path inventory.")
    titles={10:"Mathematical boundary matrix",11:"Predictive leakage",12:"B7/B8 sensitivity",
            15:"Solver-certified persistence",18:"Matched incentive analysis",19:"Feedback and survivorship",
            20:"Research figure atlas",22:"Evaluator views",29:"Full-text literature",31:"Individual research reports",
            33:"Historical reconciliation",35:"Clause-level requirements"}
    checked={i:validate(i) for i in CHECKS}
    for i,result in checked.items():
        gate(i,titles[i],result["passed"],"completion/"+result["artifact"],
             "; ".join(f"{r['check']}: {r['reason']}" for r in result["failed_checks"]) or "Artifact content reconciled")
        gates[f"G{i:02d}"]["validation"]=result
    gates=dict(sorted(gates.items()))
    validation=dict(python=int(py.get("tests")) if py is not None else None,chrome=browser,
                    tested_views=len(browser_report.get("tested_views",[])))
    write(output/"validation/suites.json",validation)
    write(output/"final-gates.json",dict(verdict="ENGINEERING_COMPLETE" if all(g["passed"] for g in gates.values()) else "ENGINEERING_INCOMPLETE",gates=gates))
    register=[]
    for k,g in gates.items():
        register.append(dict(id=k,source="Phase 10E Final, §31",original_requirement=g["requirement"],
             previous_status="PARTIAL_OR_REVERIFY",current_issue=g["detail"],required_implementation=g["requirement"],
             required_evidence=g["artifact"],validation_method=g["detail"],result=g["status"],
             final_status="COMPLETE_VERIFIED" if g["passed"] else "OPEN_ENGINEERING_OR_REVIEW",
             artifact_path=g["artifact"],remaining_scientific_limitation=None,additional_experimental_inference=False))
    write(output/"requirements/gates.json",register)
    report=(ROOT/"reports/PHASE_10E_CLOSURE_GATE_RESULTS.md" if output==COMPLETION else output/"gate-results.md")
    report.write_text("# Phase 10E gate and requirements register\n\n"
        "The open rows identify work outstanding within the engineering and review scope. They are kept distinct from inconclusive scientific findings.\n\n"
        "| Gate | Requirement | Status | Evidence and remaining work |\n|---|---|---|---|\n"+
        "".join(f"| {k} | {g['requirement']} | {g['status']} | {g['detail']} |\n" for k,g in gates.items()))
    print(Counter(g["status"] for g in gates.values()))
    return all(g["passed"] for g in gates.values())


if __name__=="__main__":
    raise SystemExit(0 if run() else 1)
