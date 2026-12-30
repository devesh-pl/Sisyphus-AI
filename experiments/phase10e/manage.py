"""Native user LaunchAgent lifecycle and independently queryable progress."""
from contextlib import closing
from datetime import datetime, timezone
import json
import os
from pathlib import Path
import plistlib
import shutil
import subprocess
import sys
import time

from experiments import pilot10 as base
from experiments.phase10e.design import OUT, ROOT, save, verify_manifest
from experiments.phase10e.store import resource_snapshot, status

DOMAIN=f"gui/{os.getuid()}"
RUN=OUT/"checkpoints"
SMOKE=OUT/"smoke-v2-checkpoints"
LOCK=OUT/"manifests/full_enrollment.json"
BASE_LABEL="com.sisyphusai.phase10e"


def label(smoke=False):
    return BASE_LABEL+(".smoke" if smoke else "")


def plist_path(smoke=False):
    return Path.home()/"Library/LaunchAgents"/(label(smoke)+".plist")


def install(smoke=False):
    """Install one user-scoped job without editing unrelated system configuration."""
    run=SMOKE if smoke else RUN
    manifest=OUT/"manifests/smoke.json" if smoke else LOCK
    verify_manifest(manifest,smoke)
    run.mkdir(parents=True,exist_ok=True)
    dest=plist_path(smoke)
    dest.parent.mkdir(parents=True,exist_ok=True)
    binary=shutil.which("llama-server") or "/opt/homebrew/bin/llama-server"
    arguments=[str(ROOT/".venv/bin/python"),"-m","experiments.phase10e.supervisor","--run",str(run),
               "--manifest",str(manifest),"--binary",binary]
    if smoke:
        arguments.append("--smoke")
    config=dict(Label=label(smoke),ProgramArguments=arguments,WorkingDirectory=str(ROOT),RunAtLoad=True,
                KeepAlive=dict(SuccessfulExit=False),ThrottleInterval=15,ExitTimeOut=20,
                EnvironmentVariables=dict(PATH="/opt/homebrew/bin:/usr/bin:/bin:/usr/sbin:/sbin",PYTHONUNBUFFERED="1",
                                          PYTHONDONTWRITEBYTECODE="1"),
                StandardOutPath=str(run/"launchd.stdout.log"),StandardErrorPath=str(run/"launchd.stderr.log"))
    data=plistlib.dumps(config)
    if dest.exists() and dest.read_bytes()!=data:
        raise ValueError("Existing LaunchAgent differs; uninstall reviewed label before replacing it")
    if not dest.exists():
        dest.write_bytes(data)
    subprocess.run(["/usr/bin/plutil","-lint",str(dest)],check=True)
    return dest


def launchctl(action,smoke=False,check=True):
    args=["/bin/launchctl",action]
    if action=="bootstrap":
        args.extend([DOMAIN,str(plist_path(smoke))])
    else:
        args.append(f"{DOMAIN}/{label(smoke)}")
    return subprocess.run(args,check=check,capture_output=True,text=True)


def start(smoke=False):
    """Register or restart an unpaused authorized job within the original window."""
    run=SMOKE if smoke else RUN
    manifest=OUT/"manifests/smoke.json" if smoke else LOCK
    cfg=verify_manifest(manifest,smoke)["protocol"]
    if time.time()>=cfg["collection_cutoff"]:
        raise RuntimeError("Original authorization window has reached the collection cutoff")
    if (run/"paused.json").exists() or (run/"completed.json").exists():
        raise RuntimeError("Run is paused or complete")
    if not smoke:
        proof=OUT/"validation/durability.json"
        benchmark=OUT/"resources/benchmark.json"
        if not proof.is_file() or not base.read(proof).get("passed") or not benchmark.is_file():
            raise RuntimeError("Durability proof and benchmark must exist before primary collection")
        subprocess.run(["git","cat-file","-e",f"HEAD:{LOCK.relative_to(ROOT)}"],cwd=ROOT,check=True)
        subprocess.run(["git","diff","HEAD","--exit-code","--",str(LOCK.relative_to(ROOT))],cwd=ROOT,check=True)
    install(smoke)
    result=launchctl("print",smoke,False)
    result=launchctl("kickstart",smoke,False) if result.returncode==0 else launchctl("bootstrap",smoke,False)
    if result.returncode:
        raise RuntimeError(result.stderr.strip())
    show_health(smoke)


