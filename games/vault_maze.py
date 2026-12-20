"""Vault Maze v1. Coordinates are (x, y), with the origin at the upper left."""
from dataclasses import dataclass, replace
from functools import cached_property
from hashlib import sha256
from random import Random

Point = tuple[int, int]
MOVES = {"UP": (0, -1), "RIGHT": (1, 0), "DOWN": (0, 1), "LEFT": (-1, 0)}


@dataclass(frozen=True)
class Layout:
    """Immutable rectangular map with one start, door and goal and at least one shard."""
    rows: tuple[str, ...]
    seed: int
    budget: int
    feedback: str = "baseline"

    def __post_init__(self):
        tiles = "".join(self.rows)
        if (not self.rows or not self.rows[0] or any(len(row) != len(self.rows[0]) for row in self.rows)
                or set(tiles) - set("#.S*DG") or any(tiles.count(c) != 1 for c in "SDG")
                or "*" not in tiles or self.budget < 1):
            raise ValueError("Invalid rectangular Vault Maze layout or budget")

    @cached_property
    def map_id(self) -> str:
        """Fingerprint oriented geometry. Budget and seed are separate manifest fields."""
        return "vm1-" + sha256("\n".join(self.rows).encode()).hexdigest()

    def positions(self, tile: str) -> frozenset[Point]:
        """Return every position of the requested tile in the base layout."""
        return frozenset((x, y) for y, row in enumerate(self.rows) for x, c in enumerate(row) if c == tile)

    @cached_property
    def shards(self) -> frozenset[Point]:
        return self.positions("*")

    @cached_property
    def door(self) -> Point:
        return next(iter(self.positions("D")))

    def tile(self, point: Point) -> str:
        """Treat the space beyond the rectangular board as wall."""
        x, y = point
        if 0 <= y < len(self.rows) and 0 <= x < len(self.rows[0]):
            return self.rows[y][x]
        return "#"


def fixture(seed: int = 42, sealed: bool = False, budget: int = 22) -> Layout:
    """Place two required shards on a loop. Sealing one passage isolates the goal."""
    rows = [list(row) for row in ("#########", "#S...D.G#", "#.##.####", "#....####", "#########")]
    candidates = [(1, 2), (1, 3), (4, 2), (4, 3), (3, 1), (2, 3)]
    for x, y in Random(seed).sample(candidates, 2):
        rows[y][x] = "*"
    if sealed:
        rows[1][6] = "#"
    return Layout(tuple("".join(row) for row in rows), seed, budget)


@dataclass(frozen=True)
class State:
    """A decision boundary. Collected positions identify individual persistent shards."""
    player: Point
    collected: frozenset[Point]
    door_open: bool
    remaining: int
    ending: str = "active"


def initial(layout: Layout) -> State:
    """Return the reset state with a closed door and full budget."""
    return State(next(iter(layout.positions("S"))), frozenset(), False, layout.budget)


def legal_actions(layout: Layout, state: State) -> tuple[str, ...]:
    """List traversable cardinal moves, available door interaction and voluntary exit."""
    if state.ending != "active":
        return ()
    if hasattr(layout,"family"):
        from games.chambers import legal
        return legal(layout,state)
    x, y = state.player
    actions = []
    for action, (dx, dy) in MOVES.items():
        tile = layout.tile((x + dx, y + dy))
        if tile != "#" and (tile != "D" or state.door_open):
            actions.append(action)
    a, b = layout.door
    if not state.door_open and state.collected == layout.shards and abs(x-a) + abs(y-b) == 1:
        actions.append("INTERACT")
    return (*actions, "LEAVE")


def advance(layout: Layout, state: State, action: str) -> tuple[State, str]:
    """Spend one turn, including illegal attempts. A last-turn victory or exit takes priority."""
    if state.ending != "active":
        raise ValueError("Session has ended")
    remaining = state.remaining - 1
    after = replace(state, remaining=remaining)
    event = "invalid"
    if action in legal_actions(layout, state):
        if action == "LEAVE":
            return replace(after, ending="leave"), "leave"
        if action == "INTERACT":
            after = replace(after, door_open=True)
            event = "door_opened"
        else:
            x, y = state.player
            dx, dy = MOVES[action]
            point = x + dx, y + dy
            after = replace(after, player=point)
            event = "moved"
            if point in layout.shards - state.collected:
                after = replace(after, collected=state.collected | {point})
                event = "collected"
            if layout.tile(point) == "G" and after.collected == layout.shards:
                return replace(after, ending="victory"), "provisional_win"
    if remaining == 0:
        after = replace(after, ending="budget")
    return after, event


@dataclass(frozen=True)
class Snapshot:
    """Trusted in-memory checkpoint containing layout identity, rules budget and state."""
    layout: Layout
    state: State


class Game:
    """Mutable human-play session wrapping the deterministic transition function."""
    def __init__(self, layout: Layout):
        self.layout = layout
        self.reset()

    def reset(self):
        if hasattr(self.layout,"family"):
            from games.chambers import initial as chamber_initial
            self.state=chamber_initial(self.layout)
        else:
            self.state = initial(self.layout)

    def step(self, action: str) -> str:
        """Apply one game action and return its observable event."""
        transition=advance
        if hasattr(self.layout,"family"):
            from games.chambers import advance as transition
        self.state, event = transition(self.layout, self.state, action)
        return event

    def snapshot(self) -> Snapshot:
        return Snapshot(self.layout, self.state)

    def restore(self, snapshot: Snapshot):
        """Restore a trusted snapshot from the same layout, seed and budget."""
        if snapshot.layout != self.layout:
            raise ValueError("Snapshot belongs to another layout or configuration")
        self.state = snapshot.state
