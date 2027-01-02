# Sisyphus-AI

Phase 11 is closed with all 10 engineering gates verified. The study covered all 2,115 sealed cells, and both primary results were inconclusive. The unsigned paper and audited literature are available below. [Research report](reports/PHASE_11_FINAL_RESEARCH_REPORT.md) · [E9 acceptance](reports/PHASE_11_E9_ACCEPTANCE.md) · [Closeout certificate](reports/PHASE_11_FINAL_COMPLETION_CERTIFICATE.md) · [Offline reproduction](reports/PHASE_11_OFFLINE_EXECUTION_GUIDE.md)

Phase 10E is **closed with an accepted exception**. The owner accepted 37/38 verified engineering gates and G35 remains open. [Closure certificate](reports/PHASE_10E_FINAL_COMPLETION_CERTIFICATE.md) · [Outstanding worklist](reports/PHASE_10E_DEFINITIVE_WORKLIST.md)

## Phase 08 · Research dataset

Run `make dataset-import dataset-validate dataset-export`, then `make start` and open [Dataset Explorer](http://127.0.0.1:8765/#dataset). The verified archive contains 40 engineering episodes. [Phase report](docs/phases/08.md) · [Research blocker status](reports/RESEARCH_BLOCKER_STATUS.md) · [Reproduction guide](docs/code/dataset_export.md)

## Three-game research platform · Phase 07

Run `make start` and open [Sisyphus Lab](http://127.0.0.1:8765/). Select Vault Maze, The Dungeon or Puzzle Chamber in Live Arena or Human Playground. Replay, independent witnesses and action-level consequences are available for evaluator inspection. [Results](docs/phases/07.md) · [Feasibility review](reports/RESEARCH_FEASIBILITY_REVIEW.md) · [Manual](reports/MANUAL_RUN_GUIDE.md)

## Sisyphus Lab · Phase 06

From the prepared checkout, run `make start` and open [the local dashboard](http://127.0.0.1:8765/). Live Arena uses the installed Qwen model. Human Playground uses keyboard input. Replay and Behaviour Analysis read checked archives. The graphical gate passed on the 8 GB Mac with a five-action corridor victory and a 22-action Easy budget ending. [Evaluator guide with screenshots](reports/EVALUATOR_DEMO_GUIDE.md) · [Phase report](docs/phases/06.md) · [Current status](docs/STATUS.md)

A local game study asks when a language agent chooses LEAVE and whether a failed game still had a solution. Phase 02 qualified a local Qwen model on an easy navigation fixture. See the [measured results](docs/phases/02.md). Phase 01 delivers a working local dashboard and health API. Run make setup, make test and make start from the checkout. Open http://127.0.0.1:8765/. Start with the [project report](reports/PROJECT_REPORT.md), [manual](reports/MANUAL_RUN_GUIDE.md) and [status](docs/STATUS.md). The [research protocol](docs/research/protocol.md), [comparison matrix](docs/research/claims.md) and [source audit](docs/research/sources.md) support the decision.

Play Vault Maze with `.venv/bin/python -m games.play_vault --seed 42`. See the [orientation results](docs/phases/03.md) and [preliminary hypothesis](docs/research/spatial_transformation_hypothesis.md).

Watch local Qwen with `make agent-play`. See the [Phase 04 gameplay report](docs/phases/04.md) for recorded episodes, figures and replay commands.

Run the local verified fictional-key demo with `make vault-demo` or `make vault-agent-demo`. See the [Phase 05 results](docs/phases/05.md) and [run guide](reports/MANUAL_RUN_GUIDE.md).

For handoff, select a coding agent and explicitly request the next phase after reviewing AGENTS.md, docs/CODEX_PLAN.md, docs/STATUS.md and docs/phases/08.md.

### Phase 10C · Local exploratory research

Run `make phase10c-status` to inspect the frozen roster's progress and `make phase10c-reproduce` to rebuild analyses from saved records. Open **Research Pilot → Phase 10C Research** for matched traces and evaluator-only solver evidence. [Research report](reports/PHASE_10C_RESEARCH_REPORT.md) · [Reproduction](reports/PHASE_10C_REPRODUCIBILITY.md)

### Phase 10D · Measurement and long horizons

`make phase10d-status` compares completed and planned enrollment. `make phase10d-reproduce` rebuilds derived evidence without repeating inference. See [reproduction](reports/PHASE_10D_REPRODUCIBILITY.md) and [feedback and dataset definitions](docs/research/phase10d_data_dictionary.md).

### Phase 10E · Durable full enrollment

The [canonical status](docs/STATUS.md#phase-10e--closed-with-accepted-exception) records the owner's closure decision. The frozen enrollment and earlier execution windows are documented in the [execution guide](reports/PHASE_10E_EXECUTION_GUIDE.md) and [protocol](reports/PHASE_10E_EXPERIMENTAL_PROTOCOL.md). The [current research package](reports/PHASE_10E_COMPLETION_INDEX.md) links the paper, appendix, and evidence.
