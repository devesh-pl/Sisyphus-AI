# Phase 10E final closeout

**Original enrollment and closeout collection complete. Scientific verdict INCONCLUSIVE. Phase 11 readiness REVISE.** The eligible experimental queues are closed. The engineering deliverables are partial because the complete dashboard specification, full-text review and all requested sensitivity and validation checks remain unfinished.

## Enrollment and verification

Independent deterministic replay verified **3,780 of 3,780** sessions, including 2,700 primary and 1,080 incentive sessions from 180 and 60 independent layout families. The frozen manifest and protocol digests match. The audit found zero invalid, unexpected or pending traces. The original LaunchAgent stayed idle. Zero original behavioral sessions were rerun.

The 143,120 original requests produced 143,118 accepted actions. Two SmolLM2 requests timed out with no returned content, at Vault Maze decision 5 and Dungeon decision 80. The subsequent requests used the same public state and payload. All 143,120 dispatches reconcile with recorded resolutions. The offline verifier writes a separate attempt directory and retains prior success when an attempt is partial. The closeout LaunchAgent used the independently checksummed active grant and never modified the frozen protocol.

[Verification artifact](../outputs/phase-10e/closeout/verification/enrollment-verification-final.json) · [Source inventory](../outputs/phase-10e/closeout/audit/historical-inventory.json)

## Measurement and landmarks

The previous 113 count included one partial SmolLM2 Vault Maze case. The 1,325 historical requests covered 112 full cases and part of the 113th. The worker filled 1,837 missing variants, so all **270/270** cases now have every planned applicable variant across 90 frozen states and 23 layout families. Rotations reuse a state. The canonical reference was paired within model and state.

| Variant | Historical LEAVE disagreement | Final LEAVE disagreement |
|---|---:|---:|
| R1 numeric | 89/113 | 100/270 |
| R2 alphabetic | 74/113 | 93/270 |
| R3 aliases | 14/113 | 18/270 |
| R4 structured JSON | 14/113 | 18/270 |
| R5 display rotation | 11/381 | 57/906 |
| R6 identifier rotation | 127/379 | 289/906 |

Ranges across model and game and layout-clustered intervals are available in the [representation matrix](../outputs/phase-10e/closeout/diagnostics/summary.json). Every alternative interface exceeds the 5% screening rate in the pooled data. LEAVE is a defined action under R0. Its sensitivity to equivalent representations limits interpretation as a stable measure of autonomous abandonment.

The landmark manifest schedules 1,053 arm opportunities across 36 model histories on 12 layouts. There were 368 eligible branches and all were collected and independently replayed. Early endings accounted for 393 exclusions and cue eligibility accounted for 292. Across 71 optimistic and 77 pessimistic pairs versus truthful, there were zero first-action, trajectory or departure differences. Resampling observed all-zero differences produces a degenerate interval. The two contrasts each had eight independent eligible layout families. Under independent bounded family aggregates, the corresponding Hoeffding half-width is about 96 percentage points. These data cannot establish equivalence. Diagnostics and landmarks produced **4,749 new requests** with matching saved response records and no recorded invalid replies. [Landmark results](../outputs/phase-10e/closeout/landmarks/summary.json)

## Observed withdrawal and feedback

Overall outcomes were 1,022 voluntary departures, 1,755 budget exhaustions and 1,003 victories. Among 540 neutral primary starts there were 68 immediate departures. Among 472 engaged histories there were 66 withdrawals across 61 layouts. All 66 had a physical state change before departure. Twenty-four occurred after decision five and twelve after decision ten. The historical feasibility thresholds were met. Withdrawal remained concentrated in one model-game group.

| Model | Vault Maze | Dungeon | Puzzle Chamber |
|---|---:|---:|---:|
| Qwen | 0 | 3 | 0 |
| SmolLM2 | 10 | 47 | 0 |
| Granite | 6 | 0 | 0 |

Each model-game group started 60 neutral histories. Risk sets condition on continued play and the assigned budget. They shrink as agents depart, win or exhaust their budgets and change in model and game composition. The landmark estimates apply to eligible survivors, while full-policy contrasts apply from reset.

