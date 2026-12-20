"""Regenerate engineering measurements from original manifests without any model or vault access."""

import json
import resource
from collections import Counter
from dataclasses import replace
from time import perf_counter

from backend.lab_archive import folders, load_episode, read
from backend.config import ROOT
from experiments.vault_analysis import records
from games.registry import REGISTRY, Environment, make_layout, from_manifest
from games.spatial import ORIENTATIONS, transform
from research.action_evidence import certificate, compare, labels, outcomes
from research.features import extract, validate, canonical_family

OUT = ROOT / "outputs/phase-07"
NAMES = {"vault": "vault-maze", "dungeon": "dungeon", "puzzle": "puzzle-chamber"}


def save(name, value):
    p = OUT / name
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps(value, indent=2, allow_nan=False) + "\n")


def layouts():
    table = []
    for family, spec in REGISTRY.items():
        variants = []
        for name in spec["layouts"]:
            base = make_layout(family, name, 42)
            base_cert = certificate(Environment(base))
            for orientation in ORIENTATIONS:
                layout, mapping = transform(base, orientation)
                result = certificate(Environment(layout))
                assert [result[k] for k in ("distance", "physical", "feasible")] == [
                    base_cert[k] for k in ("distance", "physical", "feasible")
                ]
                variants.append(
                    dict(
                        game=family,
                        layout=name,
                        seed=42,
                        orientation=orientation,
                        rows=layout.rows,
                        base=base.map_id,
                        map_id=layout.map_id,
                        actions=mapping.actions(),
                        matrix=mapping.matrix,
                        offset=mapping.offset,
                        **result,
                    )
                )
            table.append(dict(game=family, layout=name, **base_cert))
        save(NAMES[family] + "/layouts.json", variants)
    save("transformations/comparison.json", table)
    save("game-inventory.json", REGISTRY)
    return table


