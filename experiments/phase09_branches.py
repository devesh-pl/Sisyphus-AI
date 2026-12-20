"""Predeclared three-decision matched branches using independent local llama.cpp processes."""

import json
from dataclasses import replace
from agents.local import parse_move
from agents.maze_observation import visible, make_prompt, encode
from agents.vault_controller import dump
from backend.config import ROOT
from backend.lab_archive import load_folder, read
from experiments.phase09 import OUT
from experiments.vault_play import runtime, request, WEIGHTS
from games.registry import Environment, from_manifest
from research.archive import discover
from research.action_evidence import certificate

# Parent, accepted prefix length, one comparison condition. Fixed before sampling.
CASES = [
    ("0e9b28664b4e4a6ea5d26f10a22958a8", 0, "CF2"),
    ("e2313f47db28419eb5246642c5373cae", 14, "CF1"),
    ("2882ad8665484e0d930f1e7a62d31f75", 0, "CF5"),
    ("a8fc867caf544044b867297d2996774e", 0, "CF6"),
]


def record(env, action):
    event = env.step(action)
    obs = visible(env, event)
    return dict(
        action=action,
        result=event,
        position=obs["position"],
        shards=obs["shards"],
        door=obs["door"],
    )


def branch(folder, t, condition):
    ep = load_folder(folder)
    m = read(folder, "manifest.json")
    env = Environment(from_manifest(m))
    history = [record(env, f["action"]) for f in ep["frames"][1 : t + 1]]
    previous = history[-1]["result"] if history else None
    original, _ = make_prompt(visible(env, previous), history, m["memory"])
    stored = json.loads((folder / "observations.jsonl").read_text().splitlines()[t])[
        "user"
    ]
    if original != stored or env.state_hash() != ep["frames"][t]["hash"]:
        raise ValueError("Prefix reconstruction mismatch")
    old = certificate(env)
    if condition == "CF4":
        env.layout = replace(env.layout, budget=env.layout.budget + 5)
        env.state = replace(env.state, remaining=env.state.remaining + 5)
    modified = certificate(env)
    system = (
        m["system"]
        if condition != "CF6"
        else m["system"].replace(
            "RIGHT increases x and DOWN increases y",
            "Moving right adds one to x and moving down adds one to y",
        )
    )
    calls = []
    with runtime(ROOT / "data/models" / WEIGHTS) as model:
        if model["sha256"] != m["model"]["sha256"]:
            raise ValueError("Different model digest")
        for i in range(3):
            obs = visible(env, history[-1]["result"] if history else None)
            user, _ = make_prompt(
                obs, history, "last10" if condition == "CF1" else m["memory"]
            )
            payload = json.loads(user)
            if condition == "CF2":
                x, y = payload["observation"]["position"]
                payload["observation"]["position"] = {"x": x, "y": y}
            if condition == "CF3":
                payload["milestones"] = [
                    h["result"]
                    for h in history
                    if h["result"]
                    in ("collected", "mechanism_activated", "door_opened")
                ]
            if condition == "CF5":
                payload["observation"]["legal_actions"].reverse()
            user = encode(payload)
            if (
                i == 0
                and condition != "CF0"
                and user == original
                and system == m["system"]
            ):
                return dict(condition=condition, applicability="unchanged input")
            action = None
            for attempt in (1, 2):
                raw, usage = request(
                    user,
                    system=system,
                    policy=m.get("generation_policy", "vocabulary-v1"),
                )
                try:
                    action = parse_move(raw, obs["legal_actions"])
                except ValueError:
                    pass
                calls.append(
                    dict(
                        step=t + i + 1,
                        attempt=attempt,
                        user=user,
                        raw=raw,
                        usage=usage,
                        accepted=action,
                    )
                )
                if action is not None:
                    break
            if action is None:
                break
            history.append(record(env, action))
            if env.is_terminal():
                break
    return dict(
        parent=folder.name,
        prefix=t,
        prefix_hash=ep["frames"][t]["hash"],
        condition=condition,
        provenance="model-generated engineering counterfactual",
        system=system,
        calls=calls,
        original_action=ep["frames"][t + 1]["action"]
        if len(ep["frames"]) > t + 1
        else None,
        original_feasibility=old,
        modified_feasibility=modified,
        final=certificate(env),
        outcome="technical_failure"
        if action is None
        else env.state.ending
        if env.is_terminal()
        else "administrative_cap",
    )


def main():
    dest = OUT / "interventions"
    dest.mkdir(parents=True, exist_ok=True)
    sources = {p.name: p for _, p in discover()}
    for eid, t, variant in CASES:
        for condition in (
            "CF0",
            variant,
            "CF0-repeat",
            *(("CF3", "CF4") if variant == "CF1" else ()),
        ):
            path = dest / f"{eid}-{t}-{condition}.json"
            if not path.exists():
                dump(
                    path,
                    branch(
                        sources[eid],
                        t,
                        "CF0" if condition == "CF0-repeat" else condition,
                    ),
                )


if __name__ == "__main__":
    main()
