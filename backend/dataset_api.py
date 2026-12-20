"""Evaluator-only, read-only views of verified imported engineering data."""

import json
import sqlite3
from contextlib import closing
from fastapi import APIRouter, HTTPException

DETAIL = (
    "decision_attempts",
    "transitions",
    "failure_events",
    "observable_features",
    "solver_evaluations",
    "prediction_targets",
)


def router(path):
    api = APIRouter(prefix="/api/dataset")

    def connect():
        db = sqlite3.connect(path.as_uri() + "?mode=ro", uri=True)
        db.row_factory = sqlite3.Row
        return db

    @api.get("")
    def index():
        with closing(connect()) as db:
            validation = [
                dict(r)
                for r in db.execute("SELECT * FROM validation_results ORDER BY path")
            ]
            episodes = [
                json.loads(r[0])
                for r in db.execute("SELECT data FROM episodes ORDER BY id")
            ]
            missing = {
                k: sum(e.get(k) is None for e in episodes)
                for k in sorted(set().union(*(e.keys() for e in episodes)))
            }
            return dict(episodes=episodes, validation=validation, missing=missing)

    @api.get("/{episode}/{table}")
    def detail(episode: str, table: str):
        if table not in DETAIL:
            raise HTTPException(404, "Unknown dataset table")
        with closing(connect()) as db:
            if not db.execute(
                "SELECT 1 FROM episodes WHERE id=?", (episode,)
            ).fetchone():
                raise HTTPException(404, "Episode unavailable")
            if db.execute(
                "SELECT 1 FROM validation_results WHERE episode=? AND status!='verified'",
                (episode,),
            ).fetchone():
                raise HTTPException(409, "Source quarantined")
            keys = [r[1] for r in db.execute(f"PRAGMA table_info({table})") if r[5]]
            result = []
            for row in db.execute(
                f"SELECT * FROM {table} WHERE episode=? ORDER BY " + ",".join(keys),
                (episode,),
            ):
                record = dict(row)
                record.pop("episode")
                if "data" in record:
                    record.update(json.loads(record.pop("data")))
                result.append(record)
            return result

    return api
