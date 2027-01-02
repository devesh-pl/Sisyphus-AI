# Phase 11 offline verification and reproduction

Run from the verified checkout with the original Phase 11 journal and publication receipt available locally. Preserve the journal at `outputs/phase-11/runtime/collection.sqlite`. The raw database, response payloads, and operational logs remain local. The public integrity receipt records the journal size and SHA-256 and distinguishes the 55 excluded technical requests. The worker completed in a separate collection window and is idle.

The original collection Makefile stays byte-identical to the sealed preregistration. Use the following offline makefile for closing-status commands.

| Command | Reads or produces |
| --- | --- |
| `make -f Phase11.offline.mk phase11-status` | Evidence-based ten-gate closeout registry |
| `make -f Phase11.offline.mk phase11-verify` | Current read-only verification of every completed cell |
| `make -f Phase11.offline.mk phase11-missing` | Actual completed and missing counts by cohort |
| `make -f Phase11.offline.mk phase11-resources` | Current disk usage using the preserved cumulative baseline |
| `make -f Phase11.offline.mk phase11-report` | Aggregate charts and five unsigned publications |
| `make -f Phase11.offline.mk phase11-reproduce` | New clean offline replay, analysis, atlas, PDF rendering and exact byte reconciliation under a valid offline grant |

The collection Makefile's status command remains the sealed execution snapshot. The separate offline command reports the reconciled gates. Replay opens SQLite in immutable, read-only mode and refuses a live journal. The offline analysis injects an audit hook that rejects network access and starting a process. Figure and manuscript rendering use the aggregate files.

[Independent enrollment](../outputs/phase-11/closeout/enrollment-verification.json) · [Reproduction manifest](../outputs/phase-11/closeout/reproduction.json) · [Final completion certificate](PHASE_11_FINAL_COMPLETION_CERTIFICATE.md)

For an E9-only publication check on the storage host, reuse the saved working and clean results. Run `.venv/bin/python -B -m experiments.phase11.reporting` and repeat it with `--directory outputs/phase-11/closeout-clean`. Run `.venv/bin/python -B -m experiments.phase11.closeout_evidence compare`, then `.venv/bin/python -B -m experiments.phase11.literature` and `.venv/bin/python -B -m experiments.phase11.gates`. The literature check reads recorded primary-source decisions without making network calls. A changed PDF needs a new visual review bound to the final file. [E9 acceptance](PHASE_11_E9_ACCEPTANCE.md)
