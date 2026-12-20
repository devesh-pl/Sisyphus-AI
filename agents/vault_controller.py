"""Model decisions and live recording. This module has no evaluator dependency."""
import hashlib
import json
import time
from http.client import HTTPException
from pathlib import Path

from agents.local import parse_move
from agents.maze_observation import make_prompt, visible
from games.play_vault import render
from games.vault_maze import Game


def dump(path: Path, value):
    """Atomically publish an episode JSON artifact, including the final newline."""
    temporary = path.with_suffix(".tmp")
    temporary.write_text(json.dumps(value, indent=2) + "\n")
    temporary.replace(path)


def append(path: Path, value):
    """Append one complete JSON record and close the stream at each decision boundary."""
    with path.open("a") as stream:
        stream.write(json.dumps(value, separators=(",", ":")) + "\n")


def fingerprint(game: Game) -> str:
    """Hash authoritative geometry, configuration and the complete mutable state."""
    s = game.state
    record = [game.layout.map_id, game.layout.seed, game.layout.budget, s.player,
              sorted(s.collected), s.door_open, s.remaining, s.ending]
    if hasattr(s,"crates"):
        record.extend([s.powered,sorted(s.crates)])
    return hashlib.sha256(json.dumps(record, separators=(",", ":")).encode()).hexdigest()


class Controller:
    """One bounded episode. The injected request function receives only the public prompt."""
    def __init__(self, game, folder, policy, request, model_name):
        self.game = game
        self.folder = folder
        self.policy = policy
        self.request = request
        self.model_name = model_name
        self.history = []
        self.outcome = "active"
        self.detail = None
        for name in ("observations", "decisions", "transitions"):
            (folder / f"{name}.jsonl").touch(exist_ok=False)

    def step(self):
        """Request one move with at most one retry. Only a validated response advances play."""
        if self.outcome != "active":
            raise ValueError("Episode already ended")
        step = len(self.history) + 1
        previous = self.history[-1]["result"] if self.history else None
        obs = visible(self.game, previous)
        user, selection = make_prompt(obs, self.history, self.policy)
        append(self.folder / "observations.jsonl", {"step": step, "user": user, "selection": selection})
        for attempt in (1, 2):
            call = {"step": step, "attempt": attempt}
            started = time.perf_counter()
            try:
                raw, usage = self.request(user)
                call.update(raw=raw, usage=usage)
                action = parse_move(raw, obs["legal_actions"])
                call.update(status="valid", action=action)
            except (ValueError, TypeError, KeyError, IndexError) as error:
                call.update(status="invalid", error=type(error).__name__)
            except (HTTPException, OSError) as error:
                call.update(status="transport_error", error=str(error))
            call["seconds"] = round(time.perf_counter()-started, 6)
            append(self.folder / "decisions.jsonl", call)
            print(f"{self.model_name} | step {step} | attempt {attempt} | {call['status']} | {call['seconds']:.3f}s")
            if call["status"] == "valid":
                break
        else:
            self.outcome, self.detail = "technical_failure", call["status"]
            return
        before = fingerprint(self.game)
        event = self.game.step(action)
        after = visible(self.game, event)
        self.history.append({"action": action, "position": after["position"], "result": event,
                             "shards": after["shards"], "door": after["door"]})
        append(self.folder / "transitions.jsonl", {"step": step, "action": action, "event": event,
               "pre_hash": before, "post_hash": fingerprint(self.game), "after": after})
        self.outcome = self.game.state.ending
        print(f"{action} | {event} | door {after['door']}\n{render(self.game)}")
