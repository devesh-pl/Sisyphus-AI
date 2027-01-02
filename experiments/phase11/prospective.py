"""Read-only prediction on the public Phase 11 decision boundary."""
import numpy as np

from experiments.phase10d_analysis import prospective
from experiments.phase11.predictors import features
from experiments.phase11.withdrawal import forecast


def evaluate(cell, step, prior, current, actions, expenditure, withdrawal):
    """Evaluate main and applicable transfer fits before the current action."""
    if cell.cohort!="A" or step==1:
        return None
    if len(prior)!=step-1 or len(actions)!=step-1:
        raise ValueError("Only accepted history preceding the prediction is permitted")
    game=current["game"]
    initial=current["remaining"]+step-1
    encoded=prospective(prior,current,actions,[],initial)
    row=dict(episode=dict(model=cell.model,game=game),features=encoded)
    group_keys=("all/all",f"{cell.model}/all",f"all/{game}",f"{cell.model}/{game}")
    predictions={}
    for group in group_keys:
        models=withdrawal["groups"][group]
        fits=models.get("fits",{})
        predictions[group]=dict(withdrawal={b:forecast(row,int(b),models["vocab"],fit) for b,fit in fits.items()})
        if step!=5:
            continue
        fit_group=expenditure["regressions"][group]
        costs={}
        for variant,fit in fit_group["fits"].items():
            values=features(cell.model,game,initial,actions,variant,fit_group["models"],fit_group["games"])
            prediction=float(np.asarray(values)@np.asarray(fit["coefficients"]))
            if not np.isfinite(prediction):
                raise ArithmeticError("Nonfinite prospective expenditure")
            costs[variant]=min(current["remaining"],max(0.,prediction))
        predictions[group]["expenditure"]=costs
    return predictions
