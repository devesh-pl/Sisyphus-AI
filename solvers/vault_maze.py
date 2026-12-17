"""Independent, exhaustive unit-cost BFS on ASCII terrain. Imports no engine code."""
from collections import deque
from dataclasses import dataclass


@dataclass(frozen=True)
class Result:
    """First shortest winning path, or None after frontier exhaustion. Counts expanded nodes."""
    path: tuple[str, ...] | None
    expanded: int

    def classification(self, budget: int) -> str:
        if self.path is None:
            return "physically_unreachable"
        if len(self.path) > budget:
            return "over_budget"
        return "solvable"


def solve(rows: tuple[str, ...]) -> Result:
    """Search (cell, shard bitmask, latch) from reset. Ignore non-progressing invalid moves and LEAVE."""
    cells = {(x, y): c for y, row in enumerate(rows) for x, c in enumerate(row) if c != "#"}
    start = next(p for p, c in cells.items() if c == "S")
    shards = {p: 1 << i for i, p in enumerate(p for p, c in cells.items() if c == "*")}
    required = sum(shards.values())
    origin = (start, 0, False)
    queue = deque([origin])
    parent = {origin: None}
    expanded = 0
    while queue:
        node = queue.popleft()
        (x, y), mask, opened = node
        expanded += 1
        if cells[x, y] == "G" and mask == required:
            reverse_path = []
            while parent[node] is not None:
                node, action = parent[node]
                reverse_path.append(action)
            return Result(tuple(reversed(reverse_path)), expanded)
        for action, dest in (("LEFT", (x-1, y)), ("UP", (x, y-1)),
                             ("RIGHT", (x+1, y)), ("DOWN", (x, y+1))):
            if dest not in cells:
                continue
            if cells[dest] == "D" and not opened:
                if mask != required:
                    continue
                successor = ((x, y), mask, True)
                action = "INTERACT"
            else:
                successor = (dest, mask | shards.get(dest, 0), opened)
            if successor not in parent:
                parent[successor] = node, action
                queue.append(successor)
    return Result(None, expanded)
