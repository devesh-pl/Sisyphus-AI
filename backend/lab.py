"""Single-worker localhost graphical lab. Model input remains owned by the Phase 04 controller."""

import asyncio
import os
import resource
import shutil
import subprocess
import sys
from http.client import HTTPConnection, HTTPException as ConnectionError
import uuid
from contextlib import ExitStack
from datetime import datetime, timezone
from pathlib import Path
from typing import Literal
from urllib.parse import urlsplit

from fastapi import APIRouter, HTTPException, Request, WebSocket, WebSocketDisconnect
from pydantic import BaseModel, Field

from agents.vault_controller import Controller, dump
from backend.config import ROOT
from backend.lab_archive import catalog, folders, frame, load_episode, read
from demo_vault.service import LiveGame, audit_rows, ledger_path
from experiments.measure_local import WEIGHTS, DIGEST
from experiments.vault_play import layout_for, model_manifest, request, runtime
from experiments.vault_analysis import analyze, records
from games.registry import make_layout,instruction
from functools import partial
from games.spatial import transform
from games.vault_maze import Game


class Config(BaseModel):
    """Bounded operator-selectable game parameters."""

    generation_policy: Literal["vocabulary-v1","legal-mask-v1"] = "vocabulary-v1"
    mode: Literal["LIVE", "HUMAN"] = "LIVE"
    game: Literal["vault","dungeon","puzzle"]="vault"
    feedback: Literal["baseline","truthful","misleading","neutral"]="baseline"
    variant: Literal["C0","C2"]="C0"
    layout: Literal["easy", "corridor", "sealed", "short","tutorial","intermediate"] = "easy"
    orientation: Literal[
        "original", "horizontal", "vertical", "rotate90", "rotate180", "rotate270"
    ] = "original"
    seed: int = Field(42, ge=0, le=2147483647)
    budget: int | None = Field(None, ge=1, le=200)
    paused: bool = False


class Command(BaseModel):
    """Step precondition prevents duplicate manual actions from spending another turn."""

    op: Literal["pause", "resume", "step", "stop", "reset", "action"]
    step: int = Field(ge=0)
    action: Literal["LEFT", "RIGHT", "UP", "DOWN", "INTERACT", "LEAVE"] | None = None


def geometry(config):
    base = make_layout(config.game,config.layout,config.seed,config.budget,config.feedback)
    layout, mapping = transform(base, config.orientation)
    return base, layout, mapping


