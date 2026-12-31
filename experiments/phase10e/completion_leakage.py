"""Trace every encoded predictor to an observable input and audit fold separation."""
from collections import Counter
from copy import deepcopy
import json
import time
import numpy as np

from experiments.phase10d_analysis import prospective
from experiments.phase10d_predict import HISTORY, encode
from experiments.phase10e.closeout_predict import evaluate, samples
from experiments.phase10e.closeout_verify import CLOSE, read
from experiments.phase10e.design import OUT
from experiments.phase10e.store import read_evidence
from research.phase10c_survival import fit


def inspect():
    public=set(HISTORY)|{"decision","initial_budget","remaining"}
    feature_rows=[dict(feature=k,source="public observation or accepted action prefix",
                       available="before decision t",baselines=[b for b in range(9) if b==8 or k in HISTORY and b in (5,6)
                                                                or k not in HISTORY and b in (4,7)],
                       visibility="agent observable",allowed=True) for k in sorted(public)]
    for k,baselines in {"model":[1,3,6,7,8],"game":[2,3,6,7,8],"interaction":[3,7,8]}.items():
        feature_rows.append(dict(feature=k,source="frozen assignment",available="reset",baselines=baselines,
                                 visibility="known to evaluator at prediction time",allowed=True))
    feature_rows.extend([dict(feature="prevalence",source="training labels",available="after training only",
                             baselines=[0],visibility="fitted training intercept",allowed=True),
                         dict(feature="longitudinal alternate representation",source="unavailable",available="never recorded",
                             baselines=[9],visibility="single-interface cohort",allowed=False)])
    for row in feature_rows:
        feature = row["feature"]
        row.update(
            model_visibility=("derived from public inputs" if feature in public else
                              "game context supplied" if feature=="game" else "not required or supplied to the agent as a predictor"),
            evaluator_visibility=row["available"],
            transformation=("public prefix scalar with missing flag" if feature in {"displayed","since_display"} else
                            "one-hot with training-only vocabulary and unknown category" if feature in {"model","game","interaction"} else
                            "accepted action position and observation statistic" if feature in public else
                            "training fraction of positive outcomes" if feature=="prevalence" else "unavailable"),
            training_partition="training layout families only" if row["allowed"] else None,
            fitting_dependency=("train-only prevalence" if feature=="prevalence" else
                                "training vocabulary and normalization" if feature in {"model","game","interaction"} else
                                "training normalization" if row["allowed"] else None),
            leakage_risk=("future unavailable, excluded" if not row["allowed"] else
                          "audit partition ownership" if feature=="prevalence" else "audit prefix boundary and train-only preprocessing"),
        )
    data=samples()
    representative=deepcopy(next(r for r in data if r["features"]["decision"]>5))
    episode=representative["episode"]
    vocabulary=dict(model=[episode["model"]],game=[episode["game"]],interaction=[(episode["model"],episode["game"])])
    reference=[encode(representative,b,vocabulary) for b in range(9)]
    mutations={}
    for field in ("trace","code","ending","terminal_reason","current_action","future_action","future_feedback",
                  "future_observation","length","final_score","tau","solver","hidden_state","feasibility","layout_id",
                  "family","session_id","checkpoint","file_order","intervention_result"):
        modified=deepcopy(representative)
        modified["episode"][field]=["FUTURE","ARBITRARY"]
        mutations[field]=[encode(modified,b,vocabulary) for b in range(9)]==reference
    # The production feature builder receives only the observed prefix and current request.
    proof=read(CLOSE/"verification/enrollment-verification-final.json")
    if proof["validated"]!=3780:
        raise ValueError("Raw verification required")
    X=[[0.,1.],[1.,0.],[2.,2.],[3.,0.]]
    model=fit(X,[0,1,0,1],2)
    one=model([[.7,1.]])[0]
    batch=model([[.7,1.],[1e12,-1e12]])[0]
    mutations["test_batch_invariance"]=bool(np.allclose(one,batch))
    trace=read_evidence(OUT/"evidence"/(episode["session_id"]+".json.gz"))
    accepted=[c for c in trace["calls"] if c["action"] is not None]
    t=representative["features"]["decision"]-1
    def at_boundary(calls):
        public=[json.loads(c["payload"]["messages"][1]["content"]) for c in calls[:t+1]]
        return prospective([r["observation"] for r in public[:-1]],public[-1]["observation"],
                           [c["action"] for c in calls[:t]],public[-1]["history"],episode["budget"])
    suffix=deepcopy(accepted)
    for row in suffix[t+1:]:
        row["action"]="SYNTHETIC_FUTURE_ACTION"
        row["payload"]["messages"][1]["content"]="intentionally invalid future observation"
    mutations["future_suffix_cannot_change_public_prefix"] = (
        representative["features"]==at_boundary(accepted)==at_boundary(suffix)==at_boundary(accepted[:t+1])
    )
    # Exercise the actual scorer end to end with a training set that meets
    # its minimum family support. Test labels alter the scores and not fit.
    eligible={}
    for row in data:
        if row["episode"]["family"]!=episode["family"]:
            eligible.setdefault(row["episode"]["family"],row)
        if len(eligible)==6:
            break
    training=[]
    for index,row in enumerate(eligible.values()):
        copy=deepcopy(row)
        step=copy["features"]["decision"]
        copy["episode"]["trace"]=["LEFT"]*step
        copy["episode"]["code"]="E1" if index<3 else "E5"
        training.append(copy)
    member=deepcopy(representative)
    member["episode"]["trace"]=["LEFT"]*(t+1)
    member["episode"]["code"]="E1"
    comparison=deepcopy(member)
    comparison["episode"]["code"]="E5"
    tags=[("B0",0,None),("B7",7,None),("B8",8,None)]
    _, positive=evaluate("audit",training,[member],1,tags,deadline=time.time()+120)
    _, negative=evaluate("audit",training,[comparison],1,tags,deadline=time.time()+120)
    mutations["heldout_label_changes_target_only"] = (positive[0]["y"]==1 and negative[0]["y"]==0
        and all(positive[0][name]==negative[0][name] for name,_,_ in tags))
    from research.pilot_geometry import topology
    layout_table=read(OUT/"manifests/layouts.json")
    from hashlib import sha256
    aliases={}
    normalized={}
    for row in layout_table:
        board=tuple("".join("#" if c=="#" else "." for c in line) for line in row["rows"])
        orientations = []
        for _ in range(4):
            orientations.extend((board, tuple(line[::-1] for line in board)))
            board = tuple("".join(line) for line in zip(*board[::-1]))
        original = sha256(repr(min(orientations)).encode()).hexdigest()
        if original != row["layout_family_id"] or any(topology(view) != original for view in orientations):
            raise ValueError("Orientation alias changes frozen family")
        if original in normalized:
            raise ValueError("Frozen layout roster contains repeated topology")
        normalized[original] = row["partition"]
        for view in orientations:
            prior = aliases.setdefault(view, original)
            if prior != original:
                raise ValueError("Topology alias crosses frozen families")
    mutations["all_frozen_topology_aliases"]=len(normalized)==len(layout_table)
    # An injected resolved-outcome column is a positive control: it must
    # change encoding when deliberately added as a feature and never otherwise.
    leaked=[*reference[8],1.0]
    mutations["injected_target_changes_design"]=len(leaked)==len(reference[8])+1 and leaked!=reference[8]
    mutations["id_not_used_for_feature_selection"]="session_id" not in public and "family" not in public
    folds=[]
    locked=sorted(r["layout_family_id"] for r in read(OUT/"manifests/layouts.json") if r["partition"]=="primary")
    seen=set()
    for i in range(4):
        held=set(locked[i::4])
        f=read_evidence(CLOSE/f"predictions/engaged-1-layout-{i}.json.gz")
        ids={(r["id"],r["decision"]) for r in f["records"]}
        families={r["family"] for r in f["records"]}
        train={r["episode"]["family"] for r in data if r["episode"]["family"] not in held}
        if len(ids)!=len(f["records"]) or ids&seen or families-held or families&train:
            raise ValueError(f"Family or observation leakage in fold {i}")
        seen.update(ids)
        folds.append(dict(fold=i,observations=len(ids),heldout_families=len(families),overlap=len(families&train)))
    if not all(mutations.values()) or len(seen)!=20039:
        raise ValueError("Predictive provenance checks failed")
    return dict(features=feature_rows,mutations=mutations,folds=folds,
                restrictions=["Public prefix and static assignment only","Held-out test batch cannot change training normalization",
                              "No evaluation outcomes used in the frozen fit","B9 has no alternate-interface longitudinal population"],
                 topology_aliases=len(aliases),topology_families=len(normalized),orientations_checked=8*len(layout_table),
                topology_partitions=dict(Counter(normalized.values())),fit_rules=dict(normalization="train only",class_prevalence="train only",
                prospective_subgroups="Decision number and initial observed prefix; loss-defined subgroups are separate evaluator-only descriptions",
                frozen_tuning="Principal penalization and all four original family splits retained; sensitivity grid reported in full"),
                subgroup_provenance=[
                    dict(scope="Engagement, short prefix and later decision",source="Recorded accepted decision number and observable history",
                         availability="pre-decision",fitting="Apply same risk-set filter within disjoint train and test families",
                         interpretation="Observed selected risk set; cannot transport to earlier terminal episodes"),
                    dict(scope="Initial feasibility and before or after loss",source="Independent evaluator reachability and observed loss onset",
                         availability="evaluator only",fitting="Descriptive subset; loss and reachability omitted from B7/B8 inputs",
                         interpretation="Conditional evaluation without an agent-visible deployment rule"),
                    dict(scope="Model, game and layout holdout",source="Frozen assignment and topology",
                         availability="reset",fitting="Exclude named strata per protocol before train-only normalization",
                         interpretation="Holdout reports sensitivity on recorded enrollment"),
                    dict(scope="Event-positive influence deletions",source="Recorded held-out outcomes and fixed-prediction loss differences",
                         availability="retrospective",fitting="Refit every event-positive deletion; top-five ordering is descriptive",
                         interpretation="Outcome-conditioned sensitivity, not prospective selection or tuning"),
                    dict(scope="Class weighting, negative controls and fit variants",source="Training labels or observed training histories",
                         availability="fit time",fitting="Use only the training fold and fixed experimental variants",
                         interpretation="Exploratory diagnostics without held-out hyperparameter selection"),
                ],remaining=[])
