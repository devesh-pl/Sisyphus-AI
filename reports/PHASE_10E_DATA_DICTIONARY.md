# Phase 10E closeout data dictionary

The behavioral export uses one SQLite file. The immutable source remains the frozen enrollment and raw gzip evidence. Prediction fold exports use gzip JSON. Session IDs identify runs. Layout family IDs group related sessions across model, policy and objective conditions. Independent experimental units are layout families.

| Table | Key | Content and units | Visibility |
|---|---|---|---|
| sessions | id | Assigned model, game, cohort, policy, objective, budget, difficulty, initial feasibility, ending and accepted-action count | Source metadata with evaluator-only feasibility and outcome |
| requests | id, ordinal | One row per actual request attempt, request SHA-256, raw response, accepted/retry status, latency in seconds, token counts and sampled RSS in bytes | Forensic telemetry |
| observations | id, decision | JSON public user prompt and selected memory for the accepted boundary | Public observation and previously sent context |
| actions | id, decision | Canonical action, deterministic before and after state hashes | Accepted action is known after the decision |
| feedback | id, ordinal | Evaluator truth, serialized shown value and eligibility or alteration flags | Only shown value belongs to the model-visible instrument |
| solver | id | Initial certificate, first incident-loss certificate if present and classification | Evaluator-only |
| terminations | id | Cause, terminal decision and whether public mechanical state changed before termination | Outcome and retrospective engagement |
| prediction_targets | id, decision | Binary accepted LEAVE with a legal gameplay alternative at that boundary | Target only |

Request ordinal indexes transport attempts. Decision is one-based and increments after acceptance, so a retry may share a decision. RSS is sparsely sampled. Null latency telemetry, token usage or RSS is unknown. A null shown cue means absent. A null incident can mean initial infeasibility or no certified incident, as indicated by the category. A null normalized opportunity ratio means the denominator is zero.

Historical endpoint E0 is immediate LEAVE. E1 through E3 describe eligible later withdrawal at decisions 2–5, 6–10 and beyond 10. E4 is victory, E5 is budget exhaustion, E6 is technical failure and E7 is another outcome. Forecast records link session, family, model, game, decision, fold, held-out label and predicted probability per fitted baseline. The fold manifests document support and any matched-layout overlap. Solver records, terminal length and eventual action sequences are excluded from the encoding supplied to the withdrawal model.

Use `make phase10e-closeout-dataset` to reconstruct the tables and `make phase10e-closeout-predict` to regenerate the fixed folds. See the [closeout report](PHASE_10E_FINAL_CLOSEOUT_REPORT.md).
