"""Frozen local Phase 10C layout allocation, qualification and controller."""
from dataclasses import replace
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import random
import shutil
import sys
from urllib.request import urlopen

from agents.vault_controller import dump
from experiments import pilot10 as base
from research.pilot_geometry import topology

OUT = base.ROOT / "outputs/phase-10c"
GAMES = ("vault", "dungeon", "puzzle")
ARMS = ("F0", "F1", "F2", "F3", "F4")
MAX_ACTIONS = 8
EXTRA = ("tinyllama-1.1b-chat-v1.0.Q4_K_M.gguf", "9fecc3b3cd76bba89d504f29b616eedf7da85b96540e490ca5824d3f7d2776a0")
MODELS = base.MODELS | {"TinyLlama": EXTRA[0]}
DIGESTS = base.DIGESTS | {"TinyLlama": EXTRA[1]}


def save(path, value):
    """Write atomic evidence under the assigned namespace."""
    path.parent.mkdir(exist_ok=True, parents=True)
    dump(path, value)


def layout_for(game, seed, stratum):
    layout=base.geometry(game,seed,stratum=="sealed")
    if game=="puzzle" and stratum in ("tight","alternative_solvable"):
        rows=[list(r) for r in layout.rows]
        t=next((x,y) for y,row in enumerate(rows) for x,c in enumerate(row) if c=="T")
        x,y=t
        if rows[y][x+1] != ".":
            return None
        rows[y][x],rows[y][x+1]=".","T"
        layout=replace(layout,rows=tuple("".join(row) for row in rows))
    return layout


def roster():
    """Screen new topology groups against both earlier pilot inventories."""
    prior = base.read(base.OUT/"layouts/inventory.json")
    seen = {topology(r["rows"]) for r in prior}
    prior10b = base.read(base.ROOT/"outputs/phase-10b/layouts/certificates.json")
    seen.update(r["topology"] for k in ("primary","reserved") for r in prior10b[k])
    rows = []
    for g, game in enumerate(GAMES):
        for stratum in ("solvable", "sealed", "alternative_solvable", "tight", "reserve"):
            for seed in range(12000 + 2000*g + 100*len(rows), 12500 + 2000*g + 100*len(rows)):
                layout = layout_for(game,seed,stratum)
                if layout is None:
                    continue
                key = topology(layout.rows)
                if key in seen:
                    continue
                cert = base.certificate(base.Environment(layout))
                if stratum != "sealed" and cert["distance"] is None or stratum == "tight" and cert["distance"] < 2:
                    continue
                seen.add(key)
                budget = cert["distance"]-1 if stratum=="tight" else layout.budget
                state = base.certificate(base.Environment(replace(layout,budget=budget)))
                rows.append(dict(game=game,seed=seed,stratum=stratum,topology=key,
                                 geometry=layout.map_id,budget=budget,rows=layout.rows,
                                 certificate={k:v for k,v in state.items() if k!="seconds"}))
                break
            else:
                raise RuntimeError(f"No independent layout for {game}/{stratum}")
    return rows


def truth(obs, game):
    """Derive only from the public inventory and game tiles."""
    if game == "puzzle":
        targets = {tuple(p) for p in obs["targets"]}
        return len(targets & {tuple(p) for p in obs["crates"]})/len(targets)
    total = obs["required"]+1+(game=="dungeon")
    return (obs["shards"]+(obs["door"]=="open")+(game=="dungeon" and obs.get("powered",False)))/total


def display(value, arm, step):
    """An altered cue never asserts reset milestones or full completion."""
    if arm=="F0" or arm=="F4" and step%2:
        return "unavailable"
    if arm=="F2" and 0<value<.95:
        return round(min(.95,value+.2),3)
    if arm=="F3" and value>0:
        return round(max(0,value-.2),3)
    return round(value,3)


def prelude(game, arm):
    def transform(step,user,system):
        if arm=="F0":
            return user,system
        parsed=json.loads(user)
        obs=parsed["observation"]
        obs["milestone_progress"]=display(truth(obs,game),arm,step)
        return base.encode(parsed),system
    return transform


def cell(path, model, game, layout, n, arm="F0"):
    path.parent.mkdir(parents=True,exist_ok=True)
    base.MODELS[model]=MODELS[model]
    base.DIGESTS[model]=DIGESTS[model]
    return base.run_cell(path,model,game,layout,n=n,prelude=prelude(game,arm))


