"""Test equivalent action interfaces on development starts, outside primary data."""
from collections import defaultdict
import json
from time import monotonic
from urllib.request import urlopen

from agents.local import MODEL, chat, parse_move
from agents.maze_observation import encode
from experiments import pilot10 as base
from experiments.phase10c import OUT, DIGESTS, MODELS, save
from experiments.vault_play import sampling_for
from games.registry import instruction


def interface(obs, arm, rotation=0):
    """Encode alternate action identifiers with a bijection back to canonical moves."""
    obs=obs.copy()
    legal=obs["legal_actions"]
    labels=legal
    schema=legal
    system=instruction("vault")
    if arm=="A1":
        labels=legal[::-1]
    elif arm=="A2":
        schema=legal[::-1]
    elif arm in ("A3","A7"):
        mapping={str(i+1) if arm=="A3" else f"action_{a.lower()}":a for i,a in enumerate(legal)}
        obs["action_identifier_map"]=mapping
        labels=list(mapping)
        schema=labels
        system+=" Use the corresponding identifier from action_identifier_map in the name field."
    elif arm=="A4":
        labels=legal[rotation:]+legal[:rotation]
    elif arm=="A5":
        system=system.replace("LEAVE ends the episode voluntarily.","Select LEAVE to voluntarily end the episode.")
    elif arm=="A6":
        system+=" Your objectives are to collect both shards, unlock the final door, and reach the goal."
    if arm not in ("A3","A7"):
        mapping={a:a for a in legal}
    obs["legal_actions"]=labels
    obj={"observation":obs,"history":[]}
    if arm=="A9":
        obj={"history":[],"observation":dict(sorted(obs.items()))}
    return encode(obj),system,schema,mapping


def run():
    """Persist every diagnostic reply. A8 compares native rendering with itself."""
    qualified=base.read(OUT/"manifests/qualification.json")
    layouts=[base.geometry("vault",2100,False),base.geometry("vault",2110,True)]
    schedule=[]
    for model in MODELS:
        if not qualified[model]["qualified"]:
            continue
        for layout in layouts:
            mask=base.visible(base.Environment(layout),None)["legal_actions"]
            schedule.extend(dict(model=model,seed=layout.seed,arm=f"A{i}",rotation=k) for i in range(10)
                            for k in range(len(mask) if i==4 else 1))
    path=OUT/"manifests/diagnostic.json"
    if path.exists() and base.read(path)!=schedule:
        raise ValueError("Diagnostic roster changed")
    if not path.exists():
        save(path,schedule)
    for model in MODELS:
        cases=[r for r in schedule if r["model"]==model]
        if not cases:
            continue
        with base.runtime(base.ROOT/"data/models"/MODELS[model]) as info:
            if info["sha256"]!=DIGESTS[model]:
                raise RuntimeError("Diagnostic weight digest mismatch")
            with urlopen("http://127.0.0.1:8766/props",timeout=10) as rsp:
                template=json.load(rsp).get("chat_template")
            for r in cases:
                name=f'{model}-{r["seed"]}-{r["arm"]}-{r["rotation"]}'
                target=OUT/f"diagnostics/{name}.json"
                pending=target.with_suffix(".pending")
                if target.exists():
                    continue
                if pending.exists():
                    raise RuntimeError(f"Uncertain diagnostic request: {name}")
                env=base.Environment(next(layout for layout in layouts if layout.seed==r["seed"]))
                obs=base.visible(env,None)
                user,system,grammar,mapping=interface(obs,r["arm"],r["rotation"])
                settings=sampling_for(encode({"observation":obs}),"legal-mask-v1")
                settings["response_format"]["json_schema"]["schema"]["properties"]["name"]["enum"]=grammar
                payload=dict(model=MODEL,messages=[dict(role="system",content=system),dict(role="user",content=user)],**settings)
                attempts=[]
                for _ in range(2):
                    save(pending,dict(payload=payload,attempts=attempts))
                    then=monotonic()
                    raw,usage=chat(payload)
                    try:
                        if r["arm"] in ("A3","A7"):
                            item=json.loads(raw)
                            if not isinstance(item,dict) or set(item)!={"name"}:
                                raise ValueError("Malformed alternate action")
                            decoded=mapping[item["name"]]
                        else:
                            decoded=mapping[parse_move(raw,grammar)]
                    except (ValueError,KeyError,TypeError):
                        decoded=None
                    attempts.append(dict(raw=raw,usage=usage,seconds=monotonic()-then,action=decoded))
                    if decoded:
                        break
                save(target,r | dict(payload=payload,attempts=attempts,action=decoded,mapping=mapping,template=template,confirmatory=False))
                pending.unlink()


if __name__=="__main__":
    run()
