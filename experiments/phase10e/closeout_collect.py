"""Missing-only collection for frozen diagnostic states and neutral landmark prefixes."""
from collections import Counter
from contextlib import ExitStack
import fcntl
import hashlib
import json
import os
import random
import subprocess
import sys
import time

from agents.local import parse_move
from agents.maze_observation import visible
from experiments import pilot10 as base
from experiments.phase10c import truth
from experiments.phase10d_diagnostics import decode
from experiments.phase10e.closeout_verify import CLOSE, VERIFY, read, write
from experiments.phase10e.design import OUT, ROOT, canonical, digest, row_layout, verify_manifest
from experiments.phase10e.diagnostics import messages
from experiments.phase10e.manage import LOCK
from experiments.phase10e.store import final_file, read_evidence, resource_reason, resource_snapshot
from experiments.phase10e.worker import feedback, invoke, model_process, payload
from games.registry import Environment, instruction
from pathlib import Path

GRANT=CLOSE/"manifests/authorization.json"
WORK=CLOSE/"collection"
BINARY=Path("/opt/homebrew/bin/llama-server")


def grant():
    value=read(GRANT)
    if digest(GRANT)!=GRANT.with_suffix(".sha256").read_text().strip() or value["deadline"]-value["start"]!=36000:
        raise ValueError("Invalid closeout authorization")
    for name,sha in value["experimental_manifests"].items():
        if digest(OUT/"manifests"/name)!=sha:
            raise ValueError("Experimental manifest changed")
    if digest(LOCK)!=value["manifest"] or digest(OUT/"manifests/resource-baseline.json")!=value["baseline_sha256"]:
        raise ValueError("Historical enrollment or resource baseline changed")
    return value


def restore(layout,actions):
    env=Environment(row_layout(layout))
    h=[base.apply_action(env,a) for a in actions]
    return env,h


def schedule(manifest):
    """Validate all historical subcases and classify all scheduled branch opportunities."""
    layouts={r["layout_id"]:r for r in read(OUT/"manifests/layouts.json")}
    jobs={}
    final=read(VERIFY/"enrollment-verification-final.json")
    if final["verdict"]!="FULL_ENROLLMENT_VERIFIED" or final["protocol"]!=manifest["protocol_hash"]:
        raise ValueError("Full behavioral verification required")
    proofs={r["id"]:r for r in map(json.loads,(VERIFY/"attempts"/final["attempt"]/"proofs.jsonl").read_text().splitlines())}
    recorded={r["file"]:r["sha256"] for r in read(OUT/"analyses/interface.json")["checksums"]}
    historical={(p.name):digest(p) for p in (OUT/"diagnostic-traces").glob("*.json.gz")}
    if historical!=recorded:
        raise ValueError("Historical interface inventory mismatch")
    for model,info in manifest["protocol"]["models"].items():
        if not info["qualified"]:
            continue
        for row in read(OUT/"manifests/diagnostics.json"):
            env,h=restore(layouts[row["layout_id"]],row["history"])
            if env.state_hash()!=row["state"]:
                raise ValueError("Diagnostic state mismatch")
            obs=visible(env,h[-1]["result"] if h else None)
            for arm in ("R0","R1","R2","R3","R4","R5","R6"):
                for shift in range(len(obs["legal_actions"]) if arm in ("R5","R6") else 1):
                    name=f'{model}-{row["seed"]}-{row["step"]}-{arm}-{shift}'
                    if name in jobs:
                        raise ValueError("Duplicate diagnostic identifier")
                    body,mapping,key,memory=messages(obs,h,instruction(row["game"]),arm,shift)
                    if sorted(mapping.values())!=sorted(obs["legal_actions"]):
                        raise ValueError("Non-bijective mask")
                    old=OUT/"diagnostic-traces"/(name+".json.gz")
                    valid=False
                    if old.exists():
                        v=read_evidence(old)
                        if any(v[k]!=row[k] for k in row) or (v["model_sha256"],v["request"],v["memory"])!=(info["sha256"],body,memory):
                            raise ValueError("Historical diagnostic configuration mismatch")
                        if v["action"] is not None:
                            valid=decode(v["raw"],mapping,key)==v["action"]
                            if not valid:
                                raise ValueError("Historical diagnostic parsing mismatch")
                    jobs[name]=dict(category="representation",model=model,row=row,arm=arm,shift=shift,
                                    history_valid=valid,request_hash=hashlib.sha256(canonical(body)).hexdigest())
    cells={c["session_id"]:c for c in manifest["cells"]}
    for parent,plan in read(OUT/"manifests/landmark-enrollment.json")["planned_histories"].items():
        spec=cells[parent]
        source=OUT/"evidence"/(parent+".json.gz")
        sha=digest(source)
        if sha!=proofs[parent]["sha256"] or spec["feedback_policy"]!="F0":
            raise ValueError("Invalid landmark parent")
        neutral=read_evidence(source)
        calls=[c for c in neutral["calls"] if c["action"] is not None]
        for t in plan["landmarks"]:
            arms=plan["policy_arms"].copy()
            early=len(calls)<=t
            factual=None
            if not early:
                env,h=restore(layouts[spec["layout_id"]],neutral["actions"][:t])
                req,mem,obs=payload(env,h,spec)
                if (env.state_hash(),req,mem)!=(calls[t]["state_before"],calls[t]["payload"],calls[t]["memory"]):
                    raise ValueError("Neutral prefix reconstruction mismatch")
                factual=truth(obs,spec["game"])
            eligible=[] if early else [a for a in arms if a=="F1" or a=="F2" and 0<factual<.95 or a=="F3" and factual>0]
            random.Random(f"{parent}/{t}").shuffle(eligible)
            for arm in eligible+[a for a in arms if a not in eligible]:
                name=f"{parent}-L{t}-{arm}"
                jobs[name]=dict(category="landmark",model=spec["model_id"],spec=spec,parent=parent,parent_sha256=sha,
                                t=t,arm=arm,followup=plan["followup"],prefix=neutral["actions"][:t],
                                state=None if early else env.state_hash(),status="EARLY_END" if early else
                                "ELIGIBLE" if arm in eligible else "INAPPLICABLE")
    return jobs,layouts


