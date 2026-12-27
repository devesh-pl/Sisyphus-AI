"""Mechanically equivalent action-interface measurements on frozen development states."""
import json
import random
from time import monotonic

from agents.local import MODEL, chat
from agents.maze_observation import make_prompt, visible, encode
from experiments import pilot10 as base
from experiments.phase10d import OUT, generate, layout_for_row, save
from experiments.vault_play import sampling_for
from games.registry import instruction


def representation(mask,r,shift=0):
    """Map every current legal action exactly once, keeping consequences canonical."""
    actions=list(mask)
    if r in ("R5","R6"):
        actions=actions[shift:]+actions[:shift]
    if r in ("R1","R6"):
        labels=[str(i+1) for i in range(len(actions))]
    elif r=="R2":
        labels=[chr(65+i) for i in range(len(actions))]
    elif r=="R3":
        labels=["action_"+a.lower() for a in actions]
    else:
        labels=actions
    return dict(zip(labels,actions))


def decode(raw,mapping,key):
    """Validate exact schema and recover the canonical action without fallback."""
    item=json.loads(raw)
    if not isinstance(item,dict) or set(item)!={key} or not isinstance(item[key],str) or item[key] not in mapping:
        raise ValueError("Invalid interface reply")
    return mapping[item[key]]


def main():
    rows=[r for r in generate() if r["partition"]=="diagnostic"]
    schedule=[]
    for r in rows:
        env=base.Environment(layout_for_row(r,r["budget"]))
        history=[]
        offset=int(r["seed"])%5
        for _ in range(offset):
            candidates=[a for a in env.legal_actions() if a!="LEAVE"]
            if env.is_terminal() or not candidates:
                break
            next_env=base.Environment(env.layout)
            next_env.restore(env.snapshot())
            action=random.Random(r["seed"]+len(history)).choice(candidates)
            next_env.step(action)
            if next_env.is_terminal():
                break
            history.append(base.apply_action(env,action))
        schedule.append(dict(row=r,history=history,state=env.state_hash(),
                             origin="diagnostic fixture",legal=list(env.legal_actions())))
    lock=OUT/"manifests/interface.json"
    if lock.exists() and base.read(lock)!=schedule:
        raise ValueError("Diagnostic state roster changed")
    if not lock.exists():
        save(lock,schedule)
    for model,filename in base.MODELS.items():
        with base.runtime(base.ROOT/"data/models"/filename) as info:
            if info["sha256"]!=base.DIGESTS[model]:
                raise ValueError("Model mismatch")
            for item in schedule:
                r=item["row"]
                env=base.Environment(layout_for_row(r,r["budget"]))
                history=[base.apply_action(env,h["action"]) for h in item["history"]]
                assert env.state_hash()==item["state"]
                observation=visible(env,history[-1]["result"] if history else None)
                legal=observation["legal_actions"]
                for arm in ("R0","R1","R2","R3","R4","R5","R6"):
                    shifts=range(len(legal)) if arm in ("R5","R6") else range(1)
                    for shift in shifts:
                        name=f'{model}-{r["game"]}-{r["seed"]}-{arm}-{shift}'
                        path=OUT/f'diagnostics/{name}.json'
                        pending=path.with_suffix(".pending")
                        if path.exists():
                            continue
                        if pending.exists():
                            raise RuntimeError(f"Uncertain request {name}")
                        mapping=representation(legal,arm,shift)
                        public=observation|{"legal_actions":list(mapping)}
                        system=instruction(r["game"])
                        key="name"
                        if list(mapping)!=list(mapping.values()):
                            public["command_mapping"]=mapping
                            system+=" Use one selectable identifier from command_mapping in name."
                        if arm=="R4":
                            key="action"
                            system=system.replace('"name"','"action"').replace("only name","only action")
                        user,_=make_prompt(public,history,"last5")
                        settings=sampling_for(encode({"observation":observation}),"legal-mask-v1")
                        schema=settings["response_format"]["json_schema"]["schema"]
                        schema["properties"]={key:{"type":"string","enum":list(mapping)}}
                        schema["required"]=[key]
                        payload=dict(model=MODEL,messages=[dict(role="system",content=system),dict(role="user",content=user)],**settings)
                        save(pending,dict(payload=payload))
                        then=monotonic()
                        try:
                            raw,usage=chat(payload)
                            action=decode(raw,mapping,key)
                            error=None
                        except (ValueError,OSError) as exc:
                            action=None
                            error=type(exc).__name__
                        save(path,dict(game=r["game"],model=model,seed=r["seed"],topology=r["topology"],arm=arm,
                                       shift=shift,legal=legal,state=item["state"],origin=item["origin"],raw=locals().get("raw") if error!="OSError" else None,
                                       usage=locals().get("usage",{}) if error!="OSError" else {},
                                       action=action,error=error,payload=payload,seconds=monotonic()-then,confirmatory=False))
                        pending.unlink()


if __name__=="__main__":
    main()
