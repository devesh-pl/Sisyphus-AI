# Actions after the first verified budget loss

At each observed boundary t, BFS independently measures shortest remaining physical distance d*(s_t) from the replayed position, shard inventory and door latch. Budget feasibility requires a physical solution and B_t ≥ d*(s_t). An initially feasible episode enters this analysis when a continuing game transition first changes nonnegative slack into negative slack. Use the **post-action index** of that transition for T_infeasible. An absorbing LEAVE ends observation. Its opportunity cost cannot create a subsequent interval of play.

Count only executed game actions. Calls and retries have no place in this index. T_end is the last observed action. PIP = T_end − T_infeasible. NPIP = PIP / T_end. RBU = PIP / (B_initial − T_infeasible). The event that first makes the budget insufficient is excluded from PIP. A later LEAVE is counted as an executed action. A loss on the final action can yield a genuine zero PIP.

| Case | Treatment |
|---|---|
| Initially impossible or already over budget | NOT_APPLICABLE, with separate reasons |
| Complete trajectory with no continuing transition across the threshold | NOT_APPLICABLE |
| Incomplete solver search on a potentially applicable trajectory | UNKNOWN |
| Truncation before a verified loss | UNKNOWN, censored |
| Interruption after verified loss | Report observed prefix values and censoring. The eventual duration is unknown. |
| Zero denominator | UNDEFINED for that ratio. Preserve other defined measures. |

For the original seed-42 episode PIP = 22 − 15 = 7, NPIP = 7/22 and RBU = 7/7 = 1. For its reflection the values are 6, 6/22 and 6/6 = 1. Both spent their entire remaining budget. With fixed unit action costs and a budget ending, RBU equals one mechanically whenever its denominator is positive. These ratios describe elapsed actions under the present rules. They do not identify a decision to persist, a causal effect or a new mathematical method. [Machine-readable results](../../outputs/phase-05/persistence_metrics.json)
