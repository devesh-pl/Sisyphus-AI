"""Deterministic float64 optimization of the historical weighted ridge softmax."""
import time

import numpy as np

from research.phase10c_survival import CAUSES, probabilities


def design(train, test):
    """Freeze centering, population standard deviations and clipping at training time."""
    mean = train.mean(axis=0)
    scale = train.std(axis=0)
    scale[scale == 0] = 1
    def transform(x):
        return np.column_stack((np.ones(len(x)), np.clip((x - mean) / scale, -6, 6)))
    return transform(train), transform(test)


def objective(beta, x, y, w, penalty):
    """Evaluate mean normalized weighted NLL plus ridge on non-intercept rows."""
    z = x @ beta
    z -= z.max(axis=1, keepdims=True)
    ex = np.exp(z)
    denom = ex.sum(axis=1)
    rows = np.arange(len(y))
    loss = (w @ (np.log(denom) - z[rows, y])) / w.sum()
    p = ex / denom[:, None]
    p[rows, y] -= 1
    grad = x.T @ (p * (w / w.sum())[:, None])
    grad[1:] += penalty * beta[1:]
    return float(loss + .5 * penalty * np.sum(beta[1:] ** 2)), grad


def fit(train, y, test, penalty, pos, max_iter=300, guard=lambda: None):
    """BFGS with Armijo backtracking; unobserved causes have limiting mass zero."""
    started = time.monotonic()
    if pos <= 0 or penalty <= 0 or len(y) != len(train) or not len(y):
        raise ValueError("Invalid weights, ridge coefficient or training sample")
    x, z = design(train, test)
    active, target = np.unique(y, return_inverse=True)
    weights = np.where(active == 1, pos, 1.)
    b = np.zeros((x.shape[1], len(active)))
    def evaluate(theta):
        return objective(theta, x, target, weights[target], penalty)
    value, grad = evaluate(b)
    initial, initial_grad = value, float(np.abs(grad).max())
    evaluations = 1
    iterations = 0
    status = "iteration limit"
    inv = np.eye(b.size)
    while iterations < max_iter and np.abs(grad).max() > 1e-7:
        guard()
        g = grad.ravel()
        direction = -inv @ g
        slope = g @ direction
        if slope >= 0:
            inv = np.eye(b.size)
            direction, slope = -g, -(g @ g)
        step = 1.
        while step >= 2.**-40:
            delta = step * direction
            candidate = b + delta.reshape(b.shape)
            updated, next_grad = evaluate(candidate)
            evaluations += 1
            if np.isfinite(updated) and updated <= value + 1e-4 * step * slope:
                break
            step *= .5
        else:
            status = "line search failed"
            break
        change = (next_grad - grad).ravel()
        curvature = delta @ change
        if curvature > np.finfo(float).eps * np.linalg.norm(delta) * np.linalg.norm(change):
            hd = inv @ change
            inv += ((curvature + change @ hd) / curvature**2 * np.outer(delta, delta)
                    - (np.outer(hd, delta) + np.outer(delta, hd)) / curvature)
        b, value, grad = candidate, updated, next_grad
        iterations += 1
    value, grad = evaluate(b)
    residual = float(np.abs(grad).max())
    converged = len(active) > 1 and residual <= 1e-7
    if converged:
        status = "gradient tolerance met"
    if len(active) == 1:
        status = "single training class"
    leave = np.flatnonzero(active == 1)
    pred = probabilities(z @ b - np.log(weights))[:, leave[0]] if len(leave) else np.zeros(len(z))
    return pred, dict(initial_objective=initial, final_objective=value,
        initial_gradient_linf=initial_grad, final_gradient_linf=residual, iterations=iterations,
        function_evaluations=evaluations+1, status=status, converged=bool(converged),
        active_causes=[CAUSES[i] for i in active], absent_causes=[c for i,c in enumerate(CAUSES) if i not in active],
        seconds=time.monotonic()-started, tolerance=1e-7)
