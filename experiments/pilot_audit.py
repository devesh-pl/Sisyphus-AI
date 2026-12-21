"""Rebuild certificate evidence without mutating the archive; compare recovered branch prompts and actions."""
import json
from dataclasses import replace
from pathlib import Path
from experiments.phase09 import diagnose
from experiments.pilot10 import OUT,read,apply_action
from backend.config import ROOT
from agents.vault_controller import dump
from agents.maze_observation import make_prompt,visible
from agents.local import parse_move
from research.archive import discover
from research.observable import observable,ALLOW
from research.targets import TASKS
from research.phase10_metrics import metrics
from games.registry import Environment,from_manifest
from backend.lab_archive import load_folder
from experiments.vault_analysis import records

def identity(f):
    return json.dumps([f["board"],f["position"],f["shards"],f["door"],f.get("powered"),f.get("crates")],sort_keys=True)
def audit():
    old=ROOT/"outputs/phase-09"
    sources={p.name:p for _,p in discover()}
    sources.update({p.name:p for p in (old/"dungeon-normalized").iterdir()})
    checks=[];measurements=[];branches=[]
    for eid,p in sorted(sources.items()):
        m=read(p/"manifest.json");ep=load_folder(p);r=diagnose(p);arch=read(old/"certificates"/(eid+".json"))
        def stable(x):
            if isinstance(x,dict):return {k:stable(v) for k,v in x.items() if k!="seconds"}
            return [stable(v) for v in x] if isinstance(x,list) else x
        assert json.loads(json.dumps(stable(r)))==arch
        env=Environment(from_manifest(m));witnesses=0
        for row in arch["actions"]:
            assert set(row["legal"])==set(env.legal_actions())
            for a in row["preserving"]:
                other=Environment(env.layout);other.restore(env.snapshot());other.step(a)
                path=row["alternatives"][a]["witness"]
                assert len(path)<=other.state.remaining
                for step in path:other.step(step)
                assert other.state.ending=="victory";witnesses+=1
            env.step(row["action"])
        feat=observable(ep["frames"],[])
        for i in range(len(feat)):
            assert feat[i]==observable(ep["frames"][:i+1],[])[-1] and set(feat[i])==set(ALLOW)
        tau=min([r["events"][k] for k in ("budget_loss","physical_loss") if k in r["events"]],default=None)
        calls=records(p,"decisions") if (p/"decisions.jsonl").exists() else []
        measurements.append(dict(episode=eid,source=r["source"],game=r["game"],initial=r["initial"]["physical"],initial_feasible=r["initial"]["feasible"])|
              metrics([a["action"] for a in r["actions"]],calls,[identity(f) for f in ep["frames"]],tau,m["budget"],r["ending"]))
        checks.append(dict(episode=eid,witnesses=witnesses,boundaries=len(feat),status="VERIFIED"))
    for p in sorted((old/"interventions").glob("*.json")):
        b=read(p);src=sources[b["parent"]];m=read(src/"manifest.json");env=Environment(from_manifest(m));ep=load_folder(src)
        h=[apply_action(env,f["action"]) for f in ep["frames"][1:b["prefix"]+1]]
        assert env.state_hash()==b["prefix_hash"]
        if b["condition"]=="CF4":
            env.layout=replace(env.layout,budget=env.layout.budget+5);env.state=replace(env.state,remaining=env.state.remaining+5)
        for c in b["calls"]:
            obs=visible(env,h[-1]["result"] if h else None)
            if b["condition"]=="CF0":assert make_prompt(obs,h,m["memory"])[0]==c["user"]
            if c["accepted"]:
                assert parse_move(c["raw"],obs["legal_actions"])==c["accepted"]
                h.append(apply_action(env,c["accepted"]))
        assert env.state_hash()==b["final"]["state"]
        branches.append(dict(branch=p.stem,condition=b["condition"],status="PARTIALLY_VERIFIED",state_and_actions=True,
                              restriction="Runtime identity inherited from parent; no independent process telemetry in branch."))
    dump(OUT/"integrity/certificates.json",checks);dump(OUT/"integrity/branches.json",branches)
    dump(OUT/"metrics/historical.json",measurements)
if __name__=="__main__":audit()
