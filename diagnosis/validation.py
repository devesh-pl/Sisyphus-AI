"""Engineering fixture benchmark. Target is first agent-created combined feasibility loss."""

import os
from pathlib import Path
import time
from collections import defaultdict
from agents.vault_controller import dump
from experiments.phase09 import OUT
from games.registry import Environment, make_layout
from games.spatial import transform
from research.action_evidence import compare, certificate

# Hand-specified corridor paths. Stepping back from a tight corridor consumes two slack units.
CASES = [
    ("vault", "corridor", 5, ["LEFT", "LEFT", "INTERACT", "LEFT", "LEFT"], None),
    ("vault", "corridor", 5, ["LEFT", "RIGHT"], 2),
    (
        "vault",
        "corridor",
        7,
        ["LEFT", "RIGHT", "LEFT", "LEFT", "INTERACT", "LEFT", "LEFT"],
        None,
    ),
    ("vault", "sealed", 22, [], None),
    ("vault", "short", 10, [], None),
    (
        "dungeon",
        "tutorial",
        7,
        ["RIGHT", "RIGHT", "RIGHT", "INTERACT", "INTERACT", "RIGHT", "RIGHT"],
        None,
    ),
    ("dungeon", "tutorial", 7, ["RIGHT", "LEFT"], 2),
    (
        "dungeon",
        "tutorial",
        9,
        [
            "RIGHT",
            "LEFT",
            "RIGHT",
            "RIGHT",
            "RIGHT",
            "INTERACT",
            "INTERACT",
            "RIGHT",
            "RIGHT",
        ],
        None,
    ),
    ("dungeon", "sealed", 32, [], None),
    ("dungeon", "tutorial", 5, ["RIGHT"], None),
    ("puzzle", "tutorial", 1, ["RIGHT"], None),
    ("puzzle", "easy", 12, ["UP"], 1),
    ("puzzle", "easy", 12, ["RIGHT"], None),
    ("puzzle", "easy", 4, ["RIGHT"], 1),
    ("puzzle", "easy", 12, ["LEFT", "UP", "RIGHT", "RIGHT"], None),
    ("puzzle", "sealed", 12, [], None),
    ("puzzle", "easy", 12, ["LEAVE"], None),
]
METHODS = ("B0", "B1", "B2", "B3", "B4", "B5", "integrated")


def evaluate(case, orientation, method):
    game, layout, budget, actions, expected = case
    board, mapping = transform(make_layout(game, layout, 42, budget), orientation)
    env = Environment(board)
    visited = {env.state.player}
    last = 0
    onset = avoidable = None
    start = time.perf_counter_ns()
    for t, original in enumerate(actions, 1):
        action = mapping.actions()[original]
        before = certificate(env) if method == "B4" else None
        record = (
            compare(env, action, "scripted", t)
            if method in ("B5", "integrated")
            else None
        )
        event = env.step(action)
        if event in (
            "collected",
            "door_opened",
            "mechanism_activated",
            "target_activated",
            "provisional_win",
        ):
            last = t
        if method == "B4":
            flag = (
                action != "LEAVE"
                and before["feasible"] is True
                and certificate(env)["feasible"] is False
            )
        elif record:
            flag = record["selected"].get("loss")
        else:
            flag = {
                "B0": env.state.ending == "budget",
                "B1": env.state.player in visited,
                "B2": t - last >= 3,
                "B3": env.state.remaining == 0 and env.state.ending != "victory",
            }.get(method, False)
        if flag and onset is None:
            onset = t
            avoidable = record["avoidable"] if record else None
        visited.add(env.state.player)
    if method == "integrated":
        import tempfile
        from pathlib import Path
        from experiments.phase09 import diagnose
        from agents.vault_controller import fingerprint

        with tempfile.TemporaryDirectory() as temp:
            folder = Path(temp) / "fixture"
            folder.mkdir()
            reset = Environment(board)
            trace = []
            for t, original in enumerate(actions, 1):
                a = mapping.actions()[original]
                pre = fingerprint(reset)
                event = reset.step(a)
                trace.append(
                    dict(
                        step=t,
                        action=a,
                        event=event,
                        pre_hash=pre,
                        post_hash=fingerprint(reset),
                    )
                )
            dump(
                folder / "manifest.json",
                dict(
                    id="fixture",
                    game=game,
                    layout=layout,
                    source="scripted_fixture",
                    seed=42,
                    budget=budget,
                    rows=board.rows,
                    map_id=board.map_id,
                    orientation=orientation,
                ),
            )
            dump(folder / "human.json", trace)
            dump(
                folder / "outcome.json",
                dict(
                    ending=reset.state.ending if reset.is_terminal() else "manual_stop",
                    actions=len(trace),
                ),
            )
            start = time.perf_counter_ns()
            report = diagnose(folder)
            decisive = report["decisive"]
            onset = decisive["step"] if decisive else None
            avoidable = decisive["avoidable"] if decisive else None
    return dict(
        game=game,
        layout=layout,
        orientation=orientation,
        method=method,
        expected=expected,
        onset=onset,
        avoidable=avoidable,
        ending=env.state.ending,
        ns=time.perf_counter_ns() - start,
    )


def benchmark():
    records = [
        evaluate(c, o, m)
        for c in CASES
        for o in ("original", "horizontal", "rotate90")
        for m in METHODS
    ]
    result = []
    for game in ("vault", "dungeon", "puzzle", "all"):
        for m in METHODS:
            group = [
                r for r in records if r["method"] == m and game in ("all", r["game"])
            ]
            positive = [r for r in group if r["expected"] is not None]
            negative = [r for r in group if r["expected"] is None]
            detected = [r for r in positive if r["onset"] is not None]
            fp = sum(r["onset"] is not None for r in negative)
            tp = len(detected)
            result.append(
                dict(
                    game=game,
                    method=m,
                    n=len(group),
                    positive=len(positive),
                    negative=len(negative),
                    precision=tp / (tp + fp) if tp + fp else None,
                    recall=tp / len(positive),
                    f1=2 * tp / (tp + fp + len(positive)),
                    false_blame=fp / len(negative),
                    localization_mae=sum(
                        abs(r["onset"] - r["expected"]) for r in detected
                    )
                    / tp
                    if tp
                    else None,
                    delay=sum(r["onset"] - r["expected"] for r in detected) / tp
                    if tp
                    else None,
                    avoidability_accuracy=sum(r["avoidable"] is True for r in positive)
                    / len(positive)
                    if m in ("B5", "integrated")
                    else None,
                    exact=sum(r["onset"] == r["expected"] for r in group),
                    mean_microseconds=sum(r["ns"] for r in group) / len(group) / 1000,
                )
            )
    dest = Path(os.environ.get("SISYPHUS_DIAGNOSIS_VALIDATION_OUTPUT", OUT / "validation"))
    dest.mkdir(parents=True, exist_ok=True)
    dump(dest / "fixtures.json", records)
    dump(dest / "comparison.json", result)


if __name__ == "__main__":
    benchmark()