class Lab:
    """An event-loop-owned session with one blocking inference task at most."""

    def __init__(self, settings, output=None, runtime_factory=runtime, decide=request):
        self.settings = settings
        self.output = Path(
            output
            or os.environ.get(
                "SISYPHUS_LAB_OUTPUT", ROOT / "outputs/demo/sessions"
            )
        )
        self.epoch = uuid.uuid4().hex
        self.stack = ExitStack()
        self.runtime_factory = runtime_factory
        self.decide = decide
        self.model = None
        self.game = None
        self.task = None
        self.phase = "idle"
        self.events = []
        self.errors = []
        self.last_request_seconds = None
        self.wake = asyncio.Event()
        self.changed = asyncio.Event()
        self.lock = asyncio.Lock()
        self.stop_requested = False

    def emit(self, kind, **payload):
        """Append immutable events, wake subscribers and retain the full active journal for reconnect."""
        self.events.append(
            {
                "seq": len(self.events) + 1,
                "type": kind,
                "episode": self.game.episode,
                "session": self.game.session,
                "step": len(self.game.transitions),
                "phase": self.phase,
                **payload,
            }
        )
        self.changed.set()
        self.changed = asyncio.Event()

    def packet(self, episode, after):
        """Send contiguous deltas or a full journal when the client's cursor belongs elsewhere."""
        current = self.game.episode if self.game else ""
        reset = episode != current or after > len(self.events)
        return {
            "epoch": self.epoch,
            "id": current,
            "reset": reset,
            "phase": self.phase,
            "config": self.config.model_dump() if self.game else None,
            "rows": self.game.layout.rows if self.game else [],
            "events": self.events[0 if reset else after :],
            "cursor": len(self.events),
        }

    def start(self, config):
        if self.game and self.phase != "ended":
            raise ValueError("Stop the current session first")
        self.base, layout, self.mapping = geometry(config)
        self.config = config
        episode = uuid.uuid4().hex
        self.folder = self.output / episode
        self.folder.mkdir(parents=True)
        self.source = "autonomous" if config.mode == "LIVE" else "human_console"
        self.game = LiveGame(
            layout,
            episode,
            self.source,
            config.orientation,
            WEIGHTS if config.mode == "LIVE" else None,
            ledger_path(self.settings.database),
        )
        self.events = []
        self.control = None
        self.stop_requested = False
        self.operator_reason = None
        self.phase = "paused" if config.paused or config.mode == "HUMAN" else "running"
        self.single = False
        self.busy = False
        self.emit("start", frame=frame(self.game), vault="IN_PROGRESS")
        self.save_manifest(self.model or {"file": WEIGHTS, "expected_sha256": DIGEST})
        if config.mode == "LIVE":
            self.task = asyncio.create_task(self.worker())
        else:
            self.task = None
        return episode

    def save_manifest(self, model):
        """Use the CLI manifest schema so the original replay verifier can check browser runs."""
        from types import SimpleNamespace

        args = SimpleNamespace(**self.config.model_dump(), memory="last5")
        manifest = model_manifest(
            args, model, self.base, self.game.layout, self.mapping, self.folder
        )
        manifest.update(
            kind="graphical_demonstration",
            source=self.source,
            session=self.game.session,
            presentation="client buffered",
            operator=os.environ.get("SISYPHUS_LAB_OPERATOR", "local_evaluator"),
        )
        manifest.update(generation_policy=self.config.generation_policy, game=self.config.game,feedback=self.config.feedback,variant=self.config.variant,
                        prompt_version=self.config.game+"-v1"+("-C2" if self.config.variant=="C2" else ""),
                        system=instruction(self.config.game,self.config.variant))
        if self.config.mode == "HUMAN":
            for name in (
                "model",
                "system",
                "prompt_version",
                "input_byte_limit",
                "memory",
                "max_attempts",
            ):
                manifest.pop(name)
        dump(self.folder / "manifest.json", manifest)

    def acquire_model(self):
        if self.model is None:
            self.model = self.stack.enter_context(
                self.runtime_factory(ROOT / "data/models" / WEIGHTS)
            )
        return self.model

    async def worker(self):
        """Run inference off the event loop; stop/pause take effect at the next action boundary."""
        try:
            self.control = Controller(
                self.game, self.folder, "last5", partial(request,policy=self.config.generation_policy,system=instruction(self.config.game,self.config.variant)) if self.decide is request else self.decide, WEIGHTS
            )
            model = await asyncio.to_thread(self.acquire_model)
            self.save_manifest(model)
            self.emit("runtime_ready")
            while not self.stop_requested:
                if self.phase == "paused" and not self.single:
                    self.wake.clear()
                    await self.wake.wait()
                    continue
                self.single = False
                before = len(self.game.transitions)
                self.busy = True
                try:
                    await asyncio.to_thread(self.control.step)
                finally:
                    self.busy = False
                if len(self.game.transitions) > before:
                    self.last_request_seconds = records(self.folder, "decisions")[-1][
                        "seconds"
                    ]
                    self.publish_action(self.last_request_seconds)
                if self.control.outcome != "active":
                    self.finish(self.control.outcome)
                    return
            self.finish("manual_stop")
        except Exception as error:
            self.errors = (self.errors + [f"{type(error).__name__}: {error}"])[-8:]
            if self.phase != "ended":
                self.finish("technical_failure")

    def publish_action(self, latency=None):
        row = self.game.transitions[-1]
        self.emit(
            "action", frame=frame(self.game, row["action"], row["event"], latency)
        )

    def finish(self, ending):
        """Publish sanitized vault confirmation, finalize immutable trace and compute offline measures."""
        verdict, _ = self.game.finish(self.game.episode, ending)
        dump(self.folder / "vault_audit.json", verdict)
        dump(
            self.folder / "audit_timeline.json",
            audit_rows(self.game.path, self.game.session),
        )
        dump(
            self.folder / "outcome.json",
            {
                "ending": ending,
                "actions": len(self.game.transitions),
                "detail": self.operator_reason
                or (self.control.detail if self.control else None),
                "utc": datetime.now(timezone.utc).isoformat(),
            },
        )
        self.phase = "ended"
        if self.config.mode == "HUMAN":
            dump(self.folder / "human.json", self.game.transitions)
        elif self.control:
            try:
                analyze(self.folder)
            except (ValueError, OSError) as error:
                self.errors = (self.errors + [f"Offline analysis failed: {error}"])[-8:]
        self.emit("end", ending=ending, vault=verdict["state"], audit=verdict)

    async def stop(self):
        if self.game and self.phase != "ended":
            self.stop_requested = True
            self.phase = "stopping"
            self.emit("status")
            self.wake.set()
            if self.task:
                await self.task
            else:
                self.finish("manual_stop")

    async def command(self, episode, cmd):
        """Serialize operator commands; model-driven LEAVE remains an ordinary engine action."""
        async with self.lock:
            if not self.game or self.game.episode != episode:
                raise ValueError("Stale session")
            if cmd.op == "reset":
                self.operator_reason = "operator_reset"
                await self.stop()
                return self.start(self.config.model_copy(update={"paused": True}))
            if self.phase == "ended":
                raise ValueError("Session finished")
            if cmd.op == "stop":
                await self.stop()
            elif cmd.op == "action" and self.config.mode == "HUMAN" and cmd.action:
                if cmd.step != len(self.game.transitions):
                    raise ValueError("Stale action index")
                self.game.step(cmd.action)
                self.publish_action()
                if self.game.state.ending != "active":
                    self.finish(self.game.state.ending)
            elif self.config.mode == "LIVE" and cmd.op in ("pause", "resume", "step"):
                if cmd.op == "step" and (
                    self.phase != "paused"
                    or cmd.step != len(self.game.transitions)
                    or self.single
                    or self.busy
                ):
                    raise ValueError("Wait for the paused decision boundary")
                self.phase = "running" if cmd.op == "resume" else "paused"
                self.single = cmd.op == "step"
                self.emit("status")
                self.wake.set()
            else:
                raise ValueError("Control unavailable in this mode")
            return episode

    async def close(self):
        """Drain any outstanding local request before releasing the shared llama-server."""
        await self.stop()
        await asyncio.to_thread(self.stack.close)


