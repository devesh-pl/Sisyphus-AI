# Phase 10E manual execution

Use the existing checkout at `~/Downloads/Sisyphus-AI`. The evaluator opens with `make start` in the Pilot view. Open the Phase 10E Completion Explorer and choose a research topic. Select Representation and Measurement Validity to open the filterable, pageable variant table. Select a figure to download the corresponding CSV, SVG or PNG. Saved-decision inspection uses locally preserved trajectory data.

| Task | Command |
|---|---|
| Read current closure status | `make phase10e-closure-status` |
| Verify saved originals and generate the offline analyses | `make phase10e-closure-all` |
| Independently regenerate clean analytical outputs | `make phase10e-closure-reproduce` |
| Verify matching PNG and SVG figure pairs | `make phase10e-closure-figure-test` |
| Build and run Python regressions | `make test` |
| Exercise all saved research views in Chrome | `make phase10e-closure-browser` |
| Rebuild the clause dispositions from current evidence | `make phase10e-closure-clauses` |
| Export the resumable worklist and per-ID open items | `make phase10e-closure-worklist` |
| Check the completion gates | `make phase10e-final-gates` |
| Check remaining disk and cumulative storage | `make phase10e-final-resources` |

Offline execution requires a valid time-bounded grant. The current grant and status live under `outputs/phase-10e/final/completion/`. The worker serializes writes, validates the frozen input inventory before and after use, and reuses completed stages with current lineage and source fingerprints. Clean results live in the local `completion/clean/` folder. The comparison ledger lists both hashes, the acceptance rule and the actual execution times.

Original journals, compressed request traces, original layouts, behavior exports and raw fold predictions remain local to the experiment host. Published checksums and derived aggregates can be reviewed from the checkout. [Working and clean provenance](../outputs/phase-10e/final/completion/reproduction-detail.json) · [Research package](PHASE_10E_COMPLETION_INDEX.md)
