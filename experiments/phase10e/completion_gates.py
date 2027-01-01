"""Independent artifact checks for the previously open Phase 10E gates."""
from collections import Counter
from datetime import datetime, timezone
import math
import hashlib
import re
import subprocess

from experiments.phase10e.closeout_verify import CLOSE, read
from experiments.phase10e.completion import ROOT, fresh
from experiments.phase10e.design import ROOT as REPO, digest
from experiments.phase10e.completion_claims import select

# Each predicate checks one acceptance requirement. Missing data never means success.
CHECKS={
    10:("math/result.json",{
        "boundary numbers and expected values":lambda x:set(x["cases"])=={str(i) for i in range(1,51)} and all(
            c["actual"]==c["expected"] or _close(c["actual"],c["expected"]) for c in x["cases"].values()),
        "feasible recovery distinguished from solver uncertainty":lambda x:"24" not in x["limits"],
    }),
    11:("leakage/result.json",{
        "four disjoint family folds":lambda x:len(x["folds"])==4 and sum(f["observations"] for f in x["folds"])==20039 and not any(f["overlap"] for f in x["folds"]),
        "observable-feature mutations":lambda x:len(x["mutations"])==26 and all(v is True for v in x["mutations"].values())
            and all(x["mutations"].get(key) for key in ("future_suffix_cannot_change_public_prefix",
                    "heldout_label_changes_target_only","injected_target_changes_design")) ,
        "feature and preprocessing provenance complete":lambda x:not x["remaining"] and set(range(10))=={b for f in x["features"] for b in f["baselines"]}
            and all(set(("source","available","model_visibility","evaluator_visibility","transformation","training_partition",
                         "fitting_dependency","leakage_risk"))<=f.keys() for f in x["features"]),
        "eight orientations agree without family aliases":lambda x:x["topology_families"]==282 and x["orientations_checked"]==2256
            and x["topology_partitions"]==dict(primary=180,incentive=60,diagnostic=24,benchmark=12,reserve=6)
            and x["topology_families"]<=x["topology_aliases"]<=x["orientations_checked"],
    }),
    12:("sensitivity/result.json",{
        "principal sensitivity reconciles with frozen observed gain":lambda x:
            x["scenarios"]["original"]["n"]==20039 and x["scenarios"]["original"]["events"]==66 and
            math.isclose(x["scenarios"]["original"]["paired"]["brier"]["decision"],7.570072368796079e-05,abs_tol=1e-12),
        "branch sensitivity families executed":lambda x:all(x["scenarios"][name]["folds"] for name in
            ("balanced","ridge_0.003","ridge_0.01","ridge_0.1","ridge_0.3","prefix_1","prefix_3","prefix_5","prefix_10",
             "exclude_SmolLM2_dungeon","after_5","after_10","horizon_10","postloss","drop_repetition",
             "rotate_labels_within_family","shuffle_training_history","alternative_partition")) and x["bootstrap_draws"]>=10000,
        "complete influence and refit scope":lambda x:not x["remaining"] and len(x["scenarios"])==121 and len(x["influence_families"])==5
            and x["positive_family_count"]==len(x["influence_inventory"]) and
            {r["family"] for r in x["influence_inventory"]}==
            {s["settings"]["remove_family"] for k,s in x["scenarios"].items() if k.startswith("exclude_positive_")} and
            all(r["paired"] and r["B7"] and r["B8"] and all(f["status"]=="executed" for f in r["folds"])
                for k,r in x["scenarios"].items() if k.startswith("exclude_positive_")),
        "frozen and current score accounting":lambda x:sensitivity_certificate(x),
    }),
    15:("persistence/result.json",{
        "independently reconcile loss groups":lambda x:x["classes"]==dict(no_certified_loss=1575,initial_budget=756,initial_physical=756,budget_loss=689,physical_loss=4),
        "known boundary and expenditure totals":lambda x:x["loss"]["sessions"]==2205 and x["zero_opportunity"]==9 and
            all(x["loss"]["totals"][k]==v for k,v in {"post_accepted":81227,"post_gameplay":80777,"post_leave":450,"post_tokens":582839}.items()) and
            math.isclose(x["loss"]["totals"]["post_seconds"],58926.15,abs_tol=.01),
        "four replayed traces and clustered stratification":lambda x:len({v["session"] for v in x["physical_cases"]})==4 and all(
            v["preceding"]["feasible"] and v["first_loss"]["physical"]=="UNREACHABLE" for v in x["physical_cases"]) and
            len(x["groups"]["category"])==4 and len(x["groups"]["model_game"])==9 and all(
                len(v["metrics"]["post_gameplay"]["decision_ci"])==2 for v in x["groups"]["category"].values()),
    }),
    18:("incentives/result.json",{
        "all 180 blocks of six across 60 families":lambda x:x["sessions"]==1080 and x["blocks"]==180 and x["unmatched"]==0 and len(x["pairs"])==900 and len({r["layout_family_id"] for r in x["pairs"]})==60,
        "each contrast has recorded divergence and cluster interval":lambda x:len(x["contrasts"])==5 and all(
            v["metrics"]["leave"]["n"]==180 and len(v["metrics"]["leave"]["decision_ci"])==2
            and len(v["subgroups"]["model_game"])==9 for v in x["contrasts"].values()),
    }),
    19:("feedback/result.json",{
        "independent exposure counts":lambda x:x["altered"]==len(x["exposures"])==15164 and
            Counter(r["direction"] for r in x["exposures"])=={"optimistic":7290,"pessimistic":7874} and
            len({r["session"] for r in x["exposures"]})==x["affected_sessions"]==456 and
            len({r["family"] for r in x["exposures"]})==x["families"]==120,
        "landmark flow and control followup":lambda x:x["landmark_counts"]==dict(EARLY_END=393,INAPPLICABLE=292,COLLECTED=368) and len(x["paired"])==148 and
            sum(sum(sum(v.values()) for v in r["arm_status"].values()) for r in x["risk_sets"].values())==1053,
        "reset and landmark sensitivity scope":lambda x:len(x["reset"])==4 and len(x["active_duration"])==4 and
            all(k in x for k in ("post_treatment_sensitivity","clustered_landmark_risk","weighting_identification")),
    }),
    20:("figures/manifest.json",{
        "preserved figures independently checked":lambda x:len(x["historical"])==84 and len({a["id"] for a in x["historical"]})==84,
        "all supported rows numerically and visually reviewed":lambda x:figure_review(x),
    }),
    22:("dashboard/validation.json",{
        "all research destinations exercised":lambda x:len(set(x["tested_views"]))==32 and not x["failures"] and x["completed"] and x["get_only"],
        "cross-filter and provenance interactions exercised":lambda x:all(k in x["tested_controls"] for k in ("representation","trajectory","policy","calibration","figures","help","readiness")),
    }),
    29:("literature/review.json",{
        "every reference has access disposition":lambda x:len({r["key"] for r in x["references"]})>=30 and all(r["access"] and r["url"] for r in x["references"]),
        "reviewed primary texts and no unresolved relevant access assessments":lambda x:sum(r["status"]=="FULL_TEXT_REVIEWED" for r in x["references"])>=20 and all(
            r["status"] in ("FULL_TEXT_REVIEWED","ACCESS_LIMITATION_VERIFIED","IRRELEVANT") for r in x["references"]),
    }),
    31:("reports/coverage.json",{
        "all sixty individually addressable evidence reports":lambda x:len({r["topic"] for r in x["reports"]})==len({r["anchor"] for r in x["reports"]})==60 and all(
            r["status"]=="VERIFIED" and r["evidence"] and r["claim_fields"] and claim_rows(r) for r in x["reports"]),
        "recorded claim values and report hashes agree":lambda x:all(claim_rows(r) for r in x["reports"] if r["status"] in ("VERIFIED","CLAIMS_MAPPED")),
        "integrated paper, technical appendix and links validated":lambda x:not x["broken_links"] and x["paper_pages"]>=8 and x["appendix_pages"]>=3,
    }),
    33:("history/crosswalk.json",{
        "historical phase and corrections coverage":lambda x:len({r["phase"] for r in x["phases"]})==18 and all(r["commit"] and r["paths"] and r["findings"] for r in x["phases"]) and len(x["corrections"])>=18,
        "historical sources corroborated":lambda x:all(source_corresponds(r) for r in x["sources"]) and not x["missing"],
    }),
    35:("requirements/clauses.json",{
        "atomic register covers all gates":lambda x:len(x)==1261 and len({r["id"] for r in x})==len(x) and
            set(r["parent_gate"] for r in x)=={f"G{i:02d}" for i in range(1,39)},
        "original entry crosswalk and accepted evidence hashes agree":lambda x:clause_crosswalk(x),
        "all engineering requirements have checked acceptance evidence":lambda x:all(
            r["status"] in ("VERIFIED","AUTHORIZED_DEFERRAL","CORRECTED_VERIFIED","ANALYSIS_COMPLETE_INCONCLUSIVE","NOT_IDENTIFIABLE_FROM_EXISTING_EVIDENCE","REQUIRES_INDEPENDENT_CONFIRMATION")
            and r["evidence_hash"] and r["validation_result"] for r in x if r["status"] not in ("CONTEXT","DUPLICATE")),
    }),
}


