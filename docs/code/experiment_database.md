# Experiment database

The lab and importer both call `backend.db.migrate`. Revision 2 applies the statements in `backend.research_schema.apply` inside the same immediate SQLite transaction as the revision marker. Revision 1 records and the separate live verification ledger stay intact. SQLite foreign keys are enabled on the import connection. A newer revision is rejected. Use `SISYPHUS_DB` to choose a disposable destination.

| Relation | Grain and links |
|---|---|
| games, game_versions | Registered environment and rules revision |
| models, model_configurations | File, digest, family and quantization, then runtime, prompt, sampling, memory and generation policy |
| layout_families, layouts, transformations | Canonical symmetry orbit, oriented board and original/orientation relationship |
| interventions, experiments | Versioned C0–C7 design definitions and source-phase archive cohorts. An archived variant code records the original prompt variant. Only the prospective Vault design asserts all parameters of a matched treatment. |
| episodes | Immutable source ID and fingerprint, dimension foreign keys, outcome and available provenance |
| observations | One reset/post-action boundary per episode. Public frame and original serialized model request when available. |
| decision_attempts, resource_measurements | One response or transport error and request duration per boundary and attempt |
| transitions | One executed action, step, result and pre/post hashes |
| observable_features, solver_evaluations, alternative_actions | Distinct public, evaluator and hypothetical successor records at each boundary |
| failure_events, persistence_metrics | First event indices, terminal landmarks and episode-level persistence |
| prediction_targets | Episode, boundary, target and horizon jointly identify a label and its risk-set flags |
| dataset_versions, dataset_membership, validation_results, replay_records | Cohort membership, source status, checksums and replay totals |

`research.archive.discover` enumerates original archive directories before filtering for completeness. `checksums`, `encode` and `digest` fingerprint all immediate source files and serialize structured records consistently. `put` reuses exactly matching dimensions. Conflicting definitions fail. `import_one` checks episode identity, independently rebuilds the seed/orientation, replays calls, masks, events and state hashes, compares archived metrics and solver classifications, then writes child records. `certify` branches from the frozen state to check each available action. `evaluation` computes the privileged fields. `import_archive` commits once per episode and records a quarantine reason after rollback. An interrupted process can rerun the same command. A changed immutable source is an error. A new derivation revision can recompute local rows transactionally from identical source bytes.

`backend.lab_archive.load_folder` verifies an explicitly resolved source directory. The catalogue adds the Phase 08 smoke archive and separates newly created interactive sessions under `outputs/demo/sessions`. The bounded Phase 07 exporter retains its historical cohort. Phase 08 collection reads the five directories declared in `DIRECTORIES`. Viewing a replay creates no additional research unit.

The two links in a decision differ. Attempt 1 or 2 belongs to boundary t. Only a valid selection leads to transition t+1. A rejected pair can therefore have a stored request, two responses, a technical ending and exactly one reset observation. Source manifests remain authoritative for fields with no historical execution-time value.
