"""Synthetic Phase 01 tests. No test calls a model or opens a public socket."""
import sqlite3

from fastapi.testclient import TestClient
from pydantic import ValidationError
import pytest

from backend.app import create_app
from backend.config import Settings
from backend.contracts import Trace, Observation
from backend.db import migrate


def test_database_and_health(tmp_path):
    """Two boots reuse a single durable migration and report the same revision."""
    path = tmp_path / "db"
    for _ in range(2):
        with TestClient(create_app(Settings(database=path))) as client:
            assert client.get("/api/health").json() == {"status": "ready", "schema_version": 2}
    with sqlite3.connect(path) as db:
        assert db.execute("SELECT revision FROM schema_history").fetchall() == [(1,), (2,)]
        db.execute("PRAGMA user_version=3")
    with pytest.raises(RuntimeError):
        migrate(path)


def test_contract_boundary():
    """Round-trip an evaluator trace and reject privileged keys at the visible boundary."""
    visible = {"board": [["@"]], "legal_actions": ["LEAVE"], "remaining": 1}
    audit = {"seed": {"game": "fixture", "generator_version": "test", "value": 0},
             "reachable": "unknown", "pre_hash": "a", "post_hash": "b"}
    trace = Trace.model_validate(dict(run_id="fixture", step=1, observation=visible,
                                      action={"name": "LEAVE"}, outcome={"kind": "leave"}, audit=audit))
    assert Trace.model_validate_json(trace.model_dump_json()) == trace
    assert trace.observation.model_dump(exclude_defaults=True) == visible
    for addition in ({"audit": audit}, audit, {"remaining": -1}, {"version": 2}):
        with pytest.raises(ValidationError):
            Observation.model_validate(visible | addition)


def test_invalid_port(monkeypatch):
    """Reject invalid environment settings before opening a socket."""
    monkeypatch.setenv("SISYPHUS_PORT", "65536")
    with pytest.raises(ValidationError):
        Settings.from_env()
