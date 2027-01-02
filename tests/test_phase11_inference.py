"""Known-answer confirmatory-analysis fixtures. No historical inference is rerun."""
import pytest

from experiments.phase11.inference import disclosure_bounds, family_interval, holm
from research.phase10c_survival import cumulative


def test_family_weighting_and_missingness_bounds():
    values=[("small",0.)]+[("large",1.)]*9
    result=family_interval(values,(-1.,1.))
    assert result["n"]==10 and result["families"]==2
    assert result["estimate"]==.5
    assert result["method"]=="bounded_hoeffding"
    assert disclosure_bounds(.75,None)==(-.25,.75)
    assert disclosure_bounds(None,.25)==(-.25,.75)
    assert disclosure_bounds(.75,.25)==(.5,.5)


def test_layout_bootstrap_and_degenerate_intervals():
    values=[(str(i),.2 if i%2 else -.2) for i in range(40)]
    first=family_interval(values,(-1,1),draws=5000)
    assert first==family_interval(list(reversed(values)),(-1,1),draws=5000)
    assert first["method"]=="paired_layout_percentile_bootstrap"
    assert first["interval"][0]<0<first["interval"][1]
    zero=family_interval([(str(i),0.) for i in range(40)],(-1,1))
    assert zero["interval"][0]<0<zero["interval"][1]


def test_holm_preserves_prespecified_family():
    assert holm([.01,.04,None,.03])==pytest.approx([.04,.09,None,.09])


def test_competing_terminal_outcomes_conserve_probability():
    survival,incidence=cumulative([[.5,.25,.125,.125,0.],[0.,0.,.5,.5,0.]])
    assert survival.tolist()==[1,.5,0.]
    assert incidence[-1].tolist()==[.25,.375,.375,0.]
    assert survival[-1]+sum(incidence[-1])==1.
