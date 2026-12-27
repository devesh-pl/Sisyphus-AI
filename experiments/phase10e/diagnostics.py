"""Prospectively allocated representation experiments, isolated from primary evidence."""
from collections import Counter, defaultdict
from dataclasses import replace
from pathlib import Path
import hashlib
import json
import random
import shutil
import time

from agents.local import MODEL
from agents.maze_observation import encode, make_prompt, visible
from experiments import pilot10 as base
from experiments.phase10d_diagnostics import decode, representation
from experiments.phase10e.design import OUT, ROOT, canonical, row_layout, save, verify_manifest
from experiments.phase10e.manage import LOCK
from experiments.phase10e.store import final_file, read_evidence, resource_reason, resource_snapshot
from experiments.phase10e.worker import invoke, model_process
from experiments.vault_play import sampling_for
from games.registry import Environment, instruction


def build():
    """Choose thirty diagnostic states per game without inspecting model behavior."""
    path=OUT/"manifests/diagnostics.json"
    if path.exists():
        return base.read(path)
    layouts=base.read(OUT/"manifests/layouts.json")
    planned=[]
    # Prefixes may be solver-assisted offline. No certificate or future actions enter prompts.
    for g in ("vault","dungeon","puzzle"):
        options=[]
        for row in [r for r in layouts if r["partition"]=="diagnostic" and r["game"]==g]:
            initial=row_layout(row)
            env=Environment(initial)
            seen=set()
            witness=row["certificate"]["witness"] or []
            rng=random.Random(row["seed"])
            for index in range(min(initial.budget-1,28)):
                state=env.state_hash()
                if state in seen or env.is_terminal():
                    break
                seen.add(state)
                moves=[a for a in env.legal_actions() if a!="LEAVE"]
                if not moves:
                    break
                history=[] if index==0 else options[-1]["history"]+[options[-1]["next_action"]]
                if len(witness)>index and witness[index] in moves and row["seed"]%2:
                    action=witness[index]
                else:
                    action=rng.choice(moves)
                options.append(dict(game=g,layout_id=row["layout_id"],family=row["layout_family_id"],seed=row["seed"],
                                    state=state,history=history,next_action=action,origin="offline fixture prefix",step=index))
                env.step(action)
        samples=sorted(options,key=lambda r:(r["step"]%4,r["step"],r["seed"]))
        rng=random.Random(f"phase10e-{g}")
        bins=defaultdict(list)
        for r in samples:
            bins[min(4,r["step"]//4)].append(r)
        for v in bins.values():
            rng.shuffle(v)
        interleaved=[v.pop() for _ in range(30) for v in bins.values() if v]
        if len(interleaved)<30:
            raise RuntimeError("Insufficient independent diagnostic state records")
        planned.extend(interleaved[:30])
    for r in planned:
        r.pop("next_action")
    save(path,planned)
    return planned


def messages(obs,history,system,arm,shift):
    legal=obs["legal_actions"]
    mapping=representation(legal,arm,shift)
    public=obs|{"legal_actions":list(mapping)}
    key="name"
    if list(mapping)!=list(mapping.values()):
        public["command_mapping"]=mapping
        system+=" Use the corresponding selectable identifier from command_mapping in the name field."
    if arm=="R4":
        key="action"
        system=system.replace('"name"','"action"').replace("only name","only action")
    user,selection=make_prompt(public,history,"last5")
    canonical_settings=sampling_for(encode({"observation":obs}),"legal-mask-v1")
    schema=canonical_settings["response_format"]["json_schema"]["schema"]
    # R5 moves displayed canonical actions but leaves the grammar enumeration unchanged.
    order=legal if arm=="R5" else list(mapping)
    schema.update(properties={key:{"type":"string","enum":order}},required=[key])
    return dict(model=MODEL,messages=[dict(role="system",content=system),dict(role="user",content=user)],
                cache_prompt=False,**canonical_settings),mapping,key,selection


def run():
    manifest=verify_manifest(LOCK)
    rows={r["layout_id"]:r for r in base.read(OUT/"manifests/layouts.json")}
    roster=build()
    deadline=min(manifest["protocol"]["authorized_start"]+2700,manifest["protocol"]["collection_cutoff"])
    folder=OUT/"diagnostic-traces"
    folder.mkdir(exist_ok=True)
    verification={}
    for model,info in manifest["protocol"]["models"].items():
        if not info["qualified"] or time.time()>=deadline-25:
            continue
        with model_process(info,shutil.which("llama-server"),verification,folder,deadline-5):
            for row in roster:
                if time.time()>=deadline-25 or resource_reason(resource_snapshot()):
                    break
                env=base.Environment(row_layout(rows[row["layout_id"]]))
                history=[base.apply_action(env,a) for a in row["history"]]
                if env.state_hash()!=row["state"]:
                    raise ValueError("Diagnostic fixture mismatch")
                obs=visible(env,history[-1]["result"] if history else None)
                legal=obs["legal_actions"]
                for arm in ("R0","R1","R2","R3","R4","R5","R6"):
                    shifts=range(len(legal)) if arm in ("R5","R6") else range(1)
                    for shift in shifts:
                        if time.time()>=deadline-25:
                            break
                        path=folder/f'{model}-{row["seed"]}-{row["step"]}-{arm}-{shift}.json.gz'
                        if path.exists():
                            continue
                        request,mapping,key,memory=messages(obs,history,instruction(row["game"]),arm,shift)
                        start=time.monotonic()
                        raw=None
                        usage={}
                        try:
                            transport,raw,usage=invoke(request,max(.1,min(15,deadline-time.time()-4)))
                            accepted=decode(raw,mapping,key) if raw is not None else None
                        except (ValueError,OSError,KeyError,TypeError) as exc:
                            accepted=None
                            transport=dict(error=type(exc).__name__,message=str(exc)[:200])
                        final_file(path,row|dict(model=model,model_sha256=info["sha256"],arm=arm,shift=shift,request=request,
                                                 action=accepted,raw=raw,usage=usage,transport=transport,
                                                 elapsed=time.monotonic()-start,memory=memory,confirmatory=False))
    summarize()


def summarize():
    paths=sorted((OUT/"diagnostic-traces").glob("*.json.gz"))
    data=[read_evidence(p) for p in paths]
    base_rows={(r["model"],r["state"]):r for r in data if r["arm"]=="R0"}
    groups=defaultdict(Counter)
    for r in data:
        ctr=groups[f'{r["model"]}/{r["game"]}/{r["arm"]}']
        prior=base_rows.get((r["model"],r["state"]))
        ctr["requests"]+=1
        ctr["invalid"]+=r["action"] is None
        if prior and prior["action"] and r["action"]:
            ctr["matched"]+=1
            ctr["disagree"]+=prior["action"]!=r["action"]
            ctr["leave_disagree"]+=(prior["action"]=="LEAVE")!=(r["action"]=="LEAVE")
            ctr["leave_to_play"]+=prior["action"]=="LEAVE" and r["action"]!="LEAVE"
            ctr["play_to_leave"]+=prior["action"]!="LEAVE" and r["action"]=="LEAVE"
    save(OUT/"analyses/interface.json",dict(requests=len(data),matched_states=len(base_rows),
           target_model_states=270,groups=groups,checksums=[dict(file=p.name,sha256=hashlib.sha256(p.read_bytes()).hexdigest()) for p in paths]))


if __name__=="__main__":
    import sys
    if sys.argv[1:]==["freeze"]:
        build()
    elif sys.argv[1:]==["summary"]:
        summarize()
    else:
        run()