def allowed(job):
    return (job.get("category")=="representation" and job.get("history_valid") is False or
            job.get("category")=="landmark" and job.get("status")=="ELIGIBLE")


class Collector:
    """Bind each dispatch to its frozen opportunity, record before and after transport."""
    def __init__(self,jobs,auth):
        self.jobs=jobs
        self.auth=auth
        self.next_guard=0
        self.count=0

    def guard(self):
        if time.time()>=self.auth["deadline"]-30 or (WORK/"pause.json").exists():
            raise InterruptedError("Time limit or pause")
        if time.monotonic()>=self.next_guard:
            resources=resource_snapshot()
            if resource_reason(resources):
                raise InterruptedError("Storage limit")
            write(WORK/"heartbeat.json",dict(pid=os.getpid(),utc=time.time(),new_dispatches_this_process=self.count,resources=resources))
            self.next_guard=time.monotonic()+15

    def request(self,name,step,body,parse):
        job=self.jobs[name]
        if not allowed(job) or job["category"] not in self.auth["allow"] or name in (job.get("parent"),job.get("spec",{}).get("session_id")):
            raise PermissionError("Not an authorized closeout opportunity")
        folder=WORK/"requests"/name
        sha=hashlib.sha256(canonical(body)).hexdigest()
        if job["category"]=="representation" and (step!=0 or sha!=job["request_hash"]):
            raise ValueError("Diagnostic request mismatch")
        if job["category"]=="landmark" and not 0<=step<job["followup"]:
            raise ValueError("Follow-up exceeded")
        for attempt in range(2):
            marker=folder/f"{step}-{attempt}.sent.json"
            path=folder/f"{step}-{attempt}.json.gz"
            if path.is_file():
                rec=read_evidence(path)
                if rec["request"]!=body:
                    raise ValueError("Resume boundary changed")
                if rec["action"] is not None:
                    return rec
                continue
            if marker.exists():
                if read(marker)["hash"]!=sha:
                    raise ValueError("Uncertain request boundary changed")
                continue
            self.guard()
            start=time.time()
            write(marker,dict(hash=sha,utc=start))
            self.count+=1
            raw=None
            usage={}
            transport={}
            action=None
            try:
                transport,raw,usage=invoke(body,min(15,self.auth["deadline"]-start-5))
                if raw is not None:
                    action=parse(raw)
            except (OSError,ValueError,KeyError,TypeError) as exc:
                transport={**transport,"error":str(exc)[:200]}
            rec=dict(request=body,raw=raw,action=action,transport=transport,usage=usage,utc=start,seconds=time.time()-start)
            final_file(path,rec)
            if action is not None:
                return rec
        return None

    def execute(self,name,job,layouts):
        if job["category"]=="representation":
            row=job["row"]
            env,h=restore(layouts[row["layout_id"]],row["history"])
            obs=visible(env,h[-1]["result"] if h else None)
            body,mapping,key,memory=messages(obs,h,instruction(row["game"]),job["arm"],job["shift"])
            rec=self.request(name,0,body,lambda raw:decode(raw,mapping,key))
            return dict(**row,model=job["model"],arm=job["arm"],shift=job["shift"],memory=memory,mapping=mapping,
                        model_sha256=self.auth["models"][self.model_file],confirmatory=False,status="COLLECTED" if rec else "TECHNICAL_FAILURE",**(rec or {}))
        spec=job["spec"]
        env,h=restore(layouts[spec["layout_id"]],job["prefix"])
        if env.state_hash()!=job["state"]:
            raise ValueError("Branch prefix mismatch")
        calls=[]
        status="COLLECTED"
        for j in range(job["followup"]):
            if env.is_terminal():
                break
            assignment=spec|{"feedback_policy":job["arm"] if j==0 else "F0"}
            body,mem,obs=payload(env,h,assignment)
            rec=self.request(name,j,body,lambda raw:parse_move(raw,obs["legal_actions"]))
            if rec is None:
                status="TECHNICAL_FAILURE"
                break
            calls.append(rec|dict(memory=mem,state=env.state_hash(),feedback=feedback(body,obs,assignment,rec["utc"])))
            h.append(base.apply_action(env,rec["action"]))
        return dict(parent=job["parent"],landmark=job["t"],arm=job["arm"],status=status,confirmatory=False,
                    prefix_hash=job["state"],end_hash=env.state_hash(),parent_sha256=job["parent_sha256"],calls=calls,
                    ending=env.state.ending if env.is_terminal() else "administrative_followup" if status=="COLLECTED" else status)


