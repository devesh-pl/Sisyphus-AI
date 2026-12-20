"""Launch, watch or replay a bounded Vault Maze development episode on loopback."""
import argparse
import hashlib
import json
import math
import platform
import signal
import socket
import subprocess
import sys
import time
import uuid
from contextlib import contextmanager
from datetime import datetime, timezone
from http.client import HTTPConnection
from pathlib import Path

from agents.local import MODEL, chat
from agents.maze_observation import INPUT_BYTES, POLICIES, PROMPT_VERSION, SYSTEM
from agents.vault_controller import Controller, dump
from backend.config import ROOT
from experiments.measure_local import DIGEST, WEIGHTS
from games.play_vault import render
from games.spatial import ORIENTATIONS, transform
from games.vault_maze import Game, Layout, MOVES, fixture

SCHEMA = {"type": "object", "properties": {"name": {"type": "string",
          "enum": [*MOVES, "INTERACT", "LEAVE"]}}, "required": ["name"], "additionalProperties": False}
SAMPLING = {"temperature": 0, "seed": 42, "max_tokens": 32, "response_format": {
            "type": "json_schema", "json_schema": {"name": "action", "schema": SCHEMA}}}


def sampling_for(user, policy):
    """Construct a fresh enum using only the agent-visible ordered mask."""
    if policy == "vocabulary-v1":
        return SAMPLING
    if policy != "legal-mask-v1":
        raise ValueError("Unknown generation policy")
    mask = json.loads(user)["observation"]["legal_actions"]
    vocabulary = SCHEMA["properties"]["name"]["enum"]
    if not isinstance(mask, list) or not mask or len(set(mask)) != len(mask) or any(a not in vocabulary for a in mask):
        raise ValueError("Malformed legal mask")
    schema = dict(SCHEMA, properties={"name": {"type": "string", "enum": mask}})
    return dict(SAMPLING, response_format={"type": "json_schema", "json_schema": {"name": "action", "schema": schema}})


def request(user: str, system=SYSTEM, policy="vocabulary-v1"):
    """Send the exact saved public messages. Grammar restricts syntax and vocabulary only."""
    return chat({"model": MODEL, "messages": [{"role": "system", "content": system},
                 {"role": "user", "content": user}], **sampling_for(user, policy)})


@contextmanager
def runtime(path: Path):
    """Verify selected weights, own one server and release it even on interruption."""
    with path.open("rb") as file:
        digest = hashlib.file_digest(file, "sha256").hexdigest()
    if path.name == WEIGHTS and digest != DIGEST:
        raise ValueError("Qwen weight digest mismatch")
    with socket.socket() as probe:
        probe.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        probe.bind(("127.0.0.1", 8766))
    args = ["llama-server", "-m", str(path), "--host", "127.0.0.1", "--port", "8766",
            "--alias", MODEL, "-c", "2048", "-np", "1"]
    proc = subprocess.Popen(args, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, start_new_session=True)
    try:
        deadline = time.monotonic() + 90
        while time.monotonic() < deadline and proc.poll() is None:
            conn = HTTPConnection("127.0.0.1", 8766, timeout=2)
            try:
                conn.request("GET", "/health")
                if conn.getresponse().status == 200:
                    break
            except OSError:
                pass
            finally:
                conn.close()
            time.sleep(.2)
        else:
            raise RuntimeError("Local llama-server failed to become ready")
        yield {"file": path.name, "sha256": digest, "bytes": path.stat().st_size,
               "runtime": subprocess.check_output(["brew", "list", "--versions", "llama.cpp"], text=True).strip(),
               "server_args": args[3:], "sampling": SAMPLING}
    finally:
        proc.terminate()
        try:
            proc.wait(timeout=10)
        except subprocess.TimeoutExpired:
            proc.kill()
            proc.wait()


def layout_for(name: str, seed: int, budget: int | None):
    """Use existing fixtures or a one-row two-shard corridor with the same engine rules."""
    if name == "corridor":
        return Layout(("GD**S",), seed, 10 if budget is None else budget)
    default = 10 if name == "short" else 22
    return fixture(seed, sealed=name == "sealed", budget=default if budget is None else budget)


