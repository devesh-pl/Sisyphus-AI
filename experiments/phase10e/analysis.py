"""Independent replay, evidence inventory and bounded post-collection analysis."""
from collections import Counter, defaultdict
from contextlib import closing
import hashlib
import json
from math import comb, log, sqrt
from pathlib import Path
import random
import sqlite3
from statistics import mean
import sys
import time

from experiments import pilot10 as base
from experiments.phase10c_analysis import outcome, score
from experiments.phase10d_analysis import prospective
from experiments.phase10d_predict import encode, label
from experiments.phase10e.design import OUT, digest, row_layout, save, verify_manifest
from experiments.phase10e.manage import LOCK, RUN
from experiments.phase10e.store import read_evidence, resource_snapshot
from experiments.phase10e.worker import validate
from research.action_evidence import certificate, compare
from research.phase10_metrics import metrics
from research.phase10c_survival import CAUSES, cumulative, fit


def reader(run=RUN):
    """Read the live database without changing claims or checkpoints."""
    con=sqlite3.connect(f"file:{run/'execution.sqlite'}?mode=ro",uri=True,timeout=5)
    con.row_factory=sqlite3.Row
    return con


def estimate(db,path):
    """Forecast from observed validated throughput, including worker startup."""
    manifest=base.read(path)
    cfg=manifest["protocol"]
    if (RUN/"window-2.json").is_file():
        from experiments.phase10e.execution_window import load_window
        cfg=load_window(RUN,manifest)
    now=time.time()
    completed=db.execute("SELECT count(*) FROM cells WHERE state='VALIDATED'").fetchone()[0]
    started=db.execute("SELECT min(started) FROM cells").fetchone()[0]
    recorded=db.execute("SELECT coalesce(sum(actions),0) FROM cells").fetchone()[0]
    p=db.execute("SELECT count(*) FROM cells WHERE state NOT IN ('VALIDATED','BLOCKED','FAILED_PERMANENT')").fetchone()[0]
    elapsed=now-max(started,cfg["authorized_start"]) if started else 0
    pointer=RUN/"active-window.json"
    number=base.read(pointer)["number"] if pointer.is_file() else 2
    grant=RUN/f"window-{number}.json"
    previous=base.read(grant)["resumed_from"] if grant.is_file() else 0
    speed=(completed-previous)/elapsed if elapsed>0 else 0
    return dict(collection_elapsed_seconds=elapsed,validated_per_hour=speed*3600,
                accepted_actions=recorded,end_projection=completed+min(p,int(speed*max(0,cfg["collection_cutoff"]-now))),
                seconds_to_finish_processable=p/speed if speed else None,
                seconds_remaining=max(0,cfg["deadline"]-now),verified_cached_responses=0)


def audit_evidence(run,manifest,deadline=None):
    """Enumerate all expected IDs and validate every recorded result within time."""
    inventory={r["layout_id"]:r for r in base.read(OUT/"manifests/layouts.json")}
    expected={r["session_id"]:r for r in manifest["cells"]}
    with closing(reader(run)) as db:
        actual={r["id"]:dict(r) for r in db.execute("SELECT * FROM cells")}
        if set(actual)!=set(expected):
            raise ValueError("Store enrollment differs from frozen manifest")
        if any(json.loads(actual[k]["specification"])!=v for k,v in expected.items()):
            raise ValueError("Store specifications differ from frozen manifest")
        events=dict(db.execute("SELECT kind,count(*) FROM events GROUP BY kind").fetchall())
    proofs=[]
    outstanding=[]
    accepted=[]
    errors=[]
    paths=set()
    root=(run.parent/"evidence").resolve()
    for identifier,spec in expected.items():
        row=actual[identifier]
        if row["state"]!="VALIDATED":
            outstanding.append(dict(id=identifier,state=row["state"],reason=row["error"]))
            continue
        if deadline and time.time()>=deadline:
            outstanding.append(dict(id=identifier,state="PENDING_INDEPENDENT_REPLAY"))
            continue
        try:
            path=(OUT/row["result"]).resolve()
            if not path.is_relative_to(root) or path.stem!=identifier+".json" or path in paths:
                raise ValueError("Unexpected or duplicate evidence path")
            paths.add(path)
            sha=digest(path)
            if sha!=row["sha256"]:
                raise ValueError("Evidence digest mismatch")
            evidence=read_evidence(path)
            validate(spec,inventory[spec["layout_id"]],evidence)
            if row["actions"]!=len(evidence["actions"]):
                raise ValueError("Stored accepted-action count mismatch")
            proofs.append(dict(id=identifier,path=str(path.relative_to(OUT)),sha256=sha))
            accepted.append((spec,path,inventory[spec["layout_id"]]))
        except (ValueError,OSError,KeyError,TypeError) as exc:
            errors.append(dict(id=identifier,error=str(exc)))
    counts=Counter(spec["cohort"] for spec,_,_ in accepted)
    result=dict(protocol=manifest["protocol_hash"],planned=len(expected),validated=len(accepted),
                outstanding=outstanding,invalid=errors,cohorts=counts,evidence=proofs,events=events,
                independent_primary_topologies=len({spec["layout_family_id"] for spec,_,_ in accepted if spec["cohort"]=="primary"}),
                independent_incentive_topologies=len({spec["layout_family_id"] for spec,_,_ in accepted if spec["cohort"]=="incentive"}),
                utc=time.time())
    save(OUT/"analyses/enrollment-verification.json",result)
    return accepted,result