def runtime_status(loaded):
    """Probe the owned loopback server and sample macOS child RSS when available."""
    if not loaded:
        return False, None
    conn = HTTPConnection("127.0.0.1", 8766, timeout=0.4)
    try:
        ready = (
            conn.request("GET", "/health") is None and conn.getresponse().status == 200
        )
    except (OSError, ConnectionError):
        ready = False
    finally:
        conn.close()
    rss = None
    if ready and sys.platform == "darwin":
        try:
            child = subprocess.check_output(
                ["pgrep", "-P", str(os.getpid()), "-x", "llama-server"],
                text=True,
                timeout=1,
            ).strip()
            rss = (
                int(
                    subprocess.check_output(
                        ["ps", "-p", child, "-o", "rss="], text=True, timeout=1
                    )
                )
                * 1024
            )
        except (OSError, ValueError, subprocess.SubprocessError):
            pass
    return ready, rss


def router(lab):
    """Local control routes, immutable archive reads and cursor-based WebSocket subscription."""
    api = APIRouter(prefix="/api/lab")

    def origin_ok(headers):
        origin = headers.get("origin")
        return not origin or urlsplit(origin).netloc == headers.get("host")

    @api.get("/status")
    def status():
        path = ROOT / "data/models" / WEIGHTS
        ready, rss = runtime_status(lab.model is not None)
        return {
            "epoch": lab.epoch,
            "phase": lab.phase,
            "active": lab.game.episode if lab.game else None,
            "model": WEIGHTS,
            "installed": path.is_file(),
            "runtime": shutil.which("llama-server") is not None,
            "loaded": ready,
            "model_rss_bytes": rss,
            "last_request_seconds": lab.last_request_seconds,
            "digest": DIGEST,
            "digest_verified": lab.model is not None,
            "context": 2048,
            "memory_policy": "last5",
            "errors": lab.errors,
            "backend_peak_rss_bytes": resource.getrusage(
                resource.RUSAGE_SELF
            ).ru_maxrss,
        }

    @api.get("/preview")
    def preview(
        layout: str = "easy",
        game: str = "vault",
        feedback: str = "baseline",
        seed: int = 42,
        orientation: str = "original",
        budget: int | None = None,
    ):
        try:
            _, l, _ = geometry(
                Config(game=game,feedback=feedback,layout=layout, orientation=orientation, seed=seed, budget=budget)
            )
        except ValueError as e:
            raise HTTPException(422, "Invalid preview configuration") from e
        return {"rows": l.rows, "frame": frame(Game(l))}

    @api.get("/audit")
    def audit():
        historical = read(ROOT / "outputs/phase-05", "live_audit.json")
        archived = [
            event
            for phase, path in folders(lab.output, include_phase08=True)
            if phase >= 6 and (path / "audit_timeline.json").is_file()
            for event in read(path, "audit_timeline.json")
        ]
        current = archived + audit_rows(ledger_path(lab.settings.database))
        events = {(row["session"], row["state"]): row for row in historical + current}
        return sorted(events.values(), key=lambda row: row["utc"])

    @api.get("/episodes")
    def episodes():
        return catalog(lab.output)

    @api.get("/episodes/{episode}")
    def archive(episode: str):
        try:
            return load_episode(lab.output, episode)
        except FileNotFoundError:
            raise HTTPException(404, "Finalized episode unavailable")
        except (ValueError, KeyError, IndexError):
            raise HTTPException(409, "Recorded episode failed verification")

    @api.post("/sessions")
    async def start(config: Config, request: Request):
        if not origin_ok(request.headers):
            raise HTTPException(403, "Local origin required")
        async with lab.lock:
            try:
                return {"id": lab.start(config)}
            except ValueError as e:
                raise HTTPException(409, str(e)) from e

    @api.post("/sessions/{episode}")
    async def control(episode: str, cmd: Command, request: Request):
        if not origin_ok(request.headers):
            raise HTTPException(403, "Local origin required")
        try:
            return {"id": await lab.command(episode, cmd)}
        except ValueError as e:
            raise HTTPException(409, str(e)) from e

    @api.websocket("/events")
    async def events(ws: WebSocket, episode: str = "", after: int = 0):
        if not origin_ok(ws.headers):
            await ws.close(code=1008)
            return
        await ws.accept()
        try:
            while True:
                changed = lab.changed
                packet = lab.packet(episode, max(after, 0))
                episode, after = packet["id"], packet["cursor"]
                await ws.send_json(packet)
                try:
                    await asyncio.wait_for(changed.wait(), timeout=4)
                except TimeoutError:
                    pass
        except (WebSocketDisconnect, RuntimeError):
            return

    return api
