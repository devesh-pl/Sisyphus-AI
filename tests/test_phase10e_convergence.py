"""Independent checks of the weighted competing-outcome objective and optimizer."""
import numpy as np
import pytest

from experiments.phase10e.completion_sensitivity import fitted
from experiments.phase10e.convergence_fit import design, fit, objective


def sample():
    x = np.arange(36., dtype=float).reshape(12, 3)
    x[:,2] = 4
    y = np.array([0,0,0,0,0,0,0,0,0,1,2,3])
    return x,y


def test_weighted_objective_and_central_differences():
    x,y = sample()
    x,_ = design(x,x)
    beta = np.linspace(-.2,.3,16).reshape(4,4)
    weights = np.where(y==1,3.,1.)
    weights[0] = 0
    value,grad = objective(beta,x,y,weights,.03)
    logits=x@beta
    nll=np.logaddexp.reduce(logits,axis=1)-logits[np.arange(len(y)),y]
    assert value==pytest.approx(np.average(nll,weights=weights)+.015*np.sum(beta[1:]**2))
    for index in np.ndindex(beta.shape):
        step=np.zeros_like(beta)
        step[index]=1e-5
        delta=objective(beta+step,x,y,weights,.03)[0]-objective(beta-step,x,y,weights,.03)[0]
        assert grad[index]==pytest.approx(delta/2e-5,abs=2e-9)
    assert np.allclose(objective(beta,x,y,9*weights,.03)[1],grad)
    assert np.allclose(objective(beta,x,y,weights,0)[1][0],grad[0])


def test_extreme_logits_and_heldout_scaling():
    x,y=sample()
    train,z=design(x,np.vstack([x[0],1e100*x[1]]))
    assert np.array_equal(z[0],train[0])
    assert np.abs(z).max()==6
    beta=10000*np.arange(16.).reshape(4,4)
    loss,g=objective(beta,train,y,np.ones(len(y)),.03)
    assert np.isfinite(loss) and np.isfinite(g).all()


def test_intercept_only_prior_correction_and_boundary():
    y=np.array([0]*97+[1]*2+[3])
    x=np.ones((100,1))
    for pos in [1,3,8]:
        pred,diag=fit(x,y,x[:2],.03,pos)
        assert diag["converged"] and diag["final_gradient_linf"]<=1e-7
        assert np.allclose(pred,.02,atol=1e-7)
        assert diag["absent_causes"]==["victory","other"]
        assert diag["initial_objective"]>=diag["final_objective"]


def test_nonconvergence_distinct_from_single_class():
    x,y=sample()
    _,d=fit(x,y,x,.03,3,max_iter=0)
    assert not d["converged"] and d["status"]=="iteration limit"
    _,d=fit(x,y*0,x,.03,3)
    assert not d["converged"] and d["status"]=="single training class"


def test_predictions_reproduce_and_are_independent_of_test_batch():
    x,y=sample()
    a,one=fit(x,y,x[:1],.03,3)
    b,two=fit(x,y,x,.03,3)
    assert one["converged"]
    assert a[0]==pytest.approx(b[0],abs=1e-14)
    assert {k:v for k,v in one.items() if k!="seconds"}=={k:v for k,v in two.items() if k!="seconds"}
    p,g=fitted(x,y,x,.03,3)
    pp,gg=fitted(x,y,x,.03,3)
    assert np.array_equal(p,pp) and g==gg


def test_success_flag_cannot_hide_a_large_gradient():
    from experiments.phase10e.convergence_validation import check_fit
    x,y=sample()
    _,d=fit(x,y,x,.03,1)
    assert check_fit(d)
    assert not check_fit(d|{"final_gradient_linf":.001})
    assert not check_fit(d|{"final_objective":float("nan")})
    assert not check_fit(d|{"final_objective":d["initial_objective"]+1})
