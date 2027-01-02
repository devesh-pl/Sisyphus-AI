"""Independently specified Phase 11 boundary examples."""
import pytest

from experiments.phase11.estimands import (
    budget_loss_can_recover,
    normalized_branch_expenditure,
    prospective_expenditure,
)


@pytest.mark.parametrize("loss,expected", [(0,3), (4,3), (5,2), (7,0), (None,0)])
def test_fifth_decision_uses_only_future_postloss_gameplay(loss, expected):
    assert prospective_expenditure(["RIGHT"]*7+["LEAVE"],loss)==expected


def test_horizon_counts_assigned_opportunities():
    assert normalized_branch_expenditure(["RIGHT","LEAVE"])==1/16
    assert normalized_branch_expenditure(["LEAVE"])==0
    with pytest.raises(ValueError):
        normalized_branch_expenditure(["LEAVE","RIGHT"])


def test_unobserved_landmark_and_malformed_loss():
    with pytest.raises(ValueError):
        prospective_expenditure(["LEAVE"],0)
    with pytest.raises(ValueError):
        prospective_expenditure(["RIGHT"]*5,6)


def test_unit_cost_and_mechanics_counterexample():
    assert budget_loss_can_recover(10,9,9) is False
    with pytest.raises(ValueError):
        budget_loss_can_recover(10,2,9)


def test_held_out_identity_does_not_add_a_category():
    from experiments.phase11.predictors import features
    prefix=["RIGHT","RIGHT","LEFT","RIGHT"]
    assert features("Qwen","vault",16,prefix,"model",["Granite"],["vault"]) == [1,0]
    assert features("Granite","dungeon",16,prefix,"game",["Granite"],["vault"]) == [1,0]
    assert features("Qwen","vault",16,prefix,"history",[],[])[-2:] == [2,1]


def test_expenditure_ridge_leaves_the_intercept_unpenalized():
    import numpy as np
    from experiments.phase11.predictors import ridge
    fit = ridge(np.ones((4,1)), np.array([0,0,2,6]))
    assert fit["coefficients"] == [2]
    assert fit["normal_equation_residual_linf"] == 0


@pytest.mark.parametrize("game,name", [("vault","corridor"),("dungeon","tutorial"),("puzzle","tutorial")])
def test_engine_reference_matches_known_technical_fixtures(game,name):
    from games.registry import Environment, make_layout
    from experiments.phase11.solver_reference import distance_from_engine
    from research.action_evidence import certificate
    layout=make_layout(game,name,42)
    env=Environment(layout)
    reference=certificate(env)
    assert reference["physical"]=="REACHABLE"
    assert distance_from_engine(layout,env.state)==reference["distance"]
    with pytest.raises(TimeoutError):
        distance_from_engine(layout,env.state,node_limit=0)