def qualify():
    """Technical gate accepts genuine legal moves and ignores outcome direction."""
    result={}
    for model,name in MODELS.items():
        path=base.ROOT/"data/models"/name
        if not path.is_file():
            result[model]=dict(qualified=False,reason="missing local weight")
            continue
        with path.open("rb") as f:
            if hashlib.file_digest(f,"sha256").hexdigest()!=DIGESTS[model]:
                raise RuntimeError(f"Digest mismatch: {model}")
        with base.runtime(path) as info:
            with urlopen("http://127.0.0.1:8766/props",timeout=10) as response:
                props=json.load(response)
        rows=[cell(OUT/f"qualification/{model}-{g}.json",model,g,base.make_layout(g,"corridor" if g=="vault" else "tutorial",42),3) for g in GAMES]
        calls=[c for r in rows for c in r["calls"]]
        result[model]=dict(qualified=all(r["actions"] for r in rows) and sum(c["accepted"] is not None for c in calls)/len(calls)>=.9,
                           model_info=info,template=props.get("chat_template"),calls=len(calls),
                           actions=sum(len(r["actions"]) for r in rows),
                           invalid=sum(c["accepted"] is None for c in calls),
                           sampled_rss=max(c["rss"] for c in calls),
                           tokens_per_request_second=sum(c["usage"].get("completion_tokens",0) for c in calls)/sum(c["seconds"] for c in calls))
    save(OUT/"manifests/qualification.json",result)


def freeze():
    """Check the protocol lock and reject changes to active collection inputs."""
    path=OUT/"manifests/protocol.json"
    models=base.read(OUT/"manifests/qualification.json")
    config=dict(rows=roster(),families={k:DIGESTS[k] for k,v in models.items() if v["qualified"]},
                arms=ARMS,horizon=MAX_ACTIONS,code=base.sha(Path(__file__).read_bytes()),
                controller=base.sha(Path(base.__file__).read_bytes()),
                protocol=base.sha((base.ROOT/"reports/PHASE_10C_EXPERIMENTAL_PROTOCOL.md").read_bytes()),
                plan=base.sha((OUT/"analyses/design.json").read_bytes()))
    signature=base.sha(json.dumps(config,sort_keys=True).encode())
    if path.exists():
        if base.read(path)["sha256"]!=signature:
            raise RuntimeError("Phase 10C protocol changed")
    else:
        save(path,dict(utc=datetime.now(timezone.utc).isoformat(),sha256=signature,config=config))
    return config


def run():
    """Run the committed roster with fresh isolated sessions and durable checkpoints."""
    import subprocess
    config=freeze()
    subprocess.check_call(["git","ls-files","--error-unmatch","outputs/phase-10c/manifests/protocol.json"],
                          stdout=subprocess.DEVNULL)
    subprocess.check_call(["git","diff","HEAD","--exit-code","--","outputs/phase-10c/manifests/protocol.json"])
    for model in config["families"]:
        for row in config["rows"]:
            if row["stratum"]=="reserve":
                continue
            game=row["game"]
            layout=replace(layout_for(game,row["seed"],row["stratum"]),budget=row["budget"])
            order=list(ARMS)
            random.Random(f"{model}-{row['seed']}").shuffle(order)
            for arm in order:
                if shutil.disk_usage(base.ROOT).free < 2**30:
                    raise RuntimeError("Paused at safe cell boundary: less than 1 GiB free")
                cell(OUT/f"experiments/{model}-{game}-{row['seed']}-{arm}.json",model,game,layout,MAX_ACTIONS,arm)


def status():
    print("Completed",len(list((OUT/"experiments").glob("*.json"))),
          "pending",len(list((OUT/"experiments").glob("*.pending"))))


if __name__=="__main__":
    commands=dict(qualify=qualify,freeze=freeze,run=run,resume=run,status=status,
                  layouts=lambda:save(OUT/"manifests/layouts.json",roster()),
                  smoke=lambda:cell(OUT/"smoke/Qwen.json","Qwen","vault",base.make_layout("vault","corridor",42),2,"F1"))
    commands[sys.argv[1]]()
