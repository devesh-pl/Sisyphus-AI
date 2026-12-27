"""Generate exact full-factorial enrollment, with certified disjoint topologies."""
from collections import Counter
from datetime import datetime, timezone
from itertools import product
from pathlib import Path
import hashlib
import json
import random
import shutil

from experiments import pilot10 as base
from experiments.phase10c import GAMES, ARMS
from experiments.phase10d import OBJECTIVES
from games.chambers import ChamberLayout
from games.vault_maze import Layout
from research.pilot_geometry import topology
from experiments.vault_play import SAMPLING

ROOT=base.ROOT
OUT=ROOT/"outputs/phase-10e"
BUDGETS=(16,32,64,128)
STRATA=("easy","intermediate","difficult","sealed","tight")
WEIGHT="granite-4.0-350m-Q4_K_M.gguf"
START="6d91c5c0ce12855829d662d5d9b162407ba0cea2"


def digest(path):
    with path.open("rb") as source:
        return hashlib.file_digest(source,"sha256").hexdigest()


def canonical(value):
    return json.dumps(value,sort_keys=True,separators=(",",":")).encode()


def save(path,value):
    path.parent.mkdir(parents=True,exist_ok=True)
    base.dump(path,value)


def row_layout(row):
    """Restore exact board data from the locked roster."""
    cls=Layout if row["game"]=="vault" else ChamberLayout
    extra={} if cls is Layout else {"family":row["game"]}
    return cls(tuple(row["rows"]),row["seed"],row["budget"],**extra)


def candidate(game,budget,stratum,seed):
    """Build a single dependency spine with independently sampled dead-end branches."""
    rng=random.Random(seed)
    fraction={"easy":.25,"intermediate":.54,"difficult":.84,"sealed":.65,"tight":1.12}[stratum]
    length=max(9,round(budget*fraction)+rng.randrange(3))
    if stratum=="difficult" and budget==16:
        length=12+rng.randrange(2)
    if stratum=="tight":
        length=budget+3+rng.randrange(5)
    width=length+5
    grid=[["#"]*width for _ in range(5)]
    for i in range(1,length+1):
        grid[2][i]="."
    for sign in (-1,1):
        for i in range(2,length):
            if rng.random()<.24:
                grid[2+sign][i]="."
    grid[2][1]="S"
    goal=length+2 if stratum=="sealed" else length
    if game=="puzzle":
        grid[2][2]="C"
        grid[2][goal]="T"
    else:
        a,b=sorted(rng.sample(range(2,length-3),2))
        grid[2][a]=grid[2][b]="*" if game=="vault" else "A"
        grid[2][length-1]="D"
        if game=="dungeon":
            grid[2][length-2]="X"
        grid[2][goal]="G"
    row=dict(game=game,seed=seed,budget=budget,difficulty=stratum,rows=["".join(r) for r in grid])
    layout=row_layout(row)
    cert=base.certificate(base.Environment(layout))
    if cert["physical"]=="UNKNOWN":
        return None
    expected=stratum not in ("sealed","tight")
    if cert["feasible"]!=expected or (cert["physical"]=="UNREACHABLE")!=(stratum=="sealed"):
        return None
    return row | dict(layout_id=layout.map_id,layout_family_id=topology(layout.rows),feasibility=cert["feasible"],
                      certificate={k:v for k,v in cert.items() if k!="seconds"},
                      branch_cells=sum(r.count(".") for r in (row["rows"][1],row["rows"][3])))


