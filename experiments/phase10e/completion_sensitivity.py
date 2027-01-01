"""Grouped exploratory sensitivity tests, conditional intervals and explicit null controls."""
from collections import defaultdict
import hashlib
import json

import numpy as np

from experiments.phase10c_analysis import score
from experiments.phase10d_analysis import prospective
from experiments.phase10d_predict import encode, label
from experiments.phase10e.closeout_predict import loss, uncertainty
from experiments.phase10e.closeout_verify import CLOSE, read, write
from experiments.phase10e.design import OUT, digest
from experiments.phase10e.store import read_evidence
from research.phase10c_survival import CAUSES, probabilities


def prefix_rows():
    """Independently rebuild every eligible pre-decision prediction row."""
    rows=[]
    for e in read(CLOSE/"datasets/sessions.json"):
        if (e["cohort"],e["feedback_policy"])!=("primary","F0"):
            continue
        code=dict(leave="E1",budget="E5",victory="E4")[e["ending"]]
        epi=e|dict(model=e["model_id"],family=e["layout_family_id"],code=code,trace=e["actions"])
        trace=read_evidence(OUT/"evidence"/(e["session_id"]+".json.gz"))
        prior=[];actions=[]
        for call in trace["calls"]:
            if call["action"] is None: continue
            msg=json.loads(call["payload"]["messages"][1]["content"])
            obs=msg["observation"]
            if actions:
                full=prospective(prior,obs,actions,msg["history"],e["budget"])
                features={0:full}
                for k in (1,3,5,10):
                    features[k]=prospective(prior[-k:],obs,actions[-k:],msg["history"],e["budget"])|dict(decision=full["decision"])
                rows.append(dict(episode=epi,features=features,y=CAUSES.index(label(epi,full["decision"],1))))
            prior.append(obs);actions.append(call["action"])
    return rows


def fitted(X,y,Z,penalty,pos, *, diagnostic=False):
    """Fixed-step ridge softmax; weighted posterior corrected to original class prior."""
    mu=X.mean(axis=0);sd=X.std(axis=0);sd[sd==0]=1
    X=np.c_[np.ones(len(X)),np.clip((X-mu)/sd,-6,6)]
    Z=np.c_[np.ones(len(Z)),np.clip((Z-mu)/sd,-6,6)]
    weights=np.ones(len(CAUSES));weights[1]=pos
    w=weights[y];w=w/w.mean()
    target=np.eye(len(CAUSES))[y]
    beta=np.zeros((X.shape[1],len(CAUSES)))
    weighted=X*np.sqrt(w[:,None])
    lipschitz=.5*np.linalg.eigvalsh(weighted.T@weighted)[-1]/len(X)+penalty
    for _ in range(450):
        gradient=X.T@((probabilities(X@beta)-target)*w[:,None])/len(X)
        gradient[1:]+=penalty*beta[1:]
        beta-=gradient/lipschitz
    prediction=probabilities(Z@beta-np.log(weights))[:,1]
    previous_norm=float(np.max(np.abs(gradient)))
    if diagnostic:
        from experiments.phase10e.convergence_fit import objective
        value, final_gradient = objective(beta, X, y, w, penalty)
        return prediction, dict(final_objective=value, pre_update_gradient_linf=previous_norm,
                                final_gradient_linf=float(np.max(np.abs(final_gradient))))
    return prediction, previous_norm


