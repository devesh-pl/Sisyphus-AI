"""Durable transactional claims and bounded, compressed experimental evidence."""
from contextlib import contextmanager
from pathlib import Path
import gzip
import hashlib
import json
import os
import shutil
import sqlite3
import subprocess
import time
import zlib

from experiments.phase10e.design import ROOT, OUT, canonical, save

MIN_FREE=8_000_000_000
WARNING=10_000_000_000
PAUSE_AT=11_500_000_000
HARD=12_000_000_000
TERMINAL=("VALIDATED","FAILED_PERMANENT","BLOCKED")


def bytes_on_disk(root):
    """Count allocated blocks without following symlinks or hard links twice."""
    seen=set()
    total=0
    for directory,folders,files in os.walk(root,followlinks=False):
        for name in files:
            p=Path(directory)/name
            try:
                s=p.lstat()
            except FileNotFoundError:
                continue
            key=(s.st_dev,s.st_ino)
            if not p.is_symlink() and key not in seen:
                seen.add(key)
                total+=s.st_blocks*512
    return total


def resource_snapshot():
    """Report phase-owned growth and the actual free system space."""
    baseline=json.loads((OUT/"manifests/resource-baseline.json").read_text())
    project=bytes_on_disk(OUT)
    git=bytes_on_disk(ROOT/".git")
    models=bytes_on_disk(ROOT/"data/models")
    build=bytes_on_disk(ROOT/"frontend/dist")
    caches=sum(max(0,bytes_on_disk(Path(p))-size) for p,size in baseline["cache_bytes"].items())
    phase_usage=project+max(0,git-baseline["git_bytes"])+max(0,models-baseline["model_bytes"])+max(0,build-baseline["build_bytes"])+caches
    return dict(utc=time.time(),additional_bytes=phase_usage,phase_bytes=project,git_bytes=git,
                model_bytes=models,build_bytes=build,cache_growth_bytes=caches,free_bytes=shutil.disk_usage(ROOT).free,
                checkpoints_bytes=bytes_on_disk(OUT/"checkpoints"),
                traces_bytes=bytes_on_disk(OUT/"evidence"),derived_bytes=bytes_on_disk(OUT/"analyses"),
                ceiling_bytes=HARD,minimum_free_bytes=MIN_FREE,
                storage_state="PAUSE" if phase_usage>=PAUSE_AT else "WARNING" if phase_usage>=WARNING else "NORMAL")


def resource_reason(snapshot, predicted=8_000_000):
    """Maintain write headroom for database and checkpoint operations."""
    if snapshot["additional_bytes"]+predicted>=PAUSE_AT or snapshot["free_bytes"]-predicted<MIN_FREE:
        return "STORAGE_LIMIT_REACHED"
    return None


def database(run):
    """Initialize the execution database and checkpoint journal."""
    run.mkdir(parents=True,exist_ok=True)
    db=sqlite3.connect(run/"execution.sqlite",timeout=15)
    db.row_factory=sqlite3.Row
    db.execute("PRAGMA journal_mode=WAL")
    db.execute("PRAGMA synchronous=FULL")
    db.execute("PRAGMA foreign_keys=ON")
    db.executescript("""
    CREATE TABLE IF NOT EXISTS cells(
      id TEXT PRIMARY KEY, ordinal INTEGER NOT NULL, specification TEXT NOT NULL, state TEXT NOT NULL,
      attempts INTEGER NOT NULL DEFAULT 0, heartbeat REAL, worker INTEGER, started REAL, completed REAL,
      actions INTEGER NOT NULL DEFAULT 0, remaining INTEGER, result TEXT, sha256 TEXT, error TEXT);
    CREATE TABLE IF NOT EXISTS decisions(
      id TEXT NOT NULL REFERENCES cells(id), ordinal INTEGER NOT NULL, payload BLOB NOT NULL,
      PRIMARY KEY(id,ordinal));
    CREATE TABLE IF NOT EXISTS events(
      seq INTEGER PRIMARY KEY AUTOINCREMENT,id TEXT,at REAL NOT NULL,kind TEXT NOT NULL,details TEXT);
    CREATE TABLE IF NOT EXISTS metadata(key TEXT PRIMARY KEY,value TEXT NOT NULL);
    """)
    return db


@contextmanager
def transaction(db):
    db.execute("BEGIN IMMEDIATE")
    try:
        yield
    except BaseException:
        db.rollback()
        raise
    else:
        db.commit()


def event(db,identifier,kind,details=None):
    db.execute("INSERT INTO events(id,at,kind,details) VALUES (?,?,?,?)",
               (identifier,time.time(),kind,json.dumps(details) if details is not None else None))


