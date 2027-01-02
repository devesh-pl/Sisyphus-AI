"""Operator commands for verified Phase 11 execution and read-only replay."""
import argparse
from contextlib import closing
import json
import os
from pathlib import Path
import plistlib
import sqlite3
import subprocess
import time

from experiments.phase10e.closeout_verify import read, write
from experiments.phase11.collection import PAUSE, RUN, exclusive, limits
from experiments.phase11.enrollment import admission
from experiments.phase11.planning import OUT, ROOT, authorization, snapshot
from experiments.phase11.prospective import evaluate
from experiments.phase11.runner import Cell, execute_cell

LABEL="com.sisyphusai.phase11"
PLIST=RUN/"launch-agent.plist"


def _launchctl(*args,check=True):
    return subprocess.run(["/bin/launchctl",*args],text=True,capture_output=True,check=check)


def launch(*,resume=False):
    """Start the installed LaunchAgent only under a current sealed authorization."""
    protocol,_,_=admission()
    grant=authorization()
    limits(grant,snapshot(),time.time())
    if read(RUN/"publication-receipt.json")["authorization_source"]!=grant["source_sha256"]:
        raise ValueError("Publication receipt is not bound to the current authorization")
    domain=f"gui/{os.getuid()}"
    job=_launchctl("print",f"{domain}/{LABEL}",check=False)
    if "state = running" in job.stdout:
        raise ValueError("Phase 11 worker is already running")
    with exclusive(RUN/"worker.lock"):
        if PAUSE.exists() and not resume:
            raise ValueError("Use phase11-resume to clear the explicit pause marker")
        info={"Label":LABEL,"WorkingDirectory":str(ROOT),
              "ProgramArguments":[str(ROOT/".venv/bin/python"),
                                  "-B","-m","experiments.phase11.collection"],
              "StandardOutPath":str(RUN/"stdout.log"),"StandardErrorPath":str(RUN/"stderr.log"),
              "EnvironmentVariables":{"PATH":"/opt/homebrew/bin:/usr/bin:/bin"},
              "RunAtLoad":False,"KeepAlive":dict(SuccessfulExit=False),"ThrottleInterval":3}
        with PLIST.open("wb") as handle:
            plistlib.dump(info,handle)
        if job.returncode==0:
            _launchctl("bootout",f"{domain}/{LABEL}")
        _launchctl("bootstrap",domain,str(PLIST))
        PAUSE.unlink(missing_ok=True)
    _launchctl("kickstart",f"{domain}/{LABEL}")
    print(_launchctl("print",f"{domain}/{LABEL}").stdout)


def pause():
    if not (RUN/"collection.sqlite").is_file():
        raise ValueError("No confirmatory collection to pause")
    write(PAUSE,dict(reason="OPERATOR_PAUSE",requested=time.time()))
    print("Pause requested at the next safe boundary")


def progress(include_missing=False):
    """Inspect committed actions and transport attempts after expiry without inference."""
    proposed=read(OUT/"planning/execution-order.json")["cells"]
    dbpath=RUN/"collection.sqlite"
    completed=set()
    attempts=actions=0
    if dbpath.is_file():
        with closing(sqlite3.connect(dbpath.as_uri()+"?mode=ro",uri=True)) as db:
            completed={r[0] for r in db.execute("SELECT id FROM session WHERE terminal=1")}
            attempts=db.execute("SELECT count(*) FROM attempt").fetchone()[0]
            actions=db.execute("SELECT count(*) FROM accepted").fetchone()[0]
    missing=[c for c in proposed if c["id"] not in completed]
    groups={label:sum(c["cohort"]==label and c["id"] in completed for c in proposed) for label in "ABCD"}
    return dict(frozen=(OUT/"manifests/protocol-lock.json").is_file(),completed=groups,
                missing={label:sum(c["cohort"]==label for c in missing) for label in "ABCD"},
                missing_cells=[c["id"] for c in missing] if include_missing else None,
                persisted_dispatch_attempts=attempts,accepted_actions=actions,
                worker=read(RUN/"status.json") if (RUN/"status.json").is_file() else None)


def verify():
    """Independently reconstruct terminal boundaries using a read-only journal."""
    _,manifest,_=admission()
    rows={r["layout_family_id"]:r for r in read(OUT/"planning/draft-layouts.json")["layouts"]}
    models=read(OUT/"manifests/frozen-predictors.json")
    def predict(cell,step,prior,obs,actions):
        return evaluate(cell,step,prior,obs,actions,models["expenditure"],models["withdrawal"])
    def deny(*_):
        raise AssertionError("Evidence verification must never dispatch a request")
    dbpath=RUN/"collection.sqlite"
    checked=0
    with closing(sqlite3.connect(dbpath.as_uri()+"?mode=ro",uri=True)) as db:
        completed={r[0] for r in db.execute("SELECT id FROM session WHERE terminal=1")}
        for assignment in manifest["cells"]:
            if assignment["id"] not in completed:
                continue
            spec=dict(assignment)
            row=rows[spec.pop("family")]
            execute_cell(db,Cell(**spec),row,deny,predict,deny)
            checked+=1
    if checked!=len(completed):
        raise ValueError("Unexpected completed cell outside the frozen manifest")
    return dict(independently_replayed=checked,full_enrollment=(checked==len(manifest["cells"])))


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action",choices=("deadline","preflight","start","pause","resume","verify","missing","progress"))
    action=parser.parse_args().action
    try:
        result={"deadline":authorization,"preflight":lambda:dict(revision=admission()[2]),
                "start":launch,"resume":lambda:launch(resume=True),"pause":pause,
                "verify":verify,"missing":lambda:progress(True),"progress":progress}[action]()
        if result is not None:
            print(json.dumps(result,indent=2))
    except (ValueError,InterruptedError,OSError) as exc:
        parser.exit(1,f"{exc}\n")
