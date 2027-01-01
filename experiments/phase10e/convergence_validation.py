"""Verify numerical stationarity, scientific fields and independent recomputation."""
import math
from pathlib import Path

from experiments.phase10e.closeout_verify import read, write
from experiments.phase10e.completion import ROOT, stage_sources
from experiments.phase10e.design import digest


def scientific(value):
    if isinstance(value,dict):
        return {k:scientific(v) for k,v in value.items() if k!="seconds"}
    if isinstance(value,list):
        return [scientific(v) for v in value]
    return value


def check_fit(d):
    """Apply numerical and boundary checks independently of the optimizer's status."""
    return (d["converged"] is True and len(d["active_causes"]) >= 2
        and 0 <= d["final_gradient_linf"] <= 1e-7
        and math.isfinite(d["initial_objective"]) and math.isfinite(d["final_objective"])
        and d["final_objective"] <= d["initial_objective"] + 1e-13
        and d["function_evaluations"] >= d["iterations"] + 2
        and d["tolerance"] == 1e-7
        and d["status"]=="gradient tolerance met")


def verify(root=ROOT):
    folder=root/"convergence"
    clean=folder/"clean"
    historical=read(root/"sensitivity/result.json")["scenarios"]
    evidence=read(root.parent/"audit/input.json")
    if any(read(path)!=evidence for path in (folder/"before.json",folder/"after.json",clean/"after.json")):
        raise ValueError("Archive membership or file digests changed")
    version=stage_sources("sensitivity")
    for name in ("convergence","convergence_fit"):
        path=Path(__file__).with_name(name+".py")
        version[path.name]=digest(path)
    sources=read(folder/"convergence-summary.json")["sources"]
    if version!=sources:
        raise ValueError("Stale numerical implementation")
    outputs=("scenario-results.json","fit-diagnostics.json","prediction/principal.json","prediction/folds.json","convergence-summary.json")
    for file in outputs:
        if scientific(read(folder/file))!=scientific(read(clean/file)):
            raise ValueError("Independent recomputation differs: "+file)
    if (folder/"historical-comparison.csv").read_bytes()!=(clean/"historical-comparison.csv").read_bytes():
        raise ValueError("Changed comparative estimates")
    scenarios=read(folder/outputs[0])["scenarios"]
    diagnostics=read(folder/outputs[1])
    if historical.keys()!=scenarios.keys():
        raise ValueError("Missing or unexpected scenario")
    expected=set()
    for key,record in scenarios.items():
        old=historical[key]
        if (record["settings"],record["n"],record["events"])!=(old["settings"],old["n"],old["events"]):
            raise ValueError("Scenario population mismatch")
        for a,b in zip(record["folds"],old["folds"],strict=True):
            if any(a.get(k)!=b.get(k) for k in ("fold","status","train","test","positives","train_positives","test_families","train_families")):
                raise ValueError("Partition mismatch")
            if a["status"]=="executed" and record["settings"].get("control")!="null":
                for i,d in enumerate(a["fit_diagnostics"]):
                    if (not check_fit(d) or d["baseline"]!=7+i
                            or abs(d["historical"]["pre_update_gradient_linf"]-b["final_gradient_linf"][i])>1e-12
                            or d["final_objective"]>d["historical"]["final_objective"]+1e-12):
                        raise ValueError("Numerical audit failed: "+d["fit_id"])
                    expected.add(f"{key}/{a['fold']}/B{7+i}")
                if len(a["fit_diagnostics"])!=2:
                    raise ValueError("Incomplete fold")
    if expected!={d["fit_id"] for d in diagnostics} or len(expected)!=len(diagnostics) or not all(check_fit(d) for d in diagnostics):
        raise ValueError("Incomplete fit coverage")
    baseline=[d for f in read(folder/"prediction/folds.json").values() for d in f.get("fit_diagnostics",{}).values()]
    if not baseline or not all(check_fit(d) for d in baseline):
        raise ValueError("Baseline or transfer fit failed")
    return dict(scenarios=len(scenarios),sensitivity_fits=len(diagnostics),baseline_transfer_fits=len(baseline),
        comparison="Exact deterministic fields and CSV; wall-clock fit durations excluded",
        files={name:digest(folder/name) for name in outputs},frozen_files=len(evidence["files"]),
        worst_residual=max(d["final_gradient_linf"] for d in diagnostics+baseline))


if __name__=="__main__":
    write(ROOT/"convergence/validation.json",verify())
