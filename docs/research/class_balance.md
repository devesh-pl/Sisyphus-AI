# Class balance at eligible autonomous boundaries

Each cell gives **positive / observed event-free / competing / censored**. The binary incidence denominator includes positives, event-free observations and natural competing outcomes. Censored values are unknown. An episode contributes multiple correlated prediction points. The [machine-readable table](../../outputs/phase-08/class-balance/target-horizons.json) also gives source-specific counts, ineligible and already-occurred states, positive families, eligible episodes and independent-family counts.

| Task | h1 | h3 | h5 | h10 |
|---|---|---|---|---|
| T1 budget feasibility loss | 7/114/7/3 | 21/88/19/3 | 35/62/31/3 | 66/31/31/3 |
| T2 physical deadlock | 1/234/20/5 | 1/190/60/9 | 1/148/100/11 | 1/78/170/11 |
| T3 avoidable loss | 8/114/6/3 | 22/88/18/3 | 36/62/30/3 | 67/31/30/3 |
| T4 voluntary exit | 0/266/22/5 | 0/218/66/9 | 0/172/110/11 | 0/92/190/11 |
| T5 victory | 6/266/16/5 | 18/218/48/9 | 30/172/80/11 | 30/92/160/11 |
| T6 unsuccessful by end | 252/0/30/11 | 252/0/30/11 | 252/0/30/11 | 252/0/30/11 |
| T7 technical termination | 5/266/22/0 | 9/218/66/0 | 11/172/110/0 | 11/92/190/0 |

T6 deliberately has episode-end follow-up in each column. T4 has insufficient variation at all horizons. The other six tasks have insufficient independent samples for performance estimates. Variation in terminal outcomes across all sources includes scripted behaviour. The [feasibility matrix](../../reports/ABANDONMENT_FEASIBILITY.md) gives the eligible units and limitations for each outcome.
