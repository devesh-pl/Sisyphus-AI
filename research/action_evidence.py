"""Offline physical certificates and one-action alternatives for small research boards."""

from dataclasses import replace
from time import perf_counter

from games.registry import Environment
from solvers.vault_maze import solve as vault_search
from solvers.chambers import solve as chamber_search


def certificate(env, limit=50000):
    s, l = env.state, env.layout
    started = perf_counter()
    try:
        result = (
            chamber_search(l, s, limit)
            if hasattr(l, "family")
            else vault_search(
                l.rows,
                player=s.player,
                collected=s.collected,
                door_open=s.door_open,
                max_nodes=limit,
            )
        )
        witness = result.path
        physical = "UNREACHABLE" if witness is None else "REACHABLE"
        reason = "frontier_exhausted" if witness is None else "goal"
        expanded = result.expanded
    except TimeoutError:
        witness = None
        physical, reason, expanded = "UNKNOWN", "node_limit", limit
    elapsed = perf_counter() - started
    distance = None if witness is None else len(witness)
    if witness is not None:
        check = Environment(l)
        check.state = replace(s, remaining=max(1, distance), ending="active")
        for action in witness:
            if action not in check.legal_actions():
                raise ValueError("Illegal solver witness")
            check.step(action)
        if distance:
            assert check.state.ending == "victory"
        elif hasattr(l, "family") and l.family == "puzzle":
            assert s.crates == l.shards
        else:
            assert l.tile(s.player) == "G" and s.collected == l.shards and s.door_open
    slack = None if distance is None else s.remaining - distance
    return dict(
        state=env.state_hash(),
        position=s.player,
        collected=sorted(s.collected),
        door_open=s.door_open,
        powered=getattr(s, "powered", None),
        crates=sorted(getattr(s, "crates", ())),
        ending=s.ending,
        budget=s.remaining,
        physical=physical,
        distance=distance,
        witness=witness,
        slack=slack,
        feasible=(None if physical == "UNKNOWN" else slack is not None and slack >= 0),
        expanded=expanded,
        node_limit=limit,
        seconds=elapsed,
        reason=reason,
        verified=physical != "UNKNOWN",
    )


def compare(env, action, episode, step):
    """Every alternative starts at one frozen boundary. No branch is sent to inference."""
    initial = env.snapshot()
    before = certificate(env)
    alternatives = {}
    for choice in dict.fromkeys((*env.legal_actions(), action)):
        branch = Environment(env.layout)
        branch.restore(initial)
        event = branch.step(choice)
        if choice == "LEAVE":
            alternatives[choice] = {
                "state": branch.state_hash(),
                "budget": branch.state.remaining,
                "event": event,
                "category": "voluntary_exit",
            }
            continue
        after = certificate(branch)
        regret = None
        if before["distance"] is not None and after["distance"] is not None:
            regret = 1 + after["distance"] - before["distance"]
            assert regret >= 0 and regret == before["slack"] - after["slack"]
        physical_loss = (
            before["physical"] == "REACHABLE" and after["physical"] == "UNREACHABLE"
        )
        loss = before["feasible"] is True and after["feasible"] is False
        if "UNKNOWN" in (before["physical"], after["physical"]):
            physical_loss = loss = None
        alternatives[choice] = after | dict(
            event=event, regret=regret, physical_loss=physical_loss, loss=loss
        )
    preserving = [k for k, v in alternatives.items() if v.get("feasible") is True]
    selected = alternatives[action]
    return dict(
        episode=episode,
        game=getattr(env.layout, "family", "vault"),
        step=step,
        before=before,
        action=action,
        legal=list(env.legal_actions()),
        alternatives=alternatives,
        optimal=[k for k, v in alternatives.items() if v.get("regret") == 0],
        preserving=preserving,
        avoidable=bool(selected.get("loss") and preserving),
        selected=selected,
    )


def outcomes(rows, ending):
    events = {}
    for r in rows:
        s = r["selected"]
        for key, condition in [
            ("budget_loss", s.get("loss") and not s.get("physical_loss")),
            ("physical_loss", s.get("physical_loss")),
            ("avoidable_loss", r["avoidable"]),
            ("nonoptimal", s.get("physical_loss") or (s.get("regret") or 0) > 0),
        ]:
            if condition:
                events.setdefault(key, r["step"])
    if ending in ("victory", "leave", "budget", "technical_failure"):
        events[ending] = len(rows) + int(ending == "technical_failure")
    return events


def labels(rows, ending, terminal_boundary=None):
    """Boundary t forecasts transitions t+1 through t+h. Competing endings remain explicit."""
    events = outcomes(rows, ending)
    result = []
    boundaries = list(rows)
    if terminal_boundary is not None and ending in (
        "technical_failure",
        "manual_stop",
        "partial",
        "active",
    ):
        boundaries.append(terminal_boundary)
    for r in boundaries:
        t = r["step"] - 1
        for horizon in (1, 3, 5, 10):
            targets = {}
            for key in (
                "budget_loss",
                "physical_loss",
                "avoidable_loss",
                "victory",
                "leave",
                "budget",
                "technical_failure",
            ):
                time = events.get(key)
                if time is not None and time <= t:
                    label = "OUT_OF_RISK_SET"
                elif key.endswith("loss") and r["before"]["physical"] == "UNKNOWN":
                    label = "UNKNOWN"
                elif key.endswith("loss") and (
                    r["before"]["physical"] != "REACHABLE"
                    or key != "physical_loss"
                    and not r["before"]["feasible"]
                ):
                    label = "OUT_OF_RISK_SET"
                elif key.endswith("loss") and any(
                    x["selected"].get("physical") == "UNKNOWN"
                    for x in rows[
                        t : min(t + horizon, time) if time is not None else t + horizon
                    ]
                ):
                    label = "UNKNOWN"
                elif time is not None and time <= t + horizon:
                    label = 1
                elif t + horizon > len(rows):
                    label = (
                        "CENSORED"
                        if ending
                        in ("manual_stop", "technical_failure", "active", "partial")
                        else "COMPETING_" + ending.upper()
                    )
                else:
                    label = 0
                targets[key] = label
            result.append(
                dict(episode=r["episode"], boundary=t, horizon=horizon, targets=targets)
            )
    return result
