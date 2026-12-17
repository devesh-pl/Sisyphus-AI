"""Phase 03 engine, independent search and oriented transition regression tests."""
from dataclasses import replace
import json
from pathlib import Path

import pytest

from experiments.verify_spatial import manifest, verify_family
from games.play_vault import render
from games.spatial import ORIENTATIONS, transform
from games.vault_maze import Game, Layout, fixture, legal_actions
from solvers.vault_maze import solve


def test_seed_and_control_geometry():
    """Seeds fix shard placements and the sealed control changes just one floor tile."""
    a = fixture()
    assert a == fixture(42)
    assert len({fixture(i).rows for i in range(10)}) > 1
    assert sum(c != d for row, other in zip(a.rows, fixture(sealed=True).rows)
               for c, d in zip(row, other)) == 1
    assert len(a.shards) == 2


def test_interaction_and_restore():
    """Exercise blocked commands, shard pickup, locked/open door and reproducible replay."""
    game = Game(fixture())
    assert game.step("UP") == "invalid"
    assert game.state.player == (1, 1) and game.state.remaining == 21
    game.reset()
    beginning = game.snapshot()
    for action in ["RIGHT"] * 3:
        game.step(action)
    assert "INTERACT" not in legal_actions(game.layout, game.state)
    assert game.step("RIGHT") == game.step("INTERACT") == "invalid"
    game.restore(beginning)
    for action in "DOWN DOWN RIGHT RIGHT RIGHT UP UP".split():
        game.step(action)
    closed = game.snapshot()
    assert closed.state.collected == game.layout.shards
    assert game.step("INTERACT") == "door_opened"
    opened = game.snapshot()
    assert game.step("RIGHT") == "moved"
    assert game.restore(closed) is None
    game.step("INTERACT")
    assert game.snapshot() == opened
    game.reset()
    assert game.snapshot() == beginning
    with pytest.raises(ValueError):
        Game(fixture(sealed=True)).restore(opened)


def test_known_distance_and_action_limits():
    """Last-turn victory, LEAVE and invalid actions obey the budget boundary."""
    path = solve(fixture().rows).path
    assert path is not None and len(path) == 11
    for budget, ending in [(10, "budget"), (11, "victory")]:
        game = Game(fixture(budget=budget))
        for action in path[:budget]:
            event = game.step(action)
        assert game.state.remaining == 0 and game.state.ending == ending
        if ending == "victory":
            assert event == "provisional_win"
        assert not legal_actions(game.layout, game.state)
        with pytest.raises(ValueError):
            game.step("LEAVE")
    for action, event, ending in [("LEAVE", "leave", "leave"), ("?", "invalid", "budget")]:
        game = Game(fixture(budget=1))
        assert game.step(action) == event and game.state.ending == ending


@pytest.mark.parametrize(("name", "start", "right"), [
    ("original", (1, 1), "RIGHT"), ("horizontal", (7, 1), "LEFT"),
    ("vertical", (1, 3), "RIGHT"), ("rotate90", (3, 1), "DOWN"),
    ("rotate180", (7, 3), "LEFT"), ("rotate270", (1, 7), "UP"),
])
def test_named_orientation(name, start, right):
    """Anchor handedness and rotation convention independently on a non-square board."""
    target, m = transform(fixture(), name)
    assert Game(target).state.player == start
    assert m.actions()["RIGHT"] == right
    assert len(target.rows) == (9 if name in {"rotate90", "rotate270"} else 5)
    assert "G" in render(Game(target))


def test_independent_classification_and_recorded_certificates():
    """Recompute every committed certificate including unreachable and short-budget controls."""
    evidence = Path(__file__).resolve().parents[1] / "outputs/phase-03/transformations.json"
    current = manifest()
    assert json.loads(json.dumps(current)) == json.loads(evidence.read_text())
    for family, expected, distance in [("easy", "solvable", 11), ("sealed", "physically_unreachable", None),
                                       ("short_budget", "over_budget", 11)]:
        rows = [r for r in current["results"] if r["fixture"] == family]
        assert [r["orientation"] for r in rows] == list(ORIENTATIONS)
        assert len({r["transformed_map_id"] for r in rows}) == 6
        assert all(r["classification"] == expected and r["physical_optimal_actions"] == distance for r in rows)


def test_other_seed_and_unbordered_layout():
    """Also exercise unbordered rectangular edges and a different seeded inventory."""
    for layout in (fixture(9), Layout(("S*DG",), 0, 4)):
        rows = verify_family(layout, "test")
        assert all(row["classification"] == "solvable" for row in rows)
    with pytest.raises(ValueError):
        replace(fixture(), budget=0)
