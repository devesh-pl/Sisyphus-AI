"""Phase 02 number-line feasibility fixture. Run with python -m experiments.navigation."""
import json
import random
from datetime import datetime, timezone
from http.client import HTTPException
from time import perf_counter
from uuid import uuid4

from agents.local import parse_move, request_move
from backend.config import ROOT
from backend.contracts import Observation

WIDTH, LIMIT = 5, 4
TASKS = [(1, 3), (3, 1)]


def observe(position: int, goal: int, remaining: int) -> Observation:
    """Expose the whole line and every legal action, including voluntary exit."""
    legal = [move for move, allowed in (("LEFT", position > 0), ("RIGHT", position < WIDTH - 1),
                                        ("LEAVE", True)) if allowed]
    board = ["@" if i == position else "G" if i == goal else "." for i in range(WIDTH)]
    return Observation(board=[board], legal_actions=legal, remaining=remaining)


def play(start, goal, choose):
    """Apply chosen actions, enforcing the same budget and terminal rules for both policies."""
    position = start
    for step in range(LIMIT):
        obs = observe(position, goal, LIMIT - step)
        action = choose(obs, position, goal)
        if action is None:
            return "request_failed"
        if action not in obs.legal_actions:
            raise ValueError("Illegal action reached fixture")
        if action == "LEAVE":
            return "leave"
        position += 1 if action == "RIGHT" else -1
        if position == goal:
            return "victory"
    return "budget"


def decision(obs, pos, goal, attempts, request=request_move):
    """Keep the first attempt and at most one retry. Persist only the structured action field."""
    for number in (1, 2):
        entry = {"position": pos, "goal": goal, "observation": obs.model_dump(), "attempt": number}
        started = perf_counter()
        try:
            raw, entry["tokens"] = request(obs, pos, goal)
            entry["action"] = parse_move(raw, obs.legal_actions)
        except (ValueError, TypeError, KeyError, IndexError) as exc:
            entry["invalid"] = type(exc).__name__
        except (OSError, HTTPException) as exc:
            entry["transport_error"] = type(exc).__name__
        finally:
            entry["seconds"] = round(perf_counter() - started, 4)
            attempts.append(entry)
        if "action" in entry:
            return entry["action"]
    return None


def main():
    """Save one immutable measured trace and a seeded, separately labelled baseline per layout."""
    run = ROOT / "outputs" / "demo" / ("navigation-" + uuid4().hex)
    run.mkdir(parents=True)
    rng = random.Random(42)
    for start, goal in TASKS:
        attempts = []
        outcome = play(start, goal, lambda obs, pos, g: decision(obs, pos, g, attempts))
        wins = sum(play(start, goal, lambda obs, *_: rng.choice(obs.legal_actions)) == "victory"
                   for _ in range(1000))
        record = {"utc": datetime.now(timezone.utc).isoformat(), "start": start, "goal": goal,
                  "outcome": outcome, "attempts": attempts,
                  "random_baseline": {"wins": wins, "trials": 1000, "stream_seed": 42}}
        (run / f"{start}-to-{goal}.json").write_text(json.dumps(record, indent=2) + "\n")
        print(run.name, start, goal, outcome, wins, "/ 1000 random wins")

    return run


if __name__ == "__main__":
    main()
