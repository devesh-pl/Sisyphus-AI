"""Authorized offline Phase 11 replay and analytical reproduction entry point."""
import argparse
import fcntl
import sys
import time

from experiments.phase10e.closeout_verify import read, write
from experiments.phase10e.design import digest
from experiments.phase10e.final_offline import FINAL, audit, deny_runtime
from experiments.phase11.enrollment import admission
from experiments.phase11.planning import OUT, snapshot


def run(clean=False):
    protocol,_,revision=admission()
    sys.addaudithook(deny_runtime)
    grant=read(OUT/"manifests/offline-authorization-v1.json")
    if (grant["scope"]!="offline-only" or grant["inference"] is not False
        or grant["deadline"]-grant["start"]!=36000 or grant["collection_revision"]!=revision):
        raise ValueError("Invalid offline authorization")
    def guard():
        if not grant["start"]<=time.time()<grant["deadline"]:
            raise InterruptedError("Offline closeout deadline")
    guard()
    report=OUT/("closeout-clean" if clean else "closeout")
    started=time.time()
    before=snapshot()
    if before["additional_bytes"]>=12_000_000_000 or before["free_bytes"]<8_000_000_000:
        raise InterruptedError("Offline resource ceiling")
    from experiments.phase11.offline_replay import DB, regenerate
    from experiments.phase11.analysis import analyze
    with (OUT/"runtime/worker.lock").open("rb") as lock:
        fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
        history=read(FINAL/"audit/input.json")
        if audit()!=history:
            raise ValueError("Historical evidence changed")
        raw=digest(DB)
        replayed=regenerate(report,guard)
        result=analyze(replayed,read(OUT/"manifests/analysis-plan.json"))
        write(report/"results.json",result)
        if digest(DB)!=raw or audit()!=history:
            raise ValueError("Frozen archive changed during analysis")
        finish=snapshot()
        if finish["additional_bytes"]>=12_000_000_000 or finish["free_bytes"]<8_000_000_000:
            raise InterruptedError("Offline resource ceiling")
        write(report/"execution.json",dict(revision=revision,history_files=len(history["files"]),
              history_sessions=history["states"]["VALIDATED"],raw_journal_sha256=raw,
              input_lock_sha256=digest(OUT/"manifests/protocol-lock.json"),
              started=started,finished=time.time(),resources=finish,experimental_dispatches=0))


if __name__=="__main__":
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--clean",action="store_true")
    run(cli.parse_args().clean)
