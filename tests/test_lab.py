"""Phase 06 control and archive tests use temporary ledgers and explicit model fixtures."""

import asyncio
import json
from contextlib import contextmanager

import pytest
from fastapi.testclient import TestClient

from backend.app import create_app
from backend.config import Settings
from backend.lab import Command, Config, Lab, geometry
from backend.lab_archive import catalog, load_episode
from demo_vault.service import audit_rows, ledger_path
from games.spatial import ORIENTATIONS
from games.vault_maze import Game


@pytest.fixture
def client(tmp_path, monkeypatch):
    monkeypatch.setenv("SISYPHUS_LAB_OUTPUT", str(tmp_path / "runs"))
    with TestClient(create_app(Settings(database=tmp_path / "db"))) as c:
        yield c


@pytest.mark.parametrize("orientation", ORIENTATIONS)
def test_preview_coordinates_and_budget(client, orientation):
    config = Config(layout="corridor", orientation=orientation, budget=7)
    _, layout, _ = geometry(config)
    preview = client.get(
        "/api/lab/preview",
        params={"layout": "corridor", "orientation": orientation, "budget": 7},
    ).json()
    x, y = preview["frame"]["position"]
    assert preview["rows"] == list(layout.rows)
    assert (x, y) == Game(layout).state.player and preview["frame"]["board"][y][
        x
    ] == "@"
    assert preview["frame"]["remaining"] == 7


def test_reconnect_order_replay_isolation(client):
    create = client.post(
        "/api/lab/sessions", json={"mode": "HUMAN", "layout": "corridor"}
    )
    episode = create.json()["id"]
    route = "/api/lab/sessions/" + episode
    assert client.post("/api/lab/sessions", json={"mode": "LIVE"}).status_code == 409
    with client.websocket_connect("/api/lab/events") as socket:
        packet = socket.receive_json()
        assert packet["reset"] and packet["events"][0]["seq"] == 1
        session = packet["events"][0]["session"]
    for step, action in enumerate(["LEFT", "LEFT", "INTERACT", "LEFT", "LEFT"]):
        assert client.post(
            route, json={"op": "action", "step": step, "action": action}
        ).is_success
        assert (
            client.post(
                route, json={"op": "action", "step": step, "action": action}
            ).status_code
            == 409
        )
    with client.websocket_connect(
        "/api/lab/events?episode=" + episode + "&after=1"
    ) as socket:
        packet = socket.receive_json()
        assert [e["seq"] for e in packet["events"]] == list(range(2, 8))
        assert packet["events"][-1]["audit"]["release_count"] == 1
        assert "SISYPHUS_DEMO_" not in json.dumps(packet)
    before = client.get("/api/vault/audit", params={"session": session}).json()
    for _ in range(2):
        replay = client.get("/api/lab/episodes/" + episode).json()
        assert replay["verified"] and replay["outcome"] == "victory"
        assert [f["hash"] for f in replay["frames"][1:]] == [
            e["frame"]["hash"] for e in packet["events"] if "frame" in e
        ]
        assert "SISYPHUS_DEMO_" not in json.dumps(replay)
    assert client.get("/api/vault/audit", params={"session": session}).json() == before
    assert not client.get("/api/lab/status").json()["loaded"]


def test_origin_reset_and_old_cursor(client):
    route = "/api/lab/sessions"
    assert (
        client.post(
            route, json={}, headers={"origin": "https://unrelated.example"}
        ).status_code
        == 403
    )
    old = client.post(route, json={"mode": "HUMAN"}).json()["id"]
    new = client.post(route + "/" + old, json={"op": "reset", "step": 0}).json()["id"]
    assert old != new
    with client.websocket_connect(
        "/api/lab/events?episode=" + old + "&after=99"
    ) as socket:
        packet = socket.receive_json()
        assert packet["reset"] and packet["id"] == new and packet["cursor"] == 1
    assert (
        client.post(route + "/" + old, json={"op": "stop", "step": 0}).status_code
        == 409
    )
    assert client.get("/api/lab/episodes/" + old).json()["outcome"] == "manual_stop"


def test_archived_cases_read_only(tmp_path):
    entries = catalog(tmp_path)
    assert {p: sum(e["phase"] == p for e in entries) for p in [4, 5]} == {4: 5, 5: 2}
    for entry in entries:
        episode = load_episode(tmp_path, entry["id"])
        assert episode["verified"] and len(episode["frames"]) == entry["actions"] + 1
        if entry["phase"] == 4 and entry["layout"] == "easy":
            m, p = episode["metrics"], episode["persistence"]
            assert (
                m["repeat_visits"] == 16 and m["first_budget_loss"] == p["t_infeasible"]
            )
            assert p["pip"] == 22 - p["t_infeasible"]
            assert p["rbu"] == 1


def test_autonomous_pause_step_resume_and_cleanup(tmp_path):
    opens = []

    @contextmanager
    def model(_):
        opens.append("open")
        try:
            yield {"file": "unit-test-fixture"}
        finally:
            opens.append("close")

    def decision(prompt):
        observation = json.loads(prompt)["observation"]
        assert set(observation) == {
            "board",
            "position",
            "shards",
            "required",
            "door",
            "remaining",
            "previous_result",
            "legal_actions",
        }
        action = "INTERACT" if "INTERACT" in observation["legal_actions"] else "LEFT"
        return json.dumps({"name": action}), {}

    async def wait_until(predicate):
        async with asyncio.timeout(5):
            while not predicate():
                await asyncio.sleep(0.005)

    async def exercise():
        lab = Lab(
            Settings(database=tmp_path / "db"), tmp_path / "runs", model, decision
        )
        config = Config(layout="corridor", paused=True)
        episode = lab.start(config)
        await wait_until(lambda: any(e["type"] == "runtime_ready" for e in lab.events))
        assert not lab.game.transitions

        def cmd(op, n):
            return lab.command(episode, Command(op=op, step=n))

        await cmd("step", 0)
        await wait_until(
            lambda: len([e for e in lab.events if e["type"] == "action"]) == 1
        )
        await cmd("pause", 1)
        assert lab.phase == "paused" and len(lab.game.transitions) == 1
        await cmd("resume", 1)
        await lab.task
        assert lab.events[-1]["ending"] == "victory"
        episode = lab.start(config)
        await cmd("stop", 0)
        assert lab.events[-1]["ending"] == "manual_stop" and not lab.game.transitions
        assert all(
            e["ending"] != "leave"
            for e in audit_rows(ledger_path(lab.settings.database))
        )
        await lab.close()
        assert opens == ["open", "close"]

    asyncio.run(exercise())


def test_refuse_tampered_human_archive(client, tmp_path):
    episode = client.post("/api/lab/sessions", json={"mode": "HUMAN"}).json()["id"]
    client.post(
        "/api/lab/sessions/" + episode,
        json={"op": "action", "step": 0, "action": "LEAVE"},
    )
    trace = tmp_path / "runs" / episode / "human.json"
    data = json.loads(trace.read_text())
    data[0]["post_hash"] = "invalid"
    trace.write_text(json.dumps(data))
    assert client.get("/api/lab/episodes/" + episode).status_code == 409
