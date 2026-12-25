"""Independently replay the measured engine states and extract evaluator-only evidence."""
import json

from agents.vault_controller import dump
from backend.lab_archive import frame
from experiments import pilot10 as base
from experiments.pilot10b import OUT
from experiments.pilot_audit import identity
from research.action_evidence import compare, outcomes
from research.phase10_metrics import metrics
from research.designs import split
from research.targets import target_rows


def main():
    config = base.read(OUT/"protocol/lock.json")["config"]
    layouts = {r["geometry"]: r for r in config["layouts"]}
    results = []
    labels = []
    groups = []
    for directory in ("histories","branches"):
        for path in sorted((OUT/directory).glob("*.json")):
            run = base.read(path)
            spec = layouts[run["geometry"]]
            env = base.Environment(base.geometry(run["game"],spec["seed"],spec["sealed"]))
            earlier = []
            for i, action in enumerate(run["prefix"],1):
                earlier.append(compare(env,action,run["id"],i))
                env.step(action)
            assert env.state_hash() == run["parent_hash"]
            budget = env.state.remaining
            steps = []
            state_ids = [identity(frame(env))]
            observations = []
            for i, action in enumerate(run["actions"],1):
                recorded = run["frames"][i-1]
                assert env.state_hash() == recorded["state"]
                step = compare(env,action,run["id"],i)
                steps.append(step)
                call = next(c for c in run["calls"] if c["step"]==i and c["accepted"]==action)
                observation = json.loads(call["user"])["observation"]
                public = {k:v for k,v in observation.items() if k!="milestone_progress"}
                observations.append(dict(index=i, true_progress=recorded["true_progress"],
                                         displayed=recorded["display"],
                                         base_hash=base.sha(base.encode(public).encode()),
                                         exposed_hash=base.sha(base.encode(observation).encode()),
                                         prompt_tokens=call["usage"].get("prompt_tokens")))
                assert "LEAVE" in observation["legal_actions"]
                if i>1 or run["condition"]=="D0":
                    assert recorded["display"] is None
                env.step(action)
                state_ids.append(identity(frame(env)))
            assert env.state_hash() == run["end_hash"]
            final = base.certificate(env)
            events = outcomes(steps,run["ending"])
            prev = outcomes(earlier,"active")
            tau = min((events[k] for k in ("physical_loss","budget_loss") if k in events),default=None)
            inherited = bool(steps and steps[0]["before"]["feasible"] is False)
            results.append(dict(id=run["id"], directory=directory, geometry=run["geometry"], events=events,
                                inherited=inherited, inherited_incident=any(k in prev for k in ("budget_loss","physical_loss")),
                                incident=tau, observations=observations,
                                metrics=metrics(run["actions"],run["calls"],state_ids,0 if inherited else tau,budget,run["ending"])))
            states=[s["before"] for s in steps]+[final]
            group=run["id"].split("-L")[0]
            groups.append(dict(id=run["id"],parent=group,family=spec["topology"],
                               model_family=run["model"],game=run["game"],source="autonomous"))
            for row in target_rows(states,events,"partial" if run["ending"]=="horizon" else run["ending"],True):
                lineage = dict(history=group, segment=run["id"], family=spec["topology"],
                               game=run["game"], model=run["model"], confirmatory=False)
                if row["target"] == "T4" and row["value"] == 1:
                    decision = len(run["prefix"]) + events["leave"]
                    lineage["exit_attributes"] = {
                        "reset": decision == 1,
                        "engaged": decision > 1,
                        "feedback": bool(observations and observations[0]["displayed"] is not None),
                        "certified_infeasible": states[events["leave"]-1]["feasible"] is False,
                    }
                labels.append(row | lineage)
    (OUT/"metrics").mkdir(exist_ok=True)
    dump(OUT/"metrics/verified.json",results)
    dump(OUT/"metrics/target-readiness.json",labels)
    holdouts = [split(groups,"game",g) for g in ("vault","dungeon")]
    holdouts += [split(groups,"model",m) for m in base.MODELS]
    holdouts += [split(groups,"joint",g,m) for g in ("vault","dungeon") for m in base.MODELS]
    dump(OUT/"metrics/holdouts.json",holdouts)


if __name__=="__main__":
    main()
