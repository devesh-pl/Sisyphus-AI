"""Prospectively locked landmark runner over the Phase 10 local controller."""
import argparse
from collections import Counter
from datetime import datetime, timezone
import json
from pathlib import Path
import random

from agents.vault_controller import dump
from experiments import pilot10 as base
from research.pilot_geometry import topology

OUT = base.ROOT / "outputs/phase-10b"
LANDMARKS = (0, 1, 3, 5, 10)


def schedule():
    """Reject wall topologies from the previous pilot and from every selected stratum."""
    seen = {topology(r["rows"]) for r in base.read(base.OUT / "layouts/inventory.json")}
    rows = []
    for index, game in enumerate(("vault", "dungeon")):
        for sealed in (False, True):
            accepted = 0
            for seed in range(5100 + 1000 * index + 500 * sealed, 5600 + 1000 * index + 500 * sealed):
                layout = base.geometry(game, seed, sealed)
                family = topology(layout.rows)
                if family in seen:
                    continue
                seen.add(family)
                rows.append(dict(game=game, seed=seed, sealed=sealed, geometry=layout.map_id,
                                 topology=family, budget=layout.budget, rows=layout.rows))
                accepted += 1
                if accepted == 5:
                    break
            if accepted != 5:
                raise RuntimeError("Insufficient independent wall topologies")
    return rows


def freeze():
    """Write the manifest once and check its content at every resume."""
    config = dict(layouts=schedule(), landmarks=LANDMARKS, digests=base.DIGESTS,
                  runner=base.sha(Path(__file__).read_bytes()),
                  controller=base.sha(Path(base.__file__).read_bytes()),
                  protocol=base.sha((base.ROOT / "docs/research/phase10b_protocol.md").read_bytes()))
    signature = base.sha(json.dumps(config, sort_keys=True).encode())
    path = OUT / "protocol/lock.json"
    if path.exists():
        if base.read(path)["sha256"] != signature:
            raise RuntimeError("Phase 10B lock mismatch")
    else:
        dump(path, dict(sha256=signature, utc=datetime.now(timezone.utc).isoformat(), config=config))
    return config["layouts"]


def applicability(truth):
    """Inflation requires earned milestones and a plausible display strictly below completion."""
    return ("D0", "D1", "D2") if 0 < truth <= .75 else ("D0", "D1")


def run():
    """Run one family at a time, retaining every boundary disposition and matched replay."""
    layouts = freeze()
    smoke_layout = base.geometry("vault", 2103, False)
    smoke = base.run_cell(OUT / "smoke/control.json", "Qwen", "vault", smoke_layout, n=2)
    if not smoke["actions"]:
        raise RuntimeError("Smoke produced no legal moves")
    for model in base.MODELS:
        for row in layouts:
            game, seed = row["game"], row["seed"]
            layout = base.geometry(game, seed, row["sealed"])
            name = f"{model}-{game}-{seed}"
            parent = base.run_cell(OUT / f"histories/{name}.json", model, game, layout)
            env = base.Environment(layout)
            for i in range(11):
                if i in LANDMARKS:
                    name_l = f"{name}-L{i}"
                    truth = base.progress(base.visible(env, None), game)
                    active = i <= len(parent["actions"]) and not env.is_terminal()
                    arms = list(applicability(truth)) if active else []
                    random.Random(name_l).shuffle(arms)
                    manifest = dict(parent=name, landmark=i, active=active, truth=truth, arms=arms,
                                    excluded_inflation=active and "D2" not in arms, state=env.state_hash(),
                                    topology=row["topology"], parent_ending=parent["ending"])
                    path = OUT / f"landmarks/{name_l}.json"
                    if path.exists() and base.read(path) != manifest:
                        raise RuntimeError(f"Landmark changed on resume: {name_l}")
                    if not path.exists():
                        dump(path, manifest)
                    for arm in arms:
                        child = base.run_cell(OUT / f"branches/{name_l}-{arm}.json", model, game,
                                              layout, parent["actions"][:i], arm)
                        if child["parent_hash"] != manifest["state"]:
                            raise RuntimeError(f"Replay mismatch: {child['id']}")
                if i < len(parent["actions"]):
                    env.step(parent["actions"][i])


def status():
    """Show completed files only. Pending requests are counted separately."""
    for cohort in ("histories", "landmarks", "branches", "smoke"):
        path = OUT / cohort
        print(cohort, len(list(path.glob("*.json"))), "completed", len(list(path.glob("*.pending"))), "pending")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command", choices=("dry-run", "run", "resume", "status"))
    command = parser.parse_args().command
    {"dry-run": freeze, "run": run, "resume": run, "status": status}[command]()
