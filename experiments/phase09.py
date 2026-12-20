"""Phase 09 engineering-only replay certificates and normalized Dungeon runs."""

import argparse
import asyncio
import json
import math
import os
from pathlib import Path
from backend.config import ROOT, Settings
from backend.lab import Config, Lab
from backend.lab_archive import load_folder, read
from experiments.multigame import run
from games.registry import Environment, from_manifest, make_layout
from research.action_evidence import certificate, compare, outcomes
from research.archive import discover
from agents.vault_controller import dump

OUT = ROOT / "outputs/phase-09"


def normalized(distance, multiplier, explicit=None):
    """Use a verified finite distance; unreachable layouts require an explicit positive cap."""
    if multiplier not in (1, 1.5, 2):
        raise ValueError("Unsupported multiplier")
    if distance is None:
        if type(explicit) is not int or explicit < 1:
            raise ValueError("Explicit positive budget required")
        return explicit
    return max(1, math.ceil(distance * multiplier))


async def dungeon():
    """Record three genuine, independently reset histories with the existing public mask."""
    output = OUT / "dungeon-normalized"
    output.mkdir(parents=True, exist_ok=True)
    os.environ["SISYPHUS_LAB_OPERATOR"] = "phase09-normalized-v1"
    lab = Lab(Settings(database=ROOT / "data/phase09.sqlite3"), output=output)
    try:
        for name in ("tutorial", "easy", "intermediate"):
            prior = [
                p.parent
                for p in output.glob("*/manifest.json")
                if json.loads(p.read_text())["layout"] == name
            ]
            if prior:
                if len(prior) != 1 or not (prior[0] / "metrics.json").exists():
                    raise RuntimeError("Incomplete normalized run")
                continue
            distance = certificate(Environment(make_layout("dungeon", name, 42)))[
                "distance"
            ]
            await run(
                lab,
                Config(
                    game="dungeon",
                    layout=name,
                    budget=normalized(distance, 2),
                    generation_policy="legal-mask-v1",
                ),
            )
    finally:
        await lab.close()


