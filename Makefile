# Run from the repository root. Local bootstrap uv takes precedence when present.
UV ?= $(if $(wildcard .tools/bin/uv),.tools/bin/uv,uv)
.PHONY: setup start test doctor
setup:
	$(UV) sync --locked --group dev
	npm --prefix frontend ci
	npm --prefix frontend run build
start:
	@test -f frontend/dist/index.html || (echo "Run make setup first"; exit 1)
	$(UV) run --locked python -m backend.app
test:
	$(UV) run --locked pytest -q
	npm --prefix frontend run build
doctor:
	$(UV) --version
	$(UV) run --locked python --version
	node --version
	npm --version
	$(UV) run --locked python -c "from backend.config import Settings; print(Settings.from_env())"

.PHONY: dataset-import dataset-validate dataset-export dataset-summary dataset-graphs dataset-test
dataset-import dataset-validate dataset-export dataset-summary dataset-graphs:
	$(UV) run --locked python -m research.dataset $(@:dataset-%=%)
dataset-test:
	$(UV) run --locked pytest -q tests/test_dataset.py

.PHONY: agent-play
agent-play:
	$(UV) run --locked python -m experiments.vault_play $(ARGS)

.PHONY: vault-demo vault-agent-demo vault-test vault-verify vault-audit
vault-demo:
	$(UV) run --locked python -m games.play_vault --vault $(ARGS)
vault-agent-demo:
	$(UV) run --locked python -m experiments.vault_play --vault --layout corridor $(ARGS)
vault-test:
	$(UV) run --locked pytest -q tests/test_demo_vault.py tests/test_persistence.py
vault-verify:
	$(UV) run --locked python -m experiments.phase05 historical
vault-audit:
	$(UV) run --locked python -m experiments.phase05 audit

.PHONY: vault-status
vault-status:
	$(UV) run --locked python -m experiments.phase05 status

.PHONY: dashboard demo ui-test browser-test
dashboard demo: start

ui-test:
	npm --prefix frontend run build
	node --test frontend/tests/stream.mjs

browser-test: ui-test
	$(UV) run --locked python frontend/tests/isolated.py

.PHONY: diagnosis-import diagnosis-test diagnosis-graphs diagnosis-replay diagnosis-dungeon
diagnosis-import:
	$(UV) run --locked python -m experiments.phase09 export
	$(UV) run --locked python -m diagnosis.store
diagnosis-test:
	$(UV) run --locked pytest -q tests/test_phase09.py
	$(UV) run --locked python -m diagnosis.validation
diagnosis-graphs:
	$(UV) run --locked python -m diagnosis.figures
diagnosis-replay:
	$(UV) run --locked python -m experiments.phase09_branches
diagnosis-dungeon:
	$(UV) run --locked python -m experiments.phase09 dungeon
