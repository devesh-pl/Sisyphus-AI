"""Versioned offline-only completion pipeline with content-addressed checkpoints."""
import argparse
import fcntl
from pathlib import Path
import sys
import time

from experiments.phase10e.closeout_verify import read, write
from experiments.phase10e.design import digest
from experiments.phase10e.final_offline import FINAL, audit, deny_runtime
from experiments.phase10e.store import resource_reason, resource_snapshot

ROOT = FINAL / "completion"


def budget():
    grant=read(ROOT/"authorization-v1.json")
    if (grant["inference"] is not False or grant["deadline"]-grant["start"]!=36000
            or grant["previous"]!=digest(FINAL/"audit/authorization.json")):
        raise ValueError("Offline grant lineage or duration changed")
    if not grant["start"]<=time.time()<grant["deadline"] or resource_reason(resource_snapshot()):
        raise InterruptedError("Offline workload is outside its resources or authorized window")
    return grant["deadline"]


def run(stages, clean=False):
    sys.addaudithook(deny_runtime)
    from experiments.phase10e import completion_analysis, completion_sensitivity
    from experiments.phase10e import completion_math, completion_leakage
    from experiments.phase10e import closeout_verify as cv
    out=ROOT/"clean" if clean else ROOT
    handlers={
        "verify":lambda _: verify(cv,out),
        "math":lambda _: completion_math.boundaries(),
        "leakage":lambda _: completion_leakage.inspect(),
        "sensitivity":lambda dest: completion_sensitivity.run(dest,budget),
        "persistence":lambda _: completion_analysis.persistence(),
        "incentives":lambda _: completion_analysis.incentives(),
        "feedback":lambda _: completion_analysis.feedback(),
    }
    budget()
    with (ROOT/"worker.lock").open("a") as lock:
        fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
        before=audit()
        previous=read(FINAL/"audit/input.json")
        if before!=previous:
            raise ValueError("Original evidence or historical inference counters changed")
        lineage=digest(FINAL/"audit/input.json")
        version={m.__name__:digest(Path(m.__file__))
                 for m in (completion_analysis,completion_sensitivity,completion_math,completion_leakage,cv)}
        for stage in stages:
            budget()
            if (ROOT/"pause.json").exists():
                raise InterruptedError("Offline pause requested")
            result=out/stage/"result.json"
            seal=out/stage/"seal.json"
            if result.exists() and seal.exists() and read(seal)==dict(lineage=lineage,version=version,sha256=digest(result)):
                continue
            write(out/"progress.json",dict(stage=stage,started=time.time(),status="RUNNING"))
            write(result,handlers[stage](out/stage))
            write(seal,dict(lineage=lineage,version=version,sha256=digest(result)))
        after=audit()
        if before!=after:
            raise ValueError("Evidence modified or inference attempted during offline execution")
        write(out/"integrity.json",dict(input_sha256=lineage,files=len(after["files"]),original_dispatches=143120,
              historical_closeout_dispatches=after["closeout_dispatches"],new_dispatches=0,resources=resource_snapshot()))
        write(out/"progress.json",dict(stages=stages,ended=time.time(),status="FINISHED"))
        if clean:
            equal={stage:read(ROOT/stage/"result.json")==read(out/stage/"result.json") for stage in stages}
            write(ROOT/"reproduction.json",equal)
            if not all(equal.values()):
                raise ValueError("Independent output disagrees")


def verify(module,out):
    module.VERIFY=out/"verification"
    report=module.verify(deadline=budget())
    if report["validated"]!=3780 or report["invalid"] or report["unexpected"]:
        raise ValueError("Independent replay failed")
    return {k:v for k,v in report.items() if k!="attempt"}


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("stage",choices=["all","verify","math","leakage","sensitivity","persistence","incentives","feedback","status"])
    p.add_argument("--clean",action="store_true")
    a=p.parse_args()
    if a.stage=="status":
        print(read(ROOT/"progress.json"))
    else:
        run(["verify","math","leakage","persistence","incentives","feedback","sensitivity"] if a.stage=="all" else [a.stage],a.clean)
