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

.PHONY: agent-play
agent-play:
	$(UV) run --locked python -m experiments.vault_play $(ARGS)
