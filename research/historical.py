"""Reconcile the frozen Phase 07 inventory with current independent replay."""

from collections import Counter
from backend.config import ROOT
from backend.lab_archive import read
from games.registry import Environment, make_layout
from games.spatial import ORIENTATIONS, transform
from research.action_evidence import certificate
from research.dataset import rows, save


def audit(db, publish=save):
    archive = ROOT / "outputs/phase-07"
    episodes = [e for e in rows(db, "episodes") if e["phase"] < 8]
    original = {
        e["episode"]: e for e in read(archive / "certificates", "episodes.json")
    }
    if set(original) != {e["id"] for e in episodes}:
        raise ValueError("Historical catalogue mismatch")
    for e in episodes:
        old = original[e["id"]]
        if (e["actions"], e["calls"], e["outcome"]) != (
            old["decisions"],
            old["calls"],
            old["outcome"],
        ):
            raise ValueError("Historical episode mismatch")
    configurations = Counter()
    for folder in ("vault-maze", "dungeon", "puzzle-chamber"):
        for r in read(archive / folder, "layouts.json"):
            game, name = r["game"], r["layout"]
            layout = transform(make_layout(game, name, r["seed"]), r["orientation"])[0]
            cert = certificate(Environment(layout))
            if layout.map_id != r["map_id"] or any(
                cert[k] != r[k] for k in ("physical", "distance", "feasible", "state")
            ):
                raise ValueError("Historical layout mismatch")
            configurations[(game, name, r["orientation"])] += 1
    configs = {(g, n) for g, n, _ in configurations}
    if any(configurations[(g, n, o)] != 1 for g, n in configs for o in ORIENTATIONS):
        raise ValueError("Missing or duplicated oriented layout")
    publish(
        "dataset-inventory/historical.json",
        dict(
            episodes=len(episodes),
            actions=sum(e["actions"] for e in episodes),
            boundaries=sum(e["actions"] + 1 for e in episodes),
            oriented_layouts=len(configurations),
            configurations=len(configs),
            games=sorted({e["game"] for e in episodes}),
            phase_counts=dict(Counter(e["phase"] for e in episodes)),
            outside_three_game_cohort={
                "phase_00": "design",
                "phase_01": "foundation fixtures",
                "phase_02": "two number-line model trials, distinct task and schema",
                "phase_03": "18 orientation certificates and scripted walkthrough",
            },
        ),
    )
