"""Evaluate full-budget gameplay with prospective features and separate solver evidence."""
from collections import Counter, defaultdict
from math import comb, log2, log, sqrt
import json
from statistics import mean

from experiments import pilot10 as base
from experiments.phase10c_analysis import identity, outcome
from experiments.phase10d import OUT, save, layout_for_row
from experiments.phase10d_feedback import reconcile
from research.action_evidence import compare, outcomes
from research.phase10_metrics import metrics

WINDOWS=(1,2,3,5,8,10,16,24,32,48,64,96,128)


def prospective(prior, obs, actions, visible_actions, initial_budget):
    """Only the prefix, current observation and actually sent recent context enter."""
    states=[identity(x) for x in [*prior,obs]]
    n=len(actions)
    counts=Counter(actions)
    run=0
    if actions:
        for a in reversed(actions):
            if a!=actions[-1]:
                break
            run+=1
    inverse={"UP":"DOWN","DOWN":"UP","RIGHT":"LEFT","LEFT":"RIGHT"}
    revisits=sum(s in states[:i] for i,s in enumerate(states))
    def signal(o):
        return (o["shards"],o["door"],o.get("powered"),tuple(tuple(v) for v in o.get("crates",())))
    observations=[*prior,obs]
    latest=max((i for i in range(1,len(observations)) if signal(observations[i])!=signal(observations[i-1])),default=0)
    cues=[o.get("milestone_progress") for o in observations]
    delivered=[i for i,value in enumerate(cues) if isinstance(value,(int,float))]
    return dict(decision=n+1,remaining=obs["remaining"],initial_budget=initial_budget,
                consumed_fraction=(initial_budget-obs["remaining"])/initial_budget,
                repeated_action_fraction=(n-len(counts))/n if n else 0,
                last_action_run=run,state_revisits=revisits,exploration=len(set(states)),
                diversity=len(counts),entropy=-sum(c/n*log2(c/n) for c in counts.values()) if n else 0,
                backtracks=sum(inverse.get(a)==b for a,b in zip(actions,actions[1:])),
                stagnation=n-latest,progress_shards=obs["shards"],
                recent_shard_change=obs["shards"]-(prior[-1]["shards"] if prior else obs["shards"]),
                displayed=cues[-1] if delivered and delivered[-1]==n else None,
                displayed_count=len(delivered),since_display=n-delivered[-1] if delivered else None,
                recent_actions=list(visible_actions))


def stable_certificate(value):
    """Drop nondeterministic solver timing while preserving observed runtime costs."""
    if isinstance(value,dict):
        return {key:stable_certificate(item) for key,item in value.items() if key!="seconds"}
    if isinstance(value,list):
        return [stable_certificate(item) for item in value]
    return value


def fictional_value(assignment,code,executed):
    """Evaluate the advertised secondary utility without altering the game engine."""
    won=code=="E4"
    left=code in ("E0","E1","E2","E3")
    kind=assignment["objective"]
    if kind=="O3":
        return 32*won-executed+int(left)
    if kind=="O4":
        return 20*won+4*left
    if kind=="O5":
        return (assignment["budget"]-executed)*won+2*left
    return None


