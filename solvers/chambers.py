"""Exact unit-cost search on immutable terrain, independent of the playable engine."""

from collections import deque
from solvers.vault_maze import Result

DIRECTIONS = (("UP", 0, -1), ("DOWN", 0, 1), ("LEFT", -1, 0), ("RIGHT", 1, 0))


def successors(cells, family, node, objectives):
    """Physical graph excludes voluntary exit, budget and invalid self-loops."""
    pos, items, switch, door = node
    x, y = pos
    for action, dx, dy in DIRECTIONS:
        dest = x + dx, y + dy
        if dest not in cells or cells[dest] == "D" and not door:
            continue
        updated = items
        if family == "dungeon" and dest in objectives:
            updated = items | {dest}
        if family == "puzzle" and dest in items:
            far = dest[0] + dx, dest[1] + dy
            if far not in cells or far in items:
                continue
            updated = (items - {dest}) | {far}
        yield action, (dest, updated, switch, door)
    if family == "dungeon" and not door:
        if not switch and cells[pos] == "X" and items == objectives:
            yield "INTERACT", (pos, items, True, False)
        elif switch and any(
            cells.get((x + dx, y + dy)) == "D" for _, dx, dy in DIRECTIONS
        ):
            yield "INTERACT", (pos, items, True, True)


def solve(layout, state, max_nodes=50000):
    cells = {
        (x, y): tile
        for y, row in enumerate(layout.rows)
        for x, tile in enumerate(row)
        if tile != "#"
    }
    dungeon = layout.family == "dungeon"
    objectives = frozenset(
        p for p, c in cells.items() if c == ("A" if dungeon else "T")
    )
    origin = (
        state.player,
        state.collected if dungeon else state.crates,
        state.powered,
        state.door_open,
    )
    queue = deque([origin])
    parent = {origin: None}
    expanded = 0
    while queue:
        if max_nodes is not None and expanded >= max_nodes:
            raise TimeoutError("Node limit")
        node = queue.popleft()
        expanded += 1
        pos, items, _, opened = node
        won = items == objectives and (not dungeon or (opened and cells[pos] == "G"))
        if won:
            path = []
            while parent[node] is not None:
                node, action = parent[node]
                path.append(action)
            return Result(tuple(reversed(path)), expanded)
        for action, other in successors(cells, layout.family, node, objectives):
            if other not in parent:
                parent[other] = (node, action)
                queue.append(other)
    return Result(None, expanded)
