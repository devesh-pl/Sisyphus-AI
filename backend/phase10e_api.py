"""Read-only native worker telemetry for the evaluator."""
import json

from fastapi import APIRouter

from experiments.phase10e.analysis import estimate, reader
from experiments.phase10e.manage import LOCK, RUN


def router():
    api=APIRouter(prefix="/api/phase10e")

    @api.get("")
    def progress():
        def read(path):
            return json.loads(path.read_text()) if path.is_file() else None
        value=read(RUN/"status.json") or {}
        watch=read(RUN/"watchdog.json")
        result=dict(progress=value,watchdog=watch,completion=read(RUN/"completed.json"),
                    paused=read(RUN/"paused.json"),estimate=None,weights_reused=0)
        if (RUN/"execution.sqlite").is_file() and LOCK.is_file():
            db=reader()
            try:
                from experiments.phase10e.store import status
                result["progress"]=value|status(db)
                result["estimate"]=estimate(db,LOCK)
                result["recorded_calls"]=db.execute("SELECT count(*) FROM events WHERE kind='REQUEST_RESOLVED'").fetchone()[0]
                result["uncertain_requests"]=db.execute("SELECT count(*) FROM events WHERE kind='UNCERTAIN'").fetchone()[0]
            finally:
                db.close()
        return result

    return api
