"""Evaluate the ten distinct Phase 11 closeout gates."""
from math import isclose

from experiments.phase10e.closeout_verify import read, write
from experiments.phase10e.design import digest
from experiments.phase11.closeout_evidence import PUBLIC
from experiments.phase11.enrollment import admission
from experiments.phase11.literature import RECEIPT, compute
from experiments.phase11.planning import OUT


def evaluate():
    _,manifest,revision=admission()
    replay=read(PUBLIC/"enrollment-verification.json")
    run=read(PUBLIC/"integrity-and-resources.json")
    stats=read(PUBLIC/"results.json")
    software=read(PUBLIC/"software-validation.json")
    reproductions=read(PUBLIC/"reproduction.json")
    archive=read(OUT/"planning/independence-audit.json")
    life=read(OUT/"qualification/lifecycle-validation.json")
    models=read(OUT/"manifests/frozen-predictors.json")
    visuals=read(PUBLIC/"paper/visual-review.json")
    publication=read(PUBLIC/"paper/manifest.json")
    all_docs=all(digest(PUBLIC/"paper"/(name+".pdf"))==meta["pdf_sha256"]==visuals["pdf_sha256"][name]
                 for name,meta in publication["documents"].items())
    assert software["python"]["failures"]==software["python"]["errors"]==0
    entries={}
    def gate(id,requirement,artifact,procedure,passed,issue=None):
        entries[id]=dict(requirement=requirement,evidence=artifact,verification=procedure,
                         status="PASS" if passed else "OPEN",remaining_issue=issue if not passed else None)
    gate("E1","Historical archive preserved","closeout/integrity-and-resources.json",
         "Compare membership and SHA-256 before and after each independent replay",
         run["frozen_phase10e_files"]==17390 and run["frozen_phase10e_sessions"]==3780)
    gate("E2","Published protocol and independent enrollment","manifests/protocol-lock.json",
         "Validate remote receipt, frozen source bytes, exact order and wall-mask exclusion",
         run["collection_revision"]==revision and not archive["collisions"] and manifest["families"]==666)
    gate("E3","Pinned runtime and excluded model qualification","qualification/lifecycle-validation.json",
         "Check published qualification hashes, legal decoded traces and lifecycle evidence",
         life["status"]=="PASSED" and run["qualification_excluded"]==55)
    gate("E4","Complete independent enrollment replay","closeout/enrollment-verification.json",
         "Compare recorded raw payloads, predictions, actions, responses and final boundaries",
         replay["cohorts"]==manifest["counts"] and replay["attempts"]==replay["accepted"]==33750 and run["journal"]["sha256"]==replay["journal_sha256"])
    gate("E5","Mathematical and numerical validation","closeout/software-validation.json",
         "Run known-answer tests and compare separate implementations of both primary estimates",
         software["known_answer_tests"]>=3 and all(isclose(r["estimate"],r["independent_estimate"],abs_tol=1e-12) for r in stats["primary"].values()))
    gate("E6","Prospective prediction and historical convergence","manifests/frozen-predictors.json",
         "Reproduce exact saved predictions and eligibility at every accepted boundary and recheck trained fit residuals",
         run["withdrawal_prediction_rows"]==stats["natural_variation"]["all"]["withdrawal"]["7"]["n"] and
         run["expenditure_prediction_rows"]==stats["eligibility"]["reached_decision_five"] and
         max(f["residual_linf"] for g in models["withdrawal"]["groups"].values() for f in g.get("fits",{}).values())<=1e-7)
    gate("E7","Frozen primary and secondary scientific analysis","closeout/results.json",
         "Check primary family and eligibility counts and verify all locked comparison families are present",
         stats["primary"]["H1"]["families"]==243 and stats["primary"]["H2"]["n"]==run["expenditure_prediction_rows"]
         and len(stats["incident"])==5 and len(stats["feasible"])==2 and len(stats["representation"])==6 and len(stats["holdings"])==30)
    gate("E8","Offline reproduction and validated research package","closeout/reproduction.json",
         "Compare exact replay, analytical tables, charts and PDF outputs and check rendered pages and evaluator tests",
         len(reproductions["compared"])==44 and all_docs and software["browser"]["exit_status"]==0)
    try:
        audit_matches = compute() == read(RECEIPT)
    except (OSError, ValueError, KeyError) as error:
        audit_matches = False
        audit_issue = str(error)
    else:
        audit_issue = "The verification receipt differs from the current evidence."
    gate("E9","Comprehensive prior work and originality audit","reports/PHASE_11_E9_ACCEPTANCE.md",
         "Reconcile recorded searches and included full texts, check all seven contribution dimensions, and compare manuscript claims with sealed results and independent reproduction",
         audit_matches,audit_issue)
    gate("E10","Authorized runtime, safety and completion","closeout/integrity-and-resources.json",
         "Check request timestamps, archived status and lifecycle guard tests, confirm workers idle and journal immutable",
         run["collection_worker_idle"] and run["model_workers"]==run["new_requests"]==run["reruns"]==0 and
         run["last_response_utc"]<=run["collection_deadline_utc"] and run["peak_sampled_server_rss"]<=3*2**30)
    write(PUBLIC/"gates.json",dict(statuses=entries,passed=sum(g["status"]=="PASS" for g in entries.values()),
         collection_revision=revision,scientific_verdict={k:v["verdict"] for k,v in stats["primary"].items()}))


if __name__=="__main__":
    evaluate()
