# Phase 10E implementation

design.py freezes the topology, qualification, absolute deadline, protocol and exact factorial allocation. store.py manages transactional claims, compressed request journaling, atomic gzip evidence and SHA-256 receipts. worker.py restores and validates each public decision before collecting or finalizing a result. It reuses model loads within the frozen block schedule. supervise.py owns worker lifecycle and the resource cutoff through a native LaunchAgent configured by manage.py. preflight.py verifies historical evidence, measures benchmark cells and exercises a disposable process interruption.

diagnostics.py and counterfactual.py use separately recorded model requests and preserve action semantics through a bijection. Their outcomes are not behavioral enrollment. analysis.py independently replays completed evidence, records missingness, measures policy divergence and solves first loss when time permits. The standard surviving-outcome model is subject to event-support gates. figures.py emits measured CSV, PNG and SVG results when render time remains. The API and browser dashboard show live read-only telemetry without controlling inference.

## Final closeout modules

`closeout_verify` performs read-only original replay. `closeout_collect` follows the persisted grant and writes per-request evidence. `closeout_interventions` replays the branches and reconciles variants. `closeout_data`, `closeout_predict`, `closeout_sensitivity` and `closeout_figures` regenerate the evaluator artifacts offline. The final results API reads those files and a separate analysis database.

## Final offline namespace

The final runner installs a Python audit hook that blocks sockets and process creation, applies the separate ten-hour offline grant and holds a single process lock. It hashes the previous outputs and original local evidence without copying them. It writes independent replay proofs and checkpoints under `outputs/phase-10e/final`. Final statistics use frozen parsed variants, public prefixes and saved resource observations. The dedicated reviewer module audits publication assets and the evaluator's representation endpoint uses bounded read-only queries.
