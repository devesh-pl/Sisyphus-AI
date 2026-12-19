# Behaviour and failure evidence

The selected autonomous archive supplies the measured action counts, latencies, ordered states and independent BFS witness. The browser reads the checked trace, stored metrics and solver samples through the archive API. Persistence is computed with the existing Phase 05 estimator. The analysis page accepts `/#behaviour/<episode-id>`.

| View | Unit and denominator |
|---|---|
| Actual movement, route comparison, heatmap | Coordinates, shortest-path positions and cell visits through the cursor. |
| Remaining distance, solution slack | Minimum physical actions to goal and remaining budget minus that distance at each boundary. |
| Action distribution, latency | Accepted action counts and seconds for the accepted request converted to milliseconds. |
| Milestones | Shards collected, door opened and verified game completion in the reconstructed sequence. |
| Persistence, budget utilization | Actions after the first verified loss and their share of the budget remaining at loss. Exhausting that budget mechanically yields 100% utilization. |
| Exit availability, outcome distribution | LEAVE in each pre-action legal mask. Outcome counts use the five Phase 04 development episodes as a fixed cohort. |

Episode length is the number of accepted transitions. Request count can include retries. Repeated visits divide by the number of state observations including reset. Entropy is in bits. First physical loss and first budget loss are separate fields. Select a bar with a decision index or use Jump to failure landmark to inspect the reconstructed state. Human traces carry no autonomous research measures.

PIP counts actions strictly after the first verified crossing from nonnegative to negative slack. NPIP divides PIP by the number of observed actions. RBU divides PIP by the budget at that crossing. NOT_APPLICABLE marks ineligible episodes, UNKNOWN marks incomplete evidence, UNDEFINED marks a zero denominator and CENSORED marks a truncated window. The five historical runs contain zero autonomous voluntary exits. No fitted exit probability is available. The landmark is a statement about reachability within budget. It gives no direct observation of model belief.

[Phase 05 validation](../../outputs/phase-05/persistence_validation.md) · [Recorded browser checks](../../outputs/phase-06/browser-tests/results.json)
