"""Seal reusable historical next-decision competing-event parameters for Phase 11 review."""
from pathlib import Path
import time

import numpy as np

from experiments.phase10d_predict import HISTORY, encode
from experiments.phase10e.closeout_verify import CLOSE, read, write
from experiments.phase10e.completion_sensitivity import prefix_rows
from experiments.phase10e.convergence_fit import objective
from experiments.phase10e.design import digest
from experiments.phase11.planning import MANDATORY_MODELS, OUT, authorization
from experiments.phase11.layouts import GAMES
from research.phase10c_survival import CAUSES, probabilities

BASELINES = (1, 2, 4, 7, 8)
PENALTY = .03


def fit(raw, labels, guard=lambda: None):
    """Minimize the historical objective by Newton descent with backtracking.

    Fix one intercept to zero to remove the common-intercept null direction.
    Keep every coefficient for each observed cause and add the same ridge
    penalty to all nonintercept coefficients as the Phase 10E fit.
    """
    mu = raw.mean(axis=0)
    scale = raw.std(axis=0)
    scale[scale == 0] = 1
    x = np.column_stack((np.ones(len(raw)), np.clip((raw-mu)/scale, -6, 6)))
    active, y = np.unique(labels, return_inverse=True)
    if len(active) < 2 or 1 not in active:
        raise ValueError("Withdrawal has no adequate competing-event support")
    n, width = x.shape
    k = len(active)
    b = np.zeros((width,k))
    keep = np.arange(b.size)[1:]
    weights = np.ones(n)
    for iteration in range(80):
        guard()
        value, gradient = objective(b,x,y,weights,PENALTY)
        residual = float(np.abs(gradient).max())
        if residual <= 1e-7:
            return dict(mean=mu.tolist(),scale=scale.tolist(),coefficients=b.tolist(),
                        active_causes=[CAUSES[i] for i in active], objective=value,
                        residual_linf=residual, iterations=iteration,
                        calibration="Identity correction; unit class weights")
        p = probabilities(x@b)
        hessian = np.empty((width,k,width,k))
        for i in range(k):
            for j in range(k):
                w = p[:,i]*((i==j)-p[:,j])
                hessian[:,i,:,j] = (x.T*w)@x/n
        matrix = hessian.reshape(b.size,b.size)
        diag = np.arange(k,b.size)
        matrix[diag,diag] += PENALTY
        direction = np.zeros(b.size)
        direction[keep] = np.linalg.solve(matrix[np.ix_(keep,keep)],gradient.ravel()[keep])
        direction = direction.reshape(b.shape)
        slope = float(np.sum(direction*gradient))
        step = 1.
        while step > 1e-10:
            proposal = b-step*direction
            if objective(proposal,x,y,weights,PENALTY)[0] <= value-1e-4*step*slope:
                b = proposal
                break
            step /= 2
        else:
            raise ArithmeticError("Softmax line search failed")
    raise ArithmeticError("Softmax did not reach the frozen residual tolerance")


def forecast(row, variant, vocab, model):
    """Use the training vocabulary and transform without updating fit state."""
    categories = vocab | {"interaction":[tuple(level) for level in vocab["interaction"]]}
    x = np.asarray(encode(row,variant,categories),float)
    z = np.r_[1.,np.clip((x-model["mean"])/model["scale"],-6,6)]
    p = probabilities(z@np.asarray(model["coefficients"]))
    return dict(zip(model["active_causes"],p.tolist()))


def develop():
    grant = authorization()
    def guard():
        if not grant["start"] <= time.time() < grant["deadline"]:
            raise InterruptedError("Phase 11 development deadline")
    guard()
    rows = prefix_rows()
    if len(rows)!=20039 or sum(r["y"]==1 for r in rows)!=66:
        raise ValueError("Historical engaged risk set differs")
    groups = {}
    for held_model in (None,*MANDATORY_MODELS):
        for held_game in (None,*GAMES):
            subset = [r for r in rows if r["episode"]["model"]!=held_model and r["episode"]["game"]!=held_game]
            support = {r["episode"]["family"] for r in subset if r["y"]==1}
            vocab = dict(model=sorted({r["episode"]["model"] for r in subset}),
                         game=sorted({r["episode"]["game"] for r in subset}),
                         interaction=sorted({(r["episode"]["model"],r["episode"]["game"]) for r in subset}))
            group = dict(training_sessions=sorted({r["episode"]["session_id"] for r in subset}),
                         families=len({r["episode"]["family"] for r in subset}),events=sum(r["y"]==1 for r in subset),
                         positive_families=len(support), observations=len(subset), vocab=vocab)
            if len(support)>=3:
                y=np.array([r["y"] for r in subset])
                group["fits"] = {str(i):fit(np.array([encode(dict(episode=r["episode"],features=r["features"][0]),i,vocab)
                      for r in subset],float),y,guard) for i in BASELINES}
            else:
                group["status"]="INSUFFICIENT_POSITIVE_FAMILIES"
            groups[f"{held_model or 'all'}/{held_game or 'all'}"]=group
    write(OUT/"planning/withdrawal-predictor-candidates.json",dict(
        status="DRAFT_DO_NOT_ENROLL",training_sha256=digest(CLOSE/"datasets/sessions.json"),
        source_sha256=digest(Path(__file__)), risk_set="Neutral natural engaged; next accepted action, horizon one",
        penalty=PENALTY, baseline_ids=list(BASELINES), history=list(HISTORY),groups=groups))
    print(sum(len(g.get("fits",{})) for g in groups.values()),"converged withdrawal fits")


if __name__=="__main__":
    develop()
