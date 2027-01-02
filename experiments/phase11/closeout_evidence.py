"""Verify completed Phase 11 certificates and report closeout gates from local evidence."""
import argparse
from contextlib import closing
import json
import os
import sqlite3
import subprocess

from experiments.phase10e.closeout_verify import read, write
from experiments.phase10e.design import digest
from experiments.phase10e.final_offline import FINAL,audit
from experiments.phase11.enrollment import admission
from experiments.phase11.offline_replay import DB
from experiments.phase11.planning import OUT, snapshot

PUBLIC=OUT/"closeout"
CLEAN=OUT/"closeout-clean"


def record():
    protocol,manifest,revision=admission()
    archive=audit()
    if archive!=read(FINAL/"audit/input.json"):
        raise ValueError("Phase 10E frozen archive differs")
    raw=digest(DB)
    before=read(PUBLIC/"execution.json")
    if before["raw_journal_sha256"]!=raw or read(CLEAN/"execution.json")["raw_journal_sha256"]!=raw:
        raise ValueError("Closeout does not bind the same raw journal")
    status=read(OUT/"runtime/status.json")
    heartbeat=read(OUT/"runtime/heartbeat.json")
    launch=subprocess.check_output(["launchctl","print",f"gui/{os.getuid()}/com.sisyphusai.phase11"],text=True)
    if "state = not running" not in launch or "last exit code = 0" not in launch or subprocess.run(
        ["pgrep","-x","llama-server"],capture_output=True).returncode!=1:
        raise ValueError("Collection runner or local server remains active")
    earliest=float("inf")
    latest=0.
    rss=0
    request_seconds=0.
    pred_count=0
    landmark_count=0
    with closing(sqlite3.connect(DB.as_uri()+"?mode=ro&immutable=1",uri=True)) as db:
        for cell,step,response,prediction in db.execute("SELECT cell,step,response,prediction FROM attempt"):
            r=json.loads(response)
            start=r["started"]
            end=start+r["elapsed"]
            earliest=min(earliest,start)
            latest=max(latest,end)
            request_seconds+=r["elapsed"]
            rss=max(rss,r["rss"])
            prediction=json.loads(prediction)
            expected=cell.startswith("A/") and step>=2
            if (prediction is not None)!=expected:
                raise ValueError("Wrong prospective prediction eligibility")
            if expected:
                if any(("expenditure" in result)!=(step==5) for result in prediction.values()):
                    raise ValueError("Expenditure prediction not at the locked landmark")
                pred_count+=1
                landmark_count+=step==5
    grant=read(OUT/"manifests/authorization-v4.json")
    if not grant["start"]<=status["started"]<=earliest<=latest<=status["stopped"]<=grant["deadline"]:
        raise ValueError("Actual requests crossed an authorization boundary")
    live=read(OUT/"qualification/lifecycle-validation.json")
    recorded=snapshot()
    if recorded["additional_bytes"]>=12_000_000_000 or recorded["free_bytes"]<8_000_000_000:
        raise ValueError("Resource ceiling exceeded at offline checkpoint")
    if heartbeat["additional_bytes"]>=12_000_000_000 or heartbeat["free_bytes"]<8_000_000_000:
        raise ValueError("Recorded collection heartbeat crossed the resource ceiling")
    if rss>3*2**30:
        raise ValueError("Saved request exceeds the worker model memory ceiling")
    verification=read(PUBLIC/"enrollment-verification.json")
    if status["state"]!="COMPLETED" or verification["cohorts"]!=manifest["counts"]:
        raise ValueError("Completion claims differ from the frozen enrollment")
    write(PUBLIC/"integrity-and-resources.json",dict(
        frozen_phase10e_files=len(archive["files"]),frozen_phase10e_sessions=archive["states"]["VALIDATED"],
        frozen_phase10e_manifest_sha256=digest(FINAL/"audit/input.json"),collection_revision=revision,
        journal=dict(sha256=raw,bytes=DB.stat().st_size,tracked=False),run=status,last_collection_heartbeat=heartbeat,
        collection_seconds=status["stopped"]-status["started"],request_seconds=request_seconds,
        first_request_utc=earliest,last_response_utc=latest,collection_deadline_utc=grant["deadline"],
        peak_sampled_server_rss=rss,closeout_resources=recorded,collection_worker_idle=True,
        model_workers=0,withdrawal_prediction_rows=pred_count,expenditure_prediction_rows=landmark_count,
        prediction_order="Committed attempt and prediction before transport; exact prediction and boundary replay. No separate wall-clock prediction timestamp.",
        qualification_excluded=protocol["qualification_requests_excluded"],
        lifecycle_excluded=live["technical_requests"]+live["preceding_failed_policy_fixture"]["technical_requests"],
        new_requests=0,reruns=0))


def reproduce():
    """Compare saved and independent analytical products by exact file bytes."""
    files=["results.json","enrollment-verification.json"]
    files.extend(str(p.relative_to(PUBLIC)) for p in sorted((PUBLIC/"figures").glob("*")) if p.is_file())
    files.append("paper/manifest.json")
    documents=read(PUBLIC/"paper/manifest.json")["documents"]
    files.extend(f"paper/{name}.{ext}" for name in sorted(documents) for ext in ("md","pdf"))
    matches={}
    for file in files:
        a,b=PUBLIC/file,CLEAN/file
        if digest(a)!=digest(b):
            raise ValueError(f"Independent regeneration differs: {file}")
        matches[file]=digest(a)
    write(PUBLIC/"reproduction.json",dict(method="Independent read-only journal replay and exact byte comparison",
        compared=matches,working_execution_sha256=digest(PUBLIC/"execution.json"),
        clean_execution_sha256=digest(CLEAN/"execution.json"),new_requests=0))


def status():
    return read(PUBLIC/"gates.json")


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("operation",choices=("execution","compare","status"))
    args=parser.parse_args()
    value={"execution":record,"compare":reproduce,"status":status}[args.operation]()
    if value:
        print(json.dumps(value,indent=2))
