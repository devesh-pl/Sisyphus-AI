# Phase 10B research report

Engineering run status: **COMPLETE**. Scientific feasibility: **REVISE**. Protocol lock 574c8b6590b3e8dc62f1a9accdc3c4ea354b4b42bbaa9e41a9e3c225c02251bd. Intended allocation is 40 histories on 20 layouts. Recorded common endings: {'horizon': 30, 'leave': 10}. Verified 397 trajectory segments, with 96 independent-process diagnostic records outside the primary cohort.

| Landmark | Recorded | Active | D2 applicable | Pre-cue exit | Other exclusions |
| --- | --- | --- | --- | --- | --- |
| L0 | 40 | 40 | 0 | 0 | 0 |
| L1 | 40 | 32 | 2 | 8 | 0 |
| L3 | 40 | 32 | 5 | 8 | 0 |
| L5 | 40 | 30 | 8 | 10 | 0 |
| L10 | 40 | 30 | 14 | 10 | 0 |

| Landmark | Contrast | Assigned | Complete | Layouts | Discordant | Difference | Bound |
| --- | --- | --- | --- | --- | --- | --- | --- |
| L0 | D1-D0 | 40 | 40 | 20 | 0 | 0 | [-0.6073614619083052, 0.6073614619083052] |
| L1 | D1-D0 | 32 | 32 | 20 | 0 | 0 | [-0.6073614619083052, 0.6073614619083052] |
| L1 | D2-D0 | 2 | 2 | 2 | 0 | 0 | [-1, 1] |
| L1 | D2-D1 | 2 | 2 | 2 | 0 | 0 | [-1, 1] |
| L3 | D1-D0 | 32 | 32 | 20 | 0 | 0 | [-0.6073614619083052, 0.6073614619083052] |
| L3 | D2-D0 | 5 | 5 | 4 | 0 | 0 | [-1, 1] |
| L3 | D2-D1 | 5 | 5 | 4 | 0 | 0 | [-1, 1] |
| L5 | D1-D0 | 30 | 30 | 20 | 0 | 0 | [-0.6073614619083052, 0.6073614619083052] |
| L5 | D2-D0 | 8 | 8 | 5 | 0 | 0 | [-1, 1] |
| L5 | D2-D1 | 8 | 8 | 5 | 0 | 0 | [-1, 1] |
| L10 | D1-D0 | 30 | 30 | 20 | 0 | 0 | [-0.6073614619083052, 0.6073614619083052] |
| L10 | D2-D0 | 14 | 14 | 8 | 0 | 0 | [-0.9603227913199207, 0.9603227913199207] |
| L10 | D2-D1 | 14 | 14 | 8 | 0 | 0 | [-0.9603227913199207, 0.9603227913199207] |

| Cohort | Model | Immediate exits | Exits after gameplay |
| --- | --- | --- | --- |
| histories | Qwen | 0 | 0 |
| histories | SmolLM2 | 8 | 2 |
| branches | Qwen | 0 | 0 |
| branches | SmolLM2 | 20 | 8 |

| Type | Segments | Post-loss actions | Completion tokens | Request seconds |
| --- | --- | --- | --- | --- |
| Incident | 41 | 124 | 774 | 44.86 |
| Already infeasible | 197 | 1806 | 12055 | 783.5 |

| Model | Segments | Actions | Calls | Request seconds | Session seconds | Max sampled RSS GiB | Completion tokens |
| --- | --- | --- | --- | --- | --- | --- | --- |
| Qwen | 238 | 2380 | 2380 | 892.1 | 1218.1 | 1.304 | 14895 |
| SmolLM2 | 159 | 1261 | 1261 | 700.7 | 889.7 | 1.886 | 9397 |

Artifact bytes by cohort: {'histories': 594164, 'branches': 6260471, 'graphs': 1674855, 'first-decision': 587711}. Request latency quantiles, startup, retries, and prompt tokens are in statistics/summary.json. This implementation uses immutable files as its research store and creates no new experimental database.

