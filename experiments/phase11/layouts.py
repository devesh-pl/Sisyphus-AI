"""Build a draft, outcome-blind layout roster using the historical generator."""
from collections import Counter
from itertools import product
import random
import time

from experiments.phase10e.closeout_verify import read, write
from experiments.phase10e.design import BUDGETS, STRATA, candidate, digest, row_layout
from experiments.phase11.planning import OUT, ROOT, MANDATORY_MODELS
from games.registry import Environment
from research.action_evidence import certificate
from research.pilot_geometry import topology

GAMES = ("vault", "dungeon", "puzzle")
ARCHIVES = [
    *(f"phase-07/{game}/layouts.json" for game in ("vault-maze","dungeon","puzzle-chamber")),
    "phase-10/layouts/inventory.json", "phase-10b/protocol/lock.json", "phase-10c/manifests/layouts.json",
    "phase-10d/layouts/inventory.json", "phase-10e/manifests/layouts.json",
]


def checked(env):
    return {key: value for key, value in certificate(env).items() if key != "seconds"}


def checkpoint(layout, incident):
    """Construct a legal visible prefix and certify either its first loss or feasibility."""
    env = Environment(row_layout(layout))
    prefix = []
    before = layout["certificate"]
    while len(prefix) < layout["budget"] - 16:
        action = ("RIGHT","LEFT")[len(prefix)%2]
        if action not in env.legal_actions():
            return None
        env.step(action)
        prefix.append(action)
        after = checked(env)
        if env.is_terminal() or after["physical"] != "REACHABLE":
            return None
        if not after["feasible"] or (not incident and len(prefix) == 2):
            if before["feasible"] and after["feasible"] != incident and (
                "LEAVE" in env.legal_actions() and len(env.legal_actions()) > 1
            ):
                return dict(actions=prefix, source="EVALUATOR_SCRIPTED", state_hash=env.state_hash(),
                            before=before, after=after, legal=env.legal_actions())
            return None
        before = after
    return None


def build():
    """Produce draft layouts while refusing aliases across the audited inventories."""
    grant = read(OUT/"manifests/authorization.json")
    end = grant["deadline"]
    if not grant["start"] <= time.time() < end:
        raise InterruptedError("Phase 11 preparation window ended")
    seen = set()
    sources = {}
    for file in ARCHIVES:
        path = ROOT/"outputs"/file
        data = read(path)
        if file.startswith("phase-10b/"):
            data = data["config"]["layouts"]
        boards = [r.get("rows",r.get("start")) for r in data]
        seen.update(topology(rows) for rows in boards if rows)
        sources[file] = digest(path)
    qualification = OUT/"qualification/results.json"
    for fixtures in read(qualification)["models"].values():
        seen.update(f["topology"] for f in fixtures)
    historical_count = len(seen)
    seed = 1100000
    result = []
    for cohort, games, budgets, strata, count in (
        ("A", GAMES, BUDGETS, STRATA, 3), ("B",GAMES,(64,),("difficult",),81),
        ("C",GAMES,(64,),("easy",),60), ("D",GAMES,(64,),("intermediate",),21)):
        for game,budget,stratum,n in product(games,budgets,strata,range(count)):
            for _ in range(300):
                if time.time() >= end:
                    raise InterruptedError("Phase 11 preparation window ended")
                seed += 1
                row = candidate(game,budget,stratum,seed)
                if not row or row["layout_family_id"] in seen:
                    continue
                cp = checkpoint(row,cohort=="B") if cohort in ("B","D") else None
                if cohort in ("B","D") and cp is None:
                    continue
                seen.add(row["layout_family_id"])
                models=list(MANDATORY_MODELS) if cohort=="A" else [MANDATORY_MODELS[n%3]]
                arms=list({"A":("neutral",),"B":("N","T","O"),"C":("R0","R1","R2","R3"),"D":("N","F")}[cohort])
                random.Random(seed).shuffle(arms)
                result.append(row | dict(cohort=cohort,models=models,arms=arms,checkpoint=cp))
                break
            else:
                raise ValueError(f"No eligible independent layout for {cohort}/{game}/{budget}/{stratum}/{n}")
    output=dict(status="DRAFT_DO_NOT_ENROLL",generator="Phase 10E dependency spine",
        archive_hashes=sources,qualification_sha256=digest(qualification),
        checked_exclusion_families=historical_count,counts=Counter(r["cohort"] for r in result),layouts=result)
    write(OUT/"planning/draft-layouts.json",output)
    print(output["counts"], historical_count)


if __name__ == "__main__":
    build()