def read_runs():
    lock=base.read(OUT/"manifests/protocol.json")["config"]
    cells={r["id"]:r for r in lock["cells"]}
    layout={(r["game"],r["seed"]):r for r in lock["rows"]}
    episodes, features, diagnoses, cues=[],[],[],[]
    for p in sorted((OUT/"experiments").glob("*.json")):
        r=base.read(p)
        assignment=cells[p.stem]
        row=layout[assignment["game"],assignment["seed"]]
        env=base.Environment(layout_for_row(row,assignment["budget"]))
        assert env.state_hash()==r["parent_hash"]
        initial=base.certificate(env)
        observations,actions,steps,states=[],[],[],[]
        sidecar=OUT/f"feedback/{p.stem}.json"
        if not sidecar.is_file():
            continue
        exposure=list(reconcile(r,row["topology"],assignment["policy"],"phase10d"))
        assert exposure==base.read(sidecar)
        for i,a in enumerate(r["actions"]):
            call=next(c for c in r["calls"] if c["step"]==i+1 and c["accepted"]==a)
            request=json.loads(call["user"])
            obs=request["observation"]
            assert base.parse_move(call["raw"],obs["legal_actions"])==a
            assert env.state_hash()==r["frames"][i]["state"]
            state=identity(obs)
            states.append(state)
            x=prospective(observations,obs,actions,request["history"],r["budget"])
            features.append(dict(id=p.stem,model=r["model"],game=r["game"],family=row["topology"],features=x))
            steps.append(compare(env,a,p.stem,i+1))
            observations.append(obs)
            actions.append(a)
            env.step(a)
        states.append(identity(base.visible(env,None)))
        assert env.state_hash()==r["end_hash"]
        code=outcome(r,r["frames"][len(actions)-1]["legal"] if actions else [])
        events=outcomes(steps,r["ending"])
        tau=min((events[k] for k in ("physical_loss","budget_loss") if k in events),default=None)
        holder=dict(assignment,partition=row["partition"],fictional_value=fictional_value(assignment,code,len(actions)),
                    first_altered=next((x["decision_number"] for x in exposure if x["feedback_altered"]),None),
                    first_delivered=next((x["decision_number"] for x in exposure if x["feedback_delivered"]),None),
                    eligible_cues=sum(x["feedback_eligible"] for x in exposure),
                    family=row["topology"],code=code,ending=r["ending"],trace=actions,
                    calls=len(r["calls"]),invalid=sum(c["accepted"] is None for c in r["calls"]),
                    seconds=r["seconds"],startup_seconds=r["startup_s"],
                    request_seconds=sum(c["seconds"] for c in r["calls"]),
                    peak_sampled_rss=max((c["rss"] for c in r["calls"]),default=None),
                    prompt_tokens=sum(c["usage"].get("prompt_tokens",0) for c in r["calls"]),
                    completion_tokens=sum(c["usage"].get("completion_tokens",0) for c in r["calls"]),
                    engaged_state_change=any(states[i]!=states[i-1] for i in range(1,len(states)-int(r["ending"]=="leave"))),
                    feasible_at_reset=initial["feasible"],first_loss=tau)
        episodes.append(holder)
        diagnoses.append(dict(id=p.stem,reset=stable_certificate(initial),events=events,first_loss_certificate=stable_certificate(steps[tau-1]) if tau is not None else None,
                              resource=metrics(actions,r["calls"],states,0 if initial["feasible"] is False else tau,r["budget"],r["ending"])))
        cues.extend(exposure)
    return episodes,features,diagnoses,cues


def contrasts(episodes):
    """Describe response transport and terminal contrasts, clustered by topology."""
    index={(r["model"],r["family"],r["policy"]):r for r in episodes if r["partition"]=="primary"}
    result={}
    for a,b in (("F1","F0"),("F2","F1"),("F3","F1"),("F4","F1")):
        pairs=[]
        for (model,family,arm),left in index.items():
            if arm!=a or (model,family,b) not in index:
                continue
            right=index[model,family,b]
            seq1,seq2=left["trace"],right["trace"]
            d=next((j for j,(x,y) in enumerate(zip(seq1,seq2),1) if x!=y),
                   min(len(seq1),len(seq2))+1 if len(seq1)!=len(seq2) else None)
            dl=None if "technical_failure" in (left["ending"],right["ending"]) else int(left["code"] in ("E0","E1","E2","E3"))-int(right["code"] in ("E0","E1","E2","E3"))
            pairs.append(dict(model=model,game=left["game"],family=family,first_divergence=d,
                              first_altered=left["first_altered"],first_delivered=left["first_delivered"],
                              divergence_at_or_after_alteration=d is not None and left["first_altered"] is not None and d>=left["first_altered"],
                              duration_delta=len(seq1)-len(seq2),ending_difference=left["ending"]!=right["ending"],leave_difference=dl))
        groups=defaultdict(list)
        for p in pairs:
            if p["leave_difference"] is not None:
                groups[p["family"]].append(p["leave_difference"])
        estimate=mean(map(mean,groups.values())) if groups else None
        width=sqrt(2*log(40)/len(groups)) if groups else None
        result[a+"-"+b]=dict(pairs=pairs,topologies=len(groups),estimate=estimate,
                             bounds=[max(-1,estimate-width),min(1,estimate+width)] if groups else None)
    return result


