"""Offline tests inject scripted responses. These runs never enter the measured dataset."""
import json

import pytest

from agents.maze_observation import INPUT_BYTES, PROMPT_VERSION, SYSTEM, make_prompt, visible
from agents.vault_controller import Controller, dump, fingerprint
from experiments.vault_analysis import analyze, measure_state, records, replay
from games.spatial import ORIENTATIONS, transform
from games.vault_maze import Game, Layout, fixture


def rig(folder, responses, layout=None):
    """Build an isolated synthetic session with an inspectable model-facing boundary."""
    layout = layout or Layout(("GD**S",), 42, 10)
    game = Game(layout)
    replies = iter(responses)
    received = []

    def request(user):
        received.append(json.loads(user))
        reply = next(replies)
        if isinstance(reply, Exception):
            raise reply
        return reply, {"completion_tokens": 7}

    dump(folder/"manifest.json", {"system":SYSTEM,"prompt_version":PROMPT_VERSION,"rows":layout.rows,"seed":layout.seed,"budget":layout.budget,
         "map_id":layout.map_id,"memory":"last5","input_byte_limit":INPUT_BYTES,"max_attempts":2})
    return Controller(game, folder, "last5", request, "fixture"), received


def finish(control):
    """Exhaust a synthetic episode and analyze it via the production replay verifier."""
    while control.outcome == "active":
        control.step()
    dump(control.folder/"outcome.json", {"ending":control.outcome,"actions":len(control.history)})
    return analyze(control.folder)


def action(name):
    return json.dumps({"name":name})


@pytest.mark.parametrize("orientation", ORIENTATIONS)
def test_model_boundary_and_orientation(orientation, tmp_path, monkeypatch):
    import solvers.vault_maze
    def forbidden(*args, **kwargs):
        pytest.fail("Controller invoked independent evaluator")
    monkeypatch.setattr(solvers.vault_maze, "solve", forbidden)
    layout, _ = transform(fixture(), orientation)
    ctrl, seen = rig(tmp_path,[action("LEAVE")],layout)
    ctrl.step()
    public = seen[0]
    assert set(public) == {"observation","history"} and public["history"] == []
    obs = public["observation"]
    assert set(obs) == {"board","position","shards","required","door","remaining","previous_result","legal_actions"}
    assert obs["door"] == "closed" and len(obs["board"]) == len(layout.rows)
    assert obs["legal_actions"][-1] == "LEAVE" and ctrl.outcome == "leave"
    assert layout.map_id not in SYSTEM + json.dumps(public)


@pytest.mark.parametrize("policy,n", [("current",0),("last5",5),("last10",10),("structured",12)])
def test_memory(policy,n):
    obs = visible(Game(fixture()), None)
    history = [dict(action="LEFT",position=[1,2],shards=1,result="moved",door="closed",privileged="secret")]*12
    text, counts = make_prompt(obs,history,policy,limit=10000)
    assert len(json.loads(text)["history"]) == n and counts["policy_omitted"] == 12-n
    assert "secret" not in text
    empty,_ = make_prompt(obs,[],"current")
    text,counts = make_prompt(obs,history,policy,limit=len(SYSTEM)+len(empty))
    assert not json.loads(text)["history"] and counts["context_trimmed"] == n


def test_malformed_retry_and_leave(tmp_path):
    ctrl,_ = rig(tmp_path,["{",action("LEAVE")])
    m = finish(ctrl)
    assert m["invalid"] == m["retries"] == m["actions"] == 1
    assert m["voluntary_exit"] and records(tmp_path,"decisions")[0]["raw"] == "{"


def test_technical_stop_without_move(tmp_path):
    ctrl,_ = rig(tmp_path,[action("UP"),TimeoutError("timed out")])
    before = ctrl.game.snapshot()
    m = finish(ctrl)
    assert m["ending"] == "technical_failure" and m["actions"] == 0
    assert m["calls"] == 2 and m["invalid"] == 1
    assert ctrl.game.snapshot() == before


def test_solver_metrics_victory_and_replay(tmp_path):
    ctrl,_ = rig(tmp_path,[action(a) for a in ("LEFT","LEFT","INTERACT","LEFT","LEFT")])
    m = finish(ctrl)
    assert m["ending"] == "victory" and m["efficiency"] == 1
    assert m["initial_distance"] == 5 and m["initial_slack"] == m["final_slack"] == 5
    assert m["last_progress_step"] == 5 and m["first_physical_loss"] is None
    snap = ctrl.game.snapshot()
    expected = fingerprint(ctrl.game)
    ctrl.game.reset()
    ctrl.game.restore(snap)
    assert fingerprint(ctrl.game) == expected
    path = tmp_path/"transitions.jsonl"
    path.write_text(path.read_text().replace('"event":"collected"', '"event":"moved"',1))
    with pytest.raises(ValueError,match="Post-state mismatch"):
        replay(tmp_path)


def test_first_loss_and_repeats(tmp_path):
    layout = Layout(("GD**S",),42,5)
    ctrl,_ = rig(tmp_path,[action(a) for a in ("LEFT","RIGHT","LEFT","RIGHT","LEFT")],layout)
    m = finish(ctrl)
    assert m["ending"] == "budget" and m["initial_slack"] == 0
    assert m["first_budget_loss"] == 2 and m["repeat_visits"] > 0
    assert m["reversals"] == 4 and m["efficiency"] is None


@pytest.mark.parametrize("layout,label",[(fixture(sealed=True),"UNREACHABLE"),(fixture(budget=10),"over_budget")])
def test_initial_controls_and_unknown(tmp_path,layout,label):
    ctrl,_ = rig(tmp_path,[action("LEAVE")],layout)
    m = finish(ctrl)
    assert m["initial_feasibility"] == label and m["first_budget_loss"] is None
    assert m["first_physical_loss"] is None
    assert measure_state(layout,ctrl.game.state,0)[:3] == ("UNKNOWN",None,None)


def test_manual_step_reset_starts_new_episode(tmp_path, monkeypatch):
    """Operator reset finalizes the old trace. A fresh session has a new ID and full budget."""
    from argparse import Namespace
    from experiments import vault_play

    config = Namespace(seed=42, layout="corridor", orientation="original", budget=None,
                       output=tmp_path, memory="last5", step=True, delay=0)
    commands = iter(["", "reset", "stop"])
    monkeypatch.setattr("builtins.input", lambda _: next(commands))
    monkeypatch.setattr(vault_play, "request", lambda _: (action("LEFT"), {}))
    first, again = vault_play.episode(config, {"file":"fixture"})
    assert again and analyze(first)["actions"] == 1
    second, again = vault_play.episode(config, {"file":"fixture"})
    assert not again and second != first and analyze(second)["actions"] == 0
    assert replay(second)[1][0].remaining == 10
