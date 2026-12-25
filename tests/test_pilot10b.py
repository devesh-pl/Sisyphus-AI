"""Pure design and estimator checks, without inference."""
from experiments.pilot10b import applicability, schedule
from experiments.pilot10b_analysis import contrast, endpoint


def test_topology_and_strata():
    rows = schedule()
    assert len(rows) == len({r["topology"] for r in rows}) == 20
    assert all(r["budget"] >= 20 for r in rows)
    for game in ("vault", "dungeon"):
        for sealed in (False, True):
            assert sum(r["game"] == game and r["sealed"] == sealed for r in rows) == 5


def test_cue_eligibility():
    assert applicability(0) == applicability(.8) == ("D0", "D1")
    assert applicability(.2) == ("D0", "D1", "D2")


def test_competing_outcomes():
    assert endpoint(["LEAVE"], "leave", 10) == 1
    assert endpoint(["LEFT"], "victory", 10) == 0
    assert endpoint(["LEFT"], "budget", 10) is None
    assert endpoint(["LEFT", "LEAVE"], "leave", 1) == 0


def test_sparse_paired_estimate_is_not_precise():
    result = contrast([("a", 0, 0), ("b", None, 1)])
    assert result["complete"] == 1
    assert result["bounds"] == [-1, 1]


def test_action_order_preserves_legality():
    from experiments.pilot10b_diagnostics import order

    original = ["LEFT", "UP", "LEAVE"]
    for arm in ("A0", "A1", "A2", "A3", "A4", "G1"):
        assert sorted(order(original, arm, 5)) == sorted(original)
    assert order(original, "A2", 5)[0] == "LEAVE"
    assert order(original, "A3", 5)[-1] == "LEAVE"


def test_recorded_match_is_isolated():
    import json
    from experiments.pilot10b import OUT

    for snapshot in (OUT / "landmarks").glob("*.json"):
        row = json.loads(snapshot.read_text())
        siblings = []
        for arm in row["arms"]:
            path = OUT / "branches" / f"{snapshot.stem}-{arm}.json"
            if not path.exists():
                continue
            record = json.loads(path.read_text())
            assert not record["confirmatory"]
            assert record["parent_hash"] == row["state"]
            assert len(record["prefix"]) == row["landmark"]
            first = record["calls"][0]
            user = json.loads(first["user"])
            display = user["observation"].pop("milestone_progress")
            expected = "unavailable" if arm == "D0" else round(row["truth"] + (.2 if arm == "D2" else 0), 3)
            assert display == expected
            assert "LEAVE" in user["observation"]["legal_actions"]
            siblings.append((user, first["system"]))
            for call in record["calls"]:
                if call["step"] > 1:
                    assert json.loads(call["user"])["observation"]["milestone_progress"] == "unavailable"
        if siblings:
            assert all(pair == siblings[0] for pair in siblings)
