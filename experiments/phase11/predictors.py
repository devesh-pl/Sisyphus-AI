"""Prepare outcome-blind candidate regressions from archived neutral Phase 10E play."""
from pathlib import Path

import numpy as np

from experiments.phase10e.closeout_verify import CLOSE, read, write
from experiments.phase10e.design import digest
from experiments.phase11.estimands import prospective_expenditure
from experiments.phase11.planning import MANDATORY_MODELS, OUT
from experiments.phase11.layouts import GAMES

VARIANTS = ("constant","budget","model","game","model_game","structural","history")


def features(model, game, budget, prefix, variant, models, games):
    """Encode the same four-action public prefix regardless of future trajectory."""
    if len(prefix) != 4:
        raise ValueError("Expected exactly the first four accepted actions")
    values = [1.]
    if variant in ("budget","structural","history"):
        values.append((budget-4)/128)
    if variant in ("model","model_game","structural","history"):
        values.extend(float(model==level) for level in models)
    if variant in ("game","model_game","structural","history"):
        values.extend(float(game==level) for level in games)
    if variant=="history":
        values.extend((float(len(set(prefix))),
                       float(sum(a==b for a,b in zip(prefix,prefix[1:])))))
    return values


def ridge(x, y):
    """Solve mean squared error plus unit coefficient penalty in sum-of-loss units."""
    penalty=np.eye(x.shape[1])
    penalty[0,0]=0
    normal=x.T@x+penalty
    response=x.T@y
    coefficient=np.linalg.solve(normal,response)
    residual=float(np.linalg.norm((normal@coefficient-response)/len(x),ord=np.inf))
    if not np.isfinite(coefficient).all() or residual > 1e-9:
        raise ArithmeticError("Invalid least-squares solution")
    return dict(coefficients=coefficient.tolist(),normal_equation_residual_linf=residual)


def develop():
    sessions_path=CLOSE/"datasets/sessions.json"
    neutral=[r for r in read(sessions_path) if r["cohort"]=="primary" and r["feedback_policy"]=="F0"]
    if len(neutral)!=540 or len({r["session_id"] for r in neutral})!=len(neutral):
        raise ValueError("Incomplete archived neutral development population")
    groups={}
    for held_model in (None,*MANDATORY_MODELS):
        for held_game in (None,*GAMES):
            rows=[r for r in neutral if r["model_id"]!=held_model and r["game"]!=held_game
                  and len(r["actions"])>=5]
            models=[m for m in MANDATORY_MODELS if m != held_model]
            games=[g for g in GAMES if g != held_game]
            y=np.array([prospective_expenditure(r["actions"],r["tau"]) for r in rows],float)
            if not len(y):
                raise ValueError("Empty historical training group")
            fits={}
            for variant in VARIANTS:
                x=np.array([features(r["model_id"],r["game"],r["budget"],r["actions"][:4],
                                     variant,models,games) for r in rows])
                fits[variant]=ridge(x,y)
            groups[f"{held_model or 'all'}/{held_game or 'all'}"]=dict(rows=len(y),zero=int(np.sum(y==0)),
                    models=models,games=games,families=len({r["layout_family_id"] for r in rows}),fits=fits)
    write(OUT/"planning/expenditure-predictor-candidates.json",dict(
        status="DRAFT_DO_NOT_ENROLL",training_sha256=digest(sessions_path),source_sha256=digest(Path(__file__)),
        units="accepted gameplay actions", landmark=5, training="Phase 10E primary F0, reached decision five",
        unknown_category="all zeros in training vocabulary",
        inference_bounds="clip to [0, remaining opportunities]", regressions=groups))
    print(sum(len(g["fits"]) for g in groups.values()),"draft historical expenditure fits")


if __name__=="__main__":
    develop()
