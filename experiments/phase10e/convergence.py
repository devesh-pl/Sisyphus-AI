"""Run the corrected sensitivity analysis on frozen Phase 10E observations."""
import argparse
import csv
import fcntl
import json
from pathlib import Path
import sys
import time

from experiments.phase10e import completion_sensitivity
from experiments.phase10e.completion import ROOT, stage_sources
from experiments.phase10e.convergence_fit import fit
from experiments.phase10e.closeout_verify import read, write
from experiments.phase10e.design import digest
from experiments.phase10e.final_offline import FINAL, audit, deny_runtime
from experiments.phase10e.store import resource_reason, resource_snapshot


def execute(clean=False):
    sys.addaudithook(deny_runtime)
    grant = read(ROOT/"authorization-v3.json")
    old = ROOT/"authorization-v2.json"
    if not (grant["previous"] == digest(old) and grant["scope"] == "offline-analysis-only"
            and grant["inference"] is False and grant["deadline"]-grant["start"] == 36000
            and grant["storage_ceiling"] == 12000000000 and grant["minimum_free"] == 8000000000
            and grant["start"] >= read(old)["deadline"]):
        raise ValueError("Invalid offline grant")
    last = -float("inf")
    def guard():
        nonlocal last
        if not grant["start"] <= time.time() < grant["deadline"] or (ROOT/"pause.json").exists():
            raise InterruptedError("Offline window ended or paused")
        if time.monotonic() - last >= 30:
            if resource_reason(resource_snapshot()):
                raise InterruptedError("Offline storage limit")
            last = time.monotonic()
    dest = ROOT/"convergence"
    if clean:
        dest = dest/"clean"
    def guarded_fit(x,y,z,penalty,pos):
        predictions, diagnostic = fit(x,y,z,penalty,pos,guard=guard)
        _, historical = completion_sensitivity.fitted(x,y,z,penalty,pos,diagnostic=True)
        return predictions, diagnostic | {"historical":historical}

    with (ROOT/"worker.lock").open("a") as lock:
        fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
        guard()
        expected = read(FINAL/"audit/input.json")
        if read(ROOT/"convergence/before.json") != expected or audit() != expected:
            raise ValueError("Frozen evidence differs")
        sources = stage_sources("sensitivity")
        for path in (Path(__file__),Path(__file__).with_name("convergence_fit.py")):
            sources[path.name] = digest(path)
        result = completion_sensitivity.run(dest, guard, sources, estimator=guarded_fit)
        historical = read(ROOT/"sensitivity/result.json")["scenarios"]
        if historical.keys() != result["scenarios"].keys():
            raise ValueError("Changed scenario membership")
        fits = []
        rows = []
        for name, current in result["scenarios"].items():
            previous = historical[name]
            if (current["settings"],current["n"],current["events"]) != (previous["settings"],previous["n"],previous["events"]):
                raise ValueError("Changed population: "+name)
            for fold in current["folds"]:
                fits.extend(fold.get("fit_diagnostics",[]))
            row = {"scenario":name,"observations":current["n"],"events":current["events"]}
            for metric in ("brier","log_loss"):
                for version,entry in (("historical",previous),("converged",current)):
                    row[version+"_"+metric] = entry["paired"][metric]["decision"] if entry["paired"] else None
            for version, entry in (("historical",previous),("converged",current)):
                for baseline in ("B7","B8"):
                    for metric in ("brier","log_loss","average_precision","calibration_intercept","calibration_slope"):
                        row[f"{version}_{baseline}_{metric}"] = entry[baseline][metric] if entry[baseline] else None
                for metric in ("brier","log_loss"):
                    for index, bound in enumerate(("lower","upper")):
                        row[f"{version}_{metric}_{bound}"] = entry["paired"][metric]["decision_ci"][index] if entry["paired"] else None
            rows.append(row)
        if not fits or not all(f["converged"] for f in fits):
            raise ValueError("Incomplete fitting")
        write(dest/"scenario-results.json",result)
        write(dest/"fit-diagnostics.json",fits)
        tmp = dest/"historical-comparison.csv.tmp"
        with tmp.open("w",newline="") as stream:
            writer = csv.DictWriter(stream,fieldnames=list(rows[0]))
            writer.writeheader()
            writer.writerows(rows)
        tmp.replace(dest/"historical-comparison.csv")
        write(dest/"convergence-summary.json",dict(scenarios=len(rows),fits=len(fits),
            max_residual=max(f["final_gradient_linf"] for f in fits),sources=sources,
            absent_class_fits=sum(bool(f["absent_causes"]) for f in fits)))
        from experiments.phase10e import closeout_predict
        baseline_dir = dest/"prediction"
        def baseline_fit(x,y,z,penalty,pos):
            return fit(x,y,z,penalty,pos,guard=guard)
        closeout_predict.run(force=True,destination=baseline_dir,estimator=baseline_fit,
                             deadline=grant["deadline"],guard=guard)
        after = audit()
        if after != expected:
            raise ValueError("Frozen evidence changed")
        write(dest/"after.json",after)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--clean",action="store_true")
    execute(parser.parse_args().clean)
