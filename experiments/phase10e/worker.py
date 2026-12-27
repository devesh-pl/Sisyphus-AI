"""Single-model local worker with immutable cells and recoverable action journaling."""
from contextlib import contextmanager
from http.client import HTTPConnection
from pathlib import Path
import argparse
import fcntl
import hashlib
import json
import os
import signal
import socket
import subprocess
import time

from agents.local import MODEL, parse_move
from agents.maze_observation import make_prompt, visible
from experiments import pilot10 as base
from experiments.phase10c import truth
from experiments.phase10d import OBJECTIVES, prompt_transform
from experiments.phase10e.design import OUT, ROOT, canonical, digest, row_layout, save, verify_manifest
from experiments.phase10e.store import (claim, checkpoint, database, event, final_file, finalize, journal,
    populate, read_evidence, recover, resource_reason, resource_snapshot, status, transaction)
from experiments.vault_play import sampling_for
from games.registry import Environment, instruction

PORT=8767
HALT=False
ENGINE_ARGS=("--host","127.0.0.1","--port",str(PORT),"--alias",MODEL,"-c","2048","-np","1")


def stop(*_):
    global HALT
    HALT=True


def check(run,cutoff):
    marker=run/"paused.json"
    if marker.exists():
        return base.read(marker)["reason"]
    if HALT:
        return "RESOURCE_PAUSED"
    if time.time()>=cutoff:
        return "TIME_LIMIT_REACHED"
    return None


def payload(env,history,spec):
    """Create the exact public request without retained conversations or response caching."""
    game=spec["game"]
    obs=visible(env,history[-1]["result"] if history else None)
    user,selection=make_prompt(obs,history,"last5")
    user,system=prompt_transform(game,spec["feedback_policy"],spec["objective"],spec["budget"])(
        len(history),user,instruction(game)+OBJECTIVES[spec["objective"]])
    settings=sampling_for(user,"legal-mask-v1")
    body=dict(model=MODEL,messages=[dict(role="system",content=system),dict(role="user",content=user)],
              cache_prompt=False,**settings)
    return body,selection,obs


def invoke(body,timeout):
    """Perform one loopback request with a bounded transport timeout."""
    conn=HTTPConnection("127.0.0.1",PORT,timeout=timeout)
    try:
        conn.request("POST","/v1/chat/completions",canonical(body),{"Content-Type":"application/json"})
        response=conn.getresponse()
        raw=response.read()
        if response.status!=200:
            return dict(http=response.status,body=raw.decode(errors="replace")),None,{}
        output=json.loads(raw)
        return dict(http=response.status,finish=output["choices"][0].get("finish_reason"),
                    timings=output.get("timings")),output["choices"][0]["message"]["content"],output.get("usage",{})
    finally:
        conn.close()


