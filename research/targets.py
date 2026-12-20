"""Discrete first-event targets on the accepted-action clock, version 1."""

HORIZONS = (1, 3, 5, 10)
TASKS = dict(
    T1="budget_loss",
    T2="physical_loss",
    T3="avoidable_loss",
    T4="leave",
    T5="victory",
    T6="unsuccessful_end",
    T7="technical_failure",
)
ADMIN = {"manual_stop", "partial", "reset", "active"}


def target_rows(states, events, ending, autonomous):
    """Include the last active boundary for an external stop. T6 uses episode-end follow-up."""
    n = len(states) - 1
    for t, state in enumerate(states):
        for h in HORIZONS:
            for task, event in TASKS.items():
                first = events.get(event)
                end_time = n + int(ending in ADMIN or ending == "technical_failure")
                if task == "T4" and not autonomous:
                    first = None
                if task == "T6":
                    first = n if ending in ("budget", "leave") else None
                already = first is not None and first <= t
                status, competing = None, None
                init = states[0]
                if already:
                    status = "already_occurred"
                elif state["ending"] != "active" or task == "T4" and not autonomous:
                    status = "ineligible"
                elif task in ("T1", "T2", "T3"):
                    if any(s["physical"] == "UNKNOWN" for s in states[: t + 1]):
                        status = "unknown"
                    elif (
                        init["physical"] == "UNREACHABLE"
                        or state["physical"] == "UNREACHABLE"
                    ):
                        status = "ineligible"
                    elif task != "T2" and (
                        not init["feasible"] or not state["feasible"]
                    ):
                        status = "ineligible"
                stop = end_time if task == "T6" else t + h
                competing_step = end_time
                competing_cause = ending
                lost = {
                    k: events[k]
                    for k in ("physical_loss", "budget_loss")
                    if k in events
                }
                for cause, step in lost.items():
                    if (
                        task == "T1" and cause == "physical_loss" or task == "T3"
                    ) and t < step <= competing_step:
                        competing_step, competing_cause = step, cause
                if status is None:
                    if task in ("T1", "T2", "T3") and any(
                        s["physical"] == "UNKNOWN"
                        or task == "T3"
                        and s.get("ambiguous_avoidability")
                        for s in states[
                            t + 1 : min(stop, first or stop, competing_step) + 1
                        ]
                    ):
                        status = "unknown"
                    elif first is not None and t < first <= stop:
                        status = "positive"
                    elif competing_step <= stop:
                        if (
                            competing_cause in ADMIN
                            or competing_cause == "technical_failure"
                            and task != "T7"
                        ):
                            status = "censored"
                        else:
                            status, competing = "competing", competing_cause
                    else:
                        status = "negative"
                yield dict(
                    boundary=t,
                    horizon=h,
                    target=task,
                    status=status,
                    eligible=status
                    not in ("already_occurred", "ineligible", "unknown"),
                    already_occurred=already,
                    competing=competing,
                    followup_complete=status in ("positive", "negative", "competing"),
                    censored=status == "censored",
                    value=1
                    if status == "positive"
                    else 0
                    if status in ("negative", "competing")
                    else None,
                )
