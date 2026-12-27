"""Outcome-blind landmark allocation and optional isolated matched continuations."""
from collections import Counter
import json
import random
import shutil
import time

from agents.local import parse_move
from experiments import pilot10 as base
from experiments.phase10c import truth
from experiments.phase10e.design import OUT, row_layout, save, verify_manifest
from experiments.phase10e.manage import LOCK, RUN
from experiments.phase10e.store import final_file, read_evidence, resource_reason, resource_snapshot
from experiments.phase10e.worker import feedback, invoke, model_process, payload

LANDMARKS=(0,1,2,3,5,8,10,16,24,32,48,64)
FOLLOWUP=10


def freeze():
    """Prespecify a layout sample without consulting neutral outcomes."""
    locked=verify_manifest(LOCK)
    rows=base.read(OUT/"manifests/layouts.json")
    layouts={}
    for r in sorted(rows,key=lambda item:item["seed"]):
        if r["partition"]=="primary":
            layouts.setdefault((r["game"],r["budget"]),r)
    grouped={}
    for cell in locked["cells"]:
        if cell["feedback_policy"]!="F0" or cell["cohort"]!="primary":
            continue
        if cell["layout_id"]!=layouts[cell["game"],cell["budget"]]["layout_id"]:
            continue
        grouped[cell["session_id"]]=dict(landmarks=[i for i in LANDMARKS if i<cell["budget"]],
                                          followup=FOLLOWUP,policy_arms=["F1","F2","F3"])
    target=OUT/"manifests/landmark-enrollment.json"
    result=dict(protocol_hash=locked["protocol_hash"],canonical_prefix_policy="F0",
                statuses=["EARLY_END","INAPPLICABLE","MISSING_NEUTRAL","COLLECTED","PENDING_RESOURCE_WINDOW"],
                independent_layouts=len(layouts),planned_histories=grouped,
                action_ceiling=sum(len(x["landmarks"])*len(x["policy_arms"])*x["followup"] for x in grouped.values()))
    if target.exists() and base.read(target)!=result:
        raise RuntimeError("Landmark schedule changed")
    if not target.exists():
        save(target,result)
    return result


def run(deadline):
    """Collect branches only within the original inference window and available headroom."""
    manifest=verify_manifest(LOCK)
    cutoff=min(deadline,manifest["protocol"]["collection_cutoff"])
    plan=freeze()
    layouts={r["layout_id"]:r for r in base.read(OUT/"manifests/layouts.json")}
    cells={r["session_id"]:r for r in manifest["cells"]}
    found=[]
    folder=OUT/"landmark-traces"
    folder.mkdir(exist_ok=True)
    resume_checks={}
    with __import__("contextlib").ExitStack() as stack:
        active=None
        proc=None
        for identifier,r in sorted(plan["planned_histories"].items(),key=lambda x:cells[x[0]]["model_id"]):
            s=cells[identifier]
            evidence=OUT/"evidence"/f"{identifier}.json.gz"
            if not evidence.is_file():
                found.append(dict(parent=identifier,status="MISSING_NEUTRAL"))
                continue
            neutral=read_evidence(evidence)
            if time.time()>=cutoff-25 or resource_reason(resource_snapshot()):
                found.append(dict(parent=identifier,status="PENDING_RESOURCE_WINDOW"))
                continue
            model=s["model_id"]
            if model!=active:
                stack.close()
                proc,_=stack.enter_context(model_process(manifest["protocol"]["models"][model],
                                       shutil.which("llama-server") or "/opt/homebrew/bin/llama-server",
                                       resume_checks,folder,cutoff-5))
                active=model
            for landmark in r["landmarks"]:
                if len(neutral["actions"])<=landmark:
                    found.append(dict(parent=identifier,landmark=landmark,status="EARLY_END",ending=neutral["ending"]))
                    continue
                env=base.Environment(row_layout(layouts[s["layout_id"]]))
                h=[base.apply_action(env,a) for a in neutral["actions"][:landmark]]
                prefix_hash=env.state_hash()
                _,_,obs=payload(env,h,s)
                factual=truth(obs,s["game"])
                arms=["F1"]
                if 0<factual<.95:
                    arms.append("F2")
                if factual>0:
                    arms.append("F3")
                random.Random(f"{identifier}/{landmark}").shuffle(arms)
                for excluded in set(r["policy_arms"])-set(arms):
                    found.append(dict(parent=identifier,landmark=landmark,arm=excluded,status="INAPPLICABLE"))
                for arm in arms:
                    path=folder/f"{identifier}-L{landmark}-{arm}.json.gz"
                    pending=path.with_suffix(".pending.json")
                    if path.exists():
                        found.append(dict(parent=identifier,landmark=landmark,arm=arm,status="COLLECTED"))
                        continue
                    if pending.exists():
                        found.append(dict(parent=identifier,landmark=landmark,arm=arm,status="UNRESOLVED_CHECKPOINT"))
                        continue
                    if time.time()>=cutoff-25 or proc.poll() is not None:
                        found.append(dict(parent=identifier,landmark=landmark,arm=arm,status="PENDING_RESOURCE_WINDOW"))
                        continue
                    branch=base.Environment(env.layout)
                    branch.restore(env.snapshot())
                    history=h.copy()
                    transcript=[]
                    ended="administrative_followup"
                    for j in range(r["followup"]):
                        if branch.is_terminal():
                            ended=branch.state.ending
                            break
                        if time.time()>=cutoff-25:
                            ended="resource_checkpoint"
                            break
                        assignment=s|{"feedback_policy":arm if j==0 else "F0"}
                        body,selection,obs=payload(branch,history,assignment)
                        start=time.time()
                        save(pending,dict(prefix=prefix_hash,transcript=transcript,inflight=body))
                        raw=None
                        usage={}
                        try:
                            transport,raw,usage=invoke(body,max(.1,min(15,cutoff-time.time()-4)))
                            chosen=parse_move(raw,obs["legal_actions"]) if raw is not None else None
                        except (OSError,ValueError,TypeError) as exc:
                            transport=dict(error=str(exc)[:250])
                            chosen=None
                        transcript.append(dict(request=body,raw=raw,usage=usage,transport=transport,accepted=chosen,
                                               state=branch.state_hash(),memory=selection,
                                               evidence=feedback(body,obs,assignment,start),seconds=time.time()-start))
                        if chosen is None:
                            ended="technical_failure"
                            break
                        history.append(base.apply_action(branch,chosen))
                        save(pending,dict(prefix=prefix_hash,transcript=transcript,inflight=None))
                    if branch.is_terminal():
                        ended=branch.state.ending
                    if ended=="resource_checkpoint":
                        found.append(dict(parent=identifier,landmark=landmark,arm=arm,status="PENDING_RESOURCE_WINDOW"))
                        continue
                    final_file(path,dict(parent=identifier,landmark=landmark,prefix_hash=prefix_hash,arm=arm,
                         actions=[a["accepted"] for a in transcript if a["accepted"]],calls=transcript,ending=ended,confirmatory=False))
                    pending.unlink(missing_ok=True)
                    found.append(dict(parent=identifier,landmark=landmark,arm=arm,status="COLLECTED" if ended!="technical_failure" else "TECHNICAL_FAILURE"))
    save(OUT/"analyses/landmark-status.json",dict(status_counts=Counter(x["status"] for x in found),cells=found))


if __name__=="__main__":
    import sys
    if sys.argv[1:]==["freeze"]:
        freeze()
    else:
        manifest=verify_manifest(LOCK)
        run(manifest["protocol"]["collection_cutoff"])
