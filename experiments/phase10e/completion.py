"""Versioned offline-only completion pipeline with content-addressed checkpoints."""
import argparse
import ast
import fcntl
from pathlib import Path
import sys
import time

from experiments.phase10e.closeout_verify import read, write
from experiments.phase10e.design import ROOT as REPO, digest
from experiments.phase10e.final_offline import FINAL, audit, deny_runtime
from experiments.phase10e.store import resource_reason, resource_snapshot

ROOT = FINAL / "completion"


def active_grant(root):
    """Select the explicitly issued grant for the working namespace."""
    path = root/"authorization-v3.json"
    return path if path.is_file() else root/"authorization-v2.json"


def budget():
    prior=ROOT/"authorization-v1.json"
    old=read(prior)
    if old["previous"]!=digest(FINAL/"audit/authorization.json") or old["inference"] is not False:
        raise ValueError("Historical authorization lineage changed")
    grant=read(ROOT/"authorization-v2.json")
    if (grant["inference"] is not False or grant["deadline"]-grant["start"]!=36000
            or grant["scope"]!="offline-analysis-only" or grant["previous"]!=digest(prior)
            or grant["start"]<old["deadline"] or grant["storage_ceiling"]!=12000000000
            or grant["minimum_free"]!=8000000000):
        raise ValueError("Offline grant lineage, scope or duration changed")
    if (ROOT/"authorization-v3.json").exists():
        current = read(ROOT/"authorization-v3.json")
        if (current["previous"] != digest(ROOT/"authorization-v2.json")
                or current["start"] < grant["deadline"]
                or current["deadline"] - current["start"] != 36000
                or current["inference"] is not False
                or any(current[k] != grant[k] for k in ("scope","minimum_free","storage_ceiling"))):
            raise ValueError("Invalid third offline authorization")
        grant = current
    if (ROOT/"pause.json").exists():
        raise InterruptedError("Offline pause requested")
    if not grant["start"]<=time.time()<grant["deadline"] or resource_reason(resource_snapshot()):
        raise InterruptedError("Offline workload is outside its resources or authorized window")
    return grant["deadline"]


STAGES=("verify","math","leakage","persistence","incentives","feedback","sensitivity")


def stage_sources(stage):
    owner = {
        "verify": "closeout_verify", "math": "completion_math", "leakage": "completion_leakage",
        "persistence": "completion_analysis", "incentives": "completion_analysis",
        "feedback": "completion_analysis", "sensitivity": "completion_sensitivity",
    }[stage]
    pending = [f"experiments.phase10e.{name}" for name in (owner, "closeout_verify", "completion", "final_offline")]
    fingerprints = {}
    while pending:
        name = pending.pop()
        if name in fingerprints:
            continue
        module = REPO.joinpath(*name.split("."))
        path = module.with_suffix(".py")
        if not path.is_file():
            path = module/"__init__.py"
        if not path.is_file():
            continue
        fingerprints[name] = digest(path)
        # Orchestration imports every handler. Each stage binds only its own entry point.
        if name in ("experiments.phase10e.completion", "experiments.phase10e.final_offline"):
            continue
        for node in ast.walk(ast.parse(path.read_bytes())):
            if isinstance(node, ast.Import):
                pending.extend(alias.name for alias in node.names)
            elif isinstance(node, ast.ImportFrom):
                package = name.split(".") if path.name == "__init__.py" else name.split(".")[:-1]
                base = ".".join([*package[:len(package)-node.level+1], node.module or ""]).strip(".") if node.level else node.module
                if base:
                    pending.append(base)
                    pending.extend(f"{base}.{alias.name}" for alias in node.names)
    return dict(sorted(fingerprints.items()))


def fresh(stage,result,seal,lineage):
    expected=stage_sources(stage)
    recorded=seal.get("version")
    return (isinstance(recorded,dict) and all(recorded.get(k)==v for k,v in expected.items())
            and seal.get("lineage")==lineage and seal.get("sha256")==digest(result))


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
        "sensitivity":lambda dest: completion_sensitivity.run(dest, budget, stage_sources("sensitivity")),
        "persistence":lambda _: completion_analysis.persistence(),
        "incentives":lambda _: completion_analysis.incentives(),
        "feedback":lambda _: completion_analysis.feedback(),
    }
    budget()
    grant_start = read(active_grant(ROOT))["start"]
    with (ROOT/"worker.lock").open("a") as lock:
        fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
        before=audit()
        previous=read(FINAL/"audit/input.json")
        if before!=previous:
            raise ValueError("Original evidence or historical inference counters changed")
        lineage=digest(FINAL/"audit/input.json")
        for stage in stages:
            budget()
            result=out/stage/"result.json"
            seal=out/stage/"seal.json"
            version=stage_sources(stage)
            execution = out/stage/"execution.json"
            if result.exists() and seal.exists() and execution.exists() and fresh(stage,result,read(seal),lineage):
                record = read(execution)
                if record["started"] >= grant_start and record["namespace"] == ("clean" if clean else "working"):
                    continue
            started=time.time()
            write(out/"progress.json",dict(stage=stage,started=started,status="RUNNING"))
            write(result,handlers[stage](out/stage))
            write(seal,dict(lineage=lineage,version=version,sha256=digest(result)))
            write(execution,dict(started=started,finished=time.time(),namespace="clean" if clean else "working",stage=stage))
        after=audit()
        if before!=after:
            raise ValueError("Evidence modified or inference attempted during offline execution")
        write(out/"integrity.json",dict(input_sha256=lineage,files=len(after["files"]),original_dispatches=after["original"]["REQUEST_DISPATCHED"],
              historical_closeout_dispatches=after["closeout_dispatches"],new_dispatches=0,resources=resource_snapshot()))
        write(out/"progress.json",dict(stages=stages,ended=time.time(),status="FINISHED"))
        if clean:
            equal={stage:read(ROOT/stage/"result.json")==read(out/stage/"result.json") for stage in stages}
            write(ROOT/"reproduction.json",equal)
            write(ROOT/"reproduction-detail.json",dict(lineage=lineage,comparison="Exact parsed JSON equality",tolerance=0,stages={
                stage:dict(equal=equal[stage],working=digest(ROOT/stage/"result.json"),clean=digest(out/stage/"result.json"),
                           sources=stage_sources(stage),working_execution=read(ROOT/stage/"execution.json") if (ROOT/stage/"execution.json").is_file() else None,
                           clean_execution=read(out/stage/"execution.json") if (out/stage/"execution.json").is_file() else None)
                for stage in stages}))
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
        run(list(STAGES) if a.stage=="all" else [a.stage],a.clean)
