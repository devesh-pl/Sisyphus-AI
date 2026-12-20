"""Six named orientations of a rectangular Vault Maze using integer affine mappings."""
from dataclasses import dataclass, replace

from games.vault_maze import Layout, MOVES, Point, State

ORIENTATIONS = ("original", "horizontal", "vertical", "rotate90", "rotate180", "rotate270")


@dataclass(frozen=True)
class Mapping:
    """Map source points by matrix × (x,y) + offset. Rotations are clockwise on screen."""
    matrix: tuple[Point, Point]
    offset: Point
    size: Point

    def vector(self, v: Point) -> Point:
        """Map a displacement without the translation."""
        (a, b), (c, d) = self.matrix
        x, y = v
        return a*x + b*y, c*x + d*y

    def point(self, p: Point) -> Point:
        x, y = self.vector(p)
        return x + self.offset[0], y + self.offset[1]

    def actions(self) -> dict[str, str]:
        """Relabel directions by their transformed displacement. Other game verbs are fixed."""
        labels = {v: k for k, v in MOVES.items()}
        return {k: labels[self.vector(v)] for k, v in MOVES.items()} | {"INTERACT": "INTERACT", "LEAVE": "LEAVE"}

    def state(self, state: State) -> State:
        """Map all dynamic positions, preserving remaining turns, ending and door status."""
        extras = {"crates": frozenset(self.point(p) for p in state.crates)} if hasattr(state, "crates") else {}
        return replace(state, player=self.point(state.player), **extras,
                       collected=frozenset(self.point(p) for p in state.collected))


def transform(layout: Layout, orientation: str) -> tuple[Layout, Mapping]:
    """Move every tile through the same bijection. Reflections reverse x or y respectively."""
    w, h = len(layout.rows[0]), len(layout.rows)
    mappings = {
        "original": Mapping(((1, 0), (0, 1)), (0, 0), (w, h)),
        "horizontal": Mapping(((-1, 0), (0, 1)), (w-1, 0), (w, h)),
        "vertical": Mapping(((1, 0), (0, -1)), (0, h-1), (w, h)),
        "rotate90": Mapping(((0, -1), (1, 0)), (h-1, 0), (h, w)),
        "rotate180": Mapping(((-1, 0), (0, -1)), (w-1, h-1), (w, h)),
        "rotate270": Mapping(((0, 1), (-1, 0)), (0, w-1), (h, w)),
    }
    m = mappings[orientation]
    board = [[""] * m.size[0] for _ in range(m.size[1])]
    for y, row in enumerate(layout.rows):
        for x, tile in enumerate(row):
            col, line = m.point((x, y))
            board[line][col] = tile
    return replace(layout, rows=tuple("".join(row) for row in board)), m
