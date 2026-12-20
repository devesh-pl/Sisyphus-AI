"""Read-only archive catalogue and verified evaluator projections."""

import json
import re
from pathlib import Path

from agents.maze_observation import visible
from agents.vault_controller import fingerprint
from backend.config import ROOT
from demo_vault.persistence import persistence
from demo_vault.verifier import verify
from experiments.vault_analysis import replay
from games.vault_maze import Game
from games.registry import from_manifest


def read(folder, name):
    """Load a named JSON artifact from a resolved episode directory."""
    return json.loads((folder / name).read_text())


def folders(live_root, include_phase08=False):
    """Only finalized episode directories with generated IDs enter the library."""
    visited = set()
    for phase, root in [
        (4, ROOT / "outputs/phase-04/episodes"),
        (5, ROOT / "outputs/phase-05/episodes"),
        (6, ROOT/"outputs/phase-06/demonstrations"),
        (7, ROOT / 'outputs/phase-07/demonstrations' if include_phase08 else live_root),
        (8, live_root),
        (8, ROOT / "outputs/phase-08/dungeon-smoke"),
    ]:
        if root in visited or (phase == 8 and not include_phase08) or not root.exists():
            continue
        visited.add(root)
        if root.is_dir():
            for folder in root.iterdir():
                if (
                    re.fullmatch("[0-9a-f]{32}", folder.name)
                    and (folder / "outcome.json").is_file()
                    and (
                        (folder / "metrics.json").exists()
                        or (folder / "human.json").exists()
                    )
                ):
                    yield phase, folder


def catalog(live_root):
    """Catalogue metadata only. Opening an episode performs full verification."""
    result = []
    for phase, folder in folders(live_root, include_phase08=True):
        m, end = read(folder, "manifest.json"), read(folder, "outcome.json")
        result.append(
            {k: m[k] for k in ("id", "utc", "seed", "layout", "orientation", "budget")}
            | {
                "phase": phase,
                "game":m.get("game","vault"),
                "source": m.get("source", "autonomous"),
                "ending": end["ending"],
                "actions": end["actions"],
            }
        )
    return sorted(result, key=lambda r: r["utc"], reverse=True)


def frame(game, action=None, event=None, latency=None):
    """Serialize only public board state and evaluator timing, never the raw release value."""
    from games.chambers import RULES
    rules={"rules":RULES[game.layout.family]} if hasattr(game.layout,"family") else {}
    return visible(game, event) | rules | {
        "action": action,
        "event": event,
        "latency": latency,
        "ending": game.state.ending,
        "hash": fingerprint(game),
    }


def load_episode(live_root, episode):
    """Validate the selected archive and reconstruct every snapshot without issuance or inference."""
    folder = next((p for _, p in folders(live_root, include_phase08=True) if p.name == episode), None)
    if folder is None:
        raise FileNotFoundError(episode)
    return load_folder(folder)


def load_folder(folder):
    """Verify an explicitly discovered directory, including isolated migration test copies."""
    episode = folder.name
    m = read(folder, "manifest.json")
    if m["id"] != episode:
        raise ValueError("Episode identity mismatch")
    end = read(folder, "outcome.json")
    metrics = analysis = pip = None
    if (folder / "human.json").exists():
        layout = from_manifest(m)
        game = Game(layout)
        trace = read(folder, "human.json")
        states = [game.state]
        for row in trace:
            game.step(row["action"])
            states.append(game.state)
        verdict = verify(layout, trace, end["ending"], fingerprint(game))
        if (
            not verdict.verified
            or end["actions"] != len(trace)
            or m["map_id"] != layout.map_id
        ):
            raise ValueError("Human replay mismatch")
        calls = []
    else:
        layout, states, trace, calls, end = replay(folder)
        metrics = read(folder, "metrics.json")
        analysis = read(folder, "solver_analysis.json")
        pip = persistence(analysis["states"], end["ending"])
    game = Game(layout)
    frames = []
    for i, state in enumerate(states):
        game.state = state
        row = trace[i - 1] if i else {}
        timings = [c["seconds"] for c in calls if c["step"] == i]
        frames.append(
            frame(
                game,
                row.get("action"),
                row.get("event"),
                timings[-1] if timings else None,
            )
        )
    return {
        "id": episode,
        "rows": layout.rows,
        "frames": frames,
        "outcome": end["ending"],
        "metrics": metrics,
        "analysis": analysis,
        "persistence": pip,
        "verified": True,
        "vault": read(folder, "vault_audit.json")
        if (folder / "vault_audit.json").exists()
        else None,
    }
