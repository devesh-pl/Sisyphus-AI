"""Historical objective and prospective feature isolation tests."""
import json

import numpy as np

from experiments.phase10d_predict import HISTORY
from experiments.phase10e.convergence_fit import fit as historical_fit
from experiments.phase11.withdrawal import fit, forecast


def test_same_historical_softmax_objective():
    rng=np.random.default_rng(11)
    raw=rng.normal(size=(120,4))
    y=np.array([0]*65+[1]*20+[2]*15+[3]*20)
    model=fit(raw,y)
    old,diag=historical_fit(raw,y,raw,.03,1.)
    assert diag["converged"] and model["residual_linf"]<=1e-7
    assert abs(diag["final_objective"]-model["objective"])<1e-11
    assert np.allclose(model["mean"],raw.mean(axis=0))
    x=np.column_stack((np.ones(len(raw)),np.clip((raw-model["mean"])/model["scale"],-6,6)))
    from research.phase10c_survival import probabilities
    assert np.max(np.abs(old-probabilities(x@np.asarray(model["coefficients"]))[:,1]))<2e-6


def test_future_and_hidden_fields_do_not_change_predictions():
    view={"episode":{"model":"Qwen","game":"vault"},
          "features":dict(decision=5,initial_budget=16,remaining=12)}
    view["features"].update({k:.1 for k in HISTORY})
    vocab=dict(model=["Qwen"],game=["vault"],interaction=[("Qwen","vault")])
    from experiments.phase10d_predict import encode
    width=len(encode(view,8,vocab))
    rng=np.random.default_rng(82)
    center=np.asarray(encode(view,8,vocab),float)
    model=fit(center + rng.normal(size=(40,width)),np.array([0,1,2,3]*10))
    expected=forecast(view,8,vocab,model)
    published=json.loads(json.dumps(vocab))
    mutated={"episode":view["episode"] | dict(tau=55,actions=["LEAVE"],ending="leave",n=1),
             "features":view["features"] | dict(future_move="LEFT",label="victory",hidden_solver_distance=1000)}
    assert expected==forecast(mutated,8,published,model)
    changed={"episode":view["episode"],"features":view["features"]|dict(remaining=11)}
    assert expected!=forecast(changed,8,published,model)