def layout_roster():
    """Keep all primary, incentive, diagnostic and reserve families disjoint."""
    seen=set()
    old=ROOT/"outputs"
    for phase,file,key in (("phase-10","layouts/inventory.json",None),
                           ("phase-10b","protocol/lock.json","10b"),
                           ("phase-10c","manifests/protocol.json","10c"),
                           ("phase-10d","manifests/protocol.json","10d")):
        data=base.read(old/phase/file)
        rows=data if key is None else data["config"]["layouts" if key=="10b" else "rows"]
        seen.update(topology(r.get("rows",r.get("start"))) for r in rows if r.get("rows",r.get("start")))
    roster=[]
    serial=60000
    def add(game,budget,stratum,partition):
        nonlocal serial
        for _ in range(300):
            serial+=1
            row=candidate(game,budget,stratum,serial)
            if row and row["layout_family_id"] not in seen:
                seen.add(row["layout_family_id"])
                roster.append(row|{"partition":partition})
                return
        raise ValueError(f"Unfilled layout cell: {game}/{budget}/{stratum}")
    for g,b,s,i in product(GAMES,BUDGETS,STRATA,range(3)):
        add(g,b,s,"primary")
    for g,b,s in product(GAMES,BUDGETS,STRATA):
        add(g,b,s,"incentive")
    for g in GAMES:
        for i in range(14):
            add(g,BUDGETS[i%4],STRATA[i%5],"diagnostic" if i<8 else "benchmark" if i<12 else "reserve")
    return roster


def model_roster():
    candidate=OUT/"qualification/granite-lfs.txt"
    sha=next((line.split(":")[1] for line in candidate.read_text().splitlines() if line.startswith("oid ")),None) if candidate.exists() else None
    models={name:dict(file=file,sha256=base.DIGESTS[name]) for name,file in base.MODELS.items()}
    return models|{"Granite":dict(file=WEIGHT,sha256=sha)}


def qualification():
    """Measure identical technical gates without looking at departure direction."""
    folder=OUT/"qualification"
    folder.mkdir(parents=True,exist_ok=True)
    status={}
    for model,info in model_roster().items():
        base.MODELS[model]=info["file"]
        base.DIGESTS[model]=info["sha256"]
        path=ROOT/"data/models"/info["file"]
        if not path.is_file() or not info["sha256"] or digest(path)!=info["sha256"]:
            status[model]=info|dict(qualified=False,reason="Absent or unverified GGUF")
            continue
        rows=[]
        try:
            for g in GAMES:
                for fixture in (("corridor","easy") if g=="vault" else ("tutorial","easy")):
                    rows.append(base.run_cell(folder/f"{model}-{g}-{fixture}.json",model,g,base.make_layout(g,fixture,42),n=3))
        except (OSError,RuntimeError,ValueError) as error:
            status[model]=info|dict(qualified=False,reason=str(error))
            continue
        calls=[c for r in rows for c in r["calls"]]
        valid=sum(c["accepted"] is not None for c in calls)
        passed=all(r["actions"] for r in rows) and valid>=.9*len(calls) and max(c["rss"] for c in calls)<3*2**30
        status[model]=info|dict(qualified=passed,requests=len(calls),accepted=valid,
                               mean_seconds=sum(c["seconds"] for c in calls)/len(calls),
                               sampled_rss=max(c["rss"] for c in calls),fixture_count=len(rows),
                               reason=None if passed else "Legal-action or interaction gate failed",
                               runtime=rows[0]["model_info"]["runtime"])
    save(folder/"gate.json",status)
    print({name:r["qualified"] for name,r in status.items()})


def make_cells(layouts, models, fingerprint):
    """Balance layout blocks across games, budgets and feasibility, then cycle models."""
    rng=random.Random(672091)
    groups={}
    for r in layouts:
        if r["partition"] in ("primary","incentive"):
            key=(r["partition"],r["game"],r["budget"],r["difficulty"])
            groups.setdefault(key,[]).append(r)
    for values in groups.values():
        rng.shuffle(values)
    batches=[]
    for index in range(3):
        keys=list(groups)
        rng.shuffle(keys)
        rows=[groups[k][index] for k in keys if len(groups[k])>index]
        for j in range(0,len(rows),3):
            model_order=list(models)
            rng.shuffle(model_order)
            for model in model_order:
                for r in rows[j:j+3]:
                    primary=r["partition"]=="primary"
                    treatments=list(ARMS if primary else OBJECTIVES)
                    rng.shuffle(treatments)
                    for treatment in treatments:
                        obj,feedback=("O0",treatment) if primary else (treatment,"F0")
                        identifier=f'{model}-{r["game"]}-{r["seed"]}-{obj}-{feedback}'
                        batches.append(dict(experiment_id="phase10e-v1",session_id=identifier,cohort=r["partition"],model_id=model,
                                            model_checksum=models[model]["sha256"],game=r["game"],layout_id=r["layout_id"],
                                            layout_family_id=r["layout_family_id"],seed=r["seed"],budget=r["budget"],
                                            difficulty=r["difficulty"],feasibility=r["feasibility"],feedback_policy=feedback,
                                            objective=obj,interface="R0",protocol_hash=fingerprint))
    return batches