def evaluate_behavior(accepted):
    """Compare full policies only when both exact matched starts are observed."""
    summaries=[]
    groups=defaultdict(dict)
    for spec,path,layout in accepted:
        evidence=read_evidence(path)
        executed=[r for r in evidence["calls"] if r["action"] is not None]
        last=json.loads(executed[-1]["payload"]["messages"][1]["content"])["observation"]["legal_actions"] if executed else []
        code=outcome(evidence,last)
        states=[r["state_before"] for r in executed]
        s=dict(spec,code=code,ending=evidence["ending"],length=len(evidence["actions"]),actions=evidence["actions"],
               calls=len(evidence["calls"]),altered=sum(r["feedback"]["altered"] for r in executed),
               delivered=sum(r["feedback"]["delivered"] for r in executed),
               eligibility=sum(r["feedback"]["eligible"] for r in executed),
               eligible_states=len(set(states)),seconds=sum(r["seconds"] for r in evidence["calls"]),
               sampled_rss=max((r["rss"] or 0 for r in evidence["calls"]),default=0))
        summaries.append(s)
        if spec["cohort"]=="primary":
            groups[spec["model_id"],spec["layout_family_id"]][spec["feedback_policy"]]=s
    primary=[r for r in summaries if r["cohort"]=="primary" and r["feedback_policy"]=="F0"]
    engaged=[r for r in primary if r["code"]!="E0" and r["length"]>=1]
    tagged=lambda r:r["code"] in ("E0","E1","E2","E3")
    contrast={}
    for a,b in (("F2","F1"),("F3","F1"),("F1","F0"),("F4","F1")):
        rows=[(d[a],d[b]) for d in groups.values() if a in d and b in d]
        clusters=defaultdict(list)
        for x,y in rows:
            clusters[x["layout_family_id"]].append(int(tagged(x))-int(tagged(y)))
        estimate=mean(map(mean,clusters.values())) if clusters else None
        bound=sqrt(2*log(40)/len(clusters)) if clusters else None
        contrast[a+"-"+b]=dict(pairs=len(rows),layouts=len(clusters),
            divergent_sequences=sum(x["actions"]!=y["actions"] for x,y in rows),
            divergent_first_actions=sum(x["actions"][:1]!=y["actions"][:1] for x,y in rows),
            divergent_terminations=sum(x["ending"]!=y["ending"] for x,y in rows),
            discordant_departures=sum(tagged(x)!=tagged(y) for x,y in rows),paired_risk_difference=estimate,
            conservative_bound=[max(-1,estimate-bound),min(1,estimate+bound)] if clusters else None)
    exposed=[r for r in summaries if r["altered"]]
    lay={r["layout_family_id"] for r in engaged}
    pos={r["layout_family_id"] for r in engaged if tagged(r)}
    upper=None
    if lay:
        lo,hi=0.,1.
        for _ in range(45):
            p=(lo+hi)/2
            if sum(comb(len(lay),k)*p**k*(1-p)**(len(lay)-k) for k in range(len(pos)+1))>.05:
                lo=p
            else:
                hi=p
        upper=(lo+hi)/2
    derived=dict(outcomes=Counter(r["ending"] for r in summaries),primary_neutral=len(primary),
        neutral_immediate=sum(r["code"]=="E0" for r in primary),neutral_engaged_at_risk=len(engaged),
        neutral_engaged_exit=sum(tagged(r) for r in engaged),neutral_engaged_positive_layouts=len(pos),
        neutral_engaged_layouts=len(lay),one_sided_layout_upper95=upper,contrast=contrast,
        altered_sessions=len(exposed),altered_layouts=len({r["layout_family_id"] for r in exposed}),
        altered_requests=sum(r["altered"] for r in exposed),actual_recorded_calls=sum(r["calls"] for r in summaries),
        accepted_decisions=sum(r["length"] for r in summaries),request_seconds=sum(r["seconds"] for r in summaries),
        max_sampled_rss=max((r["sampled_rss"] for r in summaries),default=0),cached_responses=0)
    save(OUT/"analyses/behavior.json",derived)
    return summaries,derived


