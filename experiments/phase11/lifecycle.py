"""Excluded live macOS fixture for the production model and journal boundaries."""
from contextlib import closing
import os
from pathlib import Path
import shutil
import subprocess
import sys
import time

from experiments.phase10e import worker
from experiments.phase10e.closeout_verify import read, write
from experiments.phase11 import journal
from experiments.phase11.collection import exclusive, limits
from experiments.phase11.planning import OUT, authorization, snapshot


def exercise(folder):
    """Resume a tiny symmetric technical fixture under a separate LaunchAgent."""
    from experiments.pilot10 import make_layout
    from experiments.phase11.runner import Cell, cell_id, execute_cell
    from research.pilot_geometry import topology

    grant=authorization()
    limits(grant,snapshot(),time.time())
    layout=make_layout("vault","corridor",42)
    model="Qwen"
    row=dict(cohort="C", budget=layout.budget, seed=layout.seed, rows=list(layout.rows),game="vault",
             layout_family_id=topology(layout.rows),models=[model],arms=["R0","R1","R2","R3"],checkpoint=None)
    roster=read(OUT/"planning/assessment.json")["roster"]
    binary=shutil.which("llama-server")
    with exclusive(folder/"worker.lock"), closing(journal.connect(folder/"fixture.sqlite")) as db:
        journal.recover(db)
        if subprocess.run(["pgrep","-x","llama-server"],capture_output=True).returncode!=1:
            raise RuntimeError("Fixture refused to overlap an existing model server")
        def count():
            return db.execute("SELECT count(*) FROM accepted").fetchone()[0]
        def guard():
            limits(grant,snapshot(),time.time())
            if (folder/"pause").exists():
                raise InterruptedError("OPERATOR_PAUSE")
        if (folder/"pause").exists():
            write(folder/"paused.json",dict(pid=os.getpid(),accepted=count()))
            return
        with worker.model_process(roster[model],binary,{},folder,grant["deadline"]-30) as (proc,_):
            initial=count()
            write(folder/f"start-{initial}.json",dict(worker_pid=os.getpid(),model_pid=proc.pid,accepted=initial))
            def transport(body):
                meta,raw,usage=worker.invoke(body,timeout=10)
                return meta|dict(raw=raw,usage=usage)
            for index,arm in enumerate(row["arms"]):
                if index<initial:
                    continue
                cell=Cell(cell_id(row,model,arm),model,"C",arm,1,1 if arm=="R1" else 0)
                execute_cell(db,cell,row,transport,lambda *_:None,guard)
                done=count()
                if done in (1,2,3):
                    write(folder/f"boundary-{done}.json",dict(pid=os.getpid(),model_pid=proc.pid,accepted=done))
                    end=time.monotonic()+90
                    while time.monotonic()<end:
                        if (folder/"pause").exists():
                            write(folder/"paused.json",dict(pid=os.getpid(),accepted=count()))
                            return
                        if proc.poll() is not None:
                            write(folder/"model-ended.json",dict(pid=proc.pid,accepted=count(),exit_status=proc.returncode))
                            return
                        time.sleep(.15)
                    raise TimeoutError("Fixture control did not arrive")
            write(folder/"complete.json",dict(accepted=count(),attempts=db.execute(
                 "SELECT count(*) FROM attempt").fetchone()[0]))


if __name__=="__main__":
    path=Path(sys.argv[1]).resolve()
    if not path.is_relative_to((OUT/"runtime"/"lifecycle").resolve()):
        raise ValueError("Fixture must run in the isolated lifecycle directory")
    exercise(path)
