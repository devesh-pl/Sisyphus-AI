"""Independent breadth-first search over legal engine transitions for draft certification."""
from collections import deque
from dataclasses import replace

from games.registry import Environment


def distance_from_engine(layout, state, *, node_limit=50000):
    """Return exact physical distance, or None on exhaustion of the reachable graph.

    Exclude LEAVE and hold remaining budget constant in the visited state.
    Two temporary opportunities permit one unit-cost transition without
    producing a budget ending. Distances are compared to the actual budget
    externally. A search limit is an unknown result, signaled by TimeoutError.
    """
    env = Environment(layout)
    origin = replace(state, remaining=2, ending="active")
    visited = {origin}
    frontier = deque([(origin, 0)])
    expanded = 0
    while frontier:
        if expanded >= node_limit:
            raise TimeoutError("Reference solver node limit")
        current, distance = frontier.popleft()
        expanded += 1
        env.state = current
        actions = env.legal_actions()
        for action in actions:
            if action == "LEAVE":
                continue
            env.state = current
            env.step(action)
            if env.state.ending == "victory":
                return distance + 1
            if env.state.ending != "active":
                raise ValueError("Non-gameplay terminal result during reference search")
            nxt = replace(env.state, remaining=2)
            if nxt not in visited:
                visited.add(nxt)
                frontier.append((nxt, distance+1))
    return None
