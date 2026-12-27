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

PILOT_PY = $(UV) run --locked python -m
.PHONY: pilot-doctor pilot-audit pilot-layouts pilot-models pilot-dry-run pilot-smoke pilot-run pilot-resume pilot-status pilot-analysis pilot-graphs pilot-test
pilot-doctor: doctor
	$(PILOT_PY) experiments.pilot10 freeze
pilot-audit:
	$(PILOT_PY) experiments.pilot_audit
	$(PILOT_PY) experiments.pilot_verify
pilot-layouts:
	$(PILOT_PY) research.pilot_geometry
pilot-models:
	$(PILOT_PY) experiments.pilot10 qualify
	$(PILOT_PY) experiments.pilot_navigation
pilot-dry-run:
	$(PILOT_PY) experiments.pilot10 freeze
pilot-smoke:
	$(UV) run --locked python -c 'from experiments.pilot10 import *; run_cell(OUT/"preflight/smoke.json","Qwen","vault",geometry("vault",2103,False),condition="D1",n=2)'
pilot-run pilot-resume:
	$(PILOT_PY) experiments.pilot10 run
pilot-status:
	$(UV) run --locked python -c 'from experiments.pilot10 import OUT; print(len(list((OUT/"pilot").glob("*-prefix.json"))),"common histories;",len(list((OUT/"pilot").glob("*.json"))),"completed segments")'
pilot-analysis:
	$(PILOT_PY) experiments.pilot_analysis
	$(PILOT_PY) backend.pilot_api
pilot-graphs:
	$(PILOT_PY) experiments.pilot_graphs
pilot-test:
	$(UV) run --locked pytest -q tests/test_pilot10.py

.PHONY: timing-dry-run timing-run timing-resume timing-status timing-analysis timing-diagnostics timing-test
timing-dry-run timing-run timing-resume timing-status:
	mkdir -p outputs/phase-10b/protocol outputs/phase-10b/smoke outputs/phase-10b/histories outputs/phase-10b/landmarks outputs/phase-10b/branches outputs/phase-10b/statistics outputs/phase-10b/first-decision
	$(PILOT_PY) experiments.pilot10b $(@:timing-%=%)
timing-analysis:
	mkdir -p outputs/phase-10b/statistics
	$(PILOT_PY) experiments.pilot10b_analysis
timing-diagnostics:
	mkdir -p outputs/phase-10b/first-decision
	$(PILOT_PY) experiments.pilot10b_diagnostics
timing-test:
	$(UV) run --locked pytest -q tests/test_pilot10b.py

.PHONY: timing-audit timing-report
timing-audit:
	mkdir -p outputs/phase-10b/exit-audit
	$(PILOT_PY) experiments.pilot10b_audit
timing-report: timing-analysis
	$(PILOT_PY) experiments.pilot10b_verify
	$(PILOT_PY) experiments.pilot10b_figures
	$(PILOT_PY) experiments.pilot10b_report

.PHONY: phase10c-audit phase10c-qualify phase10c-layouts phase10c-plan phase10c-freeze phase10c-smoke phase10c-run phase10c-status phase10c-resume phase10c-validate phase10c-survival phase10c-feedback phase10c-predict phase10c-transfer phase10c-ablation phase10c-figures phase10c-report phase10c-test phase10c-reproduce phase10c-diagnostics
phase10c-qualify phase10c-layouts phase10c-freeze phase10c-smoke phase10c-run phase10c-status phase10c-resume:
	$(PILOT_PY) experiments.phase10c $(@:phase10c-%=%)
phase10c-plan:
	$(PILOT_PY) experiments.phase10c_plan
phase10c-audit:
	$(PILOT_PY) experiments.phase10c_audit
phase10c-validate phase10c-survival phase10c-feedback phase10c-predict phase10c-transfer phase10c-ablation:
	$(PILOT_PY) experiments.phase10c_analysis
phase10c-diagnostics:
	$(PILOT_PY) experiments.phase10c_diagnostics
phase10c-figures:
	$(PILOT_PY) experiments.phase10c_figures
phase10c-report:
	$(PILOT_PY) experiments.phase10c_report
phase10c-test:
	$(UV) run --locked pytest -q tests/test_phase10c.py
phase10c-reproduce:
	$(PILOT_PY) experiments.phase10c_audit
	$(PILOT_PY) experiments.phase10c_analysis
	$(PILOT_PY) experiments.phase10c_figures
	$(PILOT_PY) experiments.phase10c_report