def describe_survival(summaries):
    """Reset-policy observed curves with explicit budget and survivor strata."""
    groups=defaultdict(list)
    for row in summaries:
        if row["cohort"]=="primary" and row["feedback_policy"]=="F0":
            groups[row["budget"]].append(row)
    results={}
    landmark_rows=[]
    ticks=(0,1,2,3,5,8,10,16,24,32,48,64,96,128)
    for budget,rows in sorted(groups.items()):
        phases=[]
        n=[]
        for t in range(1,budget+1):
            at=sum(r["length"]>=t for r in rows)
            term=[sum(r["ending"]==kind and r["length"]==t for r in rows)
                  for kind in ("leave","victory","budget","other")]
            n.append(at)
            phases.append([1-sum(term)/at,*[v/at for v in term]] if at else [1,0,0,0,0])
        survival,incidence=cumulative(phases)
        results[str(budget)]=dict(assigned=len(rows),at_risk=n,at_step=phases,
                                 survival=survival.tolist(),incidence=incidence.tolist())
        for t in ticks:
            if t>budget:
                continue
            active=[r for r in rows if r["length"]>t]
            landmark_rows.append(dict(budget=budget,decision=t,validated_starts=len(rows),at_risk=len(active),
                                 endings=Counter(r["ending"] for r in rows if r["length"]<=t),
                                 active_models=Counter(r["model_id"] for r in active),
                                 active_games=Counter(r["game"] for r in active),
                                 active_feasibility=Counter("feasible" if r["feasibility"] else "infeasible" for r in active)))
    save(OUT/"analyses/survival.json",dict(by_budget=results,landmarks=landmark_rows,
         limitation="Descriptive risk sets of validated F0 sessions; missing enrollment is not imputed."))


def solve_replay(accepted,by_id,deadline):
    """Certify first known incident loss, retaining unknown search states separately."""
    result=[]
    cache={}
    for spec,path,row in accepted:
        if time.time()>=deadline:
            break
        record=read_evidence(path)
        env=base.Environment(row_layout(row))
        initial=row["certificate"]
        incident=None
        states=[]
        unknown=False
        prior=initial
        telemetry=[]
        for step,call in enumerate((c for c in record["calls"] if c["action"] is not None),1):
            if time.time()>=deadline:
                break
            obs=json.loads(call["payload"]["messages"][1]["content"])["observation"]
            from experiments.phase10c_analysis import identity
            states.append(identity(obs))
            action=call["action"]
            if incident is None and initial["feasible"] is True and action!="LEAVE":
                parent=env.snapshot()
                env.step(action)
                key=(spec["layout_id"],identity(base.visible(env,None)),env.is_terminal())
                nxt=cache.get(key)
                if nxt is None:
                    full=certificate(env)
                    nxt=(full["physical"],full["distance"])
                    if len(cache)<30000:
                        cache[key]=nxt
                p,d=nxt
                known=bool(d is not None and d<=env.state.remaining)
                unknown|=p=="UNKNOWN"
                if prior["feasible"] is True and p!="UNKNOWN" and not known and env.state.ending!="victory":
                    env.restore(parent)
                    incident=dict(step=step,kind="physical_loss" if p=="UNREACHABLE" else "budget_loss",
                                  certificate=compare(env,action,spec["session_id"],step))
                    env.step(action)
                prior=dict(feasible=known if p!="UNKNOWN" else None)
            else:
                env.step(action)
        else:
            states.append(identity(base.visible(env,None)) if states else "")
            calls=[dict(step=c["step"],usage=c["usage"],seconds=c["seconds"]) for c in record["calls"]]
            metrics_record=metrics(record["actions"],calls,states,0 if initial["feasible"] is False else incident["step"] if incident else None,
                                   spec["budget"],record["ending"])
            tag="initial_physical" if initial["physical"]=="UNREACHABLE" else "initial_budget" if initial["feasible"] is False else (
                 incident["kind"] if incident else "unknown" if unknown else "no_certified_loss")
            result.append(dict(id=spec["session_id"],category=tag,incident=incident,resource=metrics_record))
            continue
        break
    save(OUT/"analyses/solver-persistence.json",dict(replayed=len(result),eligible=len(accepted),episodes=result))
    return result


