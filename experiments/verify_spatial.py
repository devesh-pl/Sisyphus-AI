"""Emit reproducible Phase 03 fixture certificates as JSON on stdout."""
import json
from dataclasses import asdict

from games.spatial import Mapping, ORIENTATIONS, transform
from games.vault_maze import Game, Layout, MOVES, advance, fixture, initial, legal_actions
from solvers.vault_maze import solve


def check(condition: bool, message: str):
    """Reject a failed equivalence check even when Python assertions are disabled."""
    if not condition:
        raise ValueError(message)


def verify_graph(source: Layout, target: Layout, mapping: Mapping) -> tuple[int, int]:
    """For every reachable active state, check action masks, events and successor states.

    Include blocked moves and one unknown verb since all unknown strings share a rule.
    Decreasing budget bounds the graph. Terminal successors have no further actions.
    """
    labels = mapping.actions() | {"?": "?"}
    start = initial(source)
    check(mapping.state(start) == initial(target), "Start state mismatch")
    seen = {start}
    frontier = [start]
    transitions = 0
    while frontier:
        state = frontier.pop()
        mapped = mapping.state(state)
        expected = {labels[a] for a in legal_actions(source, state)}
        check(expected == set(legal_actions(target, mapped)), "Legal action mismatch")
        for action, mapped_action in labels.items():
            after, event = advance(source, state, action)
            actual, other_event = advance(target, mapped, mapped_action)
            check(event == other_event and mapping.state(after) == actual, "Transition mismatch")
            transitions += 1
            if after.ending == "active" and after not in seen:
                frontier.append(after)
                seen.add(after)
    return len(seen), transitions


def verify_geometry(source: Layout, target: Layout, m: Mapping):
    """Check bijection, tiles and cardinal adjacency including disconnected areas."""
    domain = {(x, y) for y, row in enumerate(source.rows) for x in range(len(row))}
    image = {(x, y) for y, row in enumerate(target.rows) for x in range(len(row))}
    check(len(domain) == len(image) and {m.point(p) for p in domain} == image, "Cell bijection")
    for x, y in domain:
        dest = m.point((x, y))
        check(source.tile((x, y)) == target.tile(dest), "Tile mismatch")
        for dx, dy in MOVES.values():
            neighbor = (x+dx, y+dy)
            if neighbor in domain:
                a, b = m.point(neighbor)
                check(abs(a-dest[0]) + abs(b-dest[1]) == 1, "Adjacency mismatch")


def verify_family(layout: Layout, name: str) -> list[dict]:
    """Solve each oriented board independently and cross-check against engine play."""
    original = solve(layout.rows)
    results = []
    for orientation in ORIENTATIONS:
        target, mapping = transform(layout, orientation)
        verify_geometry(layout, target, mapping)
        nodes, edges = verify_graph(layout, target, mapping)
        solution = solve(target.rows)
        distance = None if solution.path is None else len(solution.path)
        base_distance = None if original.path is None else len(original.path)
        check(distance == base_distance and target.budget == layout.budget, "Distance or budget changed")
        classification = solution.classification(target.budget)
        labels = mapping.actions()
        if classification == "solvable":
            for witness in (solution.path, tuple(labels[a] for a in original.path)):
                session = Game(target)
                for action in witness:
                    check(action in legal_actions(target, session.state), "Invalid witness")
                    session.step(action)
                check(session.state.ending == "victory", "Witness failed")
        results.append({"fixture": name, "seed": target.seed, "orientation": orientation,
                        "original_map_id": layout.map_id, "transformed_map_id": target.map_id,
                        "budget": target.budget, "board": target.rows,
                        "classification": classification, "physical_optimal_actions": distance,
                        "shortest_witness": solution.path, "bfs_nodes_expanded": solution.expanded,
                        "active_states_checked": nodes, "transitions_checked": edges,
                        "coordinate_mapping": asdict(mapping), "action_mapping": labels})
    return results


def manifest() -> dict:
    """Build evidence for a solvable, physically impossible and budget-limited reset."""
    cases = [("easy", fixture()), ("sealed", fixture(sealed=True)),
             ("short_budget", fixture(budget=10))]
    return {"schema": 1, "kind": "deterministic fixture verification",
            "state_mapping": "matrix times (x,y) plus offset for player, shards, door and goal. "
                             "Inventory maps elementwise. Door latch, remaining turns and ending are invariant.",
            "results": [r for name, layout in cases for r in verify_family(layout, name)]}


if __name__ == "__main__":
    print(json.dumps(manifest(), indent=2))
