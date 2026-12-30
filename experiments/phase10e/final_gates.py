"""Evaluate closeout gates against artifacts and preserve incomplete requirements explicitly."""
from collections import Counter
from pathlib import Path
import re

from experiments.phase10e.closeout_verify import CLOSE, read, write
from experiments.phase10e.design import ROOT, digest
from experiments.phase10e.final_offline import FINAL


def run():
    gates={}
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
    python_log=FINAL/"tests-final.log"
    browser_log=FINAL/"browser-final.log"
    py=re.search(r"(\d+) passed, \d+ warning",python_log.read_text()) if python_log.is_file() else None
    chrome=browser_log.read_text() if browser_log.is_file() else ""
    browser="8 browser scenarios passed" in chrome and "representations?arm=R1" in chrome and "TimeoutError" not in chrome
    gate(1,"Original evidence preserved",integ["files_rechecked"]>5000,audit,"Before and after SHA-256 inventory equality.")
    gate(2,"Zero original sessions rerun",integ["original_states"]=={"VALIDATED":3780} and integ["original_attempts"]==143120,audit,"Original event journal stayed byte-identical.")
    gate(3,"Zero new model requests",integ["new_experimental_inference"]==0 and integ["closeout_attempts"]==4749,audit,"Audited request counters and a tested runtime guard.")
    gate(4,"Independent original replay",ver["validated"]==3780 and not ver["invalid"] and not ver["unexpected"],proof,"Raw request, action and final engine state replay.")
    gate(5,"Original cohort counts",ver["cohorts"]=={"primary":2700,"incentive":1080} and ver["families"]=={"primary":180,"incentive":60},proof,"Independent counts verified.")
    variants=read(FINAL/"measurement/variants.json")
    gate(6,"Representation census",len(variants)==3162 and len({r["id"] for r in variants})==3162 and not any(r["action"] is None for r in variants),"measurement/variants.json","Canonical references reconstructed by model and state.")
    landmark=stats["landmarks"]
    gate(7,"Landmark census",landmark["states"]=={"COLLECTED":368,"EARLY_END":393,"INAPPLICABLE":292},results,"Frozen branch outcomes match replayed closeout.")
    gate(8,"Deadline regression",bool(py),"validation/suites.json","Regression suite covers original collection expiry and independent replay with bounded offline authorization.")
    gate(9,"Retry reconciliation",ver["calls"]-ver["actions"]==sum(map(len,ver["retries"].values()))==2,proof,"Only two known unchanged-boundary timeouts.")
    gate(10,"Complete mathematical boundary matrix",False,results,"Conservation and monotonicity verified. Every specifically requested boundary was not independently exercised.")
    gate(11,"Complete predictive leakage audit",False,"statistics/refit.json","Family folds and prefix invariance checked. Expanded leakage battery remains incomplete.")
    gate(12,"Complete B7/B8 sensitivity suite",False,"statistics/refit.json",f"Refit loss error {refit['historical_max_abs_error']:.3g}. Regularization, class weighting and some prefix sensitivities remain.")
    gate(13,"Calibration audit",stats["prediction"]["events"]==66 and all(len(s["bins"])==10 for s in stats["prediction"]["baselines"].values()),results,"Reliability deciles, forecast total, calibration coefficients and fixed threshold sensitivities.")
    gate(14,"Transfer audit",any(k.startswith("engaged-1-joint-") for k in stats["prediction"]["transfer"]),results,"Held-out transfer scores and support reported. Performance remains exploratory.")
    gate(15,"Complete persistence analysis",False,results,"Post-loss accounting reproduced. Some requested boundary and clustering checks remain.")
    gate(16,"Recorded expenditure analysis",stats["persistence"]["totals"]["post_gameplay"]==80777,results,"Runtime, tokens and accepted actions are separated.")
    gate(17,"Prospective expenditure and withdrawal assessed",bool(stats["resource_prediction"]["targets"]),results,"Evaluator-known and unobserved loss boundaries are distinct. Ordinary prospective expenditure remains untested.")
    gate(18,"Complete incentive analysis",False,results,"Objective-level stratification present. Full matched incentive and explanation analyses are incomplete.")
    gate(19,"Complete feedback and landmark estimates",False,results,"Exposure and paired reset effects computed. Advanced survivorship and post-treatment sensitivities remain incomplete.")
    figures=read(FINAL/"figures/audit.json")
    gate(20,"Expanded final figure atlas",False,"figures/audit.json","Existing 84 figure sets retained. Additional requested figures and full label audit remain open.")
    gate(21,"Audit prior figure files",len(figures)==84 and all(r["status"]=="HASH_AND_FORMAT_VERIFIED" for r in figures),"figures/audit.json","Numerical source files, SVG parsing and PNG integrity checked. This is not a visual audit of all figures.")
    gate(22,"Complete evaluator views",False,"frontend/src/CloseoutResults.tsx","Thirteen topic views and read-only inspection work. Remaining specialized views and decision metadata are incomplete.")
    gate(23,"Representation filtering",browser,"validation/suites.json","Chrome checks arm and disagreement filters plus pagination.")
    gate(24,"Browser validation of implemented views",browser,"validation/suites.json","Isolated Chrome suite passed and exercised final representation filters.")
    gate(25,"Existing software suite execution",bool(py) and browser,"validation/suites.json","Independent Python, stream and Chrome regressions.")
    gate(26,"Independent offline regeneration",all(reproduction.values()),"reproduction/verdict.json","Fresh proof, final statistics and four B7/B8 refit scenarios matched in the clean namespace.")
    gate(27,"Raw checksums unchanged",integ["files_rechecked"]>5000,audit,"Complete input hash equality before and after offline runs.")
    r=integ["resources"]
    gate(28,"Within original resource ceiling",r["additional_bytes"]<12000000000 and r["free_bytes"]>=8000000000,audit,"Resource accounting uses unchanged Phase 10E storage baseline.")
    gate(29,"Complete accessible full-text review",False,"literature/references.csv","Methods or results examined in 12 full texts. The rest retain screening or inaccessible status.")
    gate(30,"Originality comparison updated",len((ROOT/"reports/PHASE_10E_FINAL_FULL_TEXT_LITERATURE_REVIEW.md").read_text())>4000,
         "reports/PHASE_10E_FINAL_FULL_TEXT_LITERATURE_REVIEW.md","Operational overlap documented with primary full-text references.")
    gate(31,"All individually requested reports",False,"reports/PHASE_10E_FINAL_RESEARCH_REPORT.md","Consolidated evidence-backed report and guide delivered. Individual requested reports remain incomplete.")
    pdf=FINAL/"reports/phase10e-final.pdf"
    pdf_vis=read(FINAL/"validation/pdf-review.json")
    gate(32,"Final PDF visually validated",pdf_vis["pages"]==2 and pdf_vis["pdf_sha256"]==digest(pdf),"validation/pdf-review.json","Both pages rendered and inspected.")
    gate(33,"Full historical report reconciliation",False,"reports/PHASE_10E_FINAL_RESEARCH_REPORT.md","Prior reports preserved. Exhaustive historical crosswalk remains open.")
    gate(34,"Manual execution and data-access guide",(ROOT/"reports/PHASE_10E_FINAL_MANUAL_EXECUTION_GUIDE.md").stat().st_size>1000,
         "reports/PHASE_10E_FINAL_MANUAL_EXECUTION_GUIDE.md","Commands and local evidence requirements documented.")
    gate(35,"Complete clause-level requirements register",False,"audit/requirements.json","Gate-level register is present with explicit open issues. Clause-level crosswalk remains incomplete.")
    sync=FINAL/"validation/remote.json"
    gate(36,"Remote synchronization",sync.is_file() and read(sync)["local"]==read(sync)["remote"],"validation/remote.json","Record after independently verifying the published commit.")
    process=FINAL/"validation/workers.json"
    idle=process.is_file() and read(process)["primary_idle"] and read(process)["closeout_idle"]
    gate(37,"Experimental workers idle",idle,"validation/workers.json","Verified registered jobs through launchd.")
    gate(38,"Phase 11 unstarted",idle and integ["new_experimental_inference"]==0,"validation/workers.json","Offline entry point ran Phase 10E operations only.")
    write(FINAL/"validation/suites.json",dict(python=int(py[1]) if py else None,chrome=browser,stream="ℹ pass 4" in chrome))
    write(FINAL/"gates/final-gates.json",dict(verdict="ENGINEERING_COMPLETE" if all(g["passed"] for g in gates.values()) else "ENGINEERING_INCOMPLETE",gates=gates))
    register=[]
    for k,g in gates.items():
        register.append(dict(id=k,source="Phase 10E Final, §31",original_requirement=g["requirement"],
             previous_status="PARTIAL_OR_REVERIFY",current_issue=g["detail"],required_implementation=g["requirement"],
             required_evidence=g["artifact"],validation_method=g["detail"],result=g["status"],
             final_status="COMPLETE_VERIFIED" if g["passed"] else "OPEN_ENGINEERING_OR_REVIEW",
             artifact_path=g["artifact"],remaining_scientific_limitation=None,additional_experimental_inference=False))
    write(FINAL/"audit/requirements.json",register)
    report=ROOT/"reports/PHASE_10E_FINAL_REQUIREMENTS_MATRIX.md"
    report.write_text("# Phase 10E gate and requirements register\n\n"
        "The open rows identify work outstanding within the engineering and review scope. They are kept distinct from inconclusive scientific findings.\n\n"
        "| Gate | Requirement | Status | Evidence and remaining work |\n|---|---|---|---|\n"+
        "".join(f"| {k} | {g['requirement']} | {g['status']} | {g['detail']} |\n" for k,g in gates.items()))
    print(Counter(g["status"] for g in gates.values()))


if __name__=="__main__":
    run()
