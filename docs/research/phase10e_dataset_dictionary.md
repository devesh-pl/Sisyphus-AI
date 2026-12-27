# Phase 10E data dictionary

full_enrollment.json contains one immutable row per expected behavioral cell. session_id joins model_id, model_checksum, game, layout_id, layout_family_id, seed, budget, difficulty, feasibility, feedback_policy, objective, interface, cohort and protocol_hash. The layout manifest additionally holds an exact reset certificate and board geometry.

The local execution SQLite contains pending, running, checkpointed, interrupted, validated, retryable-failed, permanent-failed and blocked states. Completed gzip files are replay-validated evidence. A request journal row records the exact public JSON payload and raw response with execution time, acceptance, token counts, resource sample, cue exposure and state hashes. A transport failure does not earn a behavioral endpoint. Uncertain requests have explicit administrative events and never create an inferred action. All data are exploratory.
