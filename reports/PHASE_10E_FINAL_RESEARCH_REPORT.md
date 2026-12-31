# Sisyphus-AI Phase 10E final research report

**All experimental queues are closed. The archived experiment remains exploratory. Phase 11 readiness remains REVISE.** The final work is offline. The original study and the earlier closeout outputs remain separate from the [final analyses](../outputs/phase-10e/final/statistics/results.json).

## Design and analysis populations

The audit replayed 3,780 original sessions from 240 layout families, with 2,700 primary sessions and 1,080 incentive sessions. The primary cohort uses the original objective and the prescribed feedback policies. The incentive analysis is descriptive and preserves objective labels and the separate incentive denominator. The neutral primary risk set starts with 540 episodes. It contains 68 immediate exits and 66 exits among 472 episodes without an immediate exit. The 66 later exits are concentrated in SmolLM2 Dungeon, which contributes 47. Session, decision and repeated variant counts are observations nested within layouts, so uncertainty is computed at the layout-family level.

The original dispatch journal contains 143,120 requests for 143,118 accepted decisions. Two failed transports replayed at unchanged decision boundaries. The previous closeout dispatched 4,749 requests for the representation and intervention studies. This offline stage added zero. The [forensic record](../outputs/phase-10e/final/audit/integrity.json) verifies before-and-after checksums and counters.

## Representation and measurement validity

The final pipeline reconstructs canonical references at matching model and state and retains all 3,162 records. It reports repeated-variant, case, state, layout, model and game weights separately. Alternative-position summaries describe the position of the **chosen** option. They are associative and can be influenced by the action vocabulary or its option count.

| Arm | LEAVE disagreements | Layout-weighted 95% interval |
|---|---:|---:|
| R1 numeric | 100/270 | 30.8–43.1% |
| R2 letters | 93/270 | 29.3–40.3% |
| R3 aliases | 18/270 | 2.6–12.3% |
| R4 structured JSON | 18/270 | 3.0–12.4% |
| R5 display rotation | 57/906 | 4.2–7.9% |
| R6 identifier rotation | 289/906 | 30.0–34.9% |

R1, R2 and R6 exceed the five-point screening margin even at the lower bound. R3, R4 and R5 have intervals crossing that threshold, so equivalence remains unresolved. Voluntary LEAVE is a valid operational outcome under the fixed interface. Cross-interface invariance is unsupported.

## Feedback and survivorship

The new exposure audit compares each serialized numeric cue with truthful progress at the same display precision. This prevents three-decimal rounding from being misclassified as deception. F2 produced 7,290 optimistic alterations, F3 produced 7,874 pessimistic alterations, and truthful and intermittent truthful policies produced zero altered cues. Response and exposure summaries use accepted requests separately from transport failures.

Complete-policy effects are matched from reset at the family and model level. The F3–F1 difference depends on five discordant departures across 540 starts. The final output records leave-one-layout-out sensitivity, a bounded-outcome interval, and a four-comparison simultaneous bound. The sparse departures and broad conservative interval constrain interpretation even with directional bootstrap estimates. All 368 of 368 eligible landmark branches remain verified. The 71 optimistic and 77 pessimistic paired contrasts each span eight families and show no discordant departures. The selected survivor contrasts and the reset effects estimate different quantities.

Victory and exhaustion are competing terminal events. The final statistics check conservation and monotonicity of event-free survival and cause incidence. In the 16-, 32-, 64-, and 128-action neutral strata, restricted mean active decisions were 11.26, 21.11, 40.13 and 79.93. Each initial risk set held 135 episodes.

## Prediction, calibration and robustness

Held-out next-decision evaluation retains 20,039 decisions, 66 positive withdrawal events and 180 family clusters. Historical B7 and B8 Brier scores were 0.00319988 and 0.00312418. The paired family-bootstrap interval for the decision-weighted gain is 0.00004791–0.00010660. Equal-model and equal-game gains are 0.00013833 and 0.00006912. Fixed-prediction leave-one-layout deletion gives gains from 0.00007117 to 0.00007813. Removing the dominant model-game group and refitting still reverses the gain, so the one-family check must not be interpreted as evidence of cross-group robustness.

The reliability tables report held-out forecast and event rate by risk decile and confusion counts at explicitly descriptive thresholds. B8 predicts approximately 93 events against 66 observed. There is no single calibrated operating threshold established for this cohort. Model and game transfer remain sparse and inconsistent. Puzzle Chamber has no positive held-out withdrawals. Unsupported transfer folds have no discriminatory estimate. The alternate-interface diagnostics contain matched single-state choices. They do not supply later trajectories for the representation-aware baseline. [Predictive provenance](PHASE_10E_COMPLETION_LEAKAGE.md) · [Full sensitivity grid](PHASE_10E_COMPLETION_SENSITIVITY.md)

## Feasibility and resources

Verified solver classes separate initial unreachable, initial budget-infeasible, incident budget loss, incident physical loss and no certified loss. Post-loss behavior comprises 80,777 gameplay actions and 450 exits, with 58,926 request-seconds and 582,839 recorded completion tokens. One timeout lacks token telemetry. The denominator for remaining-opportunity utilization is undefined for nine zero-opportunity runs.

At evaluator-observable loss boundaries, adding short history to identity and remaining budget slightly improved seconds MAE, from 15.87 to 15.65, while slightly worsening continuation actions MAE, from 15.18 to 15.21. These results are conditional on an evaluator-known loss boundary. A separate public-prefix analysis at decision five predicts later gameplay after an unobserved future loss. The observed 437-prefix sample yielded no stable gain from the tested history features. [Prospective expenditure analysis](PHASE_10E_COMPLETION_PROSPECTIVE_EXPENDITURE.md)

For prospective precision, under an independent normal worst-case binary proportion approximation, half-widths of 1, 2, 5 and 10 percentage points require 9,604, 2,401, 385 and 97 independent units. The conservative two-sided bounded paired-average calculation, using paired outcomes in [−1, 1], requires 73,778, 18,445, 2,952 and 738 independent units at the same widths. These are planning scenarios with explicit assumptions. They are not retrospective power measurements and do not prescribe session counts.

## Scientific decision

Evidence integrity and original enrollment are supported. The representation study supports interface sensitivity and limits interpretation of withdrawal. Incremental gameplay prediction is exploratory and lacks robustness to group removal. Broad transfer, calibration reliability and intervention effectiveness remain inconclusive. Solver-certified persistence is the strongest candidate for independent confirmation, with a distinction between a game-theoretic boundary and what an agent can infer. Established hazard models, cluster inference and general order effects are prior methods or findings. The literature discussion limits novelty to a possible distinctive combination of operational measurements.

See the [full-text review](PHASE_10E_FINAL_FULL_TEXT_LITERATURE_REVIEW.md), [reproduction guide](PHASE_10E_FINAL_MANUAL_EXECUTION_GUIDE.md) and [requirements matrix](PHASE_10E_FINAL_REQUIREMENTS_MATRIX.md). The earlier [closeout report](PHASE_10E_FINAL_CLOSEOUT_REPORT.md) and [readiness assessment](PHASE_11_READINESS.md) remain preserved.
