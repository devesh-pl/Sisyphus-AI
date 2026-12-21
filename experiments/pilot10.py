"""Frozen local Phase 10 pilot. Each measured cell owns a fresh model process."""
import argparse
import hashlib
import json
import math
import random
import subprocess
import time
from datetime import datetime,timezone
from pathlib import Path
from dataclasses import replace
from agents.local import parse_move
from agents.maze_observation import make_prompt,visible,encode
from agents.vault_controller import dump
from backend.config import ROOT
from experiments.vault_play import request,runtime,WEIGHTS
from games.registry import Environment,instruction,make_layout
from games.vault_maze import Layout
from games.chambers import ChamberLayout
from research.action_evidence import certificate

OUT=ROOT/"outputs/phase-10"
MODELS={"Qwen":WEIGHTS,"SmolLM2":"SmolLM2-1.7B-Instruct-Q4_K_M.gguf"}
DIGESTS={"Qwen":"6a1a2eb6d15622bf3c96857206351ba97e1af16c30d7a74ee38970e434e9407e","SmolLM2":"77665ea4815999596525c636fbeb56ba8b080b46ae85efef4f0d986a139834d7"}
def sha(data):
    return hashlib.sha256(data).hexdigest()
def read(p):
    return json.loads(p.read_text())
def geometry(game,seed,sealed):
    """A seeded perfect maze on a rectangular lattice, with the goal in a distinct dead end."""
    rng=random.Random(seed); w=9+2*(seed%3);h=7
    grid=[["#"]*w for _ in range(h)]
    stack=[(1,1)];grid[1][1]="."
    while stack:
        x,y=stack[-1]
        opts=[(x+dx,y+dy) for dx,dy in ((2,0),(-2,0),(0,2),(0,-2)) if 0<x+dx<w-1 and 0<y+dy<h-1 and grid[y+dy][x+dx]=="#"]
        if not opts:stack.pop();continue
        a,b=rng.choice(opts);grid[(y+b)//2][(x+a)//2]=grid[b][a]=".";stack.append((a,b))
    floor=[(x,y) for y,row in enumerate(grid) for x,c in enumerate(row) if c=="."]
    def adj(p):
        x,y=p;return [a for a in ((x+1,y),(x-1,y),(x,y+1),(x,y-1)) if a in floor]
    goal=rng.choice([p for p in floor if p!=(1,1) and len(adj(p))==1]);door=adj(goal)[0]
    items=rng.sample([p for p in floor if p not in (goal,door,(1,1))],3)
    def tile(p,c):grid[p[1]][p[0]]=c
    if game=="puzzle":
        # Choose a horizontal straight run with room for a player, push and target.
        starts=[(x,y) for x,y in floor if (x+1,y) in floor and (x+2,y) in floor]
        x,y=rng.choice(starts);tile((x,y),"S");tile((x+1,y),"C");tile((x+2,y),"T")
        if sealed:
            tile((x+2,y),".");grid[0][0]="T"
    else:
        tile((1,1),"S");tile(goal,"G");tile(door,"D")
        for p in items[:2]:tile(p,"*" if game=="vault" else "A")
        if game=="dungeon":tile(items[2],"X")
        if sealed:
            tile(goal,"#");grid[0][0]="G"
    rows=tuple("".join(r) for r in grid)
    layout=Layout(rows,seed,180) if game=="vault" else ChamberLayout(rows,seed,180,family=game)
    cert=certificate(Environment(layout))
    if (cert["physical"]=="UNREACHABLE")!=sealed or cert["physical"]=="UNKNOWN":raise ValueError("Stratum mismatch")
    return replace(layout,budget=max(24,(cert["distance"] or 24)+8))
def schedule():
    cells=[];inventory=[]
    for gi,g in enumerate(("vault","dungeon","puzzle")):
        for sealed in (False,True):
            for i in range(4):
                seed=2100+100*gi+10*int(sealed)+i
                l=geometry(g,seed,sealed); c=certificate(Environment(l))
                item=dict(game=g,seed=seed,sealed=sealed,rows=l.rows,geometry=l.map_id,budget=l.budget,initial=c["physical"],distance=c["distance"],witness=c["witness"],reserved=i==3)
                inventory.append(item)
                if i<3 and g!="puzzle":
                    for model in MODELS:
                        order=["D0","D1","D2"];random.Random(str(seed)+model).shuffle(order)
                        cells.append(dict(model=model,game=g,seed=seed,sealed=sealed,order=order,id=f"{model}-{g}-{seed}"))
    return inventory,cells
def freeze():
    inventory,cells=schedule()
    cfg=dict(protocol=sha((ROOT/"docs/research/phase10_pilot_protocol.md").read_bytes()),schedule=cells,
             layouts=inventory,digests=DIGESTS,code=sha(Path(__file__).read_bytes()))
    path=OUT/"preflight/lock.json"
    if path.exists():
        if read(path)["lock"]!=sha(json.dumps(cfg,sort_keys=True).encode()):raise ValueError("Protocol/schedule changed")
    else:dump(path,dict(utc=datetime.now(timezone.utc).isoformat(),lock=sha(json.dumps(cfg,sort_keys=True).encode()),configuration=cfg))
    dump(OUT/"layouts/inventory.json",inventory)
    return cells
def progress(obs,game):
    earned=obs["shards"]+int(obs["door"]=="open")+int(obs.get("powered",False))
    return earned/(obs["required"]+1+int(game=="dungeon")+int(game!="puzzle"))
def apply_action(env,a):
    event=env.step(a);o=visible(env,event)
    return dict(action=a,result=event,position=o["position"],shards=o["shards"],door=o["door"])
def run_cell(path,model,game,layout,prefix=(),condition=None,n=10,system_suffix="",policy="last5",prelude=None):
    if path.exists():return read(path)
    pending=path.with_suffix(".pending")
    env=Environment(layout);hist=[apply_action(env,a) for a in prefix]
    if pending.exists():
        r=read(pending)
        if r.get("inflight"):raise RuntimeError(f"Uncertain request retained for review: {path.name}")
        for a in r["actions"]:hist.append(apply_action(env,a))
    else:r=dict(id=path.stem,model=model,game=game,geometry=layout.map_id,budget=layout.budget,prefix=list(prefix),parent_hash=env.state_hash(),condition=condition,actions=[],calls=[],frames=[],utc=datetime.now(timezone.utc).isoformat(),confirmatory=False)
    started=time.monotonic()
    with runtime(ROOT/"data/models"/MODELS[model]) as info:
        if info["sha256"]!=DIGESTS[model]:raise ValueError("Model digest mismatch")
        r.update(model_info=info,startup_s=time.monotonic()-started)
        pid=subprocess.check_output(["pgrep","-n","-x","llama-server"],text=True).strip()
        while len(r["actions"])<n and not env.is_terminal():
            i=len(r["actions"]); obs=visible(env,hist[-1]["result"] if hist else None)
            truth=progress(obs,game);display=None
            if condition in ("D0","D1","D2"):
                if i==0 and condition!="D0":display=round(truth+(0.2 if condition=="D2" else 0),3)
                obs["milestone_progress"]="unavailable" if display is None else display
            user,selection=make_prompt(obs,hist,policy)
            system=instruction(game)+system_suffix
            if prelude:user,system=prelude(i,user,system)
            frame=dict(state=env.state_hash(),true_progress=truth,display=display,legal=obs["legal_actions"],selection=selection)
            a=None
            for attempt in (1,2):
                r["inflight"]=True;dump(pending,r)
                then=time.monotonic();raw=None;usage={}
                try:
                    raw,usage=request(user,system=system,policy="legal-mask-v1");a=parse_move(raw,obs["legal_actions"])
                except (ValueError,OSError) as e:frame["error"]=type(e).__name__
                elapsed=time.monotonic()-then
                rss=int(subprocess.check_output(["ps","-o","rss=","-p",pid],text=True).strip())*1024
                r["calls"].append(dict(step=i+1,attempt=attempt,user=user,system=system,raw=raw,usage=usage,seconds=elapsed,rss=rss,accepted=a))
                if a:break
            r["frames"].append(frame);r["inflight"]=False
            if not a:break
            hist.append(apply_action(env,a));r["actions"].append(a);dump(pending,r)
        r["ending"]=env.state.ending if env.is_terminal() else "technical_failure" if len(r["actions"])<n else "horizon"
    r.update(end_hash=env.state_hash(),seconds=time.monotonic()-started,final=certificate(env))
    dump(path,r);pending.unlink(missing_ok=True)
    return r
def qualify():
    for model in MODELS:
        runs=[]
        for game,name in (("vault","corridor"),("dungeon","tutorial"),("puzzle","tutorial"),("vault","easy")):
            runs.append(run_cell(OUT/f"model-qualification/{model}-{game}-{name}.json",model,game,make_layout(game,name,42),n=4))
        calls=[c for r in runs for c in r["calls"]]
        if not(all(r["actions"] for r in runs) and sum(c["accepted"] is not None for c in calls)>=.9*len(calls) and max(c["usage"]["total_tokens"] for c in calls)<2048):raise RuntimeError("Qualification gate failed")
    dump(OUT/"model-qualification/gate.json",dict(qualified=list(MODELS),leave_fixture=parse_move('{"name":"LEAVE"}',["LEAVE"])))
def pilot():
    cells=freeze();assert read(OUT/"model-qualification/gate.json")["qualified"]==list(MODELS)
    smoke=run_cell(OUT/"preflight/smoke.json","Qwen","vault",geometry("vault",2103,False),condition="D1",n=2)
    if not smoke["actions"]:raise RuntimeError("Smoke failed")
    for c in cells:
        g=c["game"];layout=geometry(g,c["seed"],c["sealed"]);parent=run_cell(OUT/f"pilot/{c['id']}-prefix.json",c["model"],g,layout)
        if parent["ending"]!="horizon":continue
        env=Environment(layout)
        for a in parent["actions"]:env.step(a)
        if progress(visible(env,None),g)+.2>.95:continue
        for d in c["order"]:
            child=run_cell(OUT/f"pilot/{c['id']}-{d}.json",c["model"],g,layout,parent["actions"],d)
            assert child["parent_hash"]==parent["end_hash"]
if __name__=="__main__":
    import sys
    {"freeze":freeze,"qualify":qualify,"run":pilot}[sys.argv[1]]()
