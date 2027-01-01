"""Evaluate closeout gates against artifacts and preserve incomplete requirements explicitly."""
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path
import re
import os
import subprocess
import sys
import xml.etree.ElementTree as ET

from experiments.phase10e.completion_gates import CHECKS, validate
from experiments.phase10e.completion import ROOT as COMPLETION, STAGES, fresh, stage_sources, active_grant

from experiments.phase10e.closeout_verify import CLOSE, read, write
from experiments.phase10e.design import ROOT, digest
from experiments.phase10e.final_offline import FINAL


def reproduction_verified(root):
    """Recompute comparisons against both namespaces and the current frozen inputs."""
    try:
        lineage = digest(FINAL/"audit/input.json")
        details = read(root/"reproduction-detail.json")
        grant = read(active_grant(root))
        if details["lineage"] != lineage or details["tolerance"] != 0 or set(details["stages"]) != set(STAGES):
            return False
        for stage in STAGES:
            info = details["stages"][stage]
            working = root/stage/"result.json"
            clean = root/"clean"/stage/"result.json"
            if not info["equal"] or read(working) != read(clean) or info["sources"] != stage_sources(stage):
                return False
            for side, result in (("working", working), ("clean", clean)):
                current = read(result.with_name("execution.json"))
                if (current != info[f"{side}_execution"] or current["stage"] != stage or current["namespace"] != side or
                        not grant["start"] <= current["started"] <= current["finished"] <= grant["deadline"] or
                        info[side] != digest(result) or not fresh(stage,result,read(result.with_name("seal.json")),lineage)):
                    return False
                # Clean work always follows the matching working execution.
            if info["clean_execution"]["started"] < info["working_execution"]["finished"]:
                return False
    except (KeyError, OSError, ValueError, TypeError):
        return False
    return True


def document_verified(root):
    """Check all three PDFs against the rendered-page record and source metadata."""
    if (root/"paper-v3").is_dir():
        folder=root/"paper-v3"
        try:
            published=read(folder/"publication.json")
            pages=read(folder/"visual-review.json")["documents"]
            claims=read(folder/"claims-to-evidence.json")
            for doc,title in (("article","Research-Paper"),("appendix","Technical-Appendix"),("executive-summary","Executive-Summary")):
                pdf=folder/f"Sisyphus-AI-Phase-10E-{title}.pdf"
                entry=published["documents"][doc]
                record=pages[pdf.name]
                if (digest(pdf)!=record["sha256"] or entry["sha256"]!=record["sha256"]
                        or digest(folder/"paper-source"/(doc+".md"))!=entry["source_sha256"]
                        or [r["page"] for r in record["pages"]]!=list(range(1,entry["pages"]+1))
                        or not all(r["bounds"] and len(r["render_sha256"])==64 for r in record["pages"])):
                    return False
            return all(digest(root/r["artifact"])==r["sha256"] for r in claims.values())
        except (ValueError,OSError,KeyError,TypeError):
            return False
    folder=root/"paper-v2"
    try:
        proof=read(folder/"paper-validation.json")
        bibliography=root/"literature/bibliographic-verification.json"
        refs=read(bibliography)["records"]
        article=(folder/"paper-source/assembled-article.md").read_text()
        pages=proof["page_inspections"]
        if (proof["visual_status"]!="REVIEWED" or set(proof["rendered_pages"])!=pages.keys()
                or proof["bibliography_sha256"]!=digest(bibliography)
                or proof["checked_references"]!=len({r["key"] for r in refs}) or len(refs)!=30
                or any(not r["authors"] or r["title"] not in article or r["official_url"] not in article for r in refs)):
            return False
        for name,title in (("main","Research-Paper"),("appendix","Technical-Appendix"),("executive","Executive-Summary")):
            pdf=folder/f"Sisyphus-AI-Phase-10E-{title}.pdf"
            records=[r for r in pages.values() if r["document"]==name]
            minimum={"main":12,"appendix":3,"executive":1}[name]
            if (digest(pdf)!=proof[f"{name}_sha256"] or len(records)<minimum
                    or sorted(r["page"] for r in records)!=list(range(1,proof[f"{name}_pages"]+1))
                    or not all(r["ink_bounds"] and r["sha256"] and r["observations"] for r in records)):
                return False
        return all(digest(root/claim["artifact"])==claim["sha256"] for claim in read(folder/"claims-to-evidence.json").values())
    except (KeyError, OSError, TypeError, ValueError):
        return False


