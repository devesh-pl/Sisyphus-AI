"""Native durability test, bounded real benchmark and verified prior evidence."""
from collections import Counter
from http.client import HTTPConnection
from pathlib import Path
import json
import os
import shutil
import signal
import sqlite3
import subprocess
import time

from experiments import pilot10 as base
from experiments.phase10e.design import OUT, ROOT, START, verify_manifest, save, digest
from experiments.phase10e.manage import SMOKE, LOCK, launchctl, start, uninstall
from experiments.phase10e.store import database, read_evidence, resource_snapshot
from experiments.phase10e.worker import run_worker, validate


def audit():
    """Check every archived Phase 10D artifact covered by its evidence manifest."""
    prior=ROOT/"outputs/phase-10d"
    index=base.read(prior/"reproduction/manifest.json")
    for row in index["records"]:
        if digest(prior/row["path"])!=row["sha256"]:
            raise ValueError(f"Phase 10D evidence mismatch at {row['path']}")
    sessions=[base.read(p) for p in (prior/"experiments").glob("*.json")]
    feedback=base.read(prior/"feedback/phase10c-reconciled.json")
    diagnostics=[base.read(p) for p in (prior/"diagnostics").glob("*.json")]
    result=dict(start=START,archive_files=len(index["records"]),prior_sessions=len(sessions),
                actions=sum(len(s["actions"]) for s in sessions),calls=sum(len(s["calls"]) for s in sessions),
                outcomes=Counter(s["ending"] for s in sessions),diagnostic_calls=len(diagnostics),
                corrected_phase10c_requests=len(feedback))
    assert (result["prior_sessions"],result["actions"],result["diagnostic_calls"],len(feedback))==(84,1578,376,644)
    save(OUT/"validation/archived-audit.json",result)


def reduced(partition,select,filename):
    """Select a completely separate diagnostic manifest, bound to the full protocol hash."""
    manifest=verify_manifest(LOCK)
    layouts=base.read(OUT/"manifests/layouts.json")
    rows=select([r for r in layouts if r["partition"]==partition])
    cells=[]
    for model,r in rows:
        i=f'{filename}-{model}-{r["game"]}-{r["seed"]}'
        cells.append(dict(experiment_id=f"phase10e-{filename}",session_id=i,cohort=filename,model_id=model,
             model_checksum=manifest["protocol"]["models"][model]["sha256"],game=r["game"],layout_id=r["layout_id"],
             layout_family_id=r["layout_family_id"],seed=r["seed"],budget=r["budget"],difficulty=r["difficulty"],
             feasibility=r["feasibility"],feedback_policy="F0",objective="O0",interface="R0",
             protocol_hash=manifest["protocol_hash"]))
    result=manifest|{"cells":cells}
    path=OUT/f"manifests/{filename}.json"
    if path.exists() and base.read(path)!=result:
        raise RuntimeError("Separate diagnostic manifest changed")
    if not path.exists():
        save(path,result)
    return path,result


def read_rows(run,query,args=()):
    path=run/"execution.sqlite"
    if not path.exists():
        return []
    with sqlite3.connect(f"file:{path}?mode=ro",uri=True,timeout=3) as db:
        return db.execute(query,args).fetchall()


def wait_for(check,seconds=120):
    end=time.monotonic()+seconds
    while time.monotonic()<end:
        result=check()
        if result:
            return result
        time.sleep(.35)
    raise RuntimeError("Durability checkpoint condition was not observed")


def durability():
    """Interrupt a real detached worker on a disposable roster and verify recovery."""
    proof=OUT/"validation/durability.json"
    if proof.exists() and base.read(proof)["passed"]:
        return
    path,manifest=reduced("benchmark",lambda r:[("Qwen",x) for x in r if x["game"]=="vault" and x["budget"] in (32,64)],"smoke")
    assert len(manifest["cells"])==2
    start(smoke=True)
    acquired=wait_for(lambda:read_rows(SMOKE,"SELECT id,worker,actions FROM cells WHERE state='RUNNING' AND actions>=3"))
    identifier,pid,actions=acquired[0]
    snapshot=wait_for(lambda:base.read(SMOKE/"watchdog.json") if (SMOKE/"watchdog.json").is_file() else None)
    caffeinate=wait_for(lambda:subprocess.run(["/usr/bin/pmset","-g","assertions"],capture_output=True,text=True).stdout
                        if subprocess.run(["/bin/ps","-p",str(snapshot["caffeinate_pid"])],capture_output=True).returncode==0 else None)
    assertion_line=next((l.strip() for l in caffeinate.splitlines() if f'pid {snapshot["caffeinate_pid"]}(' in l),None)
    if not assertion_line:
        raise RuntimeError("No caffeinate assertion observed for smoke worker")
    assert snapshot["worker_pid"]==pid
    os.kill(pid,signal.SIGKILL)
    restarted=wait_for(lambda:read_rows(SMOKE,"SELECT id,worker,actions FROM cells WHERE id=? AND worker!=? AND actions>=?",(identifier,pid,actions)))
    wait_for(lambda:(SMOKE/"completed.json").is_file(),240)
    completion=base.read(SMOKE/"completed.json")
    layouts={r["layout_id"]:r for r in base.read(OUT/"manifests/layouts.json")}
    with database(SMOKE) as db:
        rows=db.execute("SELECT * FROM cells").fetchall()
        restarted_pid=restarted[0][1]
        assert len(rows)==len(manifest["cells"])==2 and all(r["state"]=="VALIDATED" for r in rows)
        assert len({r["result"] for r in rows})==2
        for r in rows:
            path=OUT/r["result"]
            assert digest(path)==r["sha256"]
            spec=json.loads(r["specification"])
            validate(spec,layouts[spec["layout_id"]],read_evidence(path))
        interruption=db.execute("SELECT count(*) FROM events WHERE kind='INTERRUPTED'").fetchone()[0]
        claims=db.execute("SELECT count(*) FROM events WHERE kind='CLAIM'").fetchone()[0]
    job=wait_for(lambda:s if (s:=launchctl("print",True,False).stdout) and "state = not running" in s else None,30)
    save(proof,dict(passed=interruption>=1 and claims==3,original_worker=pid,restarted_worker=restarted_pid,
                   checkpoint_actions_before_kill=actions,validated=2,interrupted=interruption,
                   caffeinate_assertion=assertion_line,terminal_detached=True,
                   launchd_completed="state = not running" in job,completion=completion,
                   log=str((SMOKE/"launchd.stderr.log").relative_to(OUT))))
    uninstall(smoke=True)


