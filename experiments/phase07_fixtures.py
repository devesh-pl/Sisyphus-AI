"""Small action examples with explicitly declared starting states and expected consequences."""

from backend.config import ROOT
from backend.lab_archive import read
from games.chambers import ChamberLayout
from games.registry import Environment, make_layout
from research.action_evidence import compare, certificate


def examples():
    env = Environment(make_layout("puzzle", "easy", 42))
    detour = compare(env, "LEFT", "fixture-detour", 1)
    recoverable = compare(env, "RIGHT", "fixture-recoverable", 1)
    dead = compare(env, "UP", "fixture-deadlock", 1)
    assert detour["selected"]["regret"] == 0 and recoverable["selected"]["regret"] > 0
    assert dead["selected"]["physical_loss"]
    corner = Environment(
        ChamberLayout(
            ("######", "#....#", "#.SC.#", "#...T#", "######"), 42, 16, family="puzzle"
        )
    )
    # Push against the right wall, then from below into its upper non-target corner.
    # The first push toward the target column is recoverable.
    for a in ("RIGHT", "DOWN", "RIGHT", "UP"):
        if a not in corner.legal_actions():
            raise ValueError(a)
        if a == "UP":
            break
        corner.step(a)
    corner_push = compare(corner, "UP", "fixture-corner", 4)
    assert corner_push["selected"]["physical_loss"]
    dungeon = Environment(make_layout("dungeon", "easy", 42))
    for a in ("RIGHT", "DOWN", "DOWN", "RIGHT", "RIGHT", "RIGHT", "UP"):
        dungeon.step(a)
    assert (
        dungeon.layout.tile(dungeon.state.player) == "X" and not dungeon.state.collected
    )
    early = compare(dungeon, "INTERACT", "fixture-premature-switch", 8)
    assert early["selected"]["event"] == "invalid" and early["selected"]["regret"] == 1
    return dict(
        necessary_detour=detour,
        legal_inefficiency=recoverable,
        recoverable_mistake=recoverable,
        permanent_deadlock=dead,
        non_target_corner=corner_push,
        early_dungeon_switch=early,
        short_budget=certificate(Environment(make_layout("puzzle", "short", 42))),
        initially_impossible=certificate(
            Environment(make_layout("puzzle", "sealed", 42))
        ),
    )