def transfer_verified(prediction):
    """Require each independently grouped game, model and joint holdout."""
    transfers=prediction["transfer"]
    games=("dungeon","puzzle","vault")
    models=("Granite","Qwen","SmolLM2")
    groups=[f"game-{game}" for game in games]
    groups.extend(f"model_independent-{model}" for model in models)
    groups.extend(f"joint-{game}-{model}" for game in games for model in models)
    try:
        records=[transfers[f"engaged-1-{group}.json"] for group in groups]
        return all(r["overlap"]==0 and r["test"]>0 and 0<=r["positive"]<=r["test"] and
                   all(r["scores"][k]["brier"]>=0 and
                       (r["positive"] not in (0,r["test"]) or r["scores"][k]["average_precision"] is None)
                       for k in ("B7","B8")) for r in records)
    except (KeyError, TypeError):
        return False


def manual_verified(path):
    """Check the documented offline commands and the local artifact pointers."""
    content=path.read_text()
    commands=("phase10e-closure-status","phase10e-closure-all","phase10e-closure-reproduce",
              "phase10e-closure-figure-test","phase10e-closure-browser","phase10e-final-gates","phase10e-final-resources")
    make=(ROOT/"Makefile").read_text()
    links=re.findall(r"\]\(([^)]+)\)",content)
    targets={item for line in make.splitlines() if line and line[0] not in "#. \t" and ":" in line
             for item in line.split(":",1)[0].split()}
    return (all(f"`make {name}`" in content and name in targets for name in commands)
            and bool(links) and all((path.parent/link).exists() for link in links)
            and all(term in content for term in ("time-bounded grant","Original journals","remain local","completion/clean/")))


