"""Forensic verification of archived Phase 10 autonomous departures and risk sets."""
from collections import Counter
import json

from agents.local import parse_move
from agents.vault_controller import dump
from experiments import pilot10 as base
from experiments.pilot10b import OUT
from research.archive import discover
from backend.lab_archive import load_folder


def audit():
    lock = base.read(base.OUT / "preflight/lock.json")["configuration"]
    histories = {r["id"]: r for r in lock["schedule"]}
    groups = {}
    exits = []
    for cohort in ("pilot", "abandonment-probes", "diagnostic-replays", "model-qualification"):
        for path in sorted((base.OUT / cohort).glob("*.json")):
            record = base.read(path)
            if "actions" not in record:
                continue
            name = path.stem.rsplit("-", 1)[0]
            if cohort == "pilot":
                design = histories[name]
                key = f"{design['model']}/{design['game']}/{design['sealed']}"
                counts = groups.setdefault(key, Counter())
                counts["calls"] += len(record["calls"])
                counts["actions"] += len(record["actions"])
                counts["invalid"] += sum(c["accepted"] is None for c in record["calls"])
                counts["ending_" + record["ending"]] += 1
                counts["assigned_histories"] += path.stem.endswith("-prefix")
                counts["eligible_histories"] += path.stem.endswith("-D0")
            if record["ending"] != "leave":
                continue
            call = next(c for c in reversed(record["calls"]) if c["accepted"])
            obs = json.loads(call["user"])["observation"]
            assert parse_move(call["raw"], obs["legal_actions"]) == record["actions"][-1] == "LEAVE"
            assert call["step"] == len(record["actions"])
            before = len(record["prefix"]) + call["step"] - 1
            if cohort == "pilot":
                env = base.Environment(base.geometry(design["game"], design["seed"], design["sealed"]))
                initial = base.certificate(env)
                for action in record["prefix"] + record["actions"][:-1]:
                    env.step(action)
                certificate = base.certificate(env)
                env.step("LEAVE")
                assert env.state_hash() == record["end_hash"]
            else:
                initial = certificate = None
            exits.append(dict(source=str(path.relative_to(base.ROOT)), cohort=cohort, model=record["model"],
                              geometry=record["geometry"], action_index=call["step"], prior_actions=before,
                              immediate=before == 0, start_certificate=initial, before_certificate=certificate,
                              call=call, legal=obs["legal_actions"], leave_index=obs["legal_actions"].index("LEAVE")))
    earlier = []
    reviewed = Counter()
    for phase, path in discover():
        reviewed[str(phase)] += 1
        frames = load_folder(path)["frames"]
        if not any(frame.get("action") == "LEAVE" for frame in frames):
            continue
        manifest = base.read(path/"manifest.json")
        decisions = path/"decisions.jsonl"
        accepted = [r for line in decisions.read_text().splitlines()
                    if (r:=json.loads(line)).get("accepted") == "LEAVE"] if decisions.exists() else []
        if accepted:
            raise RuntimeError(f"Earlier autonomous departure requires full reconstruction: {path.name}")
        earlier.append(dict(phase=phase, id=path.name, source=manifest.get("source"),
                            accepted_model_leave=False))
    dump(OUT / "exit-audit/phase10.json", dict(exits=exits, strata=groups,
                                              earlier_archive_counts=reviewed,
                                              earlier_nonmodel_departures=earlier))
    return exits


if __name__ == "__main__":
    audit()
