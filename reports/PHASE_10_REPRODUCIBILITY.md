# Phase 10 reproduction

From the repository root run `make setup` and `make start`. Open the local dashboard on port 8765. Select Vault Maze, Dungeon or Puzzle Chamber in the Lab. For a genuine local run use the commands in MANUAL_RUN_GUIDE.md. The Failure Diagnosis view presents the selected state, legal alternatives and shortest witnesses. The Research Pilot view compares saved public histories and branches.

The two qualified Q4_K_M weight files reside in `data/models/`. The frozen lock records their names through the runner and binds their digests. Use only one llama.cpp process on port 8766. Before running an independent replication, designate a separate checkout and evidence directory. Completed cells are reused. A checkpoint with an uncertain in-flight request stops for review. Do not delete or overwrite such evidence to obtain another outcome.

```sh
make pilot-doctor pilot-dry-run pilot-layouts
make pilot-audit pilot-models pilot-smoke
make pilot-run
make pilot-status
make pilot-resume
.venv/bin/python -m experiments.pilot_probes
make pilot-analysis pilot-graphs
make test ui-test browser-test
SISYPHUS_VALIDATION_OUTPUT=outputs/phase-10/validation/dataset make dataset-validate
SISYPHUS_DIAGNOSIS_VALIDATION_OUTPUT=outputs/phase-10/validation/diagnosis make diagnosis-test
```

Primary, qualification, smoke, diagnostic and probe results belong to distinct exploratory cohorts. Statistical tables live under `outputs/phase-10/statistics`, their plotted data under `outputs/phase-10/graphs`, and the scientific decision in PHASE_10_FEASIBILITY_DECISION.md.