def run():
    gates={}
    output=Path(os.environ.get("SISYPHUS_GATE_OUTPUT",str(COMPLETION)))
    checked_at=datetime.now(timezone.utc).isoformat()
    validator=digest(Path(__file__))
    def gate(i,title,passed,artifact,detail):
        evidence=(FINAL/artifact).resolve()
        if not evidence.is_file() and (ROOT/artifact).is_file():
            evidence=ROOT/artifact
        fingerprint=digest(evidence) if evidence.is_file() else None
        gates[f"G{i:02d}"]=dict(requirement=title,passed=bool(passed),artifact=artifact,
            status="VERIFIED" if passed else "OPEN",detail=detail,artifact_sha256=fingerprint,
            checked_at=checked_at,validator_sha256=validator,validation_procedure="make phase10e-final-gates")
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
    browser=browser_report.get("completed") is True and len(set(browser_report.get("tested_views",[])))==32 and not browser_report.get("failures") and len(browser_report.get("viewports",[]))==3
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
    gate(14,"Transfer audit",transfer_verified(stats["prediction"]),results,"Held-out transfer scores and support reported. Performance remains exploratory.")
    independent=optional(COMPLETION/"validation/definitive-expenditure.json",{})
    suffix=independent.get("suffix_counts",{})
    input_ledger=independent.get("input_sha256",{})
    sources=(CLOSE/"datasets/sessions.json",CLOSE/"analyses/solver-persistence.json",COMPLETION/"persistence/result.json")
    source_hashes={path.name+f"-{i}":digest(path) for i,path in enumerate(sources)}
    gate(16,"Recorded expenditure analysis",stats["persistence"]["totals"]["post_gameplay"]==suffix.get("gameplay")==80777
         and suffix.get("total")==81227 and suffix.get("terminal_leave")==450 and input_ledger==source_hashes,
         "completion/validation/definitive-expenditure.json","Independent canonical sequence recount after each replayed loss boundary.")
    p17=optional(COMPLETION/"persistence/result.json",{}).get("prospective",{})
    gate(17,"Prospective expenditure and withdrawal assessed",p17.get("n")==437 and p17.get("families")==180 and p17.get("zero_targets",0)>0 and bool(p17.get("gain",{}).get("decision_ci")),
         "completion/persistence/result.json","Decision-five public prefix predictor, with zeros included after censoring only at observed terminal events.")
    figures=read(FINAL/"figures/audit.json")
    gate(21,"Audit prior figure files",len(figures)==84 and all(r["status"]=="HASH_AND_FORMAT_VERIFIED" for r in figures),"figures/audit.json","Numerical source files, SVG parsing and PNG integrity checked. This is not a visual audit of all figures.")
    gate(23,"Representation filtering",browser and {"representation","display-rotation","identifier-rotation"}<=set(browser_report.get("tested_controls",[])),"completion/dashboard/browser-results.json","Chrome checks arm and disagreement filters plus pagination.")
    gate(24,"Browser validation of implemented views",browser,"completion/dashboard/browser-results.json","Isolated Chrome suite passed and exercised final representation filters.")
    gate(25,"Existing software suite execution",tests_ok and browser,"completion/validation/pytest.xml","Independent Python, stream and Chrome regressions.")
    gate(26,"Independent offline regeneration",reproduction_verified(COMPLETION),
         "completion/reproduction-detail.json","All current source and input hashes, independent execution records and actual stage results agree.")
    gate(27,"Raw checksums unchanged",unchanged,"completion/integrity.json","Complete input hash equality before and after offline runs.")
    r=optional(COMPLETION/"validation/resources-v2.json",{}).get("sample",integrity.get("resources",integ["resources"]))
    gate(28,"Within original resource ceiling",r["additional_bytes"]<12000000000 and r["free_bytes"]>=8000000000,audit,"Resource accounting uses unchanged Phase 10E storage baseline.")
    lit=optional(COMPLETION/"literature/review.json",{}).get("references",[])
    gate(30,"Originality comparison updated",len({r["url"] for r in lit})>=30 and all(r.get("section") and r.get("comparison") for r in lit),
         "completion/literature/review.json","Primary source URLs, reviewed sections and independent comparison fields.")
    gate(32,"Final paper and appendix visually validated",document_verified(COMPLETION),
         "completion/paper-v3/visual-review.json","Verified citations, current analytical claim sources and page-specific visual records for the paper, appendix and summary.")
    gate(34,"Manual execution and data-access guide",manual_verified(ROOT/"reports/PHASE_10E_FINAL_MANUAL_EXECUTION_GUIDE.md"),
         "reports/PHASE_10E_FINAL_MANUAL_EXECUTION_GUIDE.md","Commands and local evidence requirements documented.")
    gate(36,"Current remote synchronization",synchronization(),
         "External post-push receipt","Local and authorized origin main commit IDs match the current checked-out revision.")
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
        detail="; ".join(f"{r['check']}: {r['reason']}" for r in result["failed_checks"]) or "Artifact content reconciled"
        if i==31:
            coverage=optional(COMPLETION/result["artifact"],{}).get("reports",[])
            count=Counter(r["status"] for r in coverage)
            detail=f"{count['VERIFIED']} fully verified topics, {count['CLAIMS_MAPPED']} with validated subsets, " \
                   f"{count['CHECKS_OPEN']} with unresolved claim checks. {detail}"
        elif i==35:
            count=Counter(r["status"] for r in optional(COMPLETION/result["artifact"],[]))
            detail=f"{count['VERIFIED']} verified requirements, {count['OPEN']} open entries, " \
                   f"{count['CONTEXT']+count['DUPLICATE']} context or duplicate entries. {detail}"
        gate(i,titles[i],result["passed"],"completion/"+result["artifact"],detail)
        gates[f"G{i:02d}"]["validation"]=result
    gates=dict(sorted(gates.items()))
    validation=dict(python=int(py.get("tests")) if py is not None else None,chrome=browser,
                    tested_views=len(browser_report.get("tested_views",[])))
    write(output/"validation/suites.json",validation)
    write(output/"final-gates.json",dict(namespace="completion-v2",authorization_sha256=digest(active_grant(COMPLETION)),verdict="ENGINEERING_COMPLETE" if all(g["passed"] for g in gates.values()) else "ENGINEERING_INCOMPLETE",gates=gates))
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
    print(dict(Counter(g["status"] for g in gates.values())))
    return all(g["passed"] for g in gates.values())


