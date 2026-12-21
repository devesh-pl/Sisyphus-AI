"""Evaluator-only index over frozen local pilot artifacts."""
import json
import sqlite3
from contextlib import closing
from fastapi import APIRouter
from experiments.pilot10 import OUT,read,sha
from backend.config import Settings
def dbpath():
    return Settings.from_env().database.with_suffix(".pilot.sqlite3")
def index():
    with closing(sqlite3.connect(dbpath())) as db,db:
        db.execute("BEGIN IMMEDIATE")
        db.execute("CREATE TABLE IF NOT EXISTS runs(cohort TEXT,id TEXT,parent TEXT,model TEXT,geometry TEXT,digest TEXT NOT NULL,payload TEXT NOT NULL,PRIMARY KEY(cohort,id))")
        db.execute("PRAGMA user_version=1")
        for cohort in ("pilot","model-qualification","diagnostic-replays","abandonment-probes"):
            for p in sorted((OUT/cohort).glob("*.json")):
                r=read(p)
                if "calls" not in r:continue
                digest=sha(p.read_bytes());parent=p.stem.rsplit("-",1)[0] if cohort=="pilot" else None
                prior=db.execute("SELECT digest FROM runs WHERE cohort=? AND id=?",(cohort,p.stem)).fetchone()
                if prior and prior[0]!=digest:raise ValueError("Immutable cell changed")
                db.execute("INSERT OR IGNORE INTO runs VALUES (?,?,?,?,?,?,?)",(cohort,p.stem,parent,r["model"],r["geometry"],digest,p.read_text()))
def router():
    api=APIRouter(prefix="/api/pilot")
    @api.get("")
    def summary():
        p=OUT/"statistics/summary.json"
        return read(p) if p.exists() else {"schedule":[]}
    @api.get("/status")
    def status():
        return dict(scheduled=24,prefixes=len(list((OUT/"pilot").glob("*-prefix.json"))),completed=len(list((OUT/"pilot").glob("*.json"))),pending=len(list((OUT/"pilot").glob("*.pending"))))
    return api
if __name__=="__main__":index()
