"""Authorized continuation using the unchanged Phase 10E inference and evidence code."""
import argparse
import fcntl
import json
import os
from pathlib import Path
import signal
import time

from experiments.phase10e.worker import (
    OUT, ROOT, base, cell, check, claim, database, digest, event, model_process,
    populate, recover, resource_reason, resource_snapshot, save, status, stop,
    transaction, verify_manifest, write_status,
)
from experiments.phase10e.execution_window import load_window

def run_worker(run,manifest_path,binary,smoke=False):
    signal.signal(signal.SIGTERM,stop)
    signal.signal(signal.SIGINT,stop)
    run.mkdir(parents=True,exist_ok=True)
    with (run/"worker.lock").open("a") as lock:
        fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
        if (run/"completed.json").exists() or (run/"paused.json").exists():
            return
        manifest=verify_manifest(manifest_path,smoke)
        cfg=manifest["protocol"]|load_window(run,manifest)
        if digest(Path(binary))!=cfg["engine_sha256"]:
            raise ValueError("llama.cpp binary differs from protocol lock")
        layouts={r["layout_id"]:r for r in base.read(OUT/"manifests/layouts.json")}
        cutoff=min(cfg["collection_cutoff"],cfg["deadline"]-25)
        state=dict(resource_at=0,rss_at=0)
        verified={}
        with database(run) as db:
            populate(db,manifest)
            recover(db)
            current=None
            proc=None
            active=None
            reason=None
            try:
                while not (reason:=check(run,cutoff)):
                    reason=resource_reason(resource_snapshot()) if time.monotonic()-state["resource_at"]>30 else None
                    if reason:
                        break
                    row=claim(db,os.getpid())
                    if row is None:
                        counts=status(db)
                        marker="FULL_ENROLLMENT_VERIFIED" if counts["outstanding"]==0 else "QUALIFICATION_BLOCKED" if counts["states"].get("BLOCKED") else "PARTIAL_ENROLLMENT_VERIFIED"
                        save(run/"completed.json",dict(utc=time.time(),verdict=marker,counts=counts))
                        break
                    spec=json.loads(row["specification"])
                    model=spec["model_id"]
                    try:
                        if active!=model or proc is None or proc.poll() is not None:
                            if current is not None:
                                current.__exit__(None,None,None)
                                current=None
                            candidate=model_process(cfg["models"][model],binary,verified,run,cutoff)
                            proc,startup=candidate.__enter__()
                            current=candidate
                            active=model
                            with transaction(db):
                                event(db,row["id"],"MODEL_START",{"model":model,"pid":proc.pid,"seconds":startup})
                        reason=cell(db,row,spec,layouts[spec["layout_id"]],run,cutoff,proc,state)
                    except (OSError,ValueError) as exc:
                        if current is not None:
                            current.__exit__(None,None,None)
                            current=None
                            proc=None
                        with transaction(db):
                            target="FAILED_PERMANENT" if row["attempts"]>=1 or isinstance(exc,ValueError) else "FAILED_RETRYABLE"
                            db.execute("UPDATE cells SET state=?,error=? WHERE id=?",(target,str(exc)[:300],row["id"]))
                            event(db,row["id"],target,{"reason":str(exc)[:300]})
                    if smoke or row["ordinal"]%5==0 or reason:
                        write_status(db,run,manifest|{"protocol":cfg},reason)
                    if reason:
                        break
            finally:
                if current is not None:
                    current.__exit__(None,None,None)
            if reason:
                save(run/"paused.json",dict(utc=time.time(),reason=reason))
            write_status(db,run,manifest|{"protocol":cfg},reason)
        if not smoke and reason in (None,"TIME_LIMIT_REACHED") and time.time()<cfg["deadline"]-30:
            from experiments.phase10e.analysis import finalize_analysis
            finalize_analysis(run,manifest,cfg["deadline"]-10)


if __name__=="__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("--run",type=Path,required=True)
    parser.add_argument("--manifest",type=Path,required=True)
    parser.add_argument("--binary",required=True)
    parser.add_argument("--smoke",action="store_true")
    args=parser.parse_args()
    run_worker(args.run,args.manifest,args.binary,args.smoke)
