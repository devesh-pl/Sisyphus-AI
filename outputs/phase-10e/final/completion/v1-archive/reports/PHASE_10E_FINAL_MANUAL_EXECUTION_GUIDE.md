# Phase 10E manual execution

Use the existing checkout at `~/Downloads/Sisyphus-AI`. The evaluator opens with `make start` in the Pilot view. Under Phase 10E Final Results, the research topic selector narrows the figure atlas. Select Representation and Measurement Validity to open the filterable, pageable variant table. Select a figure to download the corresponding CSV, SVG or PNG. Saved-decision inspection uses locally preserved trajectory data.

| Task | Command |
|---|---|
| Read final state | `make phase10e-final-status` |
| Verify originals offline | `make phase10e-final-verify` |
| Regenerate evidenced statistics and paired refits in the original and clean final namespaces | `make phase10e-final-reproduce` |
| Check figure format and checksums | `make phase10e-final-figures` |
| Render final research PDF and update the artifact index | `make phase10e-final-reports` |
| Run selected regressions | `make phase10e-final-test` |
| Build, run Python regressions and validate Chrome views | `make test browser-test` |
| Record implemented completion gates | `make phase10e-final-gates` |
| Check remaining local disk and cumulative storage | `make phase10e-final-resources` |

The current time-bounded final grant is stored in `outputs/phase-10e/final/audit/authorization.json`. Status and displayed results remain readable after it ends. The offline runner uses a single lock. Completed stages are reused by the `all` command. The clean output is stored under `outputs/phase-10e/final/clean` and shares the original inputs. It requires the original SQLite journal, historical and closeout gzip traces, original layouts, local behavior export and fold predictions retained on the experimental Mac. Published checksums, aggregate predictions, figures and reports can be reviewed without them. System and software limitations are recorded in the requirements matrix.