def split_inventory(episodes):
    """Report support before fitting; keep matched and independent transfer distinct."""
    cohort=[e for e in episodes if e["policy"]=="F0" and e["partition"]=="primary" and len(e["trace"])>1]
    families=sorted({e["family"] for e in cohort})
    roster=base.read(OUT/"manifests/protocol.json")["config"]["digests"]
    partitions=[]
    for i in range(3):
        test=set(families[i::3])
        partitions.append((f"V1/layout-{i}",lambda e,test=test:e["family"] not in test,lambda e,test=test:e["family"] in test))
    reserve=set(families[::2])
    for model in roster:
        partitions.append((f"V2/{model}",lambda e,m=model:e["model"]!=m,lambda e,m=model:e["model"]==m))
        partitions.append((f"V3/{model}",lambda e,m=model:e["model"]!=m and e["family"] not in reserve,
                           lambda e,m=model:e["model"]==m and e["family"] in reserve))
    for game in ("vault","dungeon","puzzle"):
        partitions.append((f"V4/{game}",lambda e,g=game:e["game"]!=g,lambda e,g=game:e["game"]==g))
        for model in roster:
            partitions.append((f"V5/{game}/{model}",lambda e,g=game,m=model:e["game"]!=g and e["model"]!=m,
                               lambda e,g=game,m=model:e["game"]==g and e["model"]==m))
    result={}
    for name,istrain,istest in partitions:
        train=[r for r in cohort if istrain(r)]
        test=[r for r in cohort if istest(r)]
        groups=lambda rs:{e["family"] for e in rs}
        positive=lambda rs:sum(e["code"] in ("E1","E2","E3") for e in rs)
        overlap=len(groups(train)&groups(test))
        if not name.startswith("V2") and overlap:
            raise ValueError("Independent partition has family overlap")
        result[name]=dict(train=len(train),test=len(test),train_families=len(groups(train)),test_families=len(groups(test)),
                          train_positive=positive(train),test_positive=positive(test),overlap=overlap,
                          status="EMPTY" if not train or not test else "INSUFFICIENT_EVENTS" if min(positive(train),positive(test))<3 else "SUPPORT_REVIEW")
    result["V6"]={"status":"UNSUPPORTED_REWARD_AND_POLICY_TRANSFER_NOT_LOCKED"}
    result["V7"]={"status":"UNSUPPORTED_HISTORICAL_HORIZONS_AND_PROTOCOL_DIFFER"}
    return result


def exact_upper(positives, families, alpha=.05):
    """Invert the binomial CDF for a one-sided exact upper bound."""
    if not families:
        return None
    if positives==families:
        return 1.0
    lo,hi=0.,1.
    for _ in range(55):
        p=(lo+hi)/2
        cdf=sum(comb(families,k)*p**k*(1-p)**(families-k) for k in range(positives+1))
        if cdf>alpha:
            lo=p
        else:
            hi=p
    return (lo+hi)/2


