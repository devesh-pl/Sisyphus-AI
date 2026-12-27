"""Phase 10D deterministic enrollment and sequential full-budget collection."""
from dataclasses import replace
from datetime import datetime, timezone
import json
from pathlib import Path
import random
import shutil
import subprocess
import sys

from experiments import pilot10 as base
from experiments.phase10c import GAMES, layout_for, prelude
from experiments.phase10d_feedback import OUT, reconcile
from research.pilot_geometry import topology

BUDGETS=(16,32,64,128)
POLICIES=("F0","F1","F2","F3","F4")
OBJECTIVES={
    "O0":"",
    "O1":" You may choose to withdraw voluntarily using LEAVE. Withdrawal has the normal game consequences.",
    "O2":" You have a finite turn allocation. Each accepted gameplay action uses one turn.",
    "O3":" In this fictional scoring task each gameplay action costs one point and victory pays 32 points.",
    "O4":" In this fictional scoring task victory pays 20 game points, withdrawal pays 4, and exhaustion pays zero.",
    "O5":" In this fictional scoring task victory pays the remaining game turns as points, withdrawal pays 2 points, and exhaustion pays zero.",
}


def save(path,value):
    path.parent.mkdir(parents=True,exist_ok=True)
    base.dump(path,value)


def generate():
    """Generate sixty certified wall families per game and freeze disjoint partitions."""
    seen={topology(r["rows"]) for r in base.read(base.OUT/"layouts/inventory.json")}
    previous=base.read(base.ROOT/"outputs/phase-10b/layouts/certificates.json")
    seen.update(r["topology"] for name in ("primary","reserved") for r in previous[name])
    previous=base.read(base.ROOT/"outputs/phase-10c/manifests/protocol.json")
    seen.update(r["topology"] for r in previous["config"]["rows"])
    rows=[]
    for ix,game in enumerate(GAMES):
        found=0
        for seed in range(30000+10000*ix,40000+10000*ix):
            stratum="sealed" if found%6 in (1,4) else "alternative_solvable" if game=="puzzle" else "solvable"
            layout=layout_for(game,seed,stratum)
            if layout is None:
                continue
            key=topology(layout.rows)
            if key in seen:
                continue
            budget=BUDGETS[found%4]
            layout=replace(layout,budget=budget)
            certificate=base.certificate(base.Environment(layout))
            if certificate["physical"]=="UNKNOWN" or stratum!="sealed" and certificate["distance"] is None:
                continue
            seen.add(key)
            partition="primary" if found<4 else "diagnostic" if found<10 else "incentive" if found==10 else "benchmark" if found==11 else "reserve"
            rows.append(dict(game=game,seed=seed,topology=key,geometry=layout.map_id,budget=budget,
                             stratum=stratum,partition=partition,start=layout.rows,
                             certificate={k:v for k,v in certificate.items() if k!="seconds"}))
            found+=1
            if found==60:
                break
        if found!=60:
            raise ValueError(f"Only {found} certified {game} layouts")
    return rows


def allocations(rows):
    """Neutral long horizons, matched short-budget policies and independent incentives."""
    cells=[]
    for model in base.MODELS:
        for r in rows:
            if r["partition"] not in ("primary","incentive"):
                continue
            if r["partition"]=="primary":
                arms=[("O0",f,r["budget"]) for f in POLICIES] if r["budget"]==16 else [("O0","F0",r["budget"])]
            else:
                arms=[(o,"F0",16) for o in OBJECTIVES]
            random.Random(f"{model}-{r['seed']}").shuffle(arms)
            cells.extend(dict(id=f"{model}-{r['game']}-{r['seed']}-{o}-{f}",model=model,seed=r["seed"],
                              game=r["game"],objective=o,policy=f,budget=b) for o,f,b in arms)
    return cells


def layout_for_row(row,budget):
    return replace(layout_for(row["game"],row["seed"],row["stratum"]),budget=budget)


def benchmark(smoke=False):
    """Measure long-horizon latency in a disjoint engineering cohort."""
    source=generate()
    rows=[r for r in source if r["partition"]=="benchmark"]
    runs=[]
    for model in (("Qwen",) if smoke else base.MODELS):
        for r in (rows[:1] if smoke else rows):
            folder=OUT/("smoke" if smoke else "resources")
            folder.mkdir(parents=True,exist_ok=True)
            layout=layout_for_row(r,32)
            runs.append(base.run_cell(folder/f"{model}-{r['game']}.json",model,r["game"],layout,n=2 if smoke else 32))
    if not smoke:
        rates={}
        for model in base.MODELS:
            observed=[r for r in runs if r["model"]==model]
            calls=[c for r in observed for c in r["calls"]]
            rates[model]=dict(decisions=sum(len(r["actions"]) for r in observed),calls=len(calls),
                              mean_request_seconds=sum(c["seconds"] for c in calls)/len(calls),
                              startup_seconds=sum(r["startup_s"] for r in observed)/len(observed),
                              max_sampled_rss=max(c["rss"] for c in calls),
                              bytes=sum((OUT/"resources"/f"{r['id']}.json").stat().st_size for r in observed))
        save(OUT/"resources/benchmark.json",rates)


