"""Inspect the authorized repository and capture a reproducible pre-publication inventory."""
from collections import Counter
import os
import subprocess
from pathlib import Path

from experiments.phase10e.completion import ROOT
from experiments.phase10e.closeout_verify import read, write
from experiments.phase10e.design import ROOT as REPO, digest
from experiments.phase10e.store import resource_snapshot


def command(*args):
    return subprocess.check_output(args, cwd=REPO, text=True).strip()


def inventory():
    base = read(ROOT/"authorization-v3.json")["starting_commit"]
    archive = read(ROOT/"convergence/before.json")
    tracked = command("git","ls-tree","-r","--name-only",base).splitlines()
    resources = resource_snapshot()
    groups = {
        "phase_reports":[p for p in tracked if p.startswith("reports/PHASE_10E")],
        "final_modules":[p for p in tracked if p.startswith("experiments/phase10e/final") and p.endswith(".py")],
        "closeout_modules":[p for p in tracked if p.startswith("experiments/phase10e/closeout") and p.endswith(".py")],
        "frontend_api":[p for p in tracked if p.startswith(("frontend/src/","backend/")) and p.endswith((".ts",".tsx",".py"))],
        "tests":[p for p in tracked if p.startswith("tests/") and "phase10e" in p],
        "dependencies":[p for p in tracked if p in ("pyproject.toml","uv.lock","frontend/package-lock.json")],
        "checkpoint_files":[str(p.relative_to(REPO)) for p in sorted((ROOT/"sensitivity/checkpoints").glob("*.json"))],
    }
    hashes={key:{p:digest(REPO/p) for p in names} for key,names in groups.items()}
    branch=command("git","branch","--show-current")
    url=command("git","remote","get-url","origin")
    live=command("git","ls-remote","origin","refs/heads/main").split()[0]
    identity=command("gh","api","user","--jq",".login")
    if (branch,url,live,identity)!=("main","https://github.com/devesh-pl/Sisyphus-AI.git",base,"devesh-pl"):
        raise ValueError("Unexpected branch, repository, revision or identity")
    jobs={}
    for label in ("com.sisyphusai.phase10e","com.sisyphusai.phase10e.closeout"):
        lines=command("launchctl","print",f"gui/{os.getuid()}/{label}").splitlines()
        jobs[label]=[s.strip() for s in lines if s.strip().startswith(("state =","last exit code ="))]
        if "state = not running" not in jobs[label]:
            raise ValueError(f"Active collection job {label}")
    inference=[line.strip() for line in command("ps","-axo","comm=").splitlines() if Path(line.strip()).name in ("llama-server","llama-cli","ollama")]
    if inference:
        raise ValueError("Inference process present")
    record=dict(branch=branch,head=command("git","rev-parse","HEAD"),remote=url,remote_head=live,
        identity=identity,porcelain=command("git","status","--porcelain=v1","-uall").splitlines(),
        archive_files=len(archive["files"]),archive_sha256=digest(ROOT/"convergence/before.json"),
        checkpoints=len(groups["checkpoint_files"]),hashes=hashes,resources=resources,
        baseline_sha256=digest(REPO/"outputs/phase-10e/manifests/resource-baseline.json"),
        jobs=jobs,inference_processes=inference)
    write(ROOT/"convergence/inventory.json",record)
    rows=read(ROOT/"requirements/worklist.json")["entries"]
    pending=[r for r in rows if r["status"]=="OPEN"]
    write(ROOT/"convergence/execution-queue.json",dict(base=base,
        source_sha256=digest(ROOT/"requirements/worklist.json"),
        by_gate=dict(Counter(r["gate"] for r in pending)),entries=pending))


if __name__=="__main__":
    inventory()
