"""Check every reachable physical edge of the new finite fixtures under all orientations."""

from collections import deque
from dataclasses import replace
from games.registry import Environment, make_layout, REGISTRY
from games.spatial import transform, ORIENTATIONS
from solvers.chambers import successors


def check(game, name):
    base = make_layout(game, name, 42)
    env = Environment(base)
    mappings = [
        (Environment(l), m) for l, m in (transform(base, o) for o in ORIENTATIONS)
    ]
    cells = {
        (x, y): c for y, r in enumerate(base.rows) for x, c in enumerate(r) if c != "#"
    }

    def canonical(s):
        return (
            s.player,
            s.crates if game == "puzzle" else s.collected,
            s.powered,
            s.door_open,
        )

    queue = deque([env.state])
    seen = set()
    edges = 0
    while queue:
        s = queue.popleft()
        if canonical(s) in seen:
            continue
        seen.add(canonical(s))
        env.state = s
        raw = dict(successors(cells, game, canonical(s), base.shards))
        assert set(raw) == set(env.legal_actions()) - {"LEAVE"}
        for action, node in raw.items():
            env.state = s
            event = env.step(action)
            after = env.state
            assert canonical(after) == node
            for other, m in mappings:
                other.state = m.state(s)
                assert set(other.legal_actions()) == {
                    m.actions()[a] for a in (*raw, "LEAVE")
                }
                assert other.step(
                    m.actions()[action]
                ) == event and other.state == m.state(after)
            edges += 1
            if after.ending == "active":
                queue.append(replace(after, remaining=base.budget))
    return {
        "game": game,
        "layout": name,
        "states": len(seen),
        "physical_edges": edges,
        "orientations": len(mappings),
    }


if __name__ == "__main__":
    from experiments.phase07 import save

    save(
        "transformations/edge-checks.json",
        [check(g, n) for g in ("dungeon", "puzzle") for n in REGISTRY[g]["layouts"]],
    )
