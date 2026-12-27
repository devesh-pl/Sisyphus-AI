"""Targeted archived-departure replays, separate from all enrollment counts."""
import json
import shutil
import time

from agents.local import MODEL
from experiments import pilot10 as base
from experiments.phase10c import display, truth
from experiments.phase10d_diagnostics import decode
from experiments.phase10e.design import OUT, ROOT, save, verify_manifest
from experiments.phase10e.diagnostics import messages
from experiments.phase10e.manage import LOCK
from experiments.phase10e.store import final_file
from experiments.phase10e.worker import invoke, model_process
from experiments.vault_play import sampling_for


def main():
    lock=verify_manifest(LOCK)
    cutoff=min(lock["protocol"]["authorized_start"]+2700,lock["protocol"]["collection_cutoff"])
    folder=OUT/"counterfactual-traces"
    folder.mkdir(exist_ok=True)
    originals=[]
    for identifier in ("SmolLM2-vault-30002-O0-F0","SmolLM2-vault-30012-O5-F0"):
        value=base.read(ROOT/f"outputs/phase-10d/experiments/{identifier}.json")
        originals.append((identifier,next(r for r in value["calls"] if r["accepted"]=="LEAVE"),"vault"))
    for p in sorted((ROOT/"outputs/phase-10b/histories").glob("SmolLM2-*.json")):
        value=base.read(p)
        if value["ending"]=="leave" and len(value["actions"])>1:
            originals.append((p.stem,next(r for r in value["calls"] if r["accepted"]=="LEAVE"),value["game"]))
    if time.time()>=cutoff-25:
        return
    model=lock["protocol"]["models"]["SmolLM2"]
    with model_process(model,shutil.which("llama-server"),{},folder,cutoff-5):
        for identifier,call,game in originals:
            observed=json.loads(call["user"])
            obs=observed["observation"]
            actual=truth(obs,game)
            arms=["R0","R1","R2","R3","R4","R5","R6","F0","F1"]
            if 0<actual<.95:
                arms.append("F2")
            if actual>0:
                arms.append("F3")
            for arm in arms:
                if time.time()>=cutoff-25:
                    break
                path=folder/f"{identifier}-{arm}.json.gz"
                if path.exists():
                    continue
                if arm=="R0":
                    settings=sampling_for(call["user"],"legal-mask-v1")
                    request=dict(model=MODEL,cache_prompt=False,messages=[dict(role="system",content=call["system"]),
                        dict(role="user",content=call["user"])],**settings)
                    mapping={a:a for a in obs["legal_actions"]}
                    key="name"
                elif arm.startswith("R"):
                    # In archived prompts, history is already limited to the actual sent prefix.
                    h=[dict(action=a) for a in observed["history"]]
                    request,mapping,key,_=messages(obs,h,call["system"],arm,1 if arm=="R6" else 0)
                else:
                    changed=json.loads(call["user"])
                    if arm=="F0":
                        changed["observation"].pop("milestone_progress",None)
                    else:
                        changed["observation"]["milestone_progress"]=display(actual,arm,0)
                    user=base.encode(changed)
                    request=dict(model=MODEL,cache_prompt=False,messages=[dict(role="system",content=call["system"]),
                        dict(role="user",content=user)],**sampling_for(user,"legal-mask-v1"))
                    mapping={a:a for a in obs["legal_actions"]}
                    key="name"
                start=time.monotonic()
                raw=None
                usage={}
                try:
                    transport,raw,usage=invoke(request,min(15,cutoff-time.time()-4))
                    action=decode(raw,mapping,key) if raw is not None else None
                except (OSError,ValueError,TypeError,KeyError) as error:
                    transport=dict(error=type(error).__name__,message=str(error)[:180])
                    action=None
                final_file(path,dict(parent=identifier,decision=call["step"],original_request=call["user"],
                    original_response=call["raw"],original_state=call["accepted"],comparison=arm,
                    model_sha256=model["sha256"],payload=request,action=action,raw=raw,usage=usage,
                    elapsed=time.monotonic()-start,transport=transport,confirmatory=False))
    save(OUT/"analyses/historical-counterfactuals.json",dict(cases=len(originals),requests=len(list(folder.glob("*.json.gz"))),
         evidence=[dict(file=p.name,sha256=__import__("hashlib").sha256(p.read_bytes()).hexdigest()) for p in sorted(folder.glob("*.json.gz"))]))


if __name__=="__main__":
    main()
