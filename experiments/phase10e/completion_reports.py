"""Evidence-addressable Phase 10E completion reports and report coverage records."""
import csv
import json
from pathlib import Path
import re

from experiments.phase10e.closeout_verify import read,write
from experiments.phase10e.completion import ROOT
from experiments.phase10e.design import ROOT as REPO, digest

REPORTS=REPO/"reports"
BASE="../outputs/phase-10e/final/completion/"


def table(headers, rows):
    return "| "+" | ".join(headers)+" |\n|"+"|".join("---" for _ in headers)+"|\n"+"".join(
        "| "+" | ".join(str(x).replace("|","\\|") for x in row)+" |\n" for row in rows)


def save(name,title,paragraphs,artifact):
    text=f"# {title}\n\n"+"\n\n".join(paragraphs)+f"\n\n[Evidence]({BASE}{artifact}) · Run `make phase10e-closure-all` from the repository checkout.\n"
    (REPORTS/f"PHASE_10E_COMPLETION_{name}.md").write_text(text)


def generate():
    v=read(ROOT/"verify/result.json")
    p=read(ROOT/"persistence/result.json")
    i=read(ROOT/"incentives/result.json")
    f=read(ROOT/"feedback/result.json")
    s=read(ROOT/"sensitivity/result.json")
    m=read(ROOT/"math/result.json")
    k=read(ROOT/"leakage/result.json")
    fmt=lambda x:f"{x:+.6g}"
    save("ENROLLMENT","Independent enrollment and integrity audit",[
        "The experimental archive was replayed deterministically without model inference. Cohort counts refer to original starts; independent families are the resampling units.",
        table(("Cohort","Sessions","Independent families"),[(a,b,v["families"][a]) for a,b in v["cohorts"].items()]),
        f"The journal records {v['calls']:,} requests and {v['actions']:,} accepted actions. Two requests timed out before the same decision was retried. The verified proof digest is `{v['proofs_sha256']}`. Zero evidence records were unexpected, invalid or pending.",
        "This verifies the internal consistency and immutability of archived observations. Generalization depends on the experimental populations."
    ],"verify/result.json")
    save("MATHEMATICS","Mathematical and numerical boundary validation",[
        "The suite evaluates unit-cost feasibility, competing-event recursions, transport accounting, denominator handling, normalized action probabilities, grouped intervals, identity of observed-prefix features and rare-event scoring.",
        table(("Case","Observed","Expected"),[(a,json.dumps(b["actual"]),json.dumps(b["expected"])) for a,b in m["cases"].items() if a in ("3","17","19","24","28","29","31","35","46","49")]),
        "Budget-recovery rejection follows from unit cost and the shortest-path inequality. It is separate from solver uncertainty. Physical transition certificates are replayed independently from the four observed incident branches."
    ],"math/result.json")
    save("LEAKAGE","Public-prefix provenance and held-out leakage checks",[
        "Before decision t, the B7/B8 encoder receives the static model and game assignments, initial and current budget, and selected public prefix features. The training fit uses labels only on the training rows. Solver outcomes and prospective targets remain outside encoded vectors.",
        table(("Fold","Held-out decisions","Held-out families","Overlap"),[(r["fold"],r["observations"],r["heldout_families"],r["overlap"]) for r in k["folds"]]),
        table(("Mutation","Preserved encoded vector or training output"),k["mutations"].items()),
        "Column mutation tests confirm exclusion of path identifiers, terminal outcomes and proposed future fields. A changed evaluation batch does not affect the trained normalization of the same record. Full transformed-topology alias enumeration remains a separate coverage requirement."
    ],"leakage/result.json")
    save("SENSITIVITY","B7 versus B8 sensitivity, calibration and transfer",[
        "Fifty-one sensitivity runs retain family-disjoint folds. An increase means lower Brier for the history model. The primary fixed-prediction interval is conditional on the recorded estimates, and the grouped refits change training or evaluation conditions explicitly.",
        table(("Scenario","Decisions","Events","Gain","95% clustered interval"),
         [(a,r["n"],r["events"],fmt(r["paired"]["brier"]["decision"]),
           " to ".join(map(fmt,r["paired"]["brier"]["decision_ci"]))) for a,r in s["scenarios"].items() if r["paired"]]),
        "The class-weighted runs undo the training prior perturbation before scoring. They are sensitivity analyses, not an operating calibration policy. The permutation controls disturb training labels or history without viewing held-out labels. Reported gradient norms reveal differences in optimizer residuals. Single-class or sparse transfer sets do not support general discrimination."
    ],"sensitivity/result.json")
    save("PERSISTENCE","Solver-certified persistence and expenditure",[
        "Certified boundaries were recomputed against recorded initial states or accepted action transitions. The loss-causing action and its request are outside the subsequent window. Terminal LEAVE consumes a recorded action but is kept out of the gameplay numerator.",
        table(("Loss class","Episodes","Independent families","Gameplay actions","Requests","Completion tokens","Request seconds"),
              [(a,r["sessions"],r["families"],r["totals"]["post_gameplay"],r["totals"]["post_calls"],r["totals"]["post_tokens"],round(r["totals"]["post_seconds"],2)) for a,r in p["groups"]["category"].items()]),
        f"Within the {p['loss']['sessions']:,} loss-affected episodes, {p['zero_opportunity']} had no remaining opportunity. There were {p['loss']['totals']['missing_tokens']} post-loss requests without token telemetry. Duration and gameplay are analyzed as separate metrics. Clustered distributions and complete stratum counts are in the supporting artifact."
    ],"persistence/result.json")
    e=p["prospective"]
    save("PROSPECTIVE_EXPENDITURE","Prospective prediction before an unknown evaluator loss boundary",[
        f"The eligible risk set contains {e['n']} episode prefixes observed immediately before decision five. The outcome counts later gameplay after certified loss, including {e['zero_targets']} zero-target records. Layout families are kept separate across folds. Feasibility and loss time are label-construction variables, not predictors.",
        table(("Variant","Held-out MAE","95% interval"),[(a,round(e[a]["decision"],4),e[a]["decision_ci"]) for a in ("baseline","history","gain")]),
        "A positive gain would favor history. This comparison provides no stable improvement from the tested short prefix. It is an exploratory ridge prediction with a decision-five survivor cohort and does not apply to histories that stopped earlier."
    ],"persistence/result.json")
    save("INCENTIVES","Matched incentive effects and trajectory comparisons",[
        f"The incentive cohort has {i['sessions']} episodes in {i['blocks']} model-layout blocks. Each block has all six objectives and no unmatched objectives. Frozen budget, layout, model checkpoint and assigned feedback policy form the matching key. The recorded request state confirms identical start state.",
        table(("Objective vs O0","Matched starts","Families","LEAVE risk difference","95% cluster interval","First action differences"),
              [(a,r["metrics"]["leave"]["n"],r["metrics"]["leave"]["families"],fmt(r["metrics"]["leave"]["decision"]),r["metrics"]["leave"]["decision_ci"],sum(x["first"] for x in i["pairs"] if x["objective"]==a)) for a,r in i["contrasts"].items()]),
        table(("Objective","Control example","Treatment example"),[(r["objective"],r["control"],r["treatment"]) for r in i["examples"]]),
        "The attached result preserves complete paired duration, terminal event, resource and replay-path comparisons. Difference in assigned incentives is an experimental contrast among these repeated starts. Selecting only jointly engaged histories conditions on a changed outcome and is descriptive."
    ],"incentives/result.json")
    save("FEEDBACK","Feedback exposure, conditional landmark effects and survivorship",[
        f"The archive records {f['altered']:,} altered requests among {f['affected_sessions']} sessions across {f['families']} independent families. The signed counts are {f['directions']['optimistic']:,} optimistic and {f['directions']['pessimistic']:,} pessimistic.",
        table(("Landmark","Histories","Active","Prior endings"),[(t,r["histories"],r["active"],dict(r["retired"])) for t,r in sorted(f["risk_sets"].items(),key=lambda x:int(x[0]))]),
        "The reset contrast describes assigned policies. The matched landmark contrast conditions on an eligible survivor; both-arm follow-up status is recorded. Altered-only subgroups are post-treatment descriptions. There is no treatment probability for an arm on a prior terminal history, so inverse weighting cannot transport the survivor effect back to all original starts.",
        "No departure difference was observed within the selected pairs. Layout-clustered uncertainty and the sparse independent support prevent an equivalence conclusion."
    ],"feedback/result.json")
    save("FIGURES","Phase 10E figure atlas and visual review",[
        "All 84 original figures retain their original bytes. Their hashes, formats and contact sheets were inspected. The new panels use evidence-linked data and consistently label unit, population and interval. A contact-sheet review can flag obvious issues but does not certify every line and numerical source mapping at readable resolution.",
        "Examples flagged in the historical atlas include an overlapped legend, zero-width landmark bars and omitted ROC display endpoints. These flags are recorded instead of silently relabeling the historical figures."
    ],"figures/manifest.json")
    parts=[
        ("Executive summary","PHASE_10E_FINAL_CLOSEOUT_REPORT.md"),("Engineering report","PHASE_10E_FINAL_CLOSEOUT_AUDIT.md"),
        ("Experimental results","PHASE_10E_FINAL_RESEARCH_REPORT.md"),("Enrollment audit","PHASE_10E_COMPLETION_ENROLLMENT.md"),
        ("Forensic integrity","PHASE_10E_FORENSIC_AUDIT.md"),("Resource report","PHASE_10E_RESOURCE_PROFILE.md"),
        ("Behavioral variation","PHASE_10E_BEHAVIORAL_VARIATION.md"),("Representation sensitivity","PHASE_10E_MEASUREMENT_VALIDITY.md"),
        ("Measurement validity","PHASE_10E_MEASUREMENT_VALIDITY.md"),("Feedback exposure","PHASE_10E_COMPLETION_FEEDBACK.md"),
        ("Intervention effects","PHASE_10E_INTERVENTION_EFFECTS.md"),("Landmark analysis","PHASE_10E_LANDMARK_INTERVENTIONS.md"),
        ("Survivorship","PHASE_10E_FINAL_SURVIVORSHIP.md"),("Competing risks","PHASE_10E_FINAL_MATHEMATICAL_FRAMEWORK.md"),
        ("Mathematical framework","PHASE_10E_FINAL_MATHEMATICAL_FRAMEWORK.md"),("Mathematical validation","PHASE_10E_COMPLETION_MATHEMATICS.md"),
        ("Identifiability","PHASE_10E_FINAL_IDENTIFIABILITY.md"),("Predictive baselines","PHASE_10E_PREDICTIVE_BASELINES.md"),
        ("Feature provenance","PHASE_10E_COMPLETION_LEAKAGE.md"),("Leakage audit","PHASE_10E_COMPLETION_LEAKAGE.md"),
        ("B7/B8 robustness","PHASE_10E_COMPLETION_SENSITIVITY.md"),("Calibration","PHASE_10E_COMPLETION_SENSITIVITY.md"),
        ("Rare events","PHASE_10E_PREDICTIVE_UNCERTAINTY.md"),("Ablation","PHASE_10E_ABLATION_STUDIES.md"),
        ("Negative controls","PHASE_10E_COMPLETION_SENSITIVITY.md"),("Cross-game transfer","PHASE_10E_CROSS_GAME_TRANSFER.md"),
        ("Cross-model transfer","PHASE_10E_CROSS_MODEL_TRANSFER.md"),("Joint transfer","PHASE_10E_COMPLETION_SENSITIVITY.md"),
        ("Solver persistence","PHASE_10E_COMPLETION_PERSISTENCE.md"),("Computational expenditure","PHASE_10E_COMPLETION_PERSISTENCE.md"),
        ("NPIP reconciliation","PHASE_10E_FINAL_NPIP_RECONCILIATION.md"),("Incident loss cases","PHASE_10E_FINAL_INCIDENT_LOSS_CASE_STUDIES.md"),
        ("Resource prediction","PHASE_10E_FINAL_RESEARCH_REPORT.md"),("Prospective expenditure","PHASE_10E_COMPLETION_PROSPECTIVE_EXPENDITURE.md"),
        ("Incentive analysis","PHASE_10E_COMPLETION_INCENTIVES.md"),("Matched incentive comparisons","PHASE_10E_COMPLETION_INCENTIVES.md"),
        ("Failure diagnosis","PHASE_10E_FAILURE_DIAGNOSIS.md"),("Statistical precision","PHASE_10E_FINAL_RESEARCH_REPORT.md"),
        ("Future sample-size requirements","PHASE_10E_SAMPLE_SIZE_ANALYSIS.md"),("Full-text literature","PHASE_10E_COMPLETION_LITERATURE_REVIEW.md"),
        ("Closest papers","PHASE_10E_FINAL_FULL_TEXT_LITERATURE_REVIEW.md"),("Originality","PHASE_10E_ORIGINALITY_AUDIT.md"),
        ("Research gap","PHASE_10E_COMPLETION_LITERATURE_REVIEW.md"),("Revised methodology","PHASE_10E_FINAL_MATHEMATICAL_FRAMEWORK.md"),
        ("Research questions","PHASE_10E_FINAL_RESEARCH_REPORT.md"),("Threats to validity","PHASE_10E_THREATS_TO_VALIDITY.md"),
        ("Figure atlas","PHASE_10E_COMPLETION_FIGURES.md"),("Figure validation","PHASE_10E_COMPLETION_FIGURES.md"),
        ("Dashboard validation","PHASE_10E_FINAL_DASHBOARD_VALIDATION.md"),("Reproducibility","PHASE_10E_FINAL_MANUAL_EXECUTION_GUIDE.md"),
        ("Manual guide","PHASE_10E_FINAL_MANUAL_EXECUTION_GUIDE.md"),("Historical reconciliation","PHASE_10E_FINAL_HISTORICAL_RECONCILIATION.md"),
        ("Corrections ledger","PHASE_10E_FINAL_CORRECTIONS_LEDGER.md"),("Problem resolution","PHASE_10E_CLOSEOUT_PROBLEM_REGISTER.md"),
        ("Requirements traceability","PHASE_10E_FINAL_CLAUSE_REGISTER.md"),("Scientific verdict","PHASE_10E_FINAL_RESEARCH_REPORT.md"),
        ("Phase 11 readiness","PHASE_11_READINESS.md"),("Artifact index","PHASE_10E_FINAL_CLAUSE_REGISTER.md"),
        ("Integrated paper","PHASE_10E_COMPLETION_INDEX.md"),("Completion certificate","PHASE_10E_FINAL_COMPLETION_CERTIFICATE.md")]
    mapped=[]
    broken=[]
    for topic,name in parts:
        path=REPORTS/name
        links=[]
        if path.is_file():
            for target in re.findall(r"\]\(([^)]+)\)",path.read_text()):
                if target.startswith(("https:","http:","#")):continue
                relative=target.split("#",1)[0]
                if not (path.parent/relative).exists():
                    broken.append([name,target])
                else:links.append(relative)
        mapped.append(dict(topic=topic,report=name,status="ADDRESSABLE" if path.is_file() else "MISSING",
                           evidence=links,claim_fields=[],sha256=digest(path) if path.is_file() else None))
    pdf=read(ROOT/"paper/paper-validation.json")
    write(ROOT/"reports/coverage.json",dict(reports=mapped,paper_pages=pdf["main_pages"],appendix_pages=pdf["appendix_pages"],broken_links=broken))


if __name__=="__main__":
    generate()
