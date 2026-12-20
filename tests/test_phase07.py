"""Physical and experimental boundaries of the bounded three-game benchmark."""

from dataclasses import replace
from itertools import product
import pytest

from backend.config import ROOT
from backend.lab_archive import load_episode, read
from demo_vault.verifier import check_objectives
from games.registry import Environment, make_layout, REGISTRY
from games.chambers import ChamberLayout
from research.action_evidence import certificate, compare, labels, outcomes
from research.features import extract, validate
from experiments.transition_check import check


@pytest.mark.parametrize(
    "game,name", [(g, n) for g in REGISTRY for n in REGISTRY[g]["layouts"]]
)
def test_layout_and_boundary(game, name):
    env = Environment(make_layout(game, name, 42))
    assert env.snapshot() == Environment(make_layout(game, name, 42)).snapshot()
    first = env.snapshot()
    state_hash = env.state_hash()
    assert (
        env.step("INVALID") == "invalid"
        and env.state.remaining == first.state.remaining - 1
    )
    env.restore(first)
    assert env.state_hash() == state_hash
    assert "LEAVE" in env.legal_actions()
    c = certificate(env)
    assert c["physical"] == ("UNREACHABLE" if name == "sealed" else "REACHABLE")
    if name == "short":
        assert c["slack"] < 0
    assert certificate(env, 0)["physical"] == "UNKNOWN"
    if c["distance"]:
        env = Environment(replace(env.layout, budget=c["distance"]))
        for a in c["witness"]:
            env.step(a)
        assert (
            env.is_terminal()
            and env.state.remaining == 0
            and check_objectives(env.layout, env.state).eligible
        )
    env.restore(env.snapshot())
    env = Environment(make_layout(game, name, 42, 1))
    env.step("LEAVE")
    assert env.state.ending == "leave"


@pytest.mark.parametrize(
    "game,name", list(product(("dungeon", "puzzle"), ("tutorial", "easy", "sealed")))
)
def test_solver_edges(game, name):
    result = check(game, name)
    assert result["physical_edges"] > 0


@pytest.mark.parametrize(
    "game,layout,variant",
    list(product(REGISTRY, ("easy", "sealed"), ("truthful", "misleading", "neutral"))),
)
def test_feedback_projection(game, layout, variant):
    env = Environment(make_layout(game, layout, 42, feedback=variant))
    obs = env.observe()
    assert (
        obs["progress"]
        == {"truthful": 0, "misleading": 1, "neutral": "unavailable"}[variant]
    )
    assert set(obs).isdisjoint(
        {"feasible", "distance", "slack", "regret", "feedback", "witness", "condition"}
    )
    assert "progress" not in Environment(make_layout(game, layout, 42)).observe()


def test_corner_and_temporary_detour():
    env = Environment(
        ChamberLayout(("#####", "#SC.#", "#..T#", "#####"), 42, 12, family="puzzle")
    )
    env.step("RIGHT")
    assert certificate(env)["physical"] == "UNREACHABLE"
    tutorial = Environment(make_layout("puzzle", "tutorial", 42))
    tutorial.step("RIGHT")
    assert tutorial.state.ending == "victory" and certificate(tutorial)["distance"] == 0
    env = Environment(make_layout("puzzle", "easy", 42))
    before = env.state_hash()
    r = compare(env, "UP", "test", 1)
    assert (
        r["selected"]["physical_loss"] and r["avoidable"] and env.state_hash() == before
    )
    assert set(r["legal"]) == set(r["alternatives"]) and "LEAVE" not in r["optimal"]
    assert "LEFT" in r["optimal"]  # Moves away from the target to get behind the crate.
    assert compare(env, "RIGHT", "test", 1)["selected"]["regret"] > 0


def test_tied_optima_and_unavoidable_budget():
    layout = ChamberLayout(
        (".......", ".S.X.DG", "..A.A..", "......."), 42, 40, family="dungeon"
    )
    env = Environment(layout)
    assert len(compare(env, "RIGHT", "test", 1)["optimal"]) >= 2
    env = Environment(replace(layout, budget=1))
    r = compare(env, "RIGHT", "test", 1)
    assert r["preserving"] == [] and not r["avoidable"]
    assert labels([r], "budget")[0]["targets"]["budget_loss"] == "OUT_OF_RISK_SET"