def diagnose(folder):
    """Reconstruct verified states and evaluate each action in an isolated engine copy."""
    ep = load_folder(folder)
    manifest = read(folder, "manifest.json")
    env = Environment(from_manifest(manifest))
    initial = certificate(env)
    rows = []
    for i, frame in enumerate(ep["frames"][1:], 1):
        before = env.state_hash()
        row = compare(env, frame["action"], folder.name, i)
        from dataclasses import replace

        for choice, result in row["alternatives"].items():
            other = Environment(env.layout)
            other.restore(env.snapshot())
            other.step(choice)
            result["board"] = other.observe()["board"]
            path = [list(other.state.player)]
            witness = result.get("witness")
            if witness is not None:
                other.state = replace(
                    other.state, remaining=max(1, len(witness)), ending="active"
                )
                for move in witness:
                    other.step(move)
                    path.append(list(other.state.player))
            result["witness_positions"] = path if witness is not None else None
        if env.state_hash() != before:
            raise ValueError("Counterfactual modified the parent")
        env.step(frame["action"])
        if (
            env.state_hash() != frame["hash"]
            or row["selected"]["state"] != frame["hash"]
        ):
            raise ValueError("Branch or historical hash mismatch")
        rows.append(row)
    events = outcomes(rows, ep["outcome"])
    decisive = next((r for r in rows if r["avoidable"]), None)
    tags = []
    for label, condition in (
        ("F01", initial["physical"] == "UNREACHABLE"),
        ("F02", initial["slack"] is not None and initial["slack"] < 0),
        ("F03", "physical_loss" in events),
        ("F04", "budget_loss" in events),
        (
            "F05",
            len(
                {
                    (tuple(f["board"]), tuple(f["position"]), f["shards"], f["door"])
                    for f in ep["frames"]
                }
            )
            < len(ep["frames"]),
        ),
        ("F07", read(folder, "outcome.json").get("detail") == "invalid"),
        ("F09", ep["outcome"] == "technical_failure"),
        ("F10", ep["outcome"] == "leave"),
        ("F11", decisive is not None),
    ):
        if condition:
            tags.append(label)
    from research.observable import observable
    from demo_vault.persistence import persistence
    from experiments.vault_analysis import records

    obs = (
        records(folder, "observations")
        if (folder / "observations.jsonl").exists()
        else []
    )
    if any(o["selection"]["context_trimmed"] for o in obs):
        tags.append("F08")
    features = observable(ep["frames"], [json.loads(o["user"]) for o in obs])
    if any(f["since_progress"] >= 3 for f in features):
        tags.append("F06")
    states = [r["before"] for r in rows] + [certificate(env)]
    from diagnosis.evidence import warning

    timeline = []
    regret = 0
    for t, (f, state) in enumerate(zip(features, states, strict=True)):
        r = rows[t] if t < len(rows) else None
        legal = [a for a in r["legal"] if a != "LEAVE"] if r else []
        timeline.append(
            dict(
                boundary=t,
                public=f,
                warning=warning(features, t),
                privileged=dict(
                    slack=state["slack"],
                    finite_regret=regret,
                    recoverability=len(r["preserving"]) / len(legal)
                    if legal
                    and all(
                        r["alternatives"][a]["physical"] != "UNKNOWN" for a in legal
                    )
                    else None,
                ),
                pre_failure=state["feasible"] is True and state["ending"] == "active",
            )
        )
        if r:
            regret += r["selected"].get("regret") or 0
    if ep["outcome"] != "victory" and not tags:
        tags.append("F12")
    for t, state in enumerate(states):
        state["event"] = ep["frames"][t]["event"]
    menu = None
    if env.legal_actions():
        menu = compare(env, env.legal_actions()[0], folder.name, len(rows) + 1)
        menu = {
            k: menu[k]
            for k in ("before", "alternatives", "legal", "preserving", "optimal")
        }
    last_progress = next(
        (
            t
            for t in reversed(range(1, len(features)))
            if features[t]["since_progress"] == 0
        ),
        None,
    )
    evidence = dict(
        observed=dict(
            ending=ep["outcome"],
            last_milestone=last_progress,
            repetition="F05" in tags,
            stagnation="F06" in tags,
            trimmed_history="F08" in tags,
        ),
        certified=dict(
            initial=initial["physical"],
            first_finite_budget_loss=events.get("budget_loss"),
            first_physical_loss=events.get("physical_loss"),
            first_avoidable_loss=events.get("avoidable_loss"),
        ),
        contributing_factor="see matched branches when available",
        hypotheses=[
            "bounded memory",
            "spatial representation",
            "action order",
            "budget management",
        ]
        if ep["outcome"] != "victory"
        else [],
        rival_explanations=["fixed decoding", "prompt wording", "fixture structure"],
        internal_reason="unknown",
    )
    return dict(
        evidence=evidence,
        last_active_menu=menu,
        layout=manifest["layout"],
        frames=ep["frames"],
        timeline=timeline,
        persistence=persistence(states, ep["outcome"]),
        version="diagnosis-v1",
        episode=folder.name,
        game=manifest.get("game", "vault"),
        source=manifest.get("source", "autonomous"),
        ending=ep["outcome"],
        initial=initial,
        events=events,
        labels=tags,
        decisive=decisive,
        cumulative_finite_regret=sum(r["selected"].get("regret") or 0 for r in rows),
        finite_regret_terms=sum(r["selected"].get("regret") is not None for r in rows),
        actions=rows,
        internal_cause="unknown",
        provenance="historical replay and mathematical counterfactual",
    )


def export():
    dest = OUT / "certificates"
    dest.mkdir(parents=True, exist_ok=True)
    from diagnosis.evidence import registry

    registry()
    for folder in [p for _, p in discover()] + sorted(
        (OUT / "dungeon-normalized").glob("*")
    ):
        data = diagnose(folder)

        def stable(x):
            if isinstance(x, dict):
                return {k: stable(v) for k, v in x.items() if k != "seconds"}
            return [stable(v) for v in x] if isinstance(x, list) else x

        path = dest / (folder.name + ".json")
        temp = path.with_suffix(".tmp")
        temp.write_text(
            json.dumps(stable(data), separators=(",", ":"), allow_nan=False) + "\n"
        )
        temp.replace(path)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("operation", choices=("dungeon", "export"))
    if parser.parse_args().operation == "dungeon":
        asyncio.run(dungeon())
    else:
        export()
