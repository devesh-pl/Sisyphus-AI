"""Watchdog for one native launchd job and one sequential local model worker."""
from pathlib import Path
import argparse
import fcntl
import os
import re
import signal
import subprocess
import sys
import time

from experiments import pilot10 as base
from experiments.phase10e.design import ROOT, save
from experiments.phase10e.store import resource_reason, resource_snapshot
from experiments.phase10e.execution_window import load_window

STOP=False


def halt(*_):
    global STOP
    STOP=True


def group_stop(process,hard=False):
    """Signal only the process group created for this project worker."""
    try:
        os.killpg(process.pid,signal.SIGKILL if hard else signal.SIGTERM)
    except ProcessLookupError:
        pass


def memory_sample():
    """Use the host utility only to pause on a conservative critical reading."""
    try:
        result=subprocess.run(["/usr/bin/memory_pressure","-Q"],capture_output=True,text=True,timeout=5)
        match=re.search(r"free percentage:\s*(\d+)%",result.stdout)
        free=int(match[1]) if match else None
        swap=subprocess.run(["/usr/sbin/sysctl","-n","vm.swapusage"],capture_output=True,text=True,timeout=3)
        return dict(free_percentage=free,swap=swap.stdout.strip() or None)
    except (OSError,subprocess.TimeoutExpired):
        return dict(free_percentage=None,swap=None)


def supervise(run,path,binary,smoke):
    signal.signal(signal.SIGTERM,halt)
    signal.signal(signal.SIGINT,halt)
    run.mkdir(parents=True,exist_ok=True)
    deadline=load_window(run,base.read(path))["deadline"]
    with (run/"supervisor.lock").open("a") as lock:
        fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
        if (run/"completed.json").exists() or (run/"paused.json").exists():
            return
        if time.time()>=deadline-25:
            save(run/"paused.json",dict(reason="TIME_LIMIT_REACHED",utc=time.time()))
            return
        crashes=0
        peak=0
        while not STOP and time.time()<deadline-25:
            args=[sys.executable,"-m","experiments.phase10e.window_worker","--run",str(run),
                  "--manifest",str(path),"--binary",binary]
            if smoke:
                args.append("--smoke")
            proc=subprocess.Popen(args,cwd=ROOT,start_new_session=True)
            keep=subprocess.Popen(["/usr/bin/caffeinate","-i","-w",str(proc.pid)],stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
            next_guard=0
            shutdown_at=None
            reason=None
            try:
                while proc.poll() is None:
                    now=time.time()
                    if STOP or now>=deadline-15:
                        reason="TIME_LIMIT_REACHED" if now>=deadline-15 else "RESOURCE_PAUSED"
                        if shutdown_at is None:
                            save(run/"paused.json",dict(reason=reason,utc=now))
                            proc.terminate()
                            shutdown_at=now+6
                    if now>=next_guard and shutdown_at is None:
                        resources=resource_snapshot()
                        memory=memory_sample()
                        peak=max(peak,resources["additional_bytes"])
                        resources.update(memory=memory,peak_additional_bytes=peak)
                        reason=resource_reason(resources)
                        if memory["free_percentage"] is not None and memory["free_percentage"]<=3:
                            reason="RESOURCE_PAUSED"
                        save(run/"watchdog.json",dict(utc=now,supervisor_pid=os.getpid(),worker_pid=proc.pid,
                              caffeinate_pid=keep.pid,deadline=deadline,resources=resources,crashes=crashes))
                        if reason:
                            save(run/"paused.json",dict(reason=reason,utc=now))
                            proc.terminate()
                            shutdown_at=now+6
                        next_guard=now+(2 if smoke else 20)
                    if shutdown_at is not None and time.time()>=shutdown_at or time.time()>=deadline-2:
                        group_stop(proc,hard=True)
                    time.sleep(.25)
            finally:
                group_stop(proc)
                try:
                    proc.wait(timeout=4)
                except subprocess.TimeoutExpired:
                    group_stop(proc,hard=True)
                    proc.wait()
                if keep.poll() is None:
                    keep.terminate()
                    keep.wait(timeout=3)
            if (run/"completed.json").exists() or (run/"paused.json").exists():
                return
            crashes+=1
            with (run/"supervisor-events.jsonl").open("a") as file:
                import json
                file.write(json.dumps(dict(utc=time.time(),exit_code=proc.returncode,restart=crashes))+"\n")
            if crashes>=5:
                save(run/"paused.json",dict(reason="RESOURCE_PAUSED",error="Repeated worker crashes",utc=time.time()))
                return
            time.sleep(2)
        if not (run/"paused.json").exists():
            save(run/"paused.json",dict(reason="RESOURCE_PAUSED" if STOP else "TIME_LIMIT_REACHED",utc=time.time()))


if __name__=="__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("--run",type=Path,required=True)
    parser.add_argument("--manifest",type=Path,required=True)
    parser.add_argument("--binary",required=True)
    parser.add_argument("--smoke",action="store_true")
    args=parser.parse_args()
    supervise(args.run,args.manifest,args.binary,args.smoke)