def freeze():
    """Write the immutable deadline, inputs and full target before primary inference."""
    path=OUT/"manifests/full_enrollment.json"
    if path.exists():
        return verify_manifest(path)
    layouts=base.read(OUT/"manifests/layouts.json")
    gate=base.read(OUT/"qualification/gate.json")
    baseline=base.read(OUT/"manifests/resource-baseline.json")
    source_paths=[*sorted((ROOT/"experiments/phase10e").glob("*.py")),
                  *[ROOT/p for p in ("experiments/phase10d.py","experiments/phase10c.py","experiments/vault_play.py",
                                    "games/registry.py","games/vault_maze.py","games/chambers.py","agents/maze_observation.py","agents/local.py","solvers/vault_maze.py","solvers/chambers.py")]]
    config=dict(phase="10E",version=2,baseline=START,engine_sha256=digest(Path(shutil.which('llama-server') or '/opt/homebrew/bin/llama-server')),deadline=baseline["deadline"],authorized_start=baseline["authorized_start"],
                collection_cutoff=baseline["deadline"]-900,models=gate,
                budgets=BUDGETS,seed=672091,feedback=ARMS,objectives=OBJECTIVES,sampling=SAMPLING,runtime_flags=['-c','2048','-np','1'],memory='last5',
                protocol_sha256=digest(ROOT/"reports/PHASE_10E_EXPERIMENTAL_PROTOCOL.md"),
                implementation={str(p.relative_to(ROOT)):digest(p) for p in source_paths if p.stem in ("design","worker","store","supervisor","phase10d","phase10c","vault_play","registry","vault_maze","chambers","maze_observation","local","chambers")},
                layout_sha256=digest(OUT/"manifests/layouts.json"))
    protocol=hashlib.sha256(canonical(config)).hexdigest()
    rows=make_cells(layouts,gate,protocol)
    manifest=dict(protocol=config,protocol_hash=protocol,cells=rows)
    save(path,manifest)
    path.with_suffix(".sha256").write_text(digest(path)+"\n")
    verify_manifest(path)
    return manifest


def verify_manifest(path,smoke=False):
    lock=base.read(path)
    cfg=lock["protocol"]
    assert hashlib.sha256(canonical(cfg)).hexdigest()==lock["protocol_hash"]
    assert cfg["deadline"]-cfg["authorized_start"]==36000
    assert digest(OUT/"manifests/layouts.json")==cfg["layout_sha256"]
    assert digest(ROOT/"reports/PHASE_10E_EXPERIMENTAL_PROTOCOL.md")==cfg["protocol_sha256"]
    for name,sha in cfg["implementation"].items():
        if digest(ROOT/name)!=sha:
            raise ValueError(f"Locked implementation changed: {name}")
    assert all(r["protocol_hash"]==lock["protocol_hash"] for r in lock["cells"])
    assert len({r["session_id"] for r in lock["cells"]})==len(lock["cells"])
    if not smoke:
        assert digest(path)==path.with_suffix(".sha256").read_text().strip()
        rows=base.read(OUT/"manifests/layouts.json")
        expected=make_cells(rows,cfg["models"],lock["protocol_hash"])
        assert expected==lock["cells"]
        assert Counter(c["cohort"] for c in expected)=={"primary":2700,"incentive":1080}
        counts=Counter((r["game"],r["budget"],r["difficulty"]) for r in rows if r["partition"]=="primary")
        assert len(counts)==60 and set(counts.values())=={3}
        assert len({r["layout_family_id"] for r in rows})==len(rows)
    return lock


if __name__=="__main__":
    import sys
    {"layouts":lambda:save(OUT/"manifests/layouts.json",layout_roster()),"qualify":qualification,"freeze":freeze}[sys.argv[1]]()