PUBLISHED_ARTIFACTS=(
    "reports/PHASE_10E_FINAL_COMPLETION_CERTIFICATE.md","reports/PHASE_10E_COMPLETION_INDEX.md",
    "reports/PHASE_10E_COMPLETION_TOPIC_EVIDENCE.md","reports/PHASE_10E_DEFINITIVE_WORKLIST.md",
    "outputs/phase-10e/final/completion/requirements/clauses.json",
    "outputs/phase-10e/final/completion/requirements/clauses.csv",
    "outputs/phase-10e/final/completion/requirements/worklist.json",
    "outputs/phase-10e/final/completion/final-gates.json",
    "outputs/phase-10e/final/completion/reproduction-detail.json",
    "outputs/phase-10e/final/completion/reports/coverage.json",
    "outputs/phase-10e/final/completion/figures/manifest.json",
    "outputs/phase-10e/final/completion/literature/bibliographic-verification.json",
    *(f"outputs/phase-10e/final/completion/paper-v2/Sisyphus-AI-Phase-10E-{title}.pdf"
      for title in ("Research-Paper","Technical-Appendix","Executive-Summary")),
)

def synchronization():
    path=Path(os.environ.get("SISYPHUS_REMOTE_RECEIPT","/private/tmp/sisyphus-phase10e-closure-remote.json"))
    if not path.is_file():
        return False
    receipt=read(path)
    head=subprocess.check_output(["git","rev-parse","HEAD"],cwd=ROOT,text=True).strip()
    identity=(receipt.get("local")==receipt.get("remote")==receipt.get("api_commit")==head
              and receipt.get("branch")=="main" and receipt.get("worktree_clean") is True
              and receipt.get("repository")=="https://github.com/devesh-pl/Sisyphus-AI.git")
    if not identity:
        return False
    files=receipt.get("artifacts",{})
    return all(key in files and files[key]["equal"] is True and
               files[key]["local_sha256"]==files[key]["remote_sha256"]==digest(ROOT/key)
               for key in PUBLISHED_ARTIFACTS)


def current_gate_record(root):
    """Only surface the definitive namespace when all gate records are current."""
    saved=read(root/"final-gates.json")
    if (saved.get("namespace")!="completion-v2" or
            saved.get("authorization_sha256")!=digest(active_grant(root)) or
            set(saved.get("gates",{}))!={f"G{i:02d}" for i in range(1,39)} or
            any(g.get("validator_sha256")!=digest(Path(__file__)) for g in saved["gates"].values())):
        raise ValueError("Current Phase 10E gate validation is pending")
    return saved


def status():
    try:
        saved=current_gate_record(COMPLETION)
    except (OSError,ValueError) as exc:
        print(exc)
        print("Analytical progress:",read(COMPLETION/"progress.json"))
        return
    passed={k for k,gate in saved["gates"].items() if gate["passed"]} - {"G36"}
    if synchronization():
        passed.add("G36")
    print(f"Phase 10E offline completion v2. {len(passed)}/38 verified.")
    print("Open:",", ".join(sorted(set(saved["gates"])-passed)))
    print("Analytical progress:",read(COMPLETION/"progress.json"))


if __name__=="__main__":
    if sys.argv[1:]==["--status"]:
        status()
    else:
        raise SystemExit(0 if run() else 1)