@contextmanager
def model_process(info,binary,verified,run,cutoff):
    """One worker-owned server per batch. Never reach outside loopback."""
    weight=ROOT/"data/models"/info["file"]
    signature=(weight.stat().st_size,weight.stat().st_mtime_ns)
    if verified.get(weight)!=signature:
        if digest(weight)!=info["sha256"]:
            raise ValueError(f"Model digest mismatch: {weight.name}")
        verified[weight]=signature
    with socket.socket() as probe:
        probe.setsockopt(socket.SOL_SOCKET,socket.SO_REUSEADDR,1)
        probe.bind(('127.0.0.1',PORT))
    startup=time.monotonic()
    proc=subprocess.Popen([binary,"-m",str(weight),*ENGINE_ARGS],stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
    save(run/"model-process.json",dict(pid=proc.pid,file=weight.name))
    try:
        ready_until=min(time.time()+50,cutoff)
        while time.time()<ready_until and proc.poll() is None and not HALT:
            conn=HTTPConnection("127.0.0.1",PORT,timeout=1)
            try:
                conn.request("GET","/health")
                if conn.getresponse().status==200:
                    break
            except OSError:
                pass
            finally:
                conn.close()
            time.sleep(.15)
        else:
            raise OSError("llama-server health check failed")
        yield proc,time.monotonic()-startup
    finally:
        if proc.poll() is None:
            proc.terminate()
            try:
                proc.wait(timeout=6)
            except subprocess.TimeoutExpired:
                proc.kill()
                proc.wait()
        (run/"model-process.json").unlink(missing_ok=True)


def replay(spec,layout,records):
    """Reconstruct every request, selected action and state from the verified layout."""
    env=Environment(row_layout(layout))
    history=[]
    for rec in records:
        expected,selection,obs=payload(env,history,spec)
        if env.is_terminal() or rec["state_before"]!=env.state_hash() or expected!=rec["payload"] or selection!=rec["memory"] or rec["feedback"]!=feedback(expected,obs,spec,rec["utc"]):
            raise ValueError("Wrong replay boundary or request")
        if rec["action"] is not None:
            if parse_move(rec["raw"],obs["legal_actions"])!=rec["action"]:
                raise ValueError("Response does not match accepted action")
            history.append(base.apply_action(env,rec["action"]))
            if env.state_hash()!=rec["state_after"]:
                raise ValueError("Accepted-action state mismatch")
    return env,history


def validate(spec,layout,value):
    """Validate complete evidence without a model or mutable session counters."""
    if value["specification"]!=spec or value["confirmatory"] is not False:
        raise ValueError("Trace does not match locked enrollment")
    env,history=replay(spec,layout,value["calls"])
    if not env.is_terminal() or env.state.ending!=value["ending"] or env.state_hash()!=value["end_hash"]:
        raise ValueError("Result is not a verified genuine terminal game")
    if [h["action"] for h in history]!=value["actions"]:
        raise ValueError("Trace action sequence mismatch")
    return env,history


def feedback(body,obs,spec,now):
    """Store actual serialized delivery, including truthful reset zero."""
    seen=json.loads(body["messages"][1]["content"])["observation"]
    from experiments.phase10c import display
    factual=truth(obs,spec["game"])
    policy=spec["feedback_policy"]
    field=seen.get("milestone_progress")
    numeric=type(field) in (int,float)
    ordinal=spec["budget"]-obs["remaining"]+1
    if policy=="F0":
        if "milestone_progress" in seen:
            raise ValueError("Neutral feedback mismatch")
    elif field!=display(factual,policy,ordinal-1):
        raise ValueError("Feedback payload mismatch")
    modified=numeric and field!=round(factual,3)
    return dict(schema_version="phase10e-feedback-v1",decision=ordinal,policy=policy,
                truthful_progress=factual,displayed_progress=field if numeric else None,delivered=numeric,
                altered=modified,eligible=modified if policy in ("F2","F3") else numeric,
                fallback_reason="neutral" if policy=="F0" else "intermittent_off" if not numeric else
                    "truthful_floor_or_ceiling" if policy in ("F2","F3") and not modified else None,
                intervention_timestamp=now,request_sha256=hashlib.sha256(canonical(body)).hexdigest())


def cell(db,row,spec,layout,run,cutoff,proc,state):
    """Collect until genuine termination or a safe checkpoint boundary."""
    ident=row["id"]
    records=journal(db,ident)
    env,history=replay(spec,layout,records)
    output=(run if run.name!="checkpoints" else run.parent)/"evidence"/f"{ident}.json.gz"
    if output.is_file():
        value=read_evidence(output)
        validate(spec,layout,value)
        finalize(db,ident,output,digest(output))
        return
    last=db.execute("SELECT kind FROM events WHERE id=? AND kind IN ('REQUEST_DISPATCHED','REQUEST_RESOLVED','UNCERTAIN') ORDER BY seq DESC LIMIT 1",(ident,)).fetchone()
    if last and last[0]=="REQUEST_DISPATCHED":
        with transaction(db):
            event(db,ident,"UNCERTAIN",{"accepted_action":False,"handling":"Retry unchanged public boundary, no inferred response"})
    invalid_tail=0
    for prior in reversed(records):
        if prior["action"] is not None:
            break
        invalid_tail+=1
    while not env.is_terminal():
        reason=check(run,cutoff)
        if not reason and time.monotonic()-state["resource_at"]>30:
            resources=resource_snapshot()
            reason=resource_reason(resources)
            state["resource_at"]=time.monotonic()
            save(run/"resources.json",resources)
        if reason:
            with transaction(db):
                db.execute("UPDATE cells SET state='CHECKPOINTED',error=? WHERE id=?",(reason,ident))
                event(db,ident,"CHECKPOINTED",{"reason":reason})
            return reason
        if proc.poll() is not None:
            raise OSError("Owned inference server exited")
        body,memory,obs=payload(env,history,spec)
        before=env.state_hash()
        now=time.time()
        actual=feedback(body,obs,spec,now)
        with transaction(db):
            event(db,ident,"REQUEST_DISPATCHED",{"request_sha256":actual["request_sha256"],"decision":len(history)+1})
        then=time.monotonic()
        raw=None
        usage={}
        action=None
        try:
            transport,raw,usage=invoke(body,max(.1,min(20.,cutoff-time.time())))
            if raw is not None:
                action=parse_move(raw,obs["legal_actions"])
        except (OSError,ValueError,TypeError,KeyError) as exc:
            transport=dict(error=type(exc).__name__,message=str(exc)[:300])
        latency=time.monotonic()-then
        rss=None
        if time.monotonic()-state["rss_at"]>8:
            sample=subprocess.run(["/bin/ps","-o","rss=","-p",str(proc.pid)],capture_output=True,text=True)
            if sample.stdout.strip().isdigit():
                rss=int(sample.stdout.strip())*1024
                state["rss_at"]=time.monotonic()
        if action is not None:
            history.append(base.apply_action(env,action))
            invalid_tail=0
        else:
            invalid_tail+=1
        record=dict(utc=now,step=actual["decision"],payload=body,memory=memory,raw=raw,usage=usage,
                    transport=transport,seconds=latency,rss=rss,action=action,status="accepted" if action else "invalid_or_transport",
                    state_before=before,state_after=env.state_hash(),feedback=actual)
        checkpoint(db,ident,record,len(history),env.state.remaining)
        records.append(record)
        if invalid_tail>=2:
            raise OSError("Two consecutive unresolved model replies")
    result=dict(specification=spec,confirmatory=False,calls=records,actions=[h["action"] for h in history],
                ending=env.state.ending,end_hash=env.state_hash(),initial_certificate=layout["certificate"],
                started=row["started"] or time.time(),finished=time.time())
    validate(spec,layout,result)
    sha=final_file(output,result)
    finalize(db,ident,output,sha)


def write_status(db,run,manifest,reason=None):
    progress=status(db)
    snapshot=resource_snapshot()
    old=base.read(run/"status.json") if (run/"status.json").exists() else {}
    snapshot["peak_additional_bytes"]=max(old.get("resources",{}).get("peak_additional_bytes",0),snapshot["additional_bytes"])
    save(run/"status.json",progress|dict(utc=time.time(),pid=os.getpid(),resources=snapshot,
         authorized_start=manifest["protocol"]["authorized_start"],deadline=manifest["protocol"]["deadline"],
         reason=reason,phase="measurement_smoke" if run.name=="smoke-checkpoints" else "full_exploratory"))


def run_worker(run,manifest_path,binary,smoke=False):
    signal.signal(signal.SIGTERM,stop)
    signal.signal(signal.SIGINT,stop)
    run.mkdir(parents=True,exist_ok=True)
    with (run/"worker.lock").open("a") as lock:
        fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
        if (run/"completed.json").exists() or (run/"paused.json").exists():
            return
        manifest=verify_manifest(manifest_path,smoke)
        cfg=manifest["protocol"]
        if digest(Path(binary))!=cfg["engine_sha256"]:
            raise ValueError("llama.cpp binary differs from protocol lock")
        layouts={r["layout_id"]:r for r in base.read(OUT/"manifests/layouts.json")}
        cutoff=min(cfg["collection_cutoff"],cfg["deadline"]-25)
        state=dict(resource_at=0,rss_at=0)
        verified={}
        with database(run) as db:
            populate(db,manifest)
            recover(db)
            current=None
            proc=None
            active=None
            reason=None
            try:
                while not (reason:=check(run,cutoff)):
                    reason=resource_reason(resource_snapshot()) if time.monotonic()-state["resource_at"]>30 else None
                    if reason:
                        break
                    row=claim(db,os.getpid())
                    if row is None:
                        counts=status(db)
                        marker="FULL_ENROLLMENT_VERIFIED" if counts["outstanding"]==0 else "QUALIFICATION_BLOCKED" if counts["states"].get("BLOCKED") else "PARTIAL_ENROLLMENT_VERIFIED"
                        save(run/"completed.json",dict(utc=time.time(),verdict=marker,counts=counts))
                        break
                    spec=json.loads(row["specification"])
                    model=spec["model_id"]
                    try:
                        if active!=model or proc is None or proc.poll() is not None:
                            if current is not None:
                                current.__exit__(None,None,None)
                                current=None
                            candidate=model_process(cfg["models"][model],binary,verified,run,cutoff)
                            proc,startup=candidate.__enter__()
                            current=candidate
                            active=model
                            with transaction(db):
                                event(db,row["id"],"MODEL_START",{"model":model,"pid":proc.pid,"seconds":startup})
                        reason=cell(db,row,spec,layouts[spec["layout_id"]],run,cutoff,proc,state)
                    except (OSError,ValueError) as exc:
                        if current is not None:
                            current.__exit__(None,None,None)
                            current=None
                            proc=None
                        with transaction(db):
                            target="FAILED_PERMANENT" if row["attempts"]>=1 or isinstance(exc,ValueError) else "FAILED_RETRYABLE"
                            db.execute("UPDATE cells SET state=?,error=? WHERE id=?",(target,str(exc)[:300],row["id"]))
                            event(db,row["id"],target,{"reason":str(exc)[:300]})
                    if smoke or row["ordinal"]%5==0 or reason:
                        write_status(db,run,manifest,reason)
                    if reason:
                        break
            finally:
                if current is not None:
                    current.__exit__(None,None,None)
            if reason:
                save(run/"paused.json",dict(utc=time.time(),reason=reason))
            write_status(db,run,manifest,reason)
        if not smoke and reason in (None,"TIME_LIMIT_REACHED") and time.time()<cfg["deadline"]-30:
            from experiments.phase10e.analysis import finalize_analysis
            finalize_analysis(run,manifest,cfg["deadline"]-10)


if __name__=="__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("--run",type=Path,required=True)
    parser.add_argument("--manifest",type=Path,required=True)
    parser.add_argument("--binary",required=True)
    parser.add_argument("--smoke",action="store_true")
    args=parser.parse_args()
    run_worker(args.run,args.manifest,args.binary,args.smoke)
