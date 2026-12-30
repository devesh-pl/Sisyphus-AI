"""Time-bounded, inference-free regeneration into a separate Phase 10E namespace."""
import argparse
import fcntl
import resource
import sqlite3
import sys
import time

from experiments.phase10e.closeout_verify import CLOSE, read, write
from experiments.phase10e.design import OUT, ROOT, digest
from experiments.phase10e.store import resource_snapshot, resource_reason

FINAL = OUT / "final"


def deny_runtime(event, args):
    """Fail closed if analysis tries to start a process or contact any service."""
    if event in {"socket.connect", "socket.connect_ex", "socket.bind", "subprocess.Popen",
                 "os.system", "os.exec", "os.posix_spawn", "os.fork", "os.forkpty"}:
        raise PermissionError(f"Offline Phase 10E forbids {event}")


def snapshot():
    """Hash original and earlier closeout files without copying experimental records."""
    paths = [p for p in OUT.rglob("*") if p.is_file() and not p.is_symlink()
             and not p.is_relative_to(FINAL) and p.name != ".DS_Store"]
    model_files = read(OUT / "manifests/full_enrollment.json")["protocol"]["models"]
    paths.extend(ROOT / "data/models" / model["file"] for model in model_files.values())
    return {str(p.relative_to(ROOT)): digest(p) for p in sorted(paths)}


def audit():
    from experiments.phase10e.manage import RUN
    path = RUN / "execution.sqlite"
    wal=path.with_name(path.name+"-wal")
    if wal.exists() and wal.stat().st_size:
        raise ValueError("Original SQLite journal has a WAL")
    with sqlite3.connect(path.as_uri()+"?mode=ro&immutable=1", uri=True) as db:
        original = dict(db.execute("SELECT kind,count(*) FROM events GROUP BY kind"))
        states = dict(db.execute("SELECT state,count(*) FROM cells GROUP BY state"))
    closeout = CLOSE/"collection/requests"
    return dict(original=original, states=states, closeout_dispatches=sum(1 for _ in closeout.glob("*/*.sent.json")),
                closeout_resolutions=sum(1 for _ in closeout.glob("*/*.json.gz")), files=snapshot())


def compute(stage, root, deadline, baseline):
    import experiments.phase10e.closeout_verify as cv
    import experiments.phase10e.final_statistics as stats
    if stage == "verify":
        cv.VERIFY = root/"verification"
        return cv.verify(deadline=deadline)
    if stage == "analyze":
        return stats.run(root, baseline)
    if stage == "refit":
        return stats.refit(root, deadline)
    if stage == "persistence":
        from experiments.phase10e.final_persistence import persisted
        return write(root/"statistics/persistence.json",persisted())
    raise ValueError(stage)


def run(command, clean=False):
    sys.addaudithook(deny_runtime)
    root=FINAL/"clean" if clean else FINAL
    if command == "status":
        for name in ("audit/integrity.json", "verification/enrollment-verification-final.json", "reproduction/verdict.json"):
            p=root/name
            if p.is_file():
                value=read(p)
                print(name, {k:v for k,v in value.items() if k not in ("files","retries")})
        return
    if command == "resources":
        print(resource_snapshot())
        return
    grant=read(FINAL/"audit/authorization.json")
    deadline=grant["deadline"]
    if deadline-grant["start"]!=36000 or grant["inference"] is not False:
        raise ValueError("Invalid offline authorization")
    def check():
        if time.time() >= deadline or resource_reason(resource_snapshot()):
            raise InterruptedError("Offline analysis paused at resource or time limit")
    check()
    started=time.time()
    with (FINAL/"audit/worker.lock").open("a") as lock:
        fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
        baseline=audit()
        recorded=root/"audit/input.json"
        if recorded.exists() and read(recorded)!=baseline:
            raise ValueError("Protected experimental evidence changed")
        if not recorded.exists():
            write(recorded,baseline)
        if command!="audit":
            for stage in (("verify","analyze","refit","persistence") if command=="all" else (command,)):
                check()
                checkpoint=root/"audit"/f"{stage}.json"
                if command=="all" and checkpoint.exists():
                    continue
                result=compute(stage,root,deadline,baseline)
                if stage=="verify" and result["verdict"]!="FULL_ENROLLMENT_VERIFIED":
                    raise RuntimeError("Independent verification incomplete")
                write(checkpoint,dict(completed=True))
        observed=audit()
        for r in read(CLOSE/"audit/historical-inventory.json")["files"]:
            path=ROOT/r["path"]
            if path.is_relative_to(OUT) and observed["files"].get(r["path"])!=r["sha256"]:
                raise ValueError(f"Original inventory discrepancy: {r['path']}")
        if baseline!=observed:
            raise ValueError("Protected evidence or inference counters changed")
        write(root/"audit/integrity.json",dict(files_rechecked=len(baseline["files"]),
              original_attempts=observed["original"]["REQUEST_DISPATCHED"],closeout_attempts=observed["closeout_dispatches"],
              original_states=observed["states"],new_experimental_inference=0,resources=resource_snapshot()))
        usage=resource.getrusage(resource.RUSAGE_SELF)
        write(root/"audit/runtime.json", dict(start=started,finish=time.time(),seconds=time.time()-started,
                      cpu_user_seconds=usage.ru_utime,cpu_system_seconds=usage.ru_stime,
                      peak_rss_bytes=usage.ru_maxrss if sys.platform=="darwin" else usage.ru_maxrss*1024))
        if clean and command=="all":
            a=read(FINAL/"statistics/results.json")
            b=read(root/"statistics/results.json")
            original=read(FINAL/"verification/enrollment-verification-final.json")
            regenerated=read(root/"verification/enrollment-verification-final.json")
            verdict=dict(statistics_equal=a==b,proofs_equal=original["proofs_sha256"]==regenerated["proofs_sha256"],
                         refits_equal=read(FINAL/"statistics/refit.json")==read(root/"statistics/refit.json"),
                         persistence_equal=read(FINAL/"statistics/persistence.json")==read(root/"statistics/persistence.json"))
            write(FINAL/"reproduction/verdict.json",verdict)
            if not all(verdict.values()):
                raise ValueError("Clean regeneration differs")


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("command",choices=("audit","verify","analyze","refit","persistence","status","resources","all"))
    p.add_argument("--clean",action="store_true")
    a=p.parse_args()
    run(a.command,a.clean)