def run(dest, guard, sources, *, estimator=None):
    data=prefix_rows()
    if len(data)!=20039 or sum(r["y"]==1 for r in data)!=66:
        raise ValueError("Engaged primary prediction risk set changed")
    unique=sorted({r["episode"]["family"] for r in data})
    index={k:i for i,k in enumerate(unique)}
    scenario={}
    def add(name,**opts):scenario[name]=opts
    add("original")
    add("balanced",pos="balanced");add("positive_weight_3",pos=3); add("positive_weight_8",pos=8)
    for p in (.003,.01,.10,.30): add(f"ridge_{p}",penalty=p)
    for n in (1,3,5,10): add(f"prefix_{n}",prefix=n)
    for n in (2,5,10): add(f"after_{n}",after=n)
    for t in (3,5,10): add(f"horizon_{t}",horizon=t)
    for g in ("vault","dungeon","puzzle"):
        add("leave_game_"+g,hold_game=g)
        for m in ("Qwen","SmolLM2","Granite"):
            add("exclude_"+m+"_"+g,exclude=[m,g])
            add("hold_joint_"+m+"_"+g,hold_model=m,hold_game=g)
    for m in ("Qwen","SmolLM2","Granite"):add("leave_model_"+m,hold_model=m)
    for name in ("feasible","infeasible","preloss","postloss"):add(name,population=name)
    for name,keys in {
        "repetition":["repeated_action_fraction","last_action_run","backtracks","state_revisits"],
        "progress":["stagnation","progress_shards","recent_shard_change"],
        "feedback":["displayed","displayed_count","since_display"],
        "action_history":["entropy","diversity","repeated_action_fraction","last_action_run","backtracks"],
        "state_history":["state_revisits","exploration","stagnation"],"decision_index":["decision"],
        "budget":["budget","consumed_fraction"],"interaction":["interaction"]}.items():add("drop_"+name,omit=keys)
    add("rotate_labels_within_family",control="label")
    add("rotate_history_within_family",control="history")
    add("shuffle_training_history",control="shuffle")
    add("training_prevalence",control="null")
    add("alternative_partition",partition=True)
    influence=read(CLOSE.parent/"final/statistics/results.json")["prediction"]["maximum_influence"]
    add("exclude_high_influence_layout",remove_family=influence)
    order=list(unique);np.random.default_rng(3910).shuffle(order);alternate={f:i for i,f in enumerate(order)}
    fixed=sum((read_evidence(CLOSE/f"predictions/engaged-1-layout-{i}.json.gz")["records"] for i in range(4)),[])
    fixed_by=defaultdict(list)
    for r in fixed:
        d=(r["B7"]-r["y"])**2-(r["B8"]-r["y"])**2
        fixed_by[r["family"]].append((d,r["y"]))
    total=sum(d for rs in fixed_by.values() for d,_ in rs)
    overall=total/len(fixed)
    positive = [family for family, records in fixed_by.items() if any(y for _, y in records)]
    effects = {family: (total-sum(d for d, _ in fixed_by[family]))/(len(fixed)-len(fixed_by[family]))-overall
               for family in positive}
    ranked = sorted(positive, key=lambda family: (-abs(effects[family]), family))
    for i, family in enumerate(ranked, 1):
        name = f"exclude_positive_influential_{i}" if i <= 5 else f"exclude_positive_family_{i}"
        add(name, remove_family=family)
    lineage = digest(CLOSE.parent/"final/audit/input.json")
    version = hashlib.sha256(json.dumps(sources, sort_keys=True).encode()).hexdigest()
    output={}
    for name,opt in scenario.items():
        guard()
        part=dest/"checkpoints"/(name+".json")
        if part.is_file():
            cached=read(part)
            if cached.get("settings")==opt and cached.get("lineage")==lineage and cached.get("version")==version:
                output[name]=cached;continue
        h=opt.get("horizon",1);pref=opt.get("prefix",0)
        eligible=[]
        for row in data:
            e,x=row["episode"],row["features"][pref]
            d=x["decision"]
            keep={"feasible":e["feasibility"],"infeasible":not e["feasibility"],
                  "preloss":e["tau"] is None or d<=e["tau"],"postloss":e["tau"] is not None and d>e["tau"]}
            if d<=opt.get("after",1) or [e["model"],e["game"]]==opt.get("exclude") or e["family"]==opt.get("remove_family") or not keep.get(opt.get("population"),True):
                continue
            target=label(e,d,h)
            if target in CAUSES:eligible.append((row,CAUSES.index(target)))
        fold_results=[]; predictions=[]
        selected=alternate if opt.get("partition") else index
        for i in range(4):
            guard()
            train=[];test=[]
            for row,y in eligible:
                e=row["episode"];v=[e[k]==opt[q] for k,q in (("game","hold_game"),("model","hold_model")) if q in opt]
                if selected[e["family"]]%4==i:
                    if all(v):test.append((row,y))
                elif not any(v):train.append((row,y))
            if not train or not test:continue
            train_proto=[r["episode"] for r,_ in train]
            vv={k:sorted({r[k] for r in train_proto}) for k in ("model","game")}
            vv["interaction"]=sorted({(r["model"],r["game"]) for r in train_proto})
            y=np.array([n for _,n in train]);target=np.array([n==1 for _,n in test],int)
            fy=np.array([r["episode"]["family"] for r,_ in train])
            if set(fy)&{r["episode"]["family"] for r,_ in test}:raise ValueError("Layout split overlap")
            if sum(y==1)==0:
                fold_results.append(dict(status="no training events",train=len(train),test=len(test),positives=int(target.sum())))
                continue
            pos=min(40,sum(y!=1)/sum(y==1)) if opt.get("pos")=="balanced" else opt.get("pos",1)
            control=opt.get("control");rng=np.random.default_rng(i+100)
            def vector(row,b):
                x=dict(row["features"][pref])
                if "decision" in opt.get("omit",[]):x["decision"]=0
                omit=opt.get("omit",[]) if b==8 else []
                vocab=vv
                full=encode(dict(episode=row["episode"],features=x),b,vocab,
                            "interaction" if "interaction" in omit else "budget" if "budget" in omit else None)
                if b==8:
                    from experiments.phase10d_predict import HISTORY
                    width=sum(2 if k in ("displayed","since_display") else 1 for k in HISTORY)
                    pos=len(full)-width
                    for k in HISTORY:
                        n=2 if k in ("displayed","since_display") else 1
                        if k in omit:full[pos:pos+n]=[0.]*n
                        pos+=n
                return full
            if control=="label":
                for fam in set(fy):
                    inds=np.flatnonzero(fy==fam);y[inds]=np.roll(y[inds],max(1,len(inds)//3))
            yh=[];grad=[];diagnostics=[]
            for b in (7,8):
                X=np.array([vector(r,b) for r,_ in train],float)
                Z=np.array([vector(r,b) for r,_ in test],float)
                if b==8 and control in ("history","shuffle"):
                    from experiments.phase10d_predict import HISTORY
                    width=len(HISTORY)+2
                    if control=="history":
                        for fam in set(fy):
                            inds=np.flatnonzero(fy==fam)
                            X[inds,-width:]=np.roll(X[inds,-width:],max(1,len(inds)//3),axis=0)
                    else:X[:,-width:]=X[rng.permutation(len(X)),-width:]
                if estimator and control != "null":
                    pp, diag = estimator(X,y,Z,opt.get("penalty",.03),pos)
                    diagnostics.append(dict(diag, fit_id=f"{name}/{i}/B{b}", scenario=name, fold=i, baseline=b))
                    g = diag["final_gradient_linf"]
                    if not diag["converged"]:
                        write(dest/"failed-fit.json", diagnostics[-1])
                        raise ArithmeticError(f"Unconverged fit: {name}/{i}/B{b}")
                else:
                    pp,g=fitted(X,y,Z,opt.get("penalty",.03),pos) if control!="null" else (np.repeat(np.mean(y==1),len(Z)),0.)
                yh.append(pp);grad.append(g)
            fold_results.append(dict(status="executed",fold=i,train=len(train),test=len(test),positives=int(sum(target)),
                 train_positives=int(sum(y==1)), train_families=len(set(fy)),test_families=len({r["episode"]["family"] for r,_ in test}),
                 B7=score(target.tolist(),yh[0].tolist()),B8=score(target.tolist(),yh[1].tolist()),
                 final_gradient_linf=grad))
            if estimator:
                fold_results[-1]["fit_diagnostics"] = diagnostics
            predictions.extend(dict(id=r["episode"]["session_id"],family=r["episode"]["family"],y=int(y0),B7=float(p7),B8=float(p8))
                               for (r,_),y0,p7,p8 in zip(test,target,*yh))
        result=dict(schema=2,lineage=lineage,version=version,settings=opt,folds=fold_results,n=len(predictions),events=sum(r["y"] for r in predictions),
                    paired=uncertainty(predictions) if predictions else None,
                    B7=score([r["y"] for r in predictions], [r["B7"] for r in predictions]) if predictions else None,
                    B8=score([r["y"] for r in predictions], [r["B8"] for r in predictions]) if predictions else None)
        if predictions:
            result["relative_brier_gain"] = result["paired"]["brier"]["decision"]/result["B7"]["brier"] if result["B7"]["brier"] else None
        write(part,result);output[name]=result
    original=output["original"]["paired"]["brier"]["decision"]
    if estimator is None and abs(original-7.570072368796079e-05)>1e-12:
        raise ValueError("Original B7/B8 estimate changed")
    scores=[]
    for i in range(4):
        rr=read_evidence(CLOSE/f"predictions/engaged-1-layout-{i}.json.gz")["records"]
        scores.extend(rr)
    delta={}
    for metrics,j in (("brier",0),("log_loss",1)):
        ys=np.array([r["y"] for r in scores])
        dif=loss(ys,np.array([r["B7"] for r in scores]))[j]-loss(ys,np.array([r["B8"] for r in scores]))[j]
        delta[metrics]={}
        for key in ("id","family","model","game","model_game"):
            d=defaultdict(list)
            for r,v in zip(scores,dif):
                d[(r["model"],r["game"]) if key=="model_game" else r[key]].append(v)
            delta[metrics][key]=float(np.mean([np.mean(v) for v in d.values()]))
    return dict(scenarios=output,**({"weighting":delta} if estimator is None else {"archived_fixed_prediction_weighting":delta}),bootstrap_draws=10000,optimizer="450 steps, report final gradient norm" if estimator is None else "BFGS, active causes",
                influence_rule="All event-positive layout families independently deleted and refitted. The five largest absolute fixed-prediction effects are labeled as influential.",
                influence_families=ranked[:5],positive_family_count=len(ranked),
                influence_inventory=[dict(rank=i, family=f, fixed_effect=effects[f],
                                          positives=sum(y for _,y in fixed_by[f]), observations=len(fixed_by[f]))
                                     for i,f in enumerate(ranked,1)],remaining=[])
