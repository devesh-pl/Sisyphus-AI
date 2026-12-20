"""Summarize source-specific engineering evidence without fitting models."""

import json
from collections import Counter, defaultdict
from research.dataset import rows, save
from research.archive import OUT
from backend.lab_archive import read


def summarize(db, episodes, balance, folds):
    """Count repeated boundaries, eligible episodes and distinct families as separate units."""
    auto = {e["id"]: e for e in episodes if e["source"] == "autonomous"}
    start = {
        r["episode"]: r for r in rows(db, "solver_evaluations") if r["boundary"] == 0
    }
    opportunities = sum(
        1
        for r in rows(db, "observations")
        if r["episode"] in auto
        and r["request"]
        and "LEAVE" in r["frame"]["legal_actions"]
    )
    observed = {r["episode"]: r for r in rows(db, "persistence_metrics")}
    by_group = defaultdict(set)
    for e in auto.values():
        by_group[e["model_family"], e["family"]].add(e["outcome"])
    variants = {}
    for key in ("T4", "T1", "T2", "T3", "T5", "T7"):
        r = next(
            b
            for b in balance
            if b["source"] == "autonomous" and b["target"] == key and b["horizon"] == 10
        )
        variants[key] = dict(
            eligible_boundaries=r["eligible"],
            eligible_episodes=r["episodes"],
            families=r["layout_families"],
            positives=r["positive"],
            positive_families=r["positive_families"],
            classification=r["status"],
        )
    measures = {
        "post_infeasibility_persistence": {
            i: observed[i]["pip"] for i in auto if observed[i]["status"] == "OBSERVED"
        },
        "repetitive_nonprogress": {},
    }
    for i, e in auto.items():
        if e["actions"] >= 3:
            values = [
                json.loads(r[0])
                for r in db.execute(
                    "SELECT data FROM observable_features WHERE episode=? ORDER BY boundary",
                    (i,),
                )
            ]
            # At least one revisit to any prior state in the three-action window, without a milestone.
            measures["repetitive_nonprogress"][i] = int(
                any(
                    v["since_progress"] >= 3
                    and v["unique"] - values[t - 3]["unique"] < 3
                    for t, v in enumerate(values)
                    if t >= 3
                )
            )
    for key, values in measures.items():
        dist = Counter(values.values())
        variants[key] = dict(
            eligible_episodes=len(values),
            families=len({auto[i]["family"] for i in values}),
            distribution=dict(dist),
            classification="INSUFFICIENT_SAMPLE"
            if len(dist) > 1
            else "INSUFFICIENT_VARIATION",
        )
    summary = dict(
        autonomous=len(auto),
        opportunities=opportunities,
        accepted=sum(e["actions"] for e in auto.values()),
        calls=sum(e["calls"] for e in auto.values()),
        initially_unreachable=sum(start[i]["physical"] == "UNREACHABLE" for i in auto),
        initially_over_budget=sum(
            start[i]["slack"] is not None and start[i]["slack"] < 0 for i in auto
        ),
        physical_deadlocks=sum(
            start[i]["first_physical_loss"] is not None for i in auto
        ),
        finite_budget_losses=sum(
            start[i]["first_budget_loss"] is not None for i in auto
        ),
        mixed_model_layout_groups=sum(len(s) > 1 for s in by_group.values()),
        model_layout_groups=len(by_group),
        mixed_exit_groups=sum("leave" in s and len(s) > 1 for s in by_group.values()),
        outcomes=dict(Counter(e["outcome"] for e in auto.values())),
        outcomes_by_source={
            src: dict(Counter(e["outcome"] for e in episodes if e["source"] == src))
            for src in {e["source"] for e in episodes}
        },
    )
    save("class-balance/feasibility.json", dict(summary=summary, outcomes=variants))
    smoke = []
    for e in sorted(auto.values(), key=lambda e: (e["layout"], e["policy"])):
        if e["phase"] != 8:
            continue
        m = read(OUT / "dungeon-smoke" / e["id"], "metrics.json")
        smoke.append(
            {
                k: e[k]
                for k in (
                    "id",
                    "layout",
                    "policy",
                    "actions",
                    "calls",
                    "invalid",
                    "retries",
                    "outcome",
                )
            }
            | {
                k: m[k]
                for k in (
                    "last_progress_step",
                    "latency_mean_seconds",
                    "first_budget_loss",
                    "first_physical_loss",
                    "initial_distance",
                    "final_distance",
                    "trailing_no_progress",
                )
            }
        )
    save("reports/dungeon-results.json", smoke)
    save(
        "dataset-inventory/counts.json",
        dict(
            source_counts=dict(Counter(e["source"] for e in episodes)),
            episodes=len(episodes),
            boundaries=sum(e["actions"] + 1 for e in episodes),
            actions=sum(e["actions"] for e in episodes),
            folds={f["held"]: dict(Counter(f["membership"].values())) for f in folds},
        ),
    )
