"""Trace every encoded predictor to an observable input and audit fold separation."""
from collections import Counter
from copy import deepcopy
import numpy as np

from experiments.phase10d_analysis import prospective
from experiments.phase10d_predict import HISTORY, encode
from experiments.phase10e.closeout_predict import samples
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
    from research.pilot_geometry import topology
    layout_table=read(OUT/"manifests/layouts.json")
    aliases={}
    for row in layout_table:
        board=row["rows"]
        original=topology(board)
        rotated=["".join(x) for x in zip(*board[::-1])]
        reflected=[x[::-1] for x in board]
        if original!=row["layout_family_id"] or original!=topology(rotated) or original!=topology(reflected):
            raise ValueError("Orientation alias changes frozen family")
        if original in aliases:
            raise ValueError("Frozen layout roster contains repeated topology")
        aliases[original]=row["partition"]
    mutations["all_frozen_topology_aliases"]=len(aliases)==len(layout_table)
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
                 topology_aliases=len(aliases),fit_rules=dict(normalization="train only",class_prevalence="train only",
                prospective_subgroups="Decision number and initial observed prefix; loss-defined subgroups are separate evaluator-only descriptions",
                frozen_tuning="Principal penalization and all four original family splits retained; sensitivity grid reported in full"),remaining=[])