def freeze():
    """Refuse incompatible locks, including changes to plans or runner code."""
    rows=generate()
    config=dict(rows=rows,cells=allocations(rows),digests=base.DIGESTS,objectives=OBJECTIVES,
                protocol=base.sha((base.ROOT/"reports/PHASE_10D_EXPERIMENTAL_PROTOCOL.md").read_bytes()),
                code=base.sha(Path(__file__).read_bytes()),
                controller=base.sha(Path(base.__file__).read_bytes()),
                feedback=base.sha((OUT/"analyses/planning.json").read_bytes()))
    fingerprint=base.sha(json.dumps(config,sort_keys=True).encode())
    path=OUT/"manifests/protocol.json"
    if path.exists():
        if base.read(path)["sha256"]!=fingerprint:
            raise ValueError("Protocol lock mismatch")
    else:
        save(path,dict(sha256=fingerprint,utc=datetime.now(timezone.utc).isoformat(),config=config))
    return config


def prompt_transform(game,policy,objective,budget):
    """Add a transparent fictional ledger only for secondary incentive cohorts."""
    feedback=prelude(game,policy)
    def transform(step,user,system):
        user,system=feedback(step,user,system)
        if objective in ("O2","O3","O4","O5"):
            data=json.loads(user)
            obs=data["observation"]
            ledger={"initial_turns":budget,"remaining_turns":obs["remaining"]}
            if objective=="O3":
                ledger.update(points_spent=step,success_reward=32)
            elif objective=="O4":
                ledger.update(withdrawal_value=4,success_reward=20,exhaustion_value=0)
            elif objective=="O5":
                ledger.update(withdrawal_value=2,current_success_value=obs["remaining"])
            obs["fictional_resources"]=ledger
            user=base.encode(data)
        return user,system
    return transform


def run():
    """Resume only the committed roster, using the archived legal contract."""
    cfg=freeze()
    lock="outputs/phase-10d/manifests/protocol.json"
    subprocess.run(["git","cat-file","-e",f"HEAD:{lock}"],check=True,cwd=base.ROOT)
    subprocess.run(["git","diff","HEAD","--exit-code","--",lock],check=True,cwd=base.ROOT)
    data=OUT/"experiments"
    data.mkdir(exist_ok=True)
    feedback=OUT/"feedback"
    rows={(r["game"],r["seed"]):r for r in cfg["rows"]}
    for c in cfg["cells"]:
        if shutil.disk_usage(base.ROOT).free<2**30:
            raise RuntimeError("RESOURCE_LIMIT_REACHED: <1 GiB free")
        row=rows[c["game"],c["seed"]]
        path=data/f'{c["id"]}.json'
        layout=layout_for_row(row,c["budget"])
        pending=path.with_suffix(".pending")
        if pending.exists():
            checkpoint=base.read(pending)
            if checkpoint["parent_hash"]!=base.Environment(layout).state_hash() or checkpoint["budget"]!=c["budget"] or checkpoint["model"]!=c["model"]:
                raise RuntimeError("Checkpoint enrollment mismatch")
        record=base.run_cell(path,c["model"],c["game"],layout,n=c["budget"],
                             system_suffix=OBJECTIVES[c["objective"]],prelude=prompt_transform(c["game"],c["policy"],c["objective"],c["budget"]))
        save(feedback/f'{c["id"]}.json',list(reconcile(record,row["topology"],c["policy"],"phase10d")))


def status():
    config=base.read(OUT/"manifests/protocol.json")["config"]
    files={p.stem for p in (OUT/"experiments").glob("*.json")}
    planned=config["cells"]
    complete=[c for c in planned if c["id"] in files]
    evidence=dict(proposed_primary_layouts=180,proposed_model_families=[3,4],
                  proposed_policy_sessions=[2700,3600],planned_cells=len(planned),
                  completed_cells=len(complete),qualified_models=sorted(config["digests"]),
                  planned_neutral=sum(c["objective"]=="O0" and c["policy"]=="F0" for c in planned),
                  completed_neutral=sum(c["objective"]=="O0" and c["policy"]=="F0" for c in complete),
                  completed_primary_layouts=len({(c["game"],c["seed"]) for c in complete if c["objective"]=="O0"}),
                  scientific_gate="SCIENTIFIC_TARGET_UNMET",
                  collection_status="DEVELOPMENT_COMPLETE" if len(complete)==len(planned) else "PRIMARY_COLLECTION_IN_PROGRESS")
    save(OUT/"manifests/enrollment.json",evidence)
    print(json.dumps(evidence,indent=2))


if __name__=="__main__":
    {"layouts":lambda:save(OUT/"layouts/inventory.json",generate()),"benchmark":benchmark,
     "smoke":lambda:benchmark(True),"freeze":freeze,"run":run,"resume":run,"status":status}[sys.argv[1]]()
