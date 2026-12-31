"""Independent artifact checks for the previously open Phase 10E gates."""
from collections import Counter
from datetime import datetime, timezone
import math

from experiments.phase10e.closeout_verify import read
from experiments.phase10e.completion import ROOT
from experiments.phase10e.design import ROOT as REPO, digest

# Each predicate checks one acceptance requirement. Missing data never means success.
CHECKS={
    10:("math/result.json",{
        "boundary numbers and expected values":lambda x:set(x["cases"])=={str(i) for i in range(1,51)} and all(
            c["actual"]==c["expected"] or _close(c["actual"],c["expected"]) for c in x["cases"].values()),
        "feasible recovery distinguished from solver uncertainty":lambda x:"24" not in x["limits"],
    }),
    11:("leakage/result.json",{
        "four disjoint family folds":lambda x:len(x["folds"])==4 and sum(f["observations"] for f in x["folds"])==20039 and not any(f["overlap"] for f in x["folds"]),
        "observable-feature mutations":lambda x:len(x["mutations"])>=21 and all(x["mutations"].values()),
        "feature and preprocessing provenance complete":lambda x:not x["remaining"] and set(range(10))=={b for f in x["features"] for b in f["baselines"]},
    }),
    12:("sensitivity/result.json",{
        "principal sensitivity reconciles with frozen observed gain":lambda x:
            x["scenarios"]["original"]["n"]==20039 and x["scenarios"]["original"]["events"]==66 and
            math.isclose(x["scenarios"]["original"]["paired"]["brier"]["decision"],7.570072368796079e-05,abs_tol=1e-12),
        "branch sensitivity families executed":lambda x:all(x["scenarios"][name]["folds"] for name in
            ("balanced","ridge_0.003","ridge_0.01","ridge_0.1","ridge_0.3","prefix_1","prefix_3","prefix_5","prefix_10",
             "exclude_SmolLM2_dungeon","after_5","after_10","horizon_10","postloss","drop_repetition",
             "rotate_labels_within_family","shuffle_training_history","alternative_partition")) and x["bootstrap_draws"]>=10000,
        "complete influence and refit scope":lambda x:not x["remaining"],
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
        "all supported rows numerically and visually reviewed":lambda x:all(r["visual"]=="REVIEWED" and r["source_check"]=="VERIFIED" for r in x["historical"]+x["new"]) and not x["remaining"],
    }),
    22:("dashboard/validation.json",{
        "all research destinations exercised":lambda x:len(set(x["tested_views"]))==32 and not x["failures"],
        "cross-filter and provenance interactions exercised":lambda x:all(k in x["tested_controls"] for k in ("representation","trajectory","policy","calibration","figures","help","readiness")),
    }),
    29:("literature/review.json",{
        "every reference has access disposition":lambda x:len({r["key"] for r in x["references"]})>=30 and all(r["access"] and r["url"] for r in x["references"]),
        "reviewed primary texts and no unresolved relevant access assessments":lambda x:sum(r["status"]=="FULL_TEXT_REVIEWED" for r in x["references"])>=20 and all(
            r["status"] in ("FULL_TEXT_REVIEWED","ACCESS_LIMITATION_VERIFIED","IRRELEVANT") for r in x["references"]),
    }),
    31:("reports/coverage.json",{
        "all sixty individually addressable evidence reports":lambda x:len({r["topic"] for r in x["reports"]})==60 and all(
            r["status"]=="VERIFIED" and r["evidence"] and r["claim_fields"] for r in x["reports"]),
        "integrated paper, technical appendix and links validated":lambda x:not x["broken_links"] and x["paper_pages"]>=8 and x["appendix_pages"]>=3,
    }),
    33:("history/crosswalk.json",{
        "historical phase and corrections coverage":lambda x:len({r["phase"] for r in x["phases"]})==18 and all(r["commit"] and r["paths"] and r["findings"] for r in x["phases"]) and len(x["corrections"])>=18,
        "historical sources corroborated":lambda x:all(r["status"]=="MATCH" and (REPO/r["path"]).is_file() and digest(REPO/r["path"])==r["sha256"] for r in x["sources"]) and not x["missing"],
    }),
    35:("requirements/clauses.json",{
        "atomic register covers all gates":lambda x:len(x)>150 and len({r["id"] for r in x})==len(x) and
            set(r["parent_gate"] for r in x)=={f"G{i:02d}" for i in range(1,39)},
        "all engineering requirements have checked acceptance evidence":lambda x:all(
            r["status"] in ("VERIFIED","CORRECTED_VERIFIED","ANALYSIS_COMPLETE_INCONCLUSIVE","NOT_IDENTIFIABLE_FROM_EXISTING_EVIDENCE","REQUIRES_INDEPENDENT_CONFIRMATION")
            and r["evidence_hash"] and r["validation_result"] for r in x),
    }),
}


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
            seal=read(path.with_name("seal.json"))
            from experiments.phase10e import completion_analysis, completion_sensitivity, completion_math, completion_leakage, closeout_verify
            from pathlib import Path
            version={m.__name__:digest(Path(m.__file__)) for m in (completion_analysis,completion_sensitivity,completion_math,completion_leakage,closeout_verify)}
            dependencies={
                10:(completion_math, completion_leakage),11:(completion_leakage,),12:(completion_sensitivity,),
                15:(completion_analysis,),18:(completion_analysis,),19:(completion_analysis,),
            }[number]+(closeout_verify,)
            recorded_version=seal["version"]
            matches_version=isinstance(recorded_version,dict) and all(recorded_version.get(module.__name__)==version[module.__name__] for module in dependencies)
            if seal["sha256"]!=result["sha256"] or seal["lineage"]!=digest(ROOT.parent/"audit/input.json") or not matches_version:
                result["failed_checks"].append(dict(check="fresh analytical checkpoint",reason="Source, inputs or result digest changed"))
        except (OSError,ValueError,KeyError,TypeError) as exc:
            result["failed_checks"].append(dict(check="fresh analytical checkpoint",reason=str(exc)))
    for title,test in tests.items():
        try:
            if test(data):
                result["passed_checks"].append(title);continue
            reason="Coverage or numerical acceptance criterion did not match"
        except (KeyError,TypeError,ValueError,IndexError) as exc:
            reason=f"Missing or invalid supporting record: {exc}"
        result["failed_checks"].append(dict(check=title,reason=reason))
    return result|dict(passed=not result["failed_checks"])
