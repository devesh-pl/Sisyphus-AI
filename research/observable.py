"""Prefix-only observable matrix. Keys and future outcomes never enter its payload."""

from collections import Counter
from research.features import FEATURES, extract

ACTIONS = ("UP", "DOWN", "LEFT", "RIGHT", "INTERACT", "LEAVE")
WINDOWS = (1, 3, 5, 10, "all")
ALLOW = (
    tuple(k for k in FEATURES if k != "invalid_response_frequency")
    + (
        "inventory",
        "previous_action",
        "repeat_run",
        "visible_history_length",
        "inventory_delta_missing",
        "previous_action_missing",
        "history_length_missing",
    )
    + tuple(f"count_{a.lower()}_{w}" for w in WINDOWS for a in ACTIONS)
)


def observable(frames, prompts):
    """Use only prefixes through t. History length comes from the currently displayed prompt."""
    result, history = [], []
    for t, (f, base) in enumerate(zip(frames, extract(frames, []), strict=True)):
        del base["invalid_response_frequency"]
        if t:
            history.append(f["action"])
        streak = 0
        for action in reversed(history):
            if action != history[-1]:
                break
            streak += 1
        length = len(prompts[t]["history"]) if t < len(prompts) else None
        base.update(
            inventory=f["shards"],
            previous_action=f["action"],
            repeat_run=streak,
            visible_history_length=length,
            inventory_delta_missing=base["inventory_delta"] is None,
            previous_action_missing=not history,
            history_length_missing=length is None,
        )
        for w in WINDOWS:
            counts = Counter(history if w == "all" else history[-w:])
            base.update({f"count_{a.lower()}_{w}": counts[a] for a in ACTIONS})
        validate(base)
        result.append(base)
    return result


def validate(row):
    """Reject injected, omitted or renamed columns at the export boundary."""
    if set(row) != set(ALLOW):
        raise ValueError("Observable allowlist mismatch")