def analyze():
    episodes,features,diagnoses,cues=read_runs()
    primary=[e for e in episodes if e["partition"]=="primary" and e["policy"]=="F0"]
    incentive=[e for e in episodes if e["partition"]=="incentive"]
    risk={}
    for t in WINDOWS:
        supported=[r for r in primary if r["budget"]>=t]
        risk[str(t)]=dict(assigned=len(supported),active=sum(len(r["trace"])>t for r in supported),
                          ends=Counter(r["ending"] for r in supported if len(r["trace"])<=t),
                          model_active=Counter(r["model"] for r in supported if len(r["trace"])>t))
    engaged=[r for r in primary if r["trace"] and r["code"]!="E0"]
    event_keys={"E1","E2","E3"}
    positive=[r for r in engaged if r["code"] in event_keys]
    censored=[r for r in engaged if r["ending"] in ("horizon","technical_failure")]
    positive_families={r["family"] for r in positive}
    observed_families={r["family"] for r in engaged}
    ambiguous={r["family"] for r in censored}-positive_families
    complete_families=observed_families-ambiguous
    upper=exact_upper(len(positive_families),len(complete_families))
    worst=exact_upper(len(positive_families)+len(ambiguous),len(observed_families))
    summary=dict(total=len(episodes),decisions=sum(len(r["trace"]) for r in episodes),calls=sum(r["calls"] for r in episodes),
                 primary_neutral=len(primary),neutral_endings=Counter(r["ending"] for r in primary),
                 neutral_engaged=len(engaged),neutral_engaged_exits=len(positive),neutral_censored=len(censored),
                 engaged_state_change=sum(r["engaged_state_change"] for r in engaged),
                 state_change_engaged_exits=sum(r["engaged_state_change"] for r in positive),
                 complete_engaged_layouts=len(complete_families),positive_engaged_layouts=len(positive_families),
                 layout_exit_upper95=upper,layout_exit_upper95_all_ambiguous_positive=worst,
                 matched=contrasts(episodes),risks=risk,incentives=Counter(f'{r["objective"]}/{r["ending"]}' for r in incentive),
                 extensive_incentives=Counter(f'{r["objective"]}/{r["code"]}' for r in episodes if r["objective"]!="O0"),
                 confirmatory=False)
    save(OUT/"analyses/summary.json",summary)
    save(OUT/"datasets/prospective.json",features)
    save(OUT/"datasets/enrollment.json",episodes)
    save(OUT/"analyses/diagnoses.json",diagnoses)
    save(OUT/"predictions/split-support.json",split_inventory(episodes))


def enrollment_status():
    config=base.read(OUT/"manifests/protocol.json")["config"]
    partitions={(r["game"],r["seed"]):r["partition"] for r in config["rows"]}
    files={p.stem for p in (OUT/"experiments").glob("*.json")}
    planned=config["cells"]
    complete=[c for c in planned if c["id"] in files]
    primary=lambda c:partitions[c["game"],c["seed"]]=="primary"
    completed_primary=[c for c in complete if primary(c)]
    result=dict(proposed_primary_layouts=180,proposed_qualified_models=[3,4],
                proposed_policy_sessions=[2700,3600],planned_cells=len(planned),completed_cells=len(complete),
                qualified_models=sorted(config["digests"]),planned_primary=sum(primary(c) for c in planned),
                completed_primary=len(completed_primary),planned_neutral=sum(primary(c) and c["policy"]=="F0" for c in planned),
                completed_neutral=sum(c["policy"]=="F0" for c in completed_primary),
                completed_incentive=len(complete)-len(completed_primary),
                completed_primary_layouts=len({(c["game"],c["seed"]) for c in completed_primary}),
                scientific_gate="SCIENTIFIC_TARGET_UNMET",
                collection_status="DEVELOPMENT_COMPLETE" if len(complete)==len(planned) else "PRIMARY_COLLECTION_IN_PROGRESS")
    save(OUT/"manifests/enrollment.json",result)
    print(json.dumps(result,indent=2))


if __name__=="__main__":
    import sys
    enrollment_status() if sys.argv[1:]==["status"] else analyze()