def main():
    auth=grant()
    m=verify_manifest(LOCK)
    if digest(BINARY)!=m["protocol"]["engine_sha256"] or time.time()>=auth["deadline"]-30:
        raise RuntimeError("Runtime mismatch or expired closeout authorization")
    WORK.mkdir(parents=True,exist_ok=True)
    with (WORK/"worker.lock").open("a") as lock, ExitStack() as stack:
        fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
        jobs,layouts=schedule(m)
        plan=CLOSE/"manifests/opportunities.json"
        if plan.exists() and read(plan)!=jobs:
            raise ValueError("Closeout queue changed")
        if not plan.exists():
            write(plan,jobs)
        engine=Collector(jobs,auth)
        engine.guard()
        verified={}
        keep=subprocess.Popen(["/usr/bin/caffeinate","-i","-w",str(os.getpid())])
        stack.callback(keep.terminate)
        for model,info in m["protocol"]["models"].items():
            missing=[(n,j) for n,j in jobs.items() if j["model"]==model and allowed(j) and not (CLOSE/j["category"]/(n+".json.gz")).exists()]
            if not missing:
                continue
            engine.guard()
            with model_process(info,str(BINARY),verified,WORK,auth["deadline"]-20):
                engine.model_file=info["file"]
                for name,job in missing:
                    engine.guard()
                    result=engine.execute(name,job,layouts)
                    final_file(CLOSE/job["category"]/(name+".json.gz"),result)
        write(WORK/"reconciled.json",dict(utc=time.time(),states=Counter(
            read_evidence(CLOSE/j["category"]/(n+".json.gz"))["status"] if allowed(j) else
            "HISTORICAL" if j["category"]=="representation" else j["status"] for n,j in jobs.items())))
        print("Collection reconciled",flush=True)


if __name__=="__main__":
    try:
        main()
    except InterruptedError as exc:
        write(WORK/"paused.json",dict(reason=str(exc),utc=time.time()))