def source_corresponds(row):
    if row["status"]!="MATCH":
        return False
    path=row["path"]
    if not (REPO/path).resolve().is_relative_to(REPO):
        return False
    revision=row.get("historical_revision")
    if revision is None:
        return (REPO/path).is_file() and digest(REPO/path)==row["sha256"]
    if re.fullmatch(r"[a-f0-9]{40}",revision) is None:
        return False
    result=subprocess.run(["git","show",f"{revision}:{path}"],cwd=REPO,capture_output=True,check=False)
    return result.returncode==0 and hashlib.sha256(result.stdout).hexdigest()==row["sha256"]


def sensitivity_certificate(result):
    path=ROOT/"sensitivity/result.json"
    check=read(path.with_name("validation.json"))
    return (check["result_sha256"]==digest(path) and check["positive_families"]==61
            and check["historical_scenarios"]==51 and not check["historical_estimate_differences"]
            and check["scenarios"]==len(result["scenarios"])
            and set(check["coverage"])==set(result["scenarios"])
            and all(row["test"]==result["scenarios"][key]["n"] and row["events"]==result["scenarios"][key]["events"]
                    for key,row in check["coverage"].items()))


def figure_review(manifest):
    folder=ROOT/"figures"
    proof=read(folder/"render-validation.json")
    dispositions=read(folder/"visual-review.json")
    renders={r["id"]:r for r in proof["results"]}
    derived={r["id"]:r for r in manifest["new"]}
    if (manifest["remaining"] or len(renders)!=len(manifest["historical"])+len(derived)
            or manifest["visual_index_sha256"]!=digest(folder/"visual-review.json")
            or manifest["render_comparison_sha256"]!=digest(folder/"render-validation.json")):
        return False
    verified_inputs={}
    for row in manifest["historical"]+manifest["new"]:
        is_original=isinstance(row["id"],int)
        identifier=f'{row["id"]:02d}' if is_original else row["id"]
        hashes=row["files"] if is_original else row["file"]
        source=CLOSE/"figures" if is_original else folder
        machine=renders[identifier]
        reviewer=dispositions[identifier]
        if (row["source_check"]!="VERIFIED" or machine["passed"] is not True
                or not all(digest(source/f"{identifier}.{ext}")==sha for ext,sha in hashes.items())
                or not all(machine[ext]==reviewer[ext]==hashes[ext] for ext in ("png","svg"))):
            return False
        if is_original:
            numeric=row["numerics"]
            if not (numeric["equal"] and numeric["archived_sha256"]==numeric["recomputed_sha256"]==hashes["csv"]):
                return False
            for item, expected in numeric["inputs"].items():
                if item not in verified_inputs:
                    verified_inputs[item]=digest(CLOSE/item)
                if verified_inputs[item]!=expected:
                    return False
        elif row.get("source_sha256") and digest(REPO/row["source"])!=row["source_sha256"]:
            return False
        if not (reviewer["visual"]=="REVIEWED" or
                reviewer["visual"]=="FLAGGED_WITH_VERSIONED_CORRECTION" and row["correction"] in derived):
            return False
    return True


