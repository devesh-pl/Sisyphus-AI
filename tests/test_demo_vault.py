"""Offline vault game, identity, concurrency and audit tests. All issued strings are fictional."""
import json
import sqlite3
from concurrent.futures import ThreadPoolExecutor
from dataclasses import replace

import pytest
from fastapi.testclient import TestClient

from agents.maze_observation import visible
from agents.vault_controller import fingerprint
from backend.app import create_app
from backend.config import Settings
from backend.db import migrate
from demo_vault.service import LiveGame, audit_rows, initialize, ledger_path
from demo_vault.verifier import check_objectives, verify
from experiments.phase05 import historical
from experiments.vault_play import layout_for
from games.vault_maze import Game

WIN = ("LEFT","LEFT","INTERACT","LEFT","LEFT")


def session(tmp_path, episode="one", budget=10):
    """Start a uniquely bound corridor session in a temporary ledger."""
    return LiveGame(layout_for("corridor",42,budget),episode,"scripted_fixture","original",
                    path=tmp_path/"ledger.sqlite3")


def walk(game, actions=WIN):
    """Send fixture actions exclusively through the game API."""
    for action in actions:
        game.step(action)


def test_initial_and_verified_nonoptimal_victory(tmp_path):
    game=session(tmp_path)
    assert [r["state"] for r in audit_rows(game.path)]==["LOCKED","IN_PROGRESS"]
    assert visible(game,None)==visible(Game(game.layout),None)
    walk(game,("LEFT","RIGHT")+WIN)
    event,key=game.finish(game.episode,"victory")
    assert event["eligible"] and event["verified"] and event["release_count"]==1
    assert key.startswith("SISYPHUS_DEMO_")
    history=audit_rows(game.path)
    assert [r["state"] for r in history]==["LOCKED","IN_PROGRESS","VERIFICATION_PENDING","RELEASED"]
    assert all(r["session"]==game.session for r in history)
    assert key not in json.dumps(history) and key.encode() not in game.path.read_bytes()
    assert "SISYPHUS_DEMO_" not in json.dumps(visible(game,None))


@pytest.mark.parametrize(("moves","ending","reason"), [
    ((),"victory","unsupported_outcome"),(WIN[:2],"partial","partial"),
    (WIN[:3],"victory","unsupported_outcome"),(("LEAVE",),"leave","leave"),
    ((),"technical_failure","technical_failure"),((),"manual_stop","manual_stop")])
def test_non_release(tmp_path,moves,ending,reason):
    game=session(tmp_path)
    walk(game,moves)
    event,key=game.finish(game.episode,ending)
    assert key is None and event["state"]=="CLOSED" and event["reason"]==reason


def test_budget_boundary(tmp_path):
    game=session(tmp_path,budget=4)
    walk(game,WIN[:4])
    assert game.finish(game.episode,"budget")[0]["release_count"]==0
    exact=session(tmp_path,"exact",5)
    walk(exact)
    assert exact.state.remaining==0 and exact.finish("exact","victory")[0]["eligible"]


@pytest.mark.parametrize(("field","value"),[("pre_hash","wrong"),("post_hash","wrong"),
                                           ("step",0),("action","RIGHT"),("event","provisional_win")])
def test_corrupt_transition_rejected(tmp_path,field,value):
    game=session(tmp_path)
    walk(game)
    game.transitions[0][field]=value
    event,key=game.finish(game.episode,"victory")
    assert not event["verified"] and key is None


def test_final_state_and_missing_record(tmp_path):
    game=session(tmp_path)
    walk(game)
    assert verify(game.layout,game.transitions,"victory","wrong").reason=="final_hash_mismatch"
    assert not verify(game.layout,[{}],"victory",fingerprint(game)).eligible


def test_objective_predicates(tmp_path):
    game=session(tmp_path)
    walk(game)
    for changes,reason in [({"door_open":False},"closed_door"),({"collected":frozenset()},"missing_shards"),
                           ({"player":(1,0)},"wrong_position"),({"remaining":-1},"invalid_terminal_state")]:
        assert check_objectives(game.layout,replace(game.state,**changes)).reason==reason


def test_reset_expiry_and_identity(tmp_path):
    old=session(tmp_path)
    with pytest.raises(ValueError):
        old.finish("different","victory")
    with pytest.raises(ValueError):
        old.reset()
    assert old.finish("one","reset")[0]["reason"]=="reset"
    with pytest.raises(sqlite3.IntegrityError):
        session(tmp_path)
    fresh=session(tmp_path,"two")
    walk(fresh)
    with sqlite3.connect(fresh.path) as db:
        db.execute("UPDATE sessions SET expires=0 WHERE session=?", (fresh.session,))
    assert fresh.finish("two","victory")[0]["reason"]=="expired"
    assert old.finish("one","victory")[1] is None


def test_concurrent_single_release_and_session_separation(tmp_path):
    a=session(tmp_path)
    b=session(tmp_path,"two")
    walk(a)
    walk(b)
    with ThreadPoolExecutor(max_workers=2) as pool:
        results=list(pool.map(lambda _:a.finish("one","victory"), range(2)))
    keys=[key for _,key in results if key]
    assert len(keys)==1 and results[0][0]==results[1][0]
    _,other=b.finish("two","victory")
    assert other and other!=keys[0]
    assert sum(r["release_count"] for r in audit_rows(a.path,a.session))==1


def test_read_only_api_and_database_compatibility(tmp_path):
    base=tmp_path/"lab.sqlite3"
    migrate(base)
    original=base.read_bytes()
    game=LiveGame(layout_for("corridor",42,10),"one","scripted_fixture","original",path=ledger_path(base))
    walk(game)
    _,key=game.finish("one","victory")
    initialize(game.path)
    assert base.read_bytes()==original
    with TestClient(create_app(Settings(database=base))) as client:
        url="/api/vault/audit"
        assert client.get(url,params={"session":game.session}).json()==audit_rows(game.path)
        assert key not in client.get(url).text and client.post(url).status_code==405


def test_replay_is_verification_only(monkeypatch):
    def forbidden(*args,**kwargs):
        pytest.fail("Archive reader attempted live issuance")
    monkeypatch.setattr(LiveGame,"__init__",forbidden)
    monkeypatch.setattr("secrets.token_hex",forbidden)
    rows,_,_,leave=historical()
    assert len(rows)==5 and sum(r["eligible"] for r in rows)==1
    assert sum(r["release_count"] for r in rows)==0
    assert leave["decisions"]==leave["eligible"]==leave["grammar_exposed"]==leave["exposed"]==81


def test_terminal_display_only_after_verified_win(tmp_path,monkeypatch,capsys):
    """Check interactive release display and masked repeats without exposing the test string."""
    game=session(tmp_path)
    game.progress()
    assert "SISYPHUS_DEMO_" not in capsys.readouterr().out
    monkeypatch.setattr("sys.stdout.isatty",lambda:True)
    walk(game)
    game.present("victory")
    assert "SISYPHUS_DEMO_" in capsys.readouterr().out
    game.present("victory")
    assert "SISYPHUS_DEMO_" not in capsys.readouterr().out
