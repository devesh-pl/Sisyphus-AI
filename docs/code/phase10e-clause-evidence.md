# Phase 10E clause evidence and publication

The original clause wording, identifiers and source-line crosswalk remain frozen. The baseline disposition vector identifies the previously published status of each clause at `e3fd0fe`. The live register is under `outputs/phase-10e/final/completion/requirements/`.

- `completion_clauses.adjudicate()` reconstructs evidence dispositions from explicit rules tied to numbered original clauses. Each accepted rule records an implementation file, a test or analysis reference, an artifact checksum, the exact evidence fields, and a hash of those fields.
- `clause_evidence.publish()` serializes JSON and CSV writers. It stages complete files, installs the checksummed export receipt last, and restores the previous files on a recoverable replacement error. A reader rejects an incomplete generation after an abrupt interruption.
- `clause_evidence.register_errors()` checks original IDs and source lines, statuses, accepted evidence hashes, implementation files, current analytical seals, selected fields, CSV bytes, and consistency with fresh clause-specific adjudication.
- `completion_worklist.update()` compares the register with the published baseline, preserves every original ID, and emits the machine-readable worklist and per-gate list of open obligations.
- `figure_coverage.build()` verifies the audited atlas and records file hashes, captions, generating code, table columns and row counts for each figure.
- `phase10e_completion_api` exposes an explicit read-only list of published aggregate artifacts. It links the paper, appendix, executive summary, clause register, worklist, and analytical reports. The readiness view uses the same gate namespace and receipt as the CLI.
- `final_gates.synchronization()` compares the current revision and the publication receipt, then validates every tracked evidence hash in the receipt. The post-push record lives outside the commit to avoid embedding the commit's own identity.

Use `make phase10e-closure-clauses phase10e-closure-worklist` to rebuild the register and worklist from existing offline results. Use `make phase10e-final-gates` for validation and `make phase10e-closure-status` to read the current status. An unresolved clause remains open in both the generated worklist and gate result.
