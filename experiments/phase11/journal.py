"""Transactional decision boundaries for the Phase 11 worker under development."""
from contextlib import contextmanager
import json
import sqlite3

from experiments.phase10e.design import canonical


def connect(path):
    """Open a durable journal whose primary keys prevent duplicate acceptance."""
    db = sqlite3.connect(path, isolation_level=None, timeout=15)
    db.execute("PRAGMA foreign_keys=ON")
    db.execute("PRAGMA journal_mode=WAL")
    db.execute("PRAGMA synchronous=FULL")
    db.executescript("""
        CREATE TABLE IF NOT EXISTS session (
          id TEXT PRIMARY KEY, next_step INTEGER NOT NULL, boundary TEXT NOT NULL,
          terminal INTEGER NOT NULL DEFAULT 0
        );
        CREATE TABLE IF NOT EXISTS attempt (
          cell TEXT REFERENCES session(id), step INTEGER, ordinal INTEGER,
          state TEXT NOT NULL, payload BLOB NOT NULL, prediction BLOB NOT NULL, response BLOB,
          PRIMARY KEY (cell, step, ordinal)
        );
        CREATE TABLE IF NOT EXISTS accepted (
          cell TEXT, step INTEGER, ordinal INTEGER, action TEXT NOT NULL, after_hash TEXT NOT NULL,
          PRIMARY KEY (cell, step),
          FOREIGN KEY (cell, step, ordinal) REFERENCES attempt(cell,step,ordinal)
        );
    """)
    return db


@contextmanager
def atomic(db):
    db.execute("BEGIN IMMEDIATE")
    try:
        yield
    except BaseException:
        db.rollback()
        raise
    else:
        db.commit()


def enroll(db, cell, boundary):
    """Persist the initial replay boundary without resetting a known cell."""
    db.execute("INSERT OR IGNORE INTO session(id,next_step,boundary) VALUES (?,1,?)",(cell,boundary))


def dispatch(db, cell, step, boundary, payload, *, prediction=None, attempt_limit=2):
    """Persist the exact request before transport. Every attempt consumes retry allowance."""
    with atomic(db):
        if db.execute("SELECT next_step,boundary,terminal FROM session WHERE id=?",(cell,)).fetchone() != (step,boundary,0):
            raise ValueError("Request is not at the active replay boundary")
        attempts = db.execute("SELECT state,payload,prediction FROM attempt WHERE cell=? AND step=? ORDER BY ordinal",
                              (cell,step)).fetchall()
        encoded = canonical(payload)
        prediction_bytes = canonical(prediction)
        if any(state not in ("UNCERTAIN","FAILED") or previous!=encoded or previous_prediction!=prediction_bytes
               for state,previous,previous_prediction in attempts):
            raise ValueError("A retry requires a resolved failure at the same request boundary")
        ordinal = len(attempts)+1
        if ordinal>attempt_limit:
            raise ValueError("Retry allowance exhausted")
        db.execute("INSERT INTO attempt VALUES (?,?,?,'DISPATCHED',?,?,NULL)",(cell,step,ordinal,encoded,prediction_bytes))
    return ordinal


def receive(db, cell, step, ordinal, response, *, usable):
    """Durably record a usable response or a resolved failed attempt."""
    with atomic(db):
        cursor=db.execute("UPDATE attempt SET state=?,response=? WHERE cell=? AND step=? AND ordinal=? AND state='DISPATCHED'",
                          ("RECEIVED" if usable else "FAILED",canonical(response),cell,step,ordinal))
        if cursor.rowcount!=1:
            raise ValueError("Response has no live dispatch")


def uncertain(db, cell, step, ordinal, reason):
    """Record a transport error without asserting whether inference happened."""
    with atomic(db):
        updated=db.execute("UPDATE attempt SET state='UNCERTAIN',response=? WHERE cell=? AND step=? AND ordinal=? AND state='DISPATCHED'",
                           (canonical({"error":reason}),cell,step,ordinal))
        if updated.rowcount!=1:
            raise ValueError("Uncertain transport has no live dispatch")


def recover(db):
    """Mark unknown transport attempts without advancing the accepted-action boundary."""
    with atomic(db):
        db.execute("UPDATE attempt SET state='UNCERTAIN' WHERE state='DISPATCHED'")


def accept(db, cell, step, ordinal, validate_response):
    """Replay stored response and atomically install its one accepted transition."""
    with atomic(db):
        boundary=db.execute("SELECT next_step,boundary,terminal FROM session WHERE id=?",(cell,)).fetchone()
        if boundary is None or boundary[0]!=step or boundary[2]:
            raise ValueError("Acceptance is not at the current decision")
        response=db.execute("SELECT response FROM attempt WHERE cell=? AND step=? AND ordinal=? AND state='RECEIVED'",
                            (cell,step,ordinal)).fetchone()
        if response is None:
            raise ValueError("Acceptance requires a durable response")
        action, after_hash, terminal = validate_response(boundary[1],json.loads(response[0]))
        db.execute("INSERT INTO accepted VALUES (?,?,?,?,?)",(cell,step,ordinal,action,after_hash))
        db.execute("UPDATE attempt SET state='ACCEPTED' WHERE cell=? AND step=? AND ordinal=?",(cell,step,ordinal))
        db.execute("UPDATE session SET next_step=?,boundary=?,terminal=? WHERE id=?",
                   (step+1,after_hash,int(terminal),cell))