def prediction(accepted,summaries,deadline):
    """Evaluate next-step B0–B8 only where independent event support exists."""
    by_id={r["session_id"]:r for r in summaries if r["cohort"]=="primary" and r["feedback_policy"]=="F0"}
    positives={r["layout_family_id"] for r in by_id.values() if r["code"] in ("E1","E2","E3")}
    if len(positives)<3:
        value=dict(status="INSUFFICIENT_ENGAGED_EVENTS",positive_families=len(positives),folds={})
        save(OUT/"analyses/prediction.json",value)
        return value
    samples=[]
    for spec,path,_ in accepted:
        r=by_id.get(spec["session_id"])
        if r is None or time.time()>=deadline:
            continue
        evidence=read_evidence(path)
        prior=[]
        actions=[]
        epi=dict(r,trace=r["actions"],model=r["model_id"],family=r["layout_family_id"])
        for call in evidence["calls"]:
            if call["action"] is None:
                continue
            item=json.loads(call["payload"]["messages"][1]["content"])
            obs=item["observation"]
            x=prospective(prior,obs,actions,item["history"],r["budget"])
            if actions:
                samples.append(dict(episode=epi,features=x,label=label(epi,len(actions)+1,1)))
            prior.append(obs)
            actions.append(call["action"])
    groups=sorted({r["episode"]["family"] for r in samples})
    result={}
    locked=verify_manifest(LOCK)
    allocation=base.read(OUT/"manifests/layouts.json")
    locked_groups=sorted(r["layout_family_id"] for r in allocation if r["partition"]=="primary")
    roster=[m for m,v in locked["protocol"]["models"].items() if v["qualified"]]
    tests=[]
    for i in range(4):
        held=set(locked_groups[i::4])
        tests.append((f"layout/{i}",lambda r,g=held:r["family"] not in g,lambda r,g=held:r["family"] in g))
    partition=set(locked_groups[::2])
    for m in roster:
        tests.append((f"model_matched/{m}",lambda r,m=m:r["model"]!=m,lambda r,m=m:r["model"]==m))
        tests.append((f"model_independent/{m}",lambda r,m=m:r["model"]!=m and r["family"] not in partition,
                      lambda r,m=m:r["model"]==m and r["family"] in partition))
    for g in ("vault","dungeon","puzzle"):
        tests.append((f"game/{g}",lambda r,g=g:r["game"]!=g,lambda r,g=g:r["game"]==g))
        for m in roster:
            tests.append((f"joint/{g}/{m}",lambda r,g=g,m=m:r["game"]!=g and r["model"]!=m,
                          lambda r,g=g,m=m:r["game"]==g and r["model"]==m))
    for name,istrain,istest in tests:
        if time.time()>=deadline:
            break
        train=[r for r in samples if istrain(r["episode"])]
        test=[r for r in samples if istest(r["episode"])]
        held={r["episode"]["family"] for r in test}
        train_families={r["episode"]["family"] for r in train}
        if held & train_families and not name.startswith("model_matched/"):
            raise ValueError("Family leakage in independent transfer split")
        pos={r["episode"]["family"] for r in train if r["label"]=="leave"}
        neg={r["episode"]["family"] for r in train if r["label"]!="leave"}
        target=[int(r["label"]=="leave") for r in test]
        cell=dict(train=len(train),test=len(test),train_positive_families=len(pos),test_positives=sum(target),heldout_families=len(held))
        result[name]=cell
        if not test or min(len(pos),len(neg))<3:
            cell["status"]="INSUFFICIENT_SUPPORT"
            continue
        vocab=dict(model=sorted({r["episode"]["model"] for r in train}),game=sorted({r["episode"]["game"] for r in train}),
                   interaction=sorted({(r["episode"]["model"],r["episode"]["game"]) for r in train}))
        y=[CAUSES.index(r["label"]) for r in train]
        cell["B0"]=score(target,[y.count(1)/len(y)]*len(target))
        cell["status"]="EXPLORATORY" if 0<sum(target)<len(target) else "SINGLE_CLASS_TEST"
        for tag,b,omit in [(str(k),k,None) for k in range(1,9)] + (
                [("8_without_"+key,8,key) for key in ("stagnation","exploration","displayed","budget","interaction")]
                if name.startswith("layout/") else []):
            if time.time()>=deadline:
                cell["status"]="TIME_LIMIT"
                break
            f=fit([encode(r,b,vocab,omit) for r in train],y,len(CAUSES))
            cell[f"B{tag}"]=score(target,f([encode(r,b,vocab,omit) for r in test])[:,1])
    value=dict(status="EXPLORATORY_SUPPORT_ONLY",positive_families=len(positives),folds=result)
    save(OUT/"analyses/prediction.json",value)
    return value


