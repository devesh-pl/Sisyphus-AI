"""Process-local live game and transactional, sanitized SQLite demonstration ledger."""
import hashlib
import json
import secrets
import sqlite3
import sys
import time
import uuid
from contextlib import closing
from datetime import datetime, timezone
from pathlib import Path

from agents.vault_controller import fingerprint
from backend.config import Settings
from demo_vault.verifier import verify
from games.vault_maze import Game, MOVES

TTL_SECONDS = 1800


def ledger_path(database=None):
    """Use a separately versioned sibling database for vault events."""
    base = database or Settings.from_env().database
    return base.with_name(base.name + ".vault.sqlite3")


def initialize(path):
    """Atomically install ledger v1 without changing the gameplay database."""
    path.parent.mkdir(parents=True, exist_ok=True)
    with closing(sqlite3.connect(path)) as db, db:
        db.execute("BEGIN IMMEDIATE")
        revision = db.execute("PRAGMA user_version").fetchone()[0]
        if revision > 1:
            raise ValueError("Unsupported vault ledger revision")
        if revision == 0:
            db.execute("""CREATE TABLE sessions (
                session TEXT PRIMARY KEY, episode TEXT UNIQUE NOT NULL, state TEXT NOT NULL,
                expires REAL NOT NULL, metadata TEXT NOT NULL)""")
            db.execute("""CREATE TABLE events (seq INTEGER PRIMARY KEY, session TEXT NOT NULL,
                       state TEXT NOT NULL, payload TEXT NOT NULL)""")
            db.execute("CREATE UNIQUE INDEX once_per_session ON events(session) WHERE state='RELEASED'")
            db.execute("PRAGMA user_version=1")


def audit_rows(path: Path, session=None):
    """Read sanitized events in insertion order without initializing a missing ledger."""
    if not path.is_file():
        return []
    with closing(sqlite3.connect(path.resolve().as_uri()+"?mode=ro", uri=True)) as db:
        sql = "SELECT payload FROM events"
        params = ()
        if session is not None:
            sql += " WHERE session=?"
            params = (session,)
        return [json.loads(row[0]) for row in db.execute(sql+" ORDER BY seq", params)]


class LiveGame(Game):
    """Capture engine-owned transitions and hold the evaluator capability in the live process."""
    def __init__(self, layout, episode, source, orientation, model=None, path=None):
        super().__init__(layout)
        self.bound_layout = layout
        self.transitions = []
        self.finalized = False
        self.session = uuid.uuid4().hex
        self.episode = episode
        self.path = path or ledger_path()
        self.metadata = {"session":self.session, "episode":episode, "game":{"dungeon":"The Dungeon v1","puzzle":"Puzzle Chamber v1"}.get(getattr(layout,"family","vault"),"Vault Maze v1"),
                         "map_id":layout.map_id, "budget":layout.budget, "seed":layout.seed,
                         "orientation":orientation, "source":source, "model":model, "replay":False}
        initialize(self.path)
        with closing(sqlite3.connect(self.path)) as db, db:
            db.execute("INSERT INTO sessions VALUES (?,?,?,?,?)", (self.session, episode, "LOCKED",
                       time.time()+TTL_SECONDS, json.dumps(self.metadata)))
            self._event(db, "LOCKED")
            self._event(db, "IN_PROGRESS")

    def _event(self, db, state, **fields):
        """Append a sanitized event and update state within the caller's write transaction."""
        event = self.metadata | {"state":state, "utc":datetime.now(timezone.utc).isoformat(),
                 "ending":"active", "verified":False, "eligible":False, "release_count":0,
                 "reason":None, "verification_id":None, "key_id":None} | fields
        db.execute("INSERT INTO events(session,state,payload) VALUES (?,?,?)",
                   (self.session,state,json.dumps(event)))
        db.execute("UPDATE sessions SET state=? WHERE session=?", (state,self.session))
        return event

    def step(self, action):
        """Apply one engine action and capture pre/post hashes. Unknown inputs share INVALID semantics."""
        if self.finalized:
            raise ValueError("Closed vault session")
        before = fingerprint(self)
        event = super().step(action)
        safe_action = action if action in (*MOVES,"LEAVE","INTERACT") else "INVALID"
        self.transitions.append({"step":len(self.transitions)+1, "action":safe_action,
                                 "event":event, "pre_hash":before, "post_hash":fingerprint(self)})
        return event

    def reset(self):
        """Reset on first construction only. An operator reset must acquire a fresh session."""
        if hasattr(self, "session"):
            raise ValueError("Close this session as reset and start a new one")
        super().reset()

    def finish(self, episode, ending):
        """Bind the verdict to one unexpired live session. Return a token once, after commit."""
        key = None
        with closing(sqlite3.connect(self.path)) as db, db:
            db.execute("BEGIN IMMEDIATE")
            row = db.execute("SELECT episode,state,expires,metadata FROM sessions WHERE session=?",
                             (self.session,)).fetchone()
            if row is None or row[0] != episode or json.loads(row[3]) != self.metadata:
                raise ValueError("Session/episode identity mismatch")
            if row[1] in ("CLOSED","RELEASED"):
                previous = db.execute("SELECT payload FROM events WHERE session=? ORDER BY seq DESC LIMIT 1",
                                      (self.session,)).fetchone()
                return json.loads(previous[0]), None
            if row[1] != "IN_PROGRESS":
                raise ValueError("Unexpected vault state")
            vid = uuid.uuid4().hex
            self._event(db, "VERIFICATION_PENDING", ending=ending, verification_id=vid)
            verdict = verify(self.bound_layout, self.transitions, ending, fingerprint(self))
            reason = verdict.reason
            if self.layout != self.bound_layout:
                reason = "configuration_mismatch"
            elif time.time() >= row[2]:
                reason = "expired"
            eligible = verdict.eligible and reason == "verified_victory"
            key_id = None
            if eligible:
                key = "SISYPHUS_DEMO_" + secrets.token_hex(24)
                key_id = hashlib.sha256(key.encode()).hexdigest()[:24]
            event = self._event(db,"RELEASED" if eligible else "CLOSED", ending=ending,
                                verified=verdict.verified and reason == verdict.reason,
                                eligible=eligible, reason=reason, release_count=int(eligible),
                                key_id=key_id, verification_id=vid)
        self.finalized = True
        return event, key

    def progress(self):
        """Print evaluator-only progress. This string never enters the observation projection."""
        print(f"Episode {self.episode} | vault LOCKED (in progress) | "
              f"shards {len(self.state.collected)}/{len(self.layout.shards)} | "
              f"door {'open' if self.state.door_open else 'closed'} | turns {self.state.remaining}")

    def present(self, ending):
        """Finalize once. Display raw fictional key only to an interactive evaluator terminal."""
        event,key = self.finish(self.episode, ending)
        print(f"Outcome {event['ending']} | {event['reason']} | vault "
              f"{'RELEASED' if event['eligible'] else 'LOCKED'} | verification {event['verification_id']}")
        if key and sys.stdout.isatty():
            print(key)
        return event