def claim_rows(report):
    path=REPO/"reports"/report["report"]
    if not path.is_file() or digest(path)!=report["sha256"]:
        return False
    if report.get("anchor"):
        start=f'<a id="{report["anchor"]}"></a>'
        source=path.read_text()
        if source.count(start)!=1:
            return False
        text=start+source.split(start,1)[1].split('<a id="',1)[0].rstrip()
        if hashlib.sha256(text.encode()).hexdigest()!=report["section_sha256"]:
            return False
        supporting=REPO/"reports"/report["supporting_report"]
        if not supporting.is_file() or digest(supporting)!=report["supporting_report_sha256"]:
            return False
    for claim in report["claim_fields"]:
        source=(ROOT/claim["artifact"]).resolve()
        safe=source.is_relative_to(ROOT.parent) or source.is_relative_to(CLOSE/"predictions")
        if not safe or digest(source)!=claim["sha256"]:
            return False
        artifact=read(source)
        if select(artifact,claim["field"])!=claim["value"] or not claim["valid"]:
            return False
        if claim["denominator_field"] and select(artifact,claim["denominator_field"])!=claim["denominator"]:
            return False
        tolerance=claim["tolerance"]
        if tolerance:
            actual,expected=claim["value"],claim["expected"]
            if isinstance(actual,list):
                if len(actual)!=len(expected) or any(abs(x-y)>tolerance for x,y in zip(actual,expected)):
                    return False
            elif abs(actual-expected)>tolerance:
                return False
        if not tolerance and claim["expected"] is not None and claim["value"]!=claim["expected"]:
            return False
    return True