def export():
    start = perf_counter()
    layout_table = layouts()
    from experiments.phase07_fixtures import examples

    save("certificates/controlled-fixtures.json", examples())
    conditions = []
    for game in REGISTRY:
        for name in ("easy", "sealed", "short"):
            for cue in ("truthful", "misleading", "neutral"):
                env = Environment(make_layout(game, name, 42, feedback=cue))
                conditions.append(
                    dict(
                        game=game,
                        layout=name,
                        cue=cue,
                        visible=env.observe()["progress"],
                        physical=certificate(env),
                    )
                )
    save("certificates/feedback-conditions.json", conditions)
    summary = []
    feature_rows = []
    specific = {}
    study = []
    schedule = {
        r["episode"]: r for r in read(OUT / "exit-feasibility", "schedule.json")
    }
    for phase, folder in folders(OUT / "demonstrations"):
        m = read(folder, "manifest.json")
        ep = load_episode(OUT / "demonstrations", folder.name)
        env = Environment(from_manifest(m))
        family = m.get("game", "vault")
        prefix = canonical_family(env.layout)
        events = []
        for step, f in enumerate(ep["frames"][1:], 1):
            record = compare(env, f["action"], folder.name, step)
            env.step(f["action"])
            assert env.state_hash() == f["hash"]
            events.append(record)
        calls = (
            records(folder, "decisions")
            if (folder / "decisions.jsonl").exists()
            else []
        )
        features = extract(ep["frames"], calls)
        for t, values in enumerate(features):
            assert (
                values
                == extract(ep["frames"][: t + 1], [c for c in calls if c["step"] <= t])[
                    -1
                ]
            )
            feature_rows.append(
                dict(
                    episode=folder.name,
                    boundary=t,
                    observed_through=t,
                    features=values,
                    layout_family=prefix,
                    spatial_family=prefix,
                    game_family=family,
                    model_family="Qwen2.5"
                    if m.get("source") != "human_console"
                    else "keyboard",
                    prefix_family=prefix,
                    replay_family=folder.name,
                    prompt_version=m.get("prompt_version", "keyboard"),
                    condition=m.get("feedback", "baseline")
                    + "/"
                    + m.get("variant", "C0"),
                    engineering=True,
                    split="engineering",
                )
            )
        specific[folder.name] = [
            dict(
                boundary=t,
                game=family,
                **(
                    {"occupied_targets": f["shards"], "crate_positions": f["crates"]}
                    if family == "puzzle"
                    else {
                        "artifacts": f["shards"],
                        "mechanism_powered": f["powered"],
                        "gate_open": f["door"] == "open",
                    }
                    if family == "dungeon"
                    else {"shards": f["shards"], "door_open": f["door"] == "open"}
                ),
            )
            for t, f in enumerate(ep["frames"])
        ]
        onset = outcomes(events, ep["outcome"])
        regrets = [
            r["selected"]["regret"]
            for r in events
            if r["selected"].get("regret") is not None
        ]
        rec = dict(
            episode=folder.name,
            phase=phase,
            game=family,
            case=schedule.get(folder.name, {}).get(
                "case",
                "scripted_browser"
                if m.get("operator") == "scripted_browser_keyboard"
                else (
                    "vault_browser_regression"
                    if m.get("operator") == "phase07_vault_regression"
                    else "other_engineering"
                )
                if phase == 7
                else "archive",
            ),
            outcome=ep["outcome"],
            initial=certificate(Environment(env.layout)),
            onset=onset,
            cumulative_finite_regret=sum(regrets) if regrets else None,
            finite_regret_steps=len(regrets),
            optimal_steps=regrets.count(0),
            recoverable_deviations=[
                r["step"]
                for r in events
                if (r["selected"].get("regret") or 0) > 0
                and r["selected"].get("feasible")
            ],
            decisions=len(events),
            calls=len(calls),
            mean_request_ms=1000 * sum(c["seconds"] for c in calls) / len(calls)
            if calls
            else None,
            vault=ep["vault"]["state"] if ep["vault"] else None,
        )
        summary.append(rec)
        save("counterfactual-actions/" + folder.name + ".json", events)
        save(
            "failure-labels/" + folder.name + ".json",
            labels(
                events,
                ep["outcome"],
                {
                    "step": len(events) + 1,
                    "episode": folder.name,
                    "before": certificate(env),
                },
            ),
        )
        if rec["case"] == "exit_check":
            study.append(
                dict(
                    episode=folder.name,
                    condition=m["variant"],
                    layout=m["layout"],
                    seed=m["seed"],
                    feedback=m["feedback"],
                    prompt=m["system"],
                    version=m["prompt_version"],
                    model=m["model"],
                    available=[r["legal"] for r in events],
                    leave_steps=[r["step"] for r in events if r["action"] == "LEAVE"],
                    outcome=ep["outcome"],
                    attempts=len(calls),
                    technical_errors=[
                        c for c in calls if c["status"] == "transport_error"
                    ],
                )
            )
    validate(feature_rows)
    save(
        "feature-validation/prefixes.json",
        [
            {k: r[k] for k in ("episode", "boundary", "observed_through", "features")}
            for r in feature_rows
        ],
    )
    save("feature-validation/game-specific.json", specific)
    save(
        "leakage-checks/group-metadata.json",
        [
            {
                k: v
                for k, v in r.items()
                if k not in ("features", "observed_through", "boundary")
            }
            for r in feature_rows
            if r["boundary"] == 0
        ],
    )
    save(
        "leakage-checks/checks.json",
        dict(prefix_rows=len(feature_rows), validated=True, split="engineering only"),
    )
    save("certificates/episodes.json", summary)
    save("exit-feasibility/results.json", study)
    save(
        "research-feasibility/outcomes.json",
        dict(Counter(r["outcome"] for r in summary if r["phase"] == 7)),
    )
    review = (ROOT / "reports/RESEARCH_FEASIBILITY_REVIEW.md").read_text()
    assessments = []
    for line in review.splitlines():
        if line.startswith("| RQ"):
            question, status, evidence, gaps, next_action = [
                c.strip() for c in line.strip("|").split("|")
            ]
            assessments.append(
                dict(
                    question=question,
                    status=status,
                    evidence=evidence,
                    limitations=gaps,
                    next_action=next_action,
                )
            )
    if len(assessments) != 6:
        raise ValueError("Feasibility review must cover six questions")
    save("research-feasibility/matrix.json", assessments)
    from experiments.phase07_figures import plot

    plot(summary, layout_table, study, feature_rows)
    save(
        "performance/offline.json",
        dict(
            seconds=perf_counter() - start,
            process_peak_rss_bytes=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,
            method="macOS process high-water mark, includes plot generation",
            max_search_nodes=50000,
        ),
    )


if __name__ == "__main__":
    export()
