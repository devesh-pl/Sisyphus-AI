"""Cross-check all sensitivity results against frozen support and historical refits."""
from collections import defaultdict
import math

from experiments.phase10e.closeout_verify import CLOSE, read, write
from experiments.phase10e.completion import ROOT
from experiments.phase10e.closure_window import check
from experiments.phase10e.design import digest
from experiments.phase10e.store import read_evidence


def validate():
    check()
    path=ROOT/"sensitivity/result.json"
    report=read(path)
    historical=read(ROOT/"v1-archive/sensitivity.json")["scenarios"]
    by_family=defaultdict(list)
    for i in range(4):
        for row in read_evidence(CLOSE/f"predictions/engaged-1-layout-{i}.json.gz")["records"]:
            by_family[row["family"]].append(row["y"])
    positives={k for k,v in by_family.items() if any(v)}
    executed={s["settings"]["remove_family"] for k,s in report["scenarios"].items() if k.startswith("exclude_positive_")}
    if positives!=executed:
        raise ValueError("Event-positive sensitivity scope differs from frozen predictions")
    coverage={}
    historical_deltas=[]
    for name,scenario in report["scenarios"].items():
        executed_folds=[f for f in scenario["folds"] if f["status"]=="executed"]
        decisions=sum(f["test"] for f in executed_folds)
        positives_count=sum(f["positives"] for f in executed_folds)
        if decisions!=scenario["n"] or positives_count!=scenario["events"]:
            raise ValueError(f"Fold accounting failed for {name}")
        if name in historical:
            old=historical[name]
            if (old["n"],old["events"])!=(scenario["n"],scenario["events"]):
                raise ValueError(f"Historical inclusion changed for {name}")
            if old["paired"] != scenario["paired"]:
                historical_deltas.append(name)
        if decisions==0:
            coverage[name]=dict(test=0,events=0,status="NOT_ESTIMABLE",folds=len(scenario["folds"]))
            continue
        for label in ("B7","B8"):
            for field in ("brier", "log_loss"):
                expected=sum(f["test"]*f[label][field] for f in executed_folds)/decisions
                if not math.isclose(scenario[label][field],expected,rel_tol=0,abs_tol=1e-12):
                    raise ValueError(f"Pooled {label} {field} differs from fold accounting for {name}")
            if scenario[label]["positive"]!=positives_count:
                raise ValueError(f"Positive counts differ for {name}")
        difference=scenario["B7"]["brier"]-scenario["B8"]["brier"]
        if not math.isclose(scenario["paired"]["brier"]["decision"],difference,rel_tol=0,abs_tol=1e-12):
            raise ValueError(f"Paired and marginal Brier differences disagree for {name}")
        gradients=[g for f in executed_folds for g in f["final_gradient_linf"]]
        coverage[name]=dict(test=decisions,events=positives_count,folds=len(executed_folds),
                            train_each_fold=[f["train"] for f in executed_folds],
                            gradient_linf_max=max(gradients),status="FIXED_ITERATION_COMPLETE",
                            exceeds_reference_tolerance=sum(g>1e-4 for g in gradients))
    write(path.with_name("validation.json"),dict(positive_families=len(positives),scenarios=len(coverage),coverage=coverage,
          result_sha256=digest(path),historical_scenarios=len(historical),historical_estimate_differences=historical_deltas,
          convergence_reference=1e-4,
          convergence_limit="The frozen fit uses 450 iterations. Residuals quantify numerical stationarity without claiming convergence of every fit.",
          comparison_tolerance=1e-12))


if __name__=="__main__":
    validate()