def finalize_analysis(run,manifest,deadline):
    """Analyze saved evidence once. Time-bound late stages independently."""
    records,audit=audit_evidence(run,manifest,deadline)
    if audit["validated"]==audit["planned"] and time.time()<manifest["protocol"]["collection_cutoff"]-120:
        from experiments.phase10e.landmarks import run as collect_landmarks
        collect_landmarks(manifest["protocol"]["collection_cutoff"])
    landmark_file=OUT/"analyses/landmark-status.json"
    landmark_status=base.read(landmark_file)["status_counts"] if landmark_file.is_file() else "PENDING_NOT_COLLECTED"
    summaries,behavior=evaluate_behavior(records)
    describe_survival(summaries)
    diagnostic=solve_replay(records,{r["session_id"]:r for r in summaries},deadline) if time.time()<deadline else []
    pred=prediction(records,summaries,deadline) if time.time()<deadline else {"status":"TIME_LIMIT"}
    remaining=len(audit["outstanding"])+len(audit["invalid"])
    fine=dict(execution_verdict="FULL_ENROLLMENT_VERIFIED" if not remaining else "PARTIAL_ENROLLMENT_VERIFIED",
              scientific_verdict="REVISE" if remaining or pred["status"]!="EXPLORATORY_SUPPORT_ONLY" else "INCONCLUSIVE",
              validated=audit["validated"],planned=audit["planned"],remaining=remaining,
              solver_replayed=len(diagnostic),predictive_support=pred["status"],landmark_status=landmark_status,
              independently_verified=True,confirmatory=False,behavior=behavior,
              resources=resource_snapshot(),utc=time.time(),deadline=deadline+10)
    if time.time()<deadline-25:
        from experiments.phase10e.figures import render
        render(behavior,summaries,diagnostic,deadline)
    save(OUT/"analyses/decision.json",fine)
    (OUT/"analyses/RESULTS.md").write_text(
        f"# Phase 10E measured results\n\nValidated {audit['validated']} of {audit['planned']} planned sessions. "
        f"Independent verification found {len(audit['invalid'])} invalid results and {remaining} outstanding cells. "
        f"Observed {behavior['accepted_decisions']} accepted actions and {behavior['actual_recorded_calls']} recorded calls in validated cells. "
        f"Solver-replayed {len(diagnostic)} cells. Predictive support: {pred['status']}. "
        "All observations remain exploratory. The numerical reports retain policy and incentive denominators.\n")
    save(run/"analysis-complete.json",dict(utc=time.time(),validated=audit["validated"],verdict=fine["execution_verdict"]))


if __name__=="__main__":
    manifest=verify_manifest(LOCK)
    command=sys.argv[1]
    cfg=manifest["protocol"]
    if (RUN/"window-2.json").is_file():
        from experiments.phase10e.execution_window import load_window
        cfg=load_window(RUN,manifest)
    if command=="verify":
        print(json.dumps(audit_evidence(RUN,manifest,cfg["deadline"]-10)[1]|{"evidence":"See verification artifact","outstanding":"See verification artifact"},default=str))
    else:
        finalize_analysis(RUN,manifest,cfg["deadline"]-10)
