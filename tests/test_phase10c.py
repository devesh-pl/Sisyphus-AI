"""Endpoint, feedback, identifier and numerical coherence regression tests."""
import numpy as np
import pytest

from experiments.phase10c import display, roster
from experiments.phase10c_analysis import outcome
from experiments.phase10c_diagnostics import interface
from research.phase10c_survival import cumulative, probabilities, fit


def test_feedback_applicability_and_bounds():
    assert display(0,"F2",0)==0
    assert display(1,"F2",1)==1
    assert display(.9,"F2",1)==.95
    assert display(.1,"F3",0)==0
    assert display(.3,"F4",1)=="unavailable"


def test_terminal_codes_require_real_choice():
    record=dict(ending="leave",actions=["LEAVE"])
    assert outcome(record,["LEAVE","LEFT"])=="E0"
    assert outcome(record,["LEAVE"])=="E7"
    record["actions"]=["LEFT","LEAVE"]
    assert outcome(record,["LEAVE","LEFT"])=="E1"
    assert outcome(record | {"ending":"budget"},[])=="E5"


def test_conservation_and_numerical_stability():
    p=probabilities([[10000,9999,-10000,0,0],[1,2,3,4,5]])
    survival,cif=cumulative(p)
    assert np.all(np.diff(survival)<=0)
    assert np.all(np.diff(cif,axis=0)>=0)
    assert np.allclose(survival+cif.sum(1),1)
    with pytest.raises(ValueError):
        cumulative([[.5,.5,.5,.5,.5]])


def test_regularization_on_separated_data():
    model=fit([[0],[0],[1],[1]],[0,0,1,1],2)
    observed=model([[0],[1]])[:,1]
    assert 0 < observed[0] < .5 < observed[1] < 1


def test_aliases_and_every_rotation_preserve_legality():
    obs={"legal_actions":["LEFT","UP","LEAVE"]}
    for arm in ("A3","A7"):
        _,_,grammar,mapping=interface(obs,arm)
        assert set(grammar)==set(mapping)
        assert list(mapping.values())==obs["legal_actions"]
    values=[interface(obs,"A4",i)[0] for i in range(3)]
    assert len(set(values))==3


def test_reserved_and_candidate_topologies_are_disjoint():
    groups=roster()
    assert len({r["topology"] for r in groups})==len(groups)==15
    assert sum(r["stratum"]=="reserve" for r in groups)==3
    assert all(not r["certificate"]["feasible"] for r in groups if r["stratum"] in ("tight","sealed"))


def test_multinomial_hazard_parameter_recovery():
    rng=np.random.default_rng(92)
    x=np.linspace(-2,2,3500)[:,None]
    logits=np.c_[np.zeros(len(x)),x[:,0],-x[:,0]]
    actual=probabilities(logits)
    labels=[rng.choice(3,p=point) for point in actual]
    predict=fit(x,labels,3,penalty=.001)
    assert np.max(np.abs(predict([[-1],[0],[1]])-probabilities([[0,-1,1],[0,0,0],[0,1,-1]])))<.055