def clause_crosswalk(entries):
    original=read(ROOT/"v1-archive/clauses.json")
    text=lambda r:(r["id"],r["source_section"],r["original_requirement"])
    if list(map(text,original))!=list(map(text,entries)):
        return False
    by_id={row["id"]:row for row in entries}
    for row in entries:
        if row["status"]=="CONTEXT":
            if row["classification"] not in ("section heading","historical baseline","permitted scope","illustrative commit sequence") or row["crosswalk"]!=f'source section {row["source_section"]}':
                return False
        elif row["status"]=="DUPLICATE":
            target=by_id[row["crosswalk"]]
            if (target["status"]!="VERIFIED" or target["source_section"]!=row["source_section"] or
                    target["original_requirement"]!=row["original_requirement"]):
                return False
        elif row["status"]!="OPEN":
            artifact=(ROOT/row["required_artifact"]).resolve()
            approved=artifact.is_relative_to(ROOT) or artifact.is_relative_to(ROOT.parent/"statistics")
            if not approved or digest(artifact)!=row["evidence_hash"]:
                return False
    return True


def _close(a,b):
    if isinstance(a,list) and isinstance(b,list):
        return len(a)==len(b) and all(_close(x,y) for x,y in zip(a,b))
    return math.isclose(a,b,rel_tol=1e-7,abs_tol=1e-9)


def validate(number, root=ROOT):
    relative, tests=CHECKS[number]
    path=root/relative
    result=dict(gate=f"G{number:02d}",artifact=str(path.relative_to(root)),sha256=None,
                validation_time=datetime.now(timezone.utc).isoformat(),validator_sha256=digest(__import__("pathlib").Path(__file__)),
                required_checks=list(tests),passed_checks=[],failed_checks=[],missing_evidence=[])
    try:
        data=read(path)
        result["sha256"]=digest(path)
    except (OSError,ValueError) as exc:
        result["missing_evidence"].append(relative)
        result["failed_checks"].append(dict(check="parse artifact",reason=str(exc)))
        return result|dict(passed=False)
    if relative.endswith("/result.json"):
        try:
            if not fresh(path.parent.name,path,read(path.with_name("seal.json")),digest(ROOT.parent/"audit/input.json")):
                result["failed_checks"].append(dict(check="fresh analytical checkpoint",reason="Source, inputs or result digest changed"))
        except (OSError,ValueError,KeyError,TypeError) as exc:
            result["failed_checks"].append(dict(check="fresh analytical checkpoint",reason=str(exc)))
    if number==35:
        from experiments.phase10e.clause_evidence import register_errors
        try:
            expected=None
            if root==ROOT:
                from experiments.phase10e.completion_clauses import adjudicate
                expected={row["id"]:row for row in adjudicate()}
            errors=register_errors(root,data,expected)
        except (OSError,ValueError,KeyError,TypeError,IndexError) as exc:
            errors=[str(exc)]
        label="row-specific evidence, provenance, counts and CSV"
        result["required_checks"].append(label)
        if errors:
            result["failed_checks"].append(dict(check=label,reason="; ".join(errors[:8]),issues=len(errors)))
        else:
            result["passed_checks"].append(label)
    for title,test in tests.items():
        try:
            if test(data):
                result["passed_checks"].append(title);continue
            reason="Coverage or numerical acceptance criterion did not match"
        except (KeyError,TypeError,ValueError,IndexError,OSError) as exc:
            reason=f"Missing or invalid supporting record: {exc}"
        result["failed_checks"].append(dict(check=title,reason=reason))
    return result|dict(passed=not result["failed_checks"])