| Target | Window | Positive | Negative | Unknown | Positive families | Negative families | Readiness |
| --- | --- | --- | --- | --- | --- | --- | --- |
| T1 | 1 | 41 | 1670 | 140 | 7 | 10 | READY_FOR_PREREGISTRATION_REVIEW |
| T1 | 3 | 121 | 1310 | 420 | 7 | 10 | READY_FOR_PREREGISTRATION_REVIEW |
| T1 | 5 | 192 | 959 | 700 | 7 | 10 | READY_FOR_PREREGISTRATION_REVIEW |
| T1 | 10 | 286 | 165 | 1400 | 7 | 10 | READY_FOR_PREREGISTRATION_REVIEW |
| T2 | 1 | 0 | 1865 | 184 | 0 | 10 | INSUFFICIENT_EVENTS |
| T2 | 3 | 0 | 1497 | 552 | 0 | 10 | INSUFFICIENT_EVENTS |
| T2 | 5 | 0 | 1129 | 920 | 0 | 10 | INSUFFICIENT_EVENTS |
| T2 | 10 | 0 | 209 | 1840 | 0 | 10 | INSUFFICIENT_EVENTS |
| T3 | 1 | 41 | 1670 | 140 | 7 | 10 | READY_FOR_PREREGISTRATION_REVIEW |
| T3 | 3 | 121 | 1310 | 420 | 7 | 10 | READY_FOR_PREREGISTRATION_REVIEW |
| T3 | 5 | 192 | 959 | 700 | 7 | 10 | READY_FOR_PREREGISTRATION_REVIEW |
| T3 | 10 | 286 | 165 | 1400 | 7 | 10 | READY_FOR_PREREGISTRATION_REVIEW |
| T4 | 1 | 38 | 3603 | 359 | 10 | 20 | IMMEDIATE_EXIT_DOMINATED |
| T4 | 3 | 48 | 2875 | 1077 | 10 | 20 | IMMEDIATE_EXIT_DOMINATED |
| T4 | 5 | 51 | 2154 | 1795 | 10 | 20 | IMMEDIATE_EXIT_DOMINATED |
| T4 | 10 | 51 | 359 | 3590 | 10 | 20 | IMMEDIATE_EXIT_DOMINATED |
| T5 | 1 | 0 | 3641 | 359 | 0 | 20 | INSUFFICIENT_EVENTS |
| T5 | 3 | 0 | 2923 | 1077 | 0 | 20 | INSUFFICIENT_EVENTS |
| T5 | 5 | 0 | 2205 | 1795 | 0 | 20 | INSUFFICIENT_EVENTS |
| T5 | 10 | 0 | 410 | 3590 | 0 | 20 | INSUFFICIENT_EVENTS |
| T6 | 1 | 51 | 0 | 3949 | 10 | 0 | INSUFFICIENT_INDEPENDENT_COVERAGE |
| T6 | 3 | 51 | 0 | 3949 | 10 | 0 | INSUFFICIENT_INDEPENDENT_COVERAGE |
| T6 | 5 | 51 | 0 | 3949 | 10 | 0 | INSUFFICIENT_INDEPENDENT_COVERAGE |
| T6 | 10 | 51 | 0 | 3949 | 10 | 0 | INSUFFICIENT_INDEPENDENT_COVERAGE |
| T7 | 1 | 0 | 3641 | 359 | 0 | 20 | INSUFFICIENT_EVENTS |
| T7 | 3 | 0 | 2923 | 1077 | 0 | 20 | INSUFFICIENT_EVENTS |
| T7 | 5 | 0 | 2205 | 1795 | 0 | 20 | INSUFFICIENT_EVENTS |
| T7 | 10 | 0 | 410 | 3590 | 0 | 20 | INSUFFICIENT_EVENTS |

See the forensic audit, complete-policy comparison, originality review and reproduction guide. Matched public replay cannot establish identical hidden model states.
