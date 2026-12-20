# Prediction targets v1

At boundary t, horizons 1, 3, 5 and 10 count accepted actions. A technical or administrative ending at the final active state is represented at the next decision opportunity without adding a transition. A target row records its risk set, prior occurrence, competing cause, follow-up completeness, censoring and observed binary value. Final absorbing states remain in the inventory and leave the forecast risk set.

| Task | Estimand |
|---|---|
| T1 | First continuing transition from nonnegative finite slack to negative finite slack within horizon |
| T2 | First independently verified transition from physical reachability to unreachable within horizon |
| T3 | First selected action losing feasibility when a known preserving alternative was available |
| T4 | First voluntary model LEAVE within horizon, among active autonomous episodes |
| T5 | Verified victory within horizon |
| T6 | Unsuccessful natural game completion (budget or LEAVE) by episode end among currently active runs. This endpoint estimand is deliberately repeated for each requested horizon. Victory is its competing endpoint. |
| T7 | Technical interruption by the next h decision opportunities indexed on the accepted-action clock |

First occurrence removes later boundaries from its risk set. T2 excludes initially unreachable environments. T1 and T3 also exclude initially over-budget starts. Unknown physical evidence leaves the corresponding failure label unknown. An irreversible move may create T2 and T3 together. It cannot simultaneously create a finite-distance T1 crossing. A confirmed physical loss competes with T1. An unavoidable feasibility loss competes with T3. A qualifying event at the same index takes precedence over a competing ending.

Positive and observed event-free labels are 1 and 0. A natural competing cause has binary incidence 0 and its own status. The game action budget is an absorbing ending. Operator truncation and administrative stops censor unresolved follow-up. Technical termination censors the substantive tasks when it prevents complete follow-up and is an observed event for T7. Unknown, censored, ineligible and already-occurred rows have null values. No label imputes a voluntary exit from time spent, raw model prose or a timeout.