def populate(db,manifest):
    """Bind the store to one manifest and leave unqualified allocations blocked."""
    value=hashlib.sha256(canonical(manifest)).hexdigest()
    with transaction(db):
        prior=db.execute("SELECT value FROM metadata WHERE key='manifest'").fetchone()
        if prior and prior[0]!=value:
            raise ValueError("Database is bound to a different enrollment")
        if prior:
            return
        db.execute("INSERT INTO metadata VALUES ('manifest',?)",(value,))
        for i,s in enumerate(manifest["cells"]):
            qualified=manifest["protocol"]["models"][s["model_id"]]["qualified"]
            db.execute("""INSERT INTO cells(id,ordinal,specification,state,remaining,error)
                        VALUES (?,?,?,?,?,?)""",(s["session_id"],i,canonical(s).decode(),
                "PENDING" if qualified else "BLOCKED",s["budget"],None if qualified else "Model qualification gate"))


def claim(db,worker):
    """Claim one row exclusively, preferring interrupted work."""
    with transaction(db):
        row=db.execute("""SELECT * FROM cells WHERE state IN ('PENDING','INTERRUPTED','CHECKPOINTED','FAILED_RETRYABLE')
                        ORDER BY ordinal LIMIT 1""").fetchone()
        if row:
            db.execute("UPDATE cells SET state='RUNNING', attempts=attempts+1, heartbeat=?,worker=?,started=coalesce(started,?) WHERE id=?",
                       (time.time(),worker,time.time(),row["id"]))
            event(db,row["id"],"CLAIM",{"worker":worker})
        return row


def recover(db):
    """Keep the last committed prefix and identify any interrupted request."""
    with transaction(db):
        for row in db.execute("SELECT id FROM cells WHERE state='RUNNING'").fetchall():
            event(db,row["id"],"INTERRUPTED")
        db.execute("UPDATE cells SET state='INTERRUPTED' WHERE state='RUNNING'")


def journal(db,identifier):
    return [json.loads(zlib.decompress(r["payload"])) for r in
            db.execute("SELECT payload FROM decisions WHERE id=? ORDER BY ordinal",(identifier,))]


def checkpoint(db,identifier,record,count,budget):
    """Atomically append a complete call and the accepted-action boundary."""
    with transaction(db):
        ordinal=db.execute("SELECT coalesce(max(ordinal),0)+1 FROM decisions WHERE id=?",(identifier,)).fetchone()[0]
        db.execute("INSERT INTO decisions VALUES (?,?,?)",(identifier,ordinal,zlib.compress(canonical(record))))
        db.execute("UPDATE cells SET actions=?,remaining=?,heartbeat=? WHERE id=?",
                   (count,budget,time.time(),identifier))
        event(db,identifier,"REQUEST_RESOLVED",{"ordinal":ordinal,"status":record["status"]})


def final_file(path,value):
    """Deterministic gzip written and fsynced before its atomic rename."""
    path.parent.mkdir(parents=True,exist_ok=True)
    temp=path.with_suffix(".tmp")
    raw=gzip.compress(canonical(value),compresslevel=5,mtime=0)
    with temp.open("wb") as fd:
        fd.write(raw)
        fd.flush()
        os.fsync(fd.fileno())
    temp.replace(path)
    return hashlib.sha256(raw).hexdigest()


def read_evidence(path):
    with gzip.open(path,"rt") as file:
        return json.load(file)


def finalize(db,identifier,path,sha):
    """Commit the validated artifact, then release the redundant active journal."""
    with transaction(db):
        db.execute("""UPDATE cells SET state='VALIDATED',result=?,sha256=?,completed=?,heartbeat=?,error=NULL
                    WHERE id=?""",(str(path.relative_to(OUT)),sha,time.time(),time.time(),identifier))
        event(db,identifier,"VALIDATED",{"sha256":sha})
        db.execute("DELETE FROM decisions WHERE id=?",(identifier,))


def status(db):
    counts={r[0]:r[1] for r in db.execute("SELECT state,count(*) FROM cells GROUP BY state")}
    work=db.execute("SELECT id,worker,actions,remaining,heartbeat FROM cells WHERE state='RUNNING' ORDER BY ordinal LIMIT 1").fetchone()
    cohorts={}
    for row in db.execute("SELECT specification,state,actions FROM cells"):
        spec=json.loads(row["specification"])
        key=f'{spec["cohort"]}/{spec["model_id"]}'
        g=cohorts.setdefault(key,dict(planned=0,validated=0,blocked=0,accepted_actions=0))
        g["planned"]+=1
        g["validated"]+=row["state"]=="VALIDATED"
        g["blocked"]+=row["state"]=="BLOCKED"
        g["accepted_actions"]+=row["actions"]
    return dict(states=counts,cohorts=cohorts,current=dict(work) if work else None,
                planned=sum(counts.values()),validated=counts.get("VALIDATED",0),
                outstanding=sum(counts.values())-counts.get("VALIDATED",0))
