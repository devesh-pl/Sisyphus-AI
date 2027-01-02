"""Phase 11 game-only expenditure labels and matched-branch outcomes."""


def prospective_expenditure(actions, loss_boundary, *, landmark=5):
    """Count future gameplay actions whose pre-action boundary follows certified loss.

    The input is a replayed terminal trajectory. The loss index is the number
    of accepted actions through first certification. A certified reset loss
    has boundary zero. A trajectory with unknown feasibility is ineligible
    for this function until the caller resolves or accounts for missingness.
    """
    if not 1 <= landmark <= len(actions):
        raise ValueError("Trajectory did not reach the prediction landmark")
    if loss_boundary is None:
        return 0
    if not 0 <= loss_boundary <= len(actions):
        raise ValueError("Loss boundary falls outside the trajectory")
    return sum(action != "LEAVE" for action in actions[max(landmark-1, loss_boundary):])


def normalized_branch_expenditure(actions, *, opportunities=16):
    """Normalize by assigned opportunities, including those unused after a terminal event."""
    if opportunities <= 0 or len(actions) > opportunities or "LEAVE" in actions[:-1]:
        raise ValueError("Trajectory violates the assigned branch horizon")
    return sum(action != "LEAVE" for action in actions) / opportunities


def budget_loss_can_recover(before_distance, after_distance, remaining):
    """Check whether a legal single unit-cost edge can reverse certified budget loss."""
    if (remaining < 1 or min(before_distance, after_distance) < 0
            or before_distance > after_distance + 1 or before_distance <= remaining):
        raise ValueError("Inputs do not describe a finite unit-cost edge after budget loss")
    return after_distance <= remaining - 1
