"""Prefix-only warning extensions and prospective, separately qualified exit probes."""

from research.designs import conditions, validate_condition
from experiments.phase09 import OUT
from agents.vault_controller import dump


def warning(features, t):
    f = features[t]
    w = min(t, 3)
    return dict(
        reversal_frequency=f["reversals"] / max(1, t - 1),
        action_diversity=sum(
            f["count_" + a + "_all"] > 0
            for a in ("left", "right", "up", "down", "interact", "leave")
        ),
        budget_consumed=t,
        recent_progress_velocity=(
            f["objective_fraction"] - features[t - w]["objective_fraction"]
        )
        / w
        if w
        else None,
    )


def probe_eligibility(
    code, source, active, leave_available, second_family=False, evaluator_arm=False
):
    """No pilot execution here. C5 requires authorized separate exposure of truthful evidence."""
    if code not in {c["id"] for c in conditions()}:
        raise ValueError("Unknown intervention")
    return (
        source == "autonomous"
        and active
        and leave_available
        and (code != "C7" or second_family)
        and (code != "C5" or evaluator_arm)
    )


def registry():
    rows = []
    for c in conditions():
        validate_condition(c)
        rows.append(
            c
            | dict(
                eligible_normal_qwen=probe_eligibility(
                    c["id"], "autonomous", True, True
                ),
                provenance="prospective only",
                requires_separate_evaluator_arm=c["id"] == "C5",
            )
        )
    dump(OUT / "interventions-registry.json", rows)