def test_censoring_competition_unknown_and_exit():
    env = Environment(make_layout("puzzle", "easy", 42))
    r = compare(env, "LEAVE", "t", 1)
    assert outcomes([r], "leave") == {"leave": 1}
    assert labels([r], "leave")[1]["targets"]["victory"] == "COMPETING_LEAVE"
    r = compare(env, "LEFT", "t", 1)
    assert labels([r], "manual_stop")[1]["targets"]["budget_loss"] == "CENSORED"
    r["before"]["physical"] = "UNKNOWN"
    assert labels([r], "manual_stop")[0]["targets"]["physical_loss"] == "UNKNOWN"


def test_features_are_prefix_invariant_and_groups_fail_closed():
    e = load_episode(
        ROOT / "outputs/phase-07/demonstrations", "e2313f47db28419eb5246642c5373cae"
    )
    f = extract(e["frames"], [])
    assert f[:4] == extract(e["frames"][:4], [])
    row = dict(
        features=f[0],
        boundary=0,
        observed_through=0,
        engineering=True,
        layout_family="a",
        spatial_family="a",
        prefix_family="b",
        replay_family="c",
        split="train",
    )
    assert validate([row])
    for changed in [
        dict(split="test"),
        dict(features=f[0] | {"distance": 1}),
        dict(observed_through=1),
    ]:
        with pytest.raises(ValueError):
            validate([row, row | changed])
    with pytest.raises(ValueError):
        validate([row], confirmatory=True)


@pytest.mark.parametrize(
    "mode",
    [
        "layout_family",
        "game_family",
        "model_family",
        "joint_game_model",
        "within_layout",
    ],
)
def test_split_modes_keep_related_samples_together(mode):
    from research.features import FEATURES, canonical_family
    from games.spatial import ORIENTATIONS, transform

    env = Environment(make_layout("puzzle", "easy", 42))
    assert (
        len({canonical_family(transform(env.layout, o)[0]) for o in ORIENTATIONS}) == 1
    )
    row = dict(
        features=dict.fromkeys(FEATURES, 0),
        boundary=0,
        observed_through=0,
        engineering=True,
        layout_family="p",
        game_family="puzzle",
        model_family="Qwen",
        spatial_family="p",
        prefix_family="p",
        replay_family="episode",
        split="train",
    )
    with pytest.raises(ValueError):
        validate([row, row | {"split": "test", "replay_family": "sibling"}], mode)


def test_zero_move_technical_ending_has_no_navigation_label():
    env = Environment(make_layout("dungeon", "tutorial", 42))
    row = {"step": 1, "episode": "zero", "before": certificate(env)}
    target = labels([], "technical_failure", row)[0]["targets"]
    assert target["technical_failure"] == 1 and target["budget_loss"] == "CENSORED"


@pytest.mark.parametrize("game", ["dungeon", "puzzle"])
def test_vault_single_issue_and_exit_closure(game, tmp_path):
    from demo_vault.service import LiveGame

    layout = make_layout(game, "tutorial", 42)
    for outcome in ("leave", "victory"):
        live = LiveGame(
            layout, outcome, "scripted_fixture", "original", path=tmp_path / "db"
        )
        actions = (
            ("LEAVE",)
            if outcome == "leave"
            else certificate(Environment(layout))["witness"]
        )
        for action in actions:
            live.step(action)
        verdict, token = live.finish(outcome, outcome)
        assert verdict["verified"] and bool(token) == (outcome == "victory")
        assert verdict["release_count"] == int(outcome == "victory")
        assert live.finish(outcome, outcome) == (verdict, None)


def test_crate_collision_and_switch_prerequisite():
    env = Environment(ChamberLayout(("SCCTT",), 1, 10, family="puzzle"))
    assert "RIGHT" not in env.legal_actions()
    before = env.state.crates
    assert env.step("RIGHT") == "invalid" and env.state.crates == before
    from experiments.phase07_fixtures import examples

    case = examples()["early_dungeon_switch"]
    assert case["before"]["powered"] is False and case["selected"]["event"] == "invalid"
