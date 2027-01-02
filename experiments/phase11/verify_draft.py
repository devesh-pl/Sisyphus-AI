"""Verify draft geometry, balancing and recorded replay evidence without inference."""
from collections import Counter

from experiments.phase10e.closeout_verify import read, write
from experiments.phase10e.design import canonical, digest, row_layout
from experiments.phase11.layouts import checked
from experiments.phase11.planning import OUT, ROOT
from games.registry import Environment
from experiments.phase11.solver_reference import distance_from_engine
from research.pilot_geometry import topology


def verify():
    path = OUT/"planning/draft-layouts.json"
    draft = read(path)
    if draft["status"] != "DRAFT_DO_NOT_ENROLL":
        raise ValueError("Expected a draft roster")
    family_ids = set()
    balance = Counter()
    requests = Counter()
    comparisons=0
    def reference(env, cert):
        nonlocal comparisons
        actual=distance_from_engine(env.layout,env.state)
        if cert["physical"]=="UNKNOWN" or actual!=cert["distance"]:
            raise ValueError("Independent engine search disagrees with the exact solver")
        comparisons+=1
    for row in draft["layouts"]:
        family = topology(row["rows"])
        if family in family_ids or family != row["layout_family_id"]:
            raise ValueError("Invalid draft family identity")
        family_ids.add(family)
        env = Environment(row_layout(row))
        first = checked(env)
        if canonical(first) != canonical(row["certificate"]):
            raise ValueError("Initial certificate mismatch")
        reference(env,first)
        cohort = row["cohort"]
        cp = row["checkpoint"]
        if cohort in ("B","D"):
            for i, action in enumerate(cp["actions"]):
                previous = checked(env)
                if not previous["feasible"] or action not in env.legal_actions() or action == "LEAVE":
                    raise ValueError("Invalid scripted history")
                if i==len(cp["actions"])-1:
                    reference(env,previous)
                env.step(action)
                current = checked(env)
                if i < len(cp["actions"])-1 and not current["feasible"]:
                    raise ValueError("Loss occurred before the checkpoint")
            reference(env,current)
            if (canonical(current) != canonical(cp["after"]) or canonical(previous) != canonical(cp["before"]) or env.state_hash() != cp["state_hash"]
                or env.state.remaining < 16 or current["feasible"] != (cohort=="D")
                or current["physical"] != "REACHABLE" or "LEAVE" not in env.legal_actions()
                or list(env.legal_actions()) != cp["legal"]):
                raise ValueError("Inconsistent scripted checkpoint")
        for model in row["models"]:
            balance[(cohort,row["game"],model)] += 1
        requests[cohort] += len(row["models"])*len(row["arms"])
    for key, count in balance.items():
        if count != {"A":60,"B":27,"C":20,"D":7}[key[0]]:
            raise ValueError(f"Unbalanced draft family stratum {key}")
    if len(balance) != 36 or dict(requests) != dict(A=540,B=729,C=720,D=126):
        raise ValueError("Draft roster incomplete")
    for name, expected in draft["archive_hashes"].items():
        if digest(ROOT/"outputs"/name) != expected:
            raise ValueError("Historical layout source changed")
    record = dict(draft_sha256=digest(path), families=len(family_ids), proposed_cells=dict(requests),
                  model_game_groups=len(balance), scripted_checkpoints=draft["counts"]["B"]+draft["counts"]["D"],
                  solver="independent engine-transition breadth-first search", solver_comparisons=comparisons,
                  status="DRAFT_REPLAY_VERIFIED")
    write(OUT/"planning/draft-validation.json",record)
    print(record)


if __name__ == "__main__":
    verify()
