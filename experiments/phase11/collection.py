"""Durable local model collection gated by independent publication verification."""
from contextlib import closing, contextmanager
import fcntl
import os
from pathlib import Path
import shutil
import signal
import subprocess
import time

from experiments.phase10e import worker
from experiments.phase10e.closeout_verify import read, write
from experiments.phase10e.design import digest
from experiments.phase10e.final_offline import FINAL, audit
from experiments.phase11 import journal
from experiments.phase11.enrollment import admission
from experiments.phase11.planning import OUT, authorization, snapshot
from experiments.phase11.prospective import evaluate
from experiments.phase11.runner import Cell, execute_cell, start

RUN=OUT/"runtime"
PAUSE=RUN/"pause.json"


@contextmanager
def exclusive(path):
    """Reject concurrent writers before marking any dispatch uncertain."""
    with path.open("a") as lock:
        fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
        yield


def limits(grant, sample, now):
    """Leave bounded request and shutdown time before expiry."""
    if not grant["start"]<=now<grant["deadline"]-30:
        raise InterruptedError("AUTHORIZATION_BOUNDARY")
    if sample["additional_bytes"]+16_000_000 >= grant["maximum_additional_bytes"] or (
        sample["free_bytes"]-16_000_000 < grant["minimum_free_bytes"]
    ):
        raise InterruptedError("STORAGE_LIMIT")


def collect():
    """Resume unfinished cells only, using a single locally pinned model."""
    protocol,manifest,revision=admission()
    grant=authorization()
    receipt=read(RUN/"publication-receipt.json")
    if receipt["authorization_source"]!=grant["source_sha256"]:
        raise ValueError("Current authorization has no receipt bound to the sealed revision")
    if audit()!=read(FINAL/"audit/input.json"):
        raise ValueError("Frozen Phase 10E evidence differs")
    binary=shutil.which("llama-server")
    if binary is None or digest(Path(binary).resolve())!=protocol["engine_sha256"] or list(worker.ENGINE_ARGS)!=protocol["engine_args"]:
        raise ValueError("Runtime configuration differs from the frozen protocol")
    if set(protocol["models"])!={"Qwen","SmolLM2","Granite"}:
        raise ValueError("Unexpected frozen model roster")
    limits(grant,snapshot(),time.time())
    for sig in (signal.SIGTERM,signal.SIGINT):
        signal.signal(sig,worker.stop)
    RUN.mkdir(exist_ok=True)
    with exclusive(RUN/"worker.lock"):
        if subprocess.run(["pgrep","-x","llama-server"],capture_output=True).returncode!=1:
            raise RuntimeError("Cannot establish one-model process exclusivity")
        subprocess.Popen(["/usr/bin/caffeinate","-i","-w",str(os.getpid())],
                         stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
        models=protocol["models"]
        draft=read(OUT/"planning/draft-layouts.json")
        rows={r["layout_family_id"]:r for r in draft["layouts"]}
        prediction=read(OUT/"manifests/frozen-predictors.json")
        def predict(cell,step,prior,obs,actions):
            return evaluate(cell,step,prior,obs,actions,prediction["expenditure"],prediction["withdrawal"])
        checked_at=float("-inf")
        resources=snapshot()
        def guard():
            nonlocal checked_at,resources
            if worker.HALT or PAUSE.exists():
                raise InterruptedError("OPERATOR_PAUSE")
            if time.monotonic()-checked_at>=15:
                resources=snapshot()
                checked_at=time.monotonic()
                write(RUN/"heartbeat.json",dict(pid=os.getpid(),revision=revision,utc=time.time(),
                    authorization_deadline=grant["deadline"],additional_bytes=resources["additional_bytes"],
                    free_bytes=resources["free_bytes"]))
            limits(grant,resources,time.time())
        started=time.time()
        with closing(journal.connect(RUN/"collection.sqlite")) as db:
            journal.recover(db)
            for assignment in manifest["cells"]:
                specification=dict(assignment)
                row=rows[specification.pop("family")]
                cell=Cell(**specification)
                env,_=start(cell,row)
                journal.enroll(db,cell.id,env.state_hash())
            active=None
            proc=None
            current=None
            verified={}
            state="COMPLETED"
            try:
                for assignment in manifest["cells"]:
                    guard()
                    specification=dict(assignment)
                    row=rows[specification.pop("family")]
                    cell=Cell(**specification)
                    terminal=db.execute("SELECT terminal FROM session WHERE id=?",(cell.id,)).fetchone()[0]
                    if terminal:
                        continue
                    def ensure_model():
                        nonlocal current,proc,active
                        if active==cell.model and proc is not None and proc.poll() is None:
                            return
                        if current is not None:
                            current.__exit__(None,None,None)
                            current=None
                        pending=worker.model_process(models[cell.model],binary,verified,RUN,grant["deadline"]-30)
                        proc,_=pending.__enter__()
                        current=pending
                        active=cell.model
                    def transport(body):
                        guard()
                        ensure_model()
                        guard()
                        rss=int(subprocess.check_output(["ps","-o","rss=","-p",str(proc.pid)],text=True))*1024
                        if rss>3*2**30:
                            raise InterruptedError("MODEL_RESIDENT_MEMORY_LIMIT")
                        sent=time.time()
                        meta,raw,usage=worker.invoke(body,timeout=20)
                        return meta|dict(raw=raw,usage=usage,started=sent,elapsed=time.time()-sent,rss=rss)
                    result=execute_cell(db,cell,row,transport,predict,guard)
                    def deny(*_):
                        raise AssertionError("Completed cell verification attempted inference")
                    if result!=execute_cell(db,cell,row,deny,predict,deny):
                        raise ValueError("Independent completed-cell replay disagrees")
                    write(RUN/"status.json",dict(state="RUNNING",pid=os.getpid(),revision=revision,
                          last_cell=cell.id,last_result=result,started=started,heartbeat=time.time()))
            except InterruptedError as exc:
                state=str(exc)
            except BaseException:
                state="NEEDS_REVIEW"
                raise
            finally:
                if current is not None:
                    current.__exit__(None,None,None)
                write(RUN/"status.json",dict(state=state,revision=revision,started=started,stopped=time.time()))
        if audit()!=read(FINAL/"audit/input.json"):
            raise ValueError("Frozen Phase 10E evidence differs after the worker stopped")


if __name__=="__main__":
    import traceback
    try:
        collect()
    except Exception as error:
        # Report a handled verification/runtime failure and wait for operator review.
        # Launchd still restarts an externally killed worker.
        write(RUN/"failure.json",dict(reason=str(error),utc=time.time()))
        traceback.print_exc()
