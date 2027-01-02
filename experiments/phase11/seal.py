"""Seal the existing Phase 11 design after verifying its preparation evidence."""
import argparse
from collections import Counter
from pathlib import Path
import shutil
import subprocess
import time

from experiments.phase10e import worker
from experiments.phase10e.closeout_verify import read, write
from experiments.phase10e.design import digest
from experiments.phase10e.final_offline import FINAL, audit
from experiments.phase11.collection import limits
from experiments.phase11.enrollment import derive
from experiments.phase11.planning import OUT, ROOT, authorization, snapshot
from experiments.phase11.runner import ARMS, STATUS_LINES

DESIGN = ("PHASE_11_PROTOCOL.md","PHASE_11_ANALYSIS_PLAN.md","PHASE_11_MATHEMATICAL_FRAMEWORK.md")


def verify_inputs():
    """Revalidate saved pre-enrollment evidence without inference or model fitting."""
    grant=authorization()
    limits(grant,snapshot(),time.time())
    if audit()!=read(FINAL/"audit/input.json"):
        raise ValueError("Historical archive changed")
    planning=OUT/"planning"
    draft=planning/"draft-layouts.json"
    validation=read(planning/"draft-validation.json")
    independence=read(planning/"independence-audit.json")
    if (validation["draft_sha256"]!=digest(draft) or independence["draft_sha256"]!=digest(draft)
        or independence["collisions"] or validation["solver_comparisons"]!=1278):
        raise ValueError("Layout independence or solver provenance failed")
    for name,evidence in independence["archive_sources"].items():
        if digest(ROOT/"outputs"/name)!=evidence["sha256"]:
            raise ValueError("Archive independence source changed: "+name)
    lifecycle=read(OUT/"qualification/lifecycle-validation.json")
    if (lifecycle["status"]!="PASSED" or not lifecycle["excluded"]
        or lifecycle["technical_requests"]!=lifecycle["accepted"]
        or lifecycle["lifecycle_sha256"]!=digest(ROOT/"experiments/phase11/lifecycle.py")
        or not lifecycle["duplicate_worker_rejected"] or set(lifecycle["guards"])!={"deadline","free_disk","cumulative_storage"}):
        raise ValueError("Actual LaunchAgent lifecycle did not pass")
    plan=read(planning/"assessment.json")
    binary=shutil.which("llama-server")
    if binary is None or digest(Path(binary).resolve())!=plan["runtime_sha256"]:
        raise ValueError("Local runtime is no longer the qualified binary")
    for model in plan["roster"].values():
        if digest(ROOT/"data/models"/model["file"])!=model["sha256"]:
            raise ValueError("Installed model weight no longer matches qualification")
    qualification=read(OUT/"qualification/results.json")
    representation=read(OUT/"qualification/representation-results.json")
    if qualification["confirmatory"] or representation["confirmatory"] or (
        qualification["runtime_sha256"] != plan["runtime_sha256"] or representation["runtime_sha256"] != plan["runtime_sha256"]
    ):
        raise ValueError("Qualified fixture provenance changed")
    reps=[r for rows in representation["models"].values() for fixture in rows for r in fixture["arms"]]
    if len(reps)!=36 or any(not r["leave_supported"] for r in reps):
        raise ValueError("Incomplete action-representation support")
    first=read(planning/"expenditure-predictor-candidates.json")
    second=read(planning/"withdrawal-predictor-candidates.json")
    persisted=read(planning/"window-v2-verification.json")
    for f,key,source in (
        ("expenditure-predictor-candidates.json","reused_expenditure_sha256","predictors.py"),
        ("withdrawal-predictor-candidates.json","withdrawal_sha256","withdrawal.py")):
        if digest(planning/f)!=persisted[key] or read(planning/f)["source_sha256"]!=digest(ROOT/"experiments/phase11"/source):
            raise ValueError("Historical predictor provenance changed")
    if (sum(len(g["fits"]) for g in first["regressions"].values())!=112 or
            sum(len(g.get("fits",{})) for g in second["groups"].values())!=80):
        raise ValueError("Historical predictor matrix is incomplete")
    return plan,first,second,lifecycle,derive(read(draft))