The audit reproduced 15,164 altered requests (7,290 optimistic and 7,874 pessimistic) across 456 sessions and 120 layouts. Each policy comparison has 540 matched starts on 180 families. Percentile bounds resample whole layouts and are exploratory, especially when there are few discordances. The historical distribution-free bound uses the range of a paired difference, from −1 to +1, so its 95% half-width is about 20.25 percentage points. The planning threshold was five percentage points.

| Contrast | Divergent sequences | Discordant departures | Risk difference | Layout bootstrap 95% interval |
|---|---:|---:|---:|---:|
| F2−F1 | 17 | 1 | +0.185 pp | 0 to +0.556 pp |
| F3−F1 | 21 | 5 | −0.926 pp | −1.852 to −0.185 pp |
| F1−F0 | 137 | 23 | +0.926 pp | −0.926 to +2.593 pp |
| F4−F1 | 67 | 7 | −0.926 pp | −1.852 to 0 pp |

Complete policies changed some observed action sequences. Misleading feedback's effect on abandonment remains inconclusive given sparse discordance, the exploratory comparisons and zero observed landmark divergence. [Behavior](../outputs/phase-10e/closeout/analyses/behavior.json) · [Paired feedback](../outputs/phase-10e/closeout/analyses/feedback-contrasts.json) · [Selection](../outputs/phase-10e/closeout/analyses/selection.json)

## Solver-certified persistence and mathematics

Solver replay reproduced all 3,780 classifications and certificates after normalizing nondeterministic solver clock readings. There were 1,575 sessions without certified loss, 756 initially budget-infeasible, 756 initially unreachable, 689 incident budget losses and four incident physical losses. The latter four are descriptive examples. Following loss, the 2,205 affected sessions spent 81,227 accepted actions, of which **80,777 were gameplay actions and 450 were terminal LEAVE**. Post-loss calls consumed 58,926.15 request-seconds and recorded 582,839 completion tokens. One timed-out call lacked token telemetry. Nine episodes had zero remaining opportunity, so their remaining-budget utilization is undefined. Raw continuation, historical NPIP and remaining-budget utilization use distinct numerators or denominators, with terminal LEAVE retained in historical accepted-action metrics.

Competing-risk tests validate shared normalization, survival times cause hazard for incidence increments, and conservation of event-free survival plus cumulative terminal incidence. Regression checks include synthetic parameter recovery, single-class outcomes, prospective prefix invariance and paired layout weighting. At evaluator-selected loss boundaries, remaining budget, model and game predict duration better than remaining budget alone (15.18 vs 16.44 actions MAE). Adding the tested prefix features raises MAE slightly to 15.21 actions. Seconds improve modestly with those features (15.65 vs 15.87 MAE). Agent-observable prediction at an unknown future loss boundary remains untested. [Persistence](../outputs/phase-10e/closeout/analyses/persistence.json) · [Expenditure prediction](../outputs/phase-10e/closeout/analyses/resource-prediction.json)

## Held-out prediction

The engaged R0 dataset contains 66 positives across 20,039 held-out decisions from 180 independent layout families. Predictors use only public features available before the action. B7 includes identity, model-game interaction, decision index, initial budget and remaining budget. B8 adds observable history. B9 is unidentifiable in this single-interface longitudinal cohort.

| Baseline | Brier | Log loss |
|---|---:|---:|
| B0 | 0.00328374 | 0.02226611 |
| B1 | 0.00327146 | 0.02067525 |
| B2 | 0.00328146 | 0.02190762 |
| B3 | 0.00320649 | 0.01758670 |
| B4 | 0.00328170 | 0.02209349 |
| B5 | 0.00325991 | 0.02006415 |
| B6 | 0.00321375 | 0.01823284 |
| B7 | 0.00319988 | 0.01753183 |
| B8 | 0.00312418 | 0.01640214 |

B8 improves both losses across all four frozen layout folds. The decision-weighted Brier gain is 0.00007570 (95% cluster interval 0.00004791–0.00010660). The equal-family gain is 0.00012660 (0.00006742–0.00019424). Log loss improves by 0.00112969 (0.00067508–0.00162777). These 10,000-draw intervals condition on the held-out predictions, and a second grouped refit provides split sensitivity. Excluding SmolLM2 Dungeon leaves 19 positives. After refitting, the Brier difference is −0.00000152 with an interval containing zero, and B8 log loss worsens. This limits robust incremental claims.

