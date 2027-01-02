"""Known-answer checks for the offline results analysis."""
import math

from experiments.phase11.analysis import gains, incidence, paired, predictions, summarize


def test_matched_contrast_is_neutral_minus_truthful():
    rows=[{"family":"a","arm":"N","cost":1.},
          {"family":"a","arm":"T","cost":.5},
          {"family":"b","arm":"N","cost":.25},
          {"family":"b","arm":"T","cost":.5}]
    sample=paired(rows,"N","T",lambda r:r["cost"])
    assert sample==[("a",.5),("b",-.25)]
    result=summarize(sample,(-1,1),dict(alpha=.025,seed=110235,draws=50000),.1)
    assert result["estimate"]==.125
    assert result["interval"][0]<0<result["interval"][1]


def test_terminal_prior_actions_and_zero_target_remain_distinct():
    row={"family":"a","actions":["RIGHT"]*4+["LEAVE"],"ending":"leave","future":0,"forecasts":[
        [4,{"all/all":{"withdrawal":{"7":{"leave":.1},"8":{"leave":.2}}}}],
        [5,{"all/all":{"withdrawal":{"7":{"leave":.3},"8":{"leave":.6}},
          "expenditure":{"structural":2,"history":1}}}]]}
    expenditure,withdrawal=predictions([row])
    assert expenditure["structural"]==[("a",0,2)]
    assert [v[1] for v in withdrawal["7"]]==[0,1]
    cost,decision=gains(expenditure,withdrawal)
    assert cost==[("a",1)]
    assert math.isclose(decision[-1][1],.33)


def test_cumulative_incidence_uses_competing_risk_denominator():
    outcomes=incidence([{"actions":["LEAVE"],"ending":"leave"},
                        {"actions":["RIGHT","INTERACT"],"ending":"victory"},
                        {"actions":["LEFT","LEFT","LEFT"],"ending":"budget"}])
    assert outcomes[-1]["risk"]==1
    assert outcomes[-1]["survival"]==0
    assert math.isclose(sum(outcomes[-1]["cif"].values()),1.)
    assert all(math.isclose(x,1/3) for x in outcomes[-1]["cif"].values())
