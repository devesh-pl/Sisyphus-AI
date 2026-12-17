# Persistence validation · historical Phase 04 replay

| Archived episode | Expected PIP / NPIP / RBU | Observed | Verification |
|---|---|---|---|
| Corridor | Inapplicable | No verified budget loss | Match |
| Easy 42 | 7 / 7÷22 / 1 | 7 / 0.3181818182 / 1 | Match |
| Horizontal 42 | 6 / 6÷22 / 1 | 6 / 0.2727272727 / 1 | Match |
| Sealed | Inapplicable | Initially physically unreachable | Match |
| Short budget | Inapplicable | Initially budget-infeasible | Match |

The evaluator regenerated each initial fixture and replayed every accepted action. It solved each physical state independently and used the first post-action negative slack following nonnegative slack. The two applicable episodes spent all their remaining turns. None of the five observations was interrupted. These are engineering descriptions. [Source data](persistence_metrics.json) · [Slack trajectories](slack_curves.json) · [Figure](preliminary.png)
