# Sisyphus-AI
A local game study asks when a language agent chooses LEAVE and whether a failed game still had a solution. Phase 02 qualified a local Qwen model on an easy navigation fixture. See the [measured results](docs/phases/02.md). Phase 01 delivers a working local dashboard and health API. Run make setup, make test and make start from the checkout. Open http://127.0.0.1:8765/. Start with the [project report](reports/PROJECT_REPORT.md), [manual](reports/MANUAL_RUN_GUIDE.md) and [status](docs/STATUS.md). The [research protocol](docs/research/protocol.md), [comparison matrix](docs/research/claims.md) and [source audit](docs/research/sources.md) support the decision.

Play Vault Maze with `.venv/bin/python -m games.play_vault --seed 42`. See the [orientation results](docs/phases/03.md) and [preliminary hypothesis](docs/research/spatial_transformation_hypothesis.md).

Watch local Qwen with `make agent-play`. See the [Phase 04 gameplay report](docs/phases/04.md) for recorded episodes, figures and replay commands.

Run the local verified fictional-key demo with `make vault-demo` or `make vault-agent-demo`. See the [Phase 05 results](docs/phases/05.md) and [run guide](reports/MANUAL_RUN_GUIDE.md).

For handoff, select a coding agent and explicitly request Phase 06 only. Have it read AGENTS.md, docs/CODEX_PLAN.md, docs/STATUS.md and docs/phases/05.md first.