def model_manifest(args, model, base, layout, mapping, folder):
    """Describe the frozen CLI/browser decision contract for verified replay."""
    return {"id": folder.name, "kind": "engineering_smoke", "confirmatory_eligible": False,
                "utc": datetime.now(timezone.utc).isoformat(), "model": model, "platform": platform.platform(),
                "python": platform.python_version(), "prompt_version": PROMPT_VERSION, "system": SYSTEM,
                "memory": args.memory, "input_byte_limit": INPUT_BYTES, "max_attempts": 2,
                "seed": args.seed, "layout": args.layout, "original_id": base.map_id, "map_id": layout.map_id,
                "orientation": args.orientation, "action_mapping": mapping.actions(), "rows": layout.rows,
                "budget": layout.budget, "order": [*MOVES, "INTERACT", "LEAVE"]}


def episode(args, model, *, source="autonomous"):
    """Create a fresh run ID. A reset closes the current run before constructing a new one."""
    base = layout_for(args.layout, args.seed, args.budget)
    layout, mapping = transform(base, args.orientation)
    folder = args.output / uuid.uuid4().hex
    folder.mkdir(parents=True)
    vault_enabled = getattr(args, "vault", False)
    if vault_enabled:
        from demo_vault.service import LiveGame
        game = LiveGame(layout, folder.name, source, args.orientation, model["file"])
        game.progress()
    else:
        game = Game(layout)
    manifest = model_manifest(args, model, base, layout, mapping, folder)
    dump(folder/"manifest.json", manifest)
    control = Controller(game, folder, args.memory, request, model["file"])
    print(f"Episode {folder.name}\n{render(game)}", flush=True)
    paused = args.step
    interrupted = False

    def pause_on_interrupt(signum, frame):
        """Finish the current logged decision before accepting pause or stopping headless play."""
        nonlocal interrupted
        interrupted = True

    old = signal.signal(signal.SIGINT, pause_on_interrupt)
    try:
        while control.outcome == "active":
            if interrupted:
                interrupted = False
                if not sys.stdin.isatty():
                    control.outcome = "manual_stop"
                    break
                paused = True
            if paused:
                cmd = input("[Enter] step / run / reset / stop > ").strip().lower()
                if cmd in ("reset", "stop"):
                    control.outcome = "manual_stop"
                    control.detail = cmd
                    break
                if cmd not in ("", "run"):
                    continue
                paused = cmd != "run"
            control.step()
            if vault_enabled:
                game.progress()
            if args.delay:
                time.sleep(args.delay)
    except (KeyboardInterrupt, EOFError):
        control.outcome = "manual_stop"
    finally:
        signal.signal(signal.SIGINT, old)
    dump(folder/"outcome.json", {"ending": control.outcome, "detail": control.detail,
                                "actions": len(control.history), "utc": datetime.now(timezone.utc).isoformat()})
    print("Outcome", control.outcome, flush=True)
    if vault_enabled:
        event = game.present("reset" if control.detail == "reset" else control.outcome)
        dump(folder/"vault_audit.json", event)
    return folder, control.detail == "reset"


def main():
    """Parse operator choices and invoke offline evaluation only after an episode ends."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--layout", choices=("easy", "corridor", "sealed", "short"), default="easy")
    parser.add_argument("--orientation", choices=ORIENTATIONS, default="original")
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument("--budget", type=int)
    parser.add_argument("--model", type=Path, default=ROOT/"data/models"/WEIGHTS)
    parser.add_argument("--memory", choices=POLICIES, default="last5")
    parser.add_argument("--delay", type=float, default=0)
    parser.add_argument("--step", action="store_true")
    parser.add_argument("--output", type=Path)
    parser.add_argument("--vault", action="store_true")
    parser.add_argument("--replay", type=Path)
    args = parser.parse_args()
    if args.output is None:
        args.output = ROOT/"outputs"/("phase-05" if args.vault else "phase-04")/"episodes"
    if not math.isfinite(args.delay) or args.delay < 0 or (args.budget is not None and args.budget < 1):
        parser.error("Budget must be positive and delay nonnegative")
    if args.replay:
        from experiments.vault_analysis import replay
        replay(args.replay, display=True)
        return
    with runtime(args.model) as model:
        again = True
        while again:
            folder, again = episode(args, model)
            from experiments.vault_analysis import analyze
            analyze(folder)


if __name__ == "__main__":
    main()
