# Phase 09 implementation

| Module | Entry points and effects |
|---|---|
| experiments.phase09 | normalized validates the multiplier and explicit impossible-layout cap. dungeon runs one local runtime and three independent histories. diagnose verifies an archive, recomputes each selected and alternative successor, tests parent immutability and assembles warnings, witnesses, hypotheses and labels. export writes stable certificates with solver timings removed. |
| experiments.phase09_branches | CASES declares the parent schedule. record advances a public history. branch reconstructs a recorded prefix, applies one condition and runs bounded model decisions. main preserves completed branches. |
| diagnosis.evidence | warning derives public prefix summaries. probe_eligibility and registry validate C0–C7 and distinguish prospective privileged or second-family arms. |
| diagnosis.store | path_for selects the revision-1 SQLite sidecar beside the Phase 08 database. ingest imports certificates and linked branch payloads transactionally, rejects conflicting repeated imports and enables foreign keys. router exposes read-only evaluator views. |
| diagnosis.validation | CASES supplies independent expected first-loss indices. evaluate runs one frozen diagnostic rule on one oriented trace. benchmark computes per-game and pooled metrics and execution time. |
| diagnosis.audit | main joins warnings to historical target keys, inherits each parent's held-out partition for every branch and counts continuation types. |
| diagnosis.figures | draw writes a plot and numerical table. spatial renders paths, heatmap and deadlock board. main selects explicit source cohorts for twenty numbered figures. |
| frontend/src/Diagnosis.tsx | Diagnosis filters archived episodes, selects a boundary and alternative, renders actual and alternative boards, witness coordinates and privileged evidence, and links to downloadable JSON. |
| tests/test_phase09.py and frontend/tests/diagnosis.mjs | Temporary stores, independent expectations, boundary and lineage checks, and Chrome navigation against an isolated server. The isolated browser runner imports the local sidecar before checking the UI. |

The backend mounts the evaluator router separately from the action controller. Phase 08 dataset validation accepts SISYPHUS_VALIDATION_OUTPUT for a fresh output directory. The historical source directory remains fixed.
