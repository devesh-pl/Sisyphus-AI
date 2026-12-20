"""Immutable diagnostics in a versioned research sidecar accessible from the evaluator only."""

import json
import sqlite3
from contextlib import closing
from pathlib import Path
from fastapi import APIRouter, HTTPException
from experiments.phase09 import OUT


def path_for(database):
    return Path(str(database) + ".phase09.sqlite3")


def ingest(database):
    with closing(sqlite3.connect(path_for(database))) as db, db:
        db.execute("PRAGMA foreign_keys=ON")
        db.execute("BEGIN IMMEDIATE")
        db.execute(
            "CREATE TABLE IF NOT EXISTS certificates(id TEXT PRIMARY KEY,game TEXT,layout TEXT,payload TEXT NOT NULL)"
        )
        db.execute(
            "CREATE TABLE IF NOT EXISTS branches(id TEXT PRIMARY KEY,parent TEXT REFERENCES certificates,payload TEXT NOT NULL)"
        )
        db.execute("PRAGMA user_version=1")
        for p in sorted((OUT / "certificates").glob("*.json")):
            r = json.loads(p.read_text())
            db.execute(
                "INSERT OR IGNORE INTO certificates VALUES(?,?,?,?)",
                (p.stem, r["game"], r["layout"], p.read_text()),
            )
            if (
                json.loads(
                    db.execute(
                        "SELECT payload FROM certificates WHERE id=?", (p.stem,)
                    ).fetchone()[0]
                )
                != r
            ):
                raise ValueError("Changed certificate")
        for p in sorted((OUT / "interventions").glob("*.json")):
            db.execute(
                "INSERT OR IGNORE INTO branches VALUES(?,?,?)",
                (p.stem, p.stem.split("-")[0], p.read_text()),
            )
            if (
                db.execute(
                    "SELECT payload FROM branches WHERE id=?", (p.stem,)
                ).fetchone()[0]
                != p.read_text()
            ):
                raise ValueError("Changed branch")


def router(database):
    api = APIRouter(prefix="/api/diagnosis")

    @api.get("")
    def listing():
        if not path_for(database).exists():
            return []
        with closing(sqlite3.connect(path_for(database))) as db:
            return [
                dict(id=i, game=g, layout=l, labels=json.loads(p)["labels"])
                for i, g, l, p in db.execute("SELECT * FROM certificates ORDER BY id")
            ]

    @api.get("/{episode}")
    def report(episode: str):
        if not path_for(database).exists():
            raise HTTPException(404)
        with closing(sqlite3.connect(path_for(database))) as db:
            row = db.execute(
                "SELECT payload FROM certificates WHERE id=?", (episode,)
            ).fetchone()
            if not row:
                raise HTTPException(404)
            return json.loads(row[0]) | {
                "branches": [
                    json.loads(p)
                    for (p,) in db.execute(
                        "SELECT payload FROM branches WHERE parent=?", (episode,)
                    )
                ]
            }

    return api


if __name__ == "__main__":
    from backend.config import Settings

    ingest(Settings.from_env().database)
