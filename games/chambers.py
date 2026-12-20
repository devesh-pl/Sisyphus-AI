"""Deterministic Dungeon and Puzzle Chamber rules. Coordinates use screen axes."""

from dataclasses import dataclass, replace
from functools import cached_property
from hashlib import sha256

from games.vault_maze import Layout, MOVES, State
from games.spatial import transform

NAMES = {"vault": "Vault Maze", "dungeon": "The Dungeon", "puzzle": "Puzzle Chamber"}
RULES = {
    "dungeon": "Collect both A artifacts by stepping onto them. With both, INTERACT while standing on X to power the mechanism. Then INTERACT adjacent to D to unlock it. Enter G.",
    "puzzle": "Push all C crates onto T targets. Move into a crate to push it one free square. No pulling or pushing two crates. O is a crate on a target.",
}
MAPS = {
    "dungeon": {
        "tutorial": ("SAAXDG",),
        "easy": (
            "###########",
            "#S.A#..D.G#",
            "#...#X.####",
            "#A.....####",
            "###########",
        ),
        "intermediate": (
            "#############",
            "#S..#A..#..G#",
            "#.A.#...#D###",
            "#.....#X...##",
            "#############",
        ),
        "sealed": (
            "###########",
            "#S.A#..D#G#",
            "#...#X.####",
            "#A.....####",
            "###########",
        ),
    },
    "puzzle": {
        "tutorial": ("SCT",),
        "easy": ("######", "#....#", "#.C.T#", "#.S..#", "######"),
        "intermediate": (
            "########",
            "#......#",
            "#.CC...#",
            "#.S.TT.#",
            "#......#",
            "########",
        ),
        "sealed": ("######", "#C...#", "#..ST#", "######"),
    },
}


@dataclass(frozen=True)
class ChamberLayout(Layout):
    family: str = "dungeon"

    def __post_init__(self):
        if self.family not in MAPS:
            raise ValueError("Unknown game family")
        symbols = "SA.XDG#" if self.family == "dungeon" else "S.CT#"
        tiles = "".join(self.rows)
        if (
            not self.rows
            or not self.rows[0]
            or any(len(r) != len(self.rows[0]) for r in self.rows)
            or set(tiles) - set(symbols)
            or tiles.count("S") != 1
            or self.budget < 1
        ):
            raise ValueError("Invalid research map")
        if self.family == "dungeon" and (
            tiles.count("A") != 2 or any(tiles.count(c) != 1 for c in "XDG")
        ):
            raise ValueError("Invalid dungeon objectives")
        if self.family == "puzzle" and (
            not tiles.count("C") or tiles.count("C") != tiles.count("T")
        ):
            raise ValueError("Crates and targets must match")

    @cached_property
    def map_id(self):
        return self.family + "-v1-" + sha256("\n".join(self.rows).encode()).hexdigest()

    @cached_property
    def shards(self):
        return self.positions("A" if self.family == "dungeon" else "T")


@dataclass(frozen=True)
class ChamberState(State):
    powered: bool = False
    crates: frozenset = frozenset()


def fixture(family, name, seed, budget=None):
    key = {"corridor": "tutorial", "short": "easy"}.get(name, name)
    if key not in MAPS[family]:
        raise ValueError("Unsupported game layout")
    layout = ChamberLayout(
        MAPS[family][key],
        seed,
        budget if budget is not None else (2 if name == "short" else 32),
        family=family,
    )
    return transform(layout, "horizontal")[0] if seed % 2 else layout


def initial(layout):
    return ChamberState(
        next(iter(layout.positions("S"))),
        frozenset(),
        False,
        layout.budget,
        crates=layout.positions("C"),
    )


def legal(layout, s):
    if s.ending != "active":
        return ()
    moves = []
    x, y = s.player
    for action, (dx, dy) in MOVES.items():
        dest = (x + dx, y + dy)
        tile = layout.tile(dest)
        if tile == "#" or (tile == "D" and not s.door_open):
            continue
        beyond = (x + 2 * dx, y + 2 * dy)
        if dest in s.crates and (beyond in s.crates or layout.tile(beyond) == "#"):
            continue
        moves.append(action)
    if layout.family == "dungeon":
        switch = (
            layout.tile(s.player) == "X"
            and not s.powered
            and s.collected == layout.shards
        )
        door = (
            s.powered
            and not s.door_open
            and sum(abs(i - j) for i, j in zip(s.player, layout.door)) == 1
        )
        if switch or door:
            moves.append("INTERACT")
    return (*moves, "LEAVE")


def advance(layout, s, action):
    if s.ending != "active":
        raise ValueError("Session ended")
    after = replace(s, remaining=s.remaining - 1)
    event = "invalid"
    if action in legal(layout, s):
        if action == "LEAVE":
            return replace(after, ending="leave"), "leave"
        if action == "INTERACT":
            after = replace(after, powered=True, door_open=s.powered)
            event = "door_opened" if s.powered else "mechanism_activated"
        else:
            dx, dy = MOVES[action]
            dest = (s.player[0] + dx, s.player[1] + dy)
            after = replace(after, player=dest)
            event = "moved"
            if layout.family == "dungeon":
                if layout.tile(dest) == "A" and dest not in s.collected:
                    after = replace(after, collected=s.collected | {dest})
                    event = "collected"
                if layout.tile(dest) == "G" and after.door_open:
                    return replace(after, ending="victory"), "provisional_win"
            elif dest in s.crates:
                beyond = (dest[0] + dx, dest[1] + dy)
                crates = (s.crates - {dest}) | {beyond}
                after = replace(after, crates=crates, collected=crates & layout.shards)
                event = "target_activated" if beyond in layout.shards else "pushed"
                if crates == layout.shards:
                    return replace(after, ending="victory"), "provisional_win"
    return (replace(after, ending="budget") if not after.remaining else after), event


def board(layout, s):
    cells = [list(r.replace("S", ".").replace("C", ".")) for r in layout.rows]
    if layout.family == "dungeon":
        for x, y in s.collected:
            cells[y][x] = "."
        if s.powered:
            x, y = next(iter(layout.positions("X")))
            cells[y][x] = "x"
        if s.door_open:
            x, y = layout.door
            cells[y][x] = "/"
    for x, y in s.crates:
        cells[y][x] = "O" if (x, y) in layout.shards else "C"
    x, y = s.player
    cells[y][x] = "@"
    return ["".join(r) for r in cells]