def show_health(smoke=False):
    result=launchctl("print",smoke,False)
    print(result.stdout if result.returncode==0 else result.stderr)
    run=SMOKE if smoke else RUN
    for name in ("watchdog.json","status.json","paused.json","completed.json"):
        p=run/name
        if p.is_file():
            print(name,p.read_text())


def pause():
    RUN.mkdir(parents=True,exist_ok=True)
    save(RUN/"paused.json",dict(utc=time.time(),reason="MANUAL_PAUSE"))
    print("Pause marker written. The worker stops at its next durable request boundary.")


def resume():
    manifest=verify_manifest(LOCK)
    continued=(RUN/"window-2.json").is_file()
    if continued:
        from experiments.phase10e.execution_window import load_window
        cfg=load_window(RUN,manifest)
    else:
        cfg=manifest["protocol"]
    if time.time()>=cfg["collection_cutoff"]:
        raise RuntimeError("The original authorized window cannot be extended by resume")
    if (RUN/"paused.json").exists():
        reason=base.read(RUN/"paused.json")["reason"]
        if reason not in ("MANUAL_PAUSE","RESOURCE_PAUSED"):
            raise RuntimeError("Pause is resource- or deadline-bound; review before further action")
        (RUN/"paused.json").unlink()
    if continued:
        launchctl("kickstart")
    else:
        start()


def stop():
    pause()
    job=launchctl("print",check=False)
    if job.returncode==0:
        print("Use health to confirm the checkpointed exit. Stop preserves the registered job.")


def uninstall(smoke=False):
    """Unregister and remove only this phase's generated LaunchAgent plist."""
    result=launchctl("bootout",smoke,False)
    if result.returncode and launchctl("print",smoke,False).returncode==0:
        raise RuntimeError(result.stderr)
    plist_path(smoke).unlink(missing_ok=True)


def report(command):
    if command in ("deadline","resources","storage"):
        from experiments.phase10e.execution_window import load_window
        start_config=load_window(RUN,verify_manifest(LOCK)) if (RUN/"window-2.json").is_file() else base.read(OUT/"manifests/resource-baseline.json")
        times={k:datetime.fromtimestamp(start_config[k],timezone.utc).isoformat() for k in ("authorized_start","deadline")}
        values=times|dict(remaining_seconds=max(0,start_config["deadline"]-time.time()))
        if command!="deadline":
            values.update(resource_snapshot())
        print(json.dumps(values,indent=2))
        return
    if not (RUN/"execution.sqlite").is_file():
        print("Execution database has not been initialized")
        return
    from experiments.phase10e.analysis import reader
    with closing(reader(RUN)) as db:
        if command=="missing":
            for r in db.execute("SELECT id,state FROM cells WHERE state!='VALIDATED' ORDER BY ordinal"):
                print(r["id"],r["state"])
        else:
            values=status(db)
            if (RUN/"status.json").is_file():
                snapshot=base.read(RUN/"status.json")
                values.update({k:snapshot.get(k) for k in ("pid","utc","deadline","resources","reason")})
            if command=="estimate":
                from experiments.phase10e.analysis import estimate
                values.update(estimate(db,LOCK))
            print(json.dumps(values,indent=2))


def logs():
    for p in (RUN/"launchd.stdout.log",RUN/"launchd.stderr.log",RUN/"supervisor-events.jsonl"):
        if p.exists():
            print(p)
            print(p.read_text()[-6000:])


if __name__=="__main__":
    command=sys.argv[1]
    smoke="--smoke" in sys.argv[2:]
    actions={"install":lambda:install(smoke),"start":lambda:start(smoke),"health":lambda:show_health(smoke),
             "pause":pause,"resume":resume,"stop":stop,"uninstall":lambda:uninstall(smoke),"logs":logs}
    (actions[command] if command in actions else lambda:report(command))()
