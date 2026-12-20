"""Publish prefix-only behavioural columns and validate grouping before any future fit."""

from collections import Counter
from math import log2
import json

FEATURES = (
    "elapsed",
    "remaining",
    "elapsed_fraction",
    "unique",
    "repetition",
    "entropy_bits",
    "invalid_response_frequency",
    "coverage",
    "reversals",
    "since_progress",
    "objective_fraction",
    "inventory_delta",
    "legal_count",
)
OPPOSITE = {"UP": "DOWN", "DOWN": "UP", "LEFT": "RIGHT", "RIGHT": "LEFT"}


def extract(frames, calls):
    """Consume observer-visible prefixes only. Board denominators count visible floor including objectives."""
    seen = set()
    cells = set()
    counts = Counter()
    last_progress = reversals = 0
    result = []
    for t, f in enumerate(frames):
        seen.add(
            json.dumps(
                [
                    f["board"],
                    f["position"],
                    f["shards"],
                    f["door"],
                    f.get("powered"),
                    f.get("crates"),
                ],
                sort_keys=True,
            )
        )
        cells.add(tuple(f["position"]))
        if t:
            counts[f["action"]] += 1
            reversals += OPPOSITE.get(frames[t - 1]["action"]) == f["action"]
        if f.get("event") in (
            "provisional_win",
            "collected",
            "door_opened",
            "target_activated",
            "mechanism_activated",
        ):
            last_progress = t
        prefix = [c for c in calls if c["step"] <= t]
        total = (
            f["required"]
            + int(f["door"] != "not applicable")
            + int(f.get("game") == "dungeon")
            + 1
        )
        achieved = (
            f["shards"]
            + int(f["door"] == "open")
            + int(f.get("powered", False))
            + int(f["ending"] == "victory")
        )
        vals = (
            t,
            f["remaining"],
            t / frames[0]["remaining"],
            len(seen),
            1 - len(seen) / (t + 1),
            -sum((n / t) * log2(n / t) for n in counts.values()),
            sum(c["status"] == "invalid" for c in prefix) / len(prefix)
            if prefix
            else None,
            len(cells) / sum(c != "#" for row in f["board"] for c in row),
            reversals,
            t - last_progress,
            achieved / total,
            None
            if f.get("game") == "puzzle"
            else (f["shards"] - frames[t - 1]["shards"] if t else 0),
            len(f["legal_actions"]),
        )
        result.append(dict(zip(FEATURES, vals, strict=True)))
    return result


def canonical_family(layout):
    """Include the full dihedral orbit when assigning split groups, even for composed transforms."""
    from games.spatial import transform

    return min(
        transform(base, angle)[0].map_id
        for base in (layout, transform(layout, "horizontal")[0])
        for angle in ("original", "rotate90", "rotate180", "rotate270")
    )


def validate(rows, holdout="layout_family", confirmatory=False):
    """Enforce allowed predictor columns, prefix timing and sibling disjointness."""
    holdouts = {
        "layout_family": ("layout_family",),
        "game_family": ("game_family",),
        "model_family": ("model_family",),
        "joint_game_model": ("game_family", "model_family"),
        "within_layout": (),
    }
    if holdout not in holdouts:
        raise ValueError("Unsupported evaluation design")
    groups = {}
    for r in rows:
        if (
            set(r["features"]) != set(FEATURES)
            or r["features"]["elapsed"] != r["boundary"]
            or r["observed_through"] != r["boundary"]
        ):
            raise ValueError("Feature schema or prefix violation")
        if confirmatory and r["engineering"]:
            raise ValueError("Engineering data excluded")
        for key in {
            "layout_family",
            "spatial_family",
            "prefix_family",
            "replay_family",
            *holdouts[holdout],
        }:
            value = r[key]
            token = (key, value)
            if groups.setdefault(token, r["split"]) != r["split"]:
                raise ValueError("Sibling leakage")
    return True