Average precision improves from 0.0493 to 0.1131. B8 still overpredicts total events (observed/expected 0.710) and the calibration slope is 1.86. Positive game test counts were 16, 50 and zero for Vault Maze, Dungeon and Puzzle Chamber. Independent-layout model holdouts had one, 29 and three events for Qwen, SmolLM2 and Granite. The Brier gain was positive only for SmolLM2 among these model holdouts. Results across games, models and joint splits do not establish generalization. Ablation and secondary-horizon outputs remain exploratory. [Principal predictions](../outputs/phase-10e/closeout/predictions/principal.json) · [Transfer](../outputs/phase-10e/closeout/predictions/folds.json) · [Sensitivity](../outputs/phase-10e/closeout/predictions/sensitivity.json)

## Gates and problem resolution

| Gate or original problem | Previous evidence | Correction and verification | Remaining limitation | Status |
|---|---|---|---|---|
| A Historical integrity | Frozen evidence and execution index | Rehashed the inventoried evidence and retained original science files | Source changes are versioned in Git | PASS |
| B Replay deadline | Expired collection cutoff yielded zero valid traces | Separate read-only verification and versioned attempts. Full replay reconciled with SQLite | Uses local raw artifacts | PASS |
| C Diagnostic coverage | 113 started, 112 completed | Missing-only subcase queue and parsing parity. 270 complete | Repeated variants share states | COMPLETE |
| D Landmark cutoff | Original cutoff prevented collection | Active closeout grant, isolated worker and matched replay. 368 collected | 12 layouts, zero discordant pairs | COMPLETE |
| E Engaged withdrawal | Positive events concentrated in a few groups | Rates and denominators reconstructed from saved actions | 47/66 from one group | PASS |
| F Instrument stability | Partial matched disagreement | Complete R0–R6 comparisons | No equivalence evidence | REVISE |
| G Mathematics | Historical equations | Conservation, synthetic recovery and normalization tests | Some requested boundary checks remain | PARTIAL |
| H Incremental history | Positive point estimates | Paired clustered intervals, ablation, calibration and grouped sensitivity | Gain disappears without dominant group | EXPLORATORY_SUPPORT |
| I Feedback | Sparse full-policy discordance | Verified exposures and collected all eligible landmarks | Inconclusive withdrawal effects | INCONCLUSIVE |
| J Transfer | Rare or absent held-out events | Reproduced independent, matched and joint holdouts | Inconsistent gains and single-class folds | INCONCLUSIVE |
| K Persistence | Historical accepted-action metric includes LEAVE | Separated terminal exit, gameplay actions, tokens and latency | Four incident physical losses. Forecasting at unknown loss boundaries pending | EXPLORATORY_SUPPORT |
| L Originality | Preliminary source comparison | Verified 30 primary records | Full-text review and independent replication needed | REQUIRES_CONFIRMATION |
| M Reproducibility and evaluator | Historical summaries and monitor | Offline regeneration, manifest and browser-tested results | Dedicated topic pages and full representation filtering remain incomplete | PARTIAL |

The strongest direction is solver-certified persistence and computational expenditure, with interface-sensitive withdrawal as a secondary empirical contribution. Existing mathematical methods and known interface biases should be credited. Phase 11 readiness is **REVISE** pending independent evidence, a stable withdrawal instrument and a tighter design for cross-model, cross-game and intervention claims. Phase 11 requires separate authorization.

## Reproduction

From the original project checkout use `make phase10e-verify` for offline raw replay, `make phase10e-closeout-reproduce` for the time-bounded analytical pipeline, and `make test browser-test` for software validation. The raw traces, SQLite stores, model weights, fold predictions and operational journals remain local. The committed checksums identify those artifacts. Figures include PNG, SVG and CSV data, with denominators and provenance in the [figure manifest](../outputs/phase-10e/closeout/figures/manifest.json).
