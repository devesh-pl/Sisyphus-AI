"""Join measured Phase 09 evidence to original sources and immutable Phase 08 holdouts."""

import json, hashlib
from collections import Counter
from experiments.phase09 import OUT
from agents.vault_controller import dump
from backend.config import ROOT
from research.dataset import rows
from research.targets import HORIZONS, TASKS
from backend.config import Settings
import sqlite3
from contextlib import closing


def main():
    read = lambda p: json.loads(p.read_text())
    d = OUT / "reports"
    d.mkdir(exist_ok=True)
    cf = OUT / "counterfactuals"
    cf.mkdir(exist_ok=True)
    reports = [read(p) for p in sorted((OUT / "certificates").glob("*.json"))]
    folds = [
        read(p)
        for p in sorted(
            (ROOT / "outputs/phase-08/leakage-checks").glob("holdout-*.json")
        )
    ]
    branches = {}
    for p in sorted((OUT / "interventions").glob("*.json")):
        r = read(p)
        eid = r["parent"]
        branches[p.stem] = dict(
            parent=eid,
            prefix=r["prefix"],
            input_hash=hashlib.sha256(r["calls"][0]["user"].encode()).hexdigest(),
            prefix_hash=r["prefix_hash"],
            condition=r["condition"],
            engineering_only=True,
            inherited_folds={f["held"]: f["membership"][eid] for f in folds},
            accepted=[c["accepted"] for c in r["calls"] if c["accepted"]],
            outcome=r["outcome"],
            budget_feasible_at_end=r["final"]["feasible"],
            physical_at_end=r["final"]["physical"],
        )
    dump(cf / "lineage.json", branches)
    continued = Counter()
    for r in reports:
        if r["source"] != "autonomous":
            continue
        for a in r["actions"]:
            s = a["before"]
            k = (
                "voluntary_leave"
                if a["action"] == "LEAVE"
                else "physical_impossibility"
                if s["physical"] == "UNREACHABLE"
                else "budget_infeasible"
                if s["feasible"] is False
                else "feasible"
                if s["feasible"]
                else "unknown"
            )
            continued[k] += 1
    with closing(sqlite3.connect(Settings.from_env().database)) as db:
        db.row_factory = sqlite3.Row
        lookup = {r["episode"]: r for r in reports}
        labels = list(rows(db, "prediction_targets"))
        for r in labels:
            assert (
                r["boundary"] < len(lookup[r["episode"]]["timeline"])
                and r["target"] in TASKS
                and r["horizon"] in HORIZONS
            )
    dump(
        d / "audit.json",
        dict(
            certificates=len(reports),
            target_rows_joined=len(labels),
            autonomous_continuations=dict(continued),
            endings=dict(
                Counter(r["ending"] for r in reports if r["source"] == "autonomous")
            ),
            label_counts=dict(Counter(l for r in reports for l in r["labels"])),
        ),
    )


if __name__ == "__main__":
    main()
