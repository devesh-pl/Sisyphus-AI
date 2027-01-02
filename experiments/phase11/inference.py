"""Family-level Phase 11 statistical primitives with bounded missingness."""
from collections import defaultdict
import math

import numpy as np


def family_interval(records, bounds, *, alpha=.025, seed=110235, draws=50000):
    """Equal-family mean and two-sided layout-bootstrap or bounded interval.

    Records contain layout-family identifiers and paired decision contrasts.
    Callers define eligibility and record missing observations separately.
    """
    groups=defaultdict(list)
    lo,hi=bounds
    if not lo<hi or not 0<alpha<1:
        raise ValueError("Invalid inference support")
    for family,contrast in records:
        if not math.isfinite(contrast) or not lo<=contrast<=hi:
            raise ValueError("Paired contrast outside its declared support")
        groups[family].append(contrast)
    if not groups:
        return dict(n=0,families=0,estimate=None,interval=None,method="NOT_IDENTIFIABLE")
    averages=np.array([np.mean(groups[key]) for key in sorted(groups)])
    estimate=float(averages.mean())
    n=len(averages)
    if n<30 or np.ptp(averages)==0:
        radius=(hi-lo)*math.sqrt(math.log(2/alpha)/(2*n))
        interval=[max(lo,estimate-radius),min(hi,estimate+radius)]
        method="bounded_hoeffding"
    else:
        rng=np.random.default_rng(seed)
        means=np.concatenate([averages[rng.integers(0,n,(min(1000,draws-i),n))].mean(axis=1)
                              for i in range(0,draws,1000)])
        interval=np.quantile(means,[alpha/2,1-alpha/2]).tolist()
        method="paired_layout_percentile_bootstrap"
    return dict(n=sum(map(len,groups.values())),families=n,estimate=estimate,interval=interval,method=method)


def disclosure_bounds(neutral, truthful):
    """Bounds for one paired expenditure difference with incomplete branches."""
    for v in (neutral,truthful):
        if v is not None and not 0<=v<=1:
            raise ValueError("Normalized expenditure must be in [0,1]")
    low_neutral,high_neutral=(0.,1.) if neutral is None else (neutral,neutral)
    low_truthful,high_truthful=(0.,1.) if truthful is None else (truthful,truthful)
    return low_neutral-high_truthful,high_neutral-low_truthful


def holm(p_values):
    """Holm adjustment on the fixed comparison family, retaining unsupported entries."""
    valid=[(i,1. if value is None else float(value)) for i,value in enumerate(p_values)]
    if any(not 0<=v<=1 for _,v in valid):
        raise ValueError("Invalid p-value")
    adjusted=[None]*len(valid)
    running=0.
    for rank,(i,value) in enumerate(sorted(valid,key=lambda item:item[1])):
        running=max(running,min(1.,(len(valid)-rank)*value))
        if p_values[i] is not None:
            adjusted[i]=running
    return adjusted