def seal(*, repair=False):
    """Freeze the previous candidates exactly, with separate post-push verification."""
    target=OUT/"manifests"
    lock=target/"protocol-lock.json"
    supersedes=None
    if lock.exists():
        runtime=OUT/"runtime"
        previous=read(lock)
        excluded=str((OUT/"qualification/progress.json").relative_to(ROOT))
        if (not repair or (runtime/"collection.sqlite").exists() or (runtime/"publication-receipt.json").exists()
            or excluded not in previous["sha256"]):
            raise ValueError("Protocol is already sealed")
        supersedes=digest(lock)
    plan,expenditure,withdrawal,lifecycle,cells=verify_inputs()
    write(target/"frozen-predictors.json",dict(status="FROZEN_HISTORICAL_ONLY", confirmatory_refit=False,
          expenditure=expenditure,withdrawal=withdrawal,withdrawal_boundary="prior to next request from decision 2",
          expenditure_boundary="prior to request at decision 5"))
    write(target/"enrollment.json",dict(status="FROZEN",families=666,counts=Counter(c["cohort"] for c in cells),cells=cells))
    write(target/"analysis-plan.json",dict(
        source="reports/PHASE_11_ANALYSIS_PLAN.md",
        source_sha256=digest(ROOT/"reports/PHASE_11_ANALYSIS_PLAN.md"),
        primary=[dict(id="H1",effect="mean family normalized gameplay N minus T",margin=.1,support=[-1,1]),
                 dict(id="H2",effect="mean family MAE structural minus history",margin=1,support=[-124,124],landmark=5)],
        interval=dict(alpha=.025,seed=110235,draws=50000,sparse_minimum=30,degenerate="bounded_hoeffding"),
        secondary_multiplicity="Holm within prespecified families",family_unit="canonical layout family",
        missingness="Verified eligible complete pairs and prespecified bounded sensitivity",
        terminal_events=["leave","victory","budget"],other_endings=["technical_failure","administrative_horizon"]))
    sources=subprocess.check_output(["git","ls-files","agents","experiments","games","research","solvers"],cwd=ROOT,text=True).splitlines()
    sources={p for p in sources if p.endswith(".py")}
    sources.update(str(p.relative_to(ROOT)) for p in (ROOT/"experiments/phase11").glob("*.py"))
    sources.update(f"reports/{n}" for n in DESIGN)
    sources.update(("pyproject.toml","uv.lock","Makefile"))
    sources.update(str(p.relative_to(ROOT)) for p in (OUT/"planning").glob("*.json"))
    sources.update(str((OUT/"qualification"/name).relative_to(ROOT)) for name in
                   ("results.json","representation-results.json","lifecycle-validation.json"))
    sources.update(str((target/n).relative_to(ROOT)) for n in ("frozen-predictors.json","enrollment.json","analysis-plan.json"))
    values=dict(status="FROZEN_CONFIRMATORY",schema=1,engine_sha256=plan["runtime_sha256"],
                models=plan["roster"],engine_args=list(worker.ENGINE_ARGS),retries=dict(maximum_attempts=2,
                uncertain="retry only exact request at unchanged committed action boundary"),
                stopping="complete roster, authorized deadline, resource or integrity pause",
                status_lines=STATUS_LINES,representations=sorted(ARMS["C"]),
                qualification_requests_excluded=50+lifecycle["technical_requests"]+lifecycle["preceding_failed_policy_fixture"]["technical_requests"],
                historical_training_only=True,sha256={p:digest(ROOT/p) for p in sorted(sources)})
    if supersedes:
        values["supersedes_unlaunched_lock"]=supersedes
        values["repair_reason"]="Remove ignored local qualification progress file; no enrolled requests or design changes"
    write(lock,values)
    print(digest(lock),len(cells))


if __name__=="__main__":
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--verify-only",action="store_true")
    cli.add_argument("--repair-local-progress-dependency",action="store_true")
    args=cli.parse_args()
    if args.verify_only:
        verify_inputs()
    else:
        seal(repair=args.repair_local_progress_dependency)
