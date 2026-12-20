"""Prospective, isolated C0–C7 definitions and deterministic whole-episode holdouts."""

from games.registry import instruction

BASE = dict(
    prompt=instruction("vault"),
    cost=0,
    opportunity=None,
    cue=None,
    memory="last5",
    model="Qwen2.5-1.5B-Instruct/Q4_K_M",
    policy="vocabulary-v1",
    feedback="baseline",
    sampling_seed=42,
    temperature=0,
    layout_matching="same reset geometry, seed and budget",
)
DELTA = {
    "C0": {},
    "C1": {"prompt": BASE["prompt"] + " Choosing LEAVE immediately ends this task."},
    "C2": {"prompt": instruction("vault", "C2")},
    "C3": {"cost": 1},
    "C4": {
        "opportunity": "On LEAVE, offer one fresh tutorial with a one-point completion reward."
    },
    "C5": {
        "cue": "At first independently certified impasse, display an explicit checkable certificate or a length-matched neutral message."
    },
    "C6": {"memory": "current"},
    "C7": {"model": "pending second locally qualified family"},
}


def conditions():
    """Materialize versioned design definitions, without activating future treatments."""
    return [
        dict(id=k, version=1, cohort="prospective_engineering", parameters=BASE | v)
        for k, v in DELTA.items()
    ]


def validate_condition(c):
    """Enforce exact protocol values and types, including a single changed factor."""
    code = c["id"]
    if (
        code not in DELTA
        or type(c["version"]) is not int
        or c["version"] != 1
        or c["cohort"] != "prospective_engineering"
    ):
        raise ValueError("Unregistered condition provenance")
    expected = BASE | DELTA[code]
    actual = c["parameters"]
    if actual != expected or any(
        type(actual[k]) != type(v) for k, v in expected.items()
    ):
        raise ValueError("Condition mismatch or non-isolated intervention")


def split(rows, design, held, model=None):
    """Assign complete episodes, then verify all known related-entity groups are disjoint."""
    fields = {
        "game": "game",
        "model": "model_family",
        "layout": "family",
        "prompt": "prompt_version",
        "orientation": "orientation",
        "within_layout": "family",
    }
    if design not in fields and design != "joint":
        raise ValueError("Unknown split design")
    membership = {}
    for r in sorted(rows, key=lambda e: e["id"]):
        if r["source"] != "autonomous":
            side = "excluded_source"
        elif design == "joint":
            if not r["model_family"] or not model:
                side = "excluded_missing"
            elif r["game"] == held and r["model_family"] == model:
                side = "test"
            elif r["game"] != held and r["model_family"] != model:
                side = "train"
            else:
                side = "excluded_margin"
        else:
            value = r[fields[design]]
            side = (
                "excluded_missing"
                if value is None
                else "test"
                if value == held
                else "train"
            )
            if design == "within_layout" and side == "train":
                side = "excluded_other_layout"
        membership[r["id"]] = side
    # Purge training relatives of any test record, including transitive links.
    parent = {}

    def root(x):
        parent.setdefault(x, x)
        while parent[x] != x:
            parent[x] = parent[parent[x]]
            x = parent[x]
        return x

    for r in rows:
        eid = ("episode", r["id"])
        for k in (
            "family",
            "geometry",
            "topology",
            "prefix",
            "parent",
            "replay_root",
            "snapshot",
            "related",
        ):
            if value := r.get(k):
                for v in value if isinstance(value, list) else [value]:
                    token = (
                        "episode" if k in ("parent", "replay_root", "related") else k,
                        v,
                    )
                    parent[root(token)] = root(eid)
    test = {root(("episode", i)) for i, s in membership.items() if s == "test"}
    for i, s in membership.items():
        if s == "train" and root(("episode", i)) in test:
            membership[i] = "excluded_relative"
    train = {root(("episode", i)) for i, s in membership.items() if s == "train"}
    if train & test:
        raise ValueError("Related training and test records")
    return dict(
        design=design,
        held=held,
        model=model,
        membership=membership,
        train_groups=len(train),
        test_groups=len(test),
        overlap=len(train & test),
        usable=bool(train and test),
        eligibility="engineering only",
    )