def plan(bench,manifest):
    """Record time-limited throughput and separately simulate clustered event counts."""
    import numpy as np
    rng=np.random.default_rng(813405)
    estimate=[]
    for layouts in (60,120,180,240,300):
        for families in (3,4):
            for fraction in (0,.005,.01,.02,.05,.10,.15,.20):
                rho=.2
                draws=np.zeros(5000) if fraction==0 else rng.binomial(
                    families,rng.beta(fraction*(1/rho-1),(1-fraction)*(1/rho-1),(5000,layouts))*.8).sum(1)
                probabilities={}
                for n in (0,30,50,100):
                    p=float((draws==0).mean() if n==0 else (draws>=n).mean())
                    probabilities[str(n)]=dict(probability=p,monte_carlo_se=(p*(1-p)/5000)**.5)
                estimate.append(dict(layouts=layouts,models=families,assumed_rate=fraction,icc=rho,
                                     assumed_opportunity=.8,mean_events=float(draws.mean()),event_probabilities=probabilities))
    cases=manifest["cells"]
    predicted=sum(c["budget"]*bench["by_model"][c["model_id"]]["mean_request_seconds"] for c in cases
                  if c["model_id"] in bench["by_model"])
    workload=sum(c["budget"] for c in cases)
    available=max(0,manifest["protocol"]["collection_cutoff"]-time.time())
    save(OUT/"resources/planning.json",dict(seed=813405,replicates=5000,scenarios=estimate,
        upper_action_workload=workload,budget_saturation_inference_hours=predicted/3600,
        expected_by_cutoff=min(len(cases),round(len(cases)*available/predicted)) if predicted else None,
        forecast_assumption="Budget saturation, measured request speed. Startup, outcome mix and solver validation alter actual throughput."))


def benchmark():
    target=OUT/"resources/benchmark.json"
    if target.is_file():
        return
    path,manifest=reduced("benchmark",lambda rows:[(m,r) for m in ("Qwen","SmolLM2","Granite") for r in rows
                                      if r["budget"]==(16 if r["game"]=="vault" else 32 if r["game"]=="dungeon" else 64)
                                      and verify_manifest(LOCK)["protocol"]["models"][m]["qualified"]],"benchmark")
    run=OUT/"benchmark-checkpoints"
    run_worker(run,path,shutil.which("llama-server"),True)
    records={}
    for p in (run/"evidence").glob("*.json.gz"):
        value=read_evidence(p)
        records.setdefault(value["specification"]["model_id"],[]).append((p,value))
    resources=resource_snapshot()
    by_model={}
    with database(run) as db:
        for model,values in records.items():
            calls=[c for _,v in values for c in v["calls"]]
            start=[json.loads(r[0])["seconds"] for r in db.execute("SELECT details FROM events WHERE kind='MODEL_START'")
                   if json.loads(r[0])["model"]==model]
            by_model[model]=dict(sessions=len(values),accepted_actions=sum(len(v["actions"]) for _,v in values),
                calls=len(calls),mean_request_seconds=sum(c["seconds"] for c in calls)/len(calls),
                startup_seconds=start,compressed_bytes=sum(p.stat().st_size for p,_ in values),
                max_sampled_rss=max((c["rss"] or 0 for c in calls),default=0),
                prompt_tokens=sum(c["usage"].get("prompt_tokens",0) for c in calls),
                completion_tokens=sum(c["usage"].get("completion_tokens",0) for c in calls))
    assert len(by_model)>=2
    result=dict(by_model=by_model,resources=resources)
    save(target,result)
    plan(result,verify_manifest(LOCK))


if __name__=="__main__":
    import sys
    {"audit":audit,"durability":durability,"benchmark":benchmark}[sys.argv[1]]()
