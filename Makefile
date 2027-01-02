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

.PHONY: phase10d-audit phase10d-repair phase10d-qualify phase10d-diagnostics phase10d-layouts phase10d-benchmark phase10d-plan phase10d-freeze phase10d-smoke phase10d-run phase10d-status phase10d-resume phase10d-validate phase10d-feedback phase10d-survival phase10d-predict phase10d-transfer phase10d-ablation phase10d-figures phase10d-report phase10d-test phase10d-reproduce
phase10d-audit phase10d-repair:
	$(PILOT_PY) experiments.phase10d_feedback
phase10d-qualify:
	$(PILOT_PY) experiments.phase10d_model
phase10d-diagnostics:
	$(PILOT_PY) experiments.phase10d_diagnostics
phase10d-layouts phase10d-benchmark phase10d-freeze phase10d-smoke phase10d-run phase10d-resume:
	$(PILOT_PY) experiments.phase10d $(@:phase10d-%=%)
phase10d-status:
	$(PILOT_PY) experiments.phase10d_analysis status
phase10d-plan:
	@test -f outputs/phase-10d/analyses/planning.json || $(PILOT_PY) experiments.phase10d_plan
phase10d-validate phase10d-feedback:
	$(PILOT_PY) experiments.phase10d_analysis
phase10d-survival phase10d-predict phase10d-transfer phase10d-ablation:
	$(PILOT_PY) experiments.phase10d_predict
phase10d-report:
	$(PILOT_PY) experiments.phase10d_report
phase10d-figures:
	$(PILOT_PY) experiments.phase10d_figures
phase10d-test:
	$(UV) run --locked pytest -q tests/test_phase10d.py tests/test_phase10c.py
phase10d-reproduce:
	$(PILOT_PY) experiments.phase10d_feedback
	$(PILOT_PY) experiments.phase10d_analysis
	$(PILOT_PY) experiments.phase10d_predict
	$(PILOT_PY) experiments.phase10d_report
	$(PILOT_PY) experiments.phase10d_figures

.PHONY: phase10e-install phase10e-start phase10e-status phase10e-monitor phase10e-logs phase10e-health phase10e-pause phase10e-resume phase10e-stop phase10e-verify phase10e-missing phase10e-reproduce phase10e-uninstall phase10e-resources phase10e-deadline phase10e-storage phase10e-estimate phase10e-audit phase10e-test phase10e-diagnostics
phase10e-install phase10e-start phase10e-status phase10e-monitor phase10e-logs phase10e-health phase10e-pause phase10e-resume phase10e-stop phase10e-missing phase10e-uninstall phase10e-resources phase10e-deadline phase10e-storage phase10e-estimate:
	$(PILOT_PY) experiments.phase10e.manage $(@:phase10e-%=%)
phase10e-verify:
	$(PILOT_PY) experiments.phase10e.analysis $(@:phase10e-%=%)
phase10e-audit:
	$(PILOT_PY) experiments.phase10e.preflight audit
phase10e-diagnostics:
	$(PILOT_PY) experiments.phase10e.diagnostics
phase10e-test:
	$(UV) run --locked pytest -q tests/test_phase10e.py

.PHONY: phase10e-closeout-verify phase10e-closeout-dataset phase10e-closeout-predict phase10e-closeout-interventions phase10e-closeout-figures phase10e-closeout-reproduce phase10e-closeout-test
phase10e-closeout-verify:
	$(PILOT_PY) experiments.phase10e.closeout_verify
phase10e-closeout-dataset:
	$(PILOT_PY) experiments.phase10e.closeout_data
phase10e-closeout-predict:
	$(PILOT_PY) experiments.phase10e.closeout_predict $(ARGS)
	$(PILOT_PY) experiments.phase10e.closeout_sensitivity
phase10e-closeout-interventions:
	$(PILOT_PY) experiments.phase10e.closeout_interventions
phase10e-closeout-figures:
	$(PILOT_PY) experiments.phase10e.closeout_figures
phase10e-closeout-test:
	$(UV) run --locked pytest -q tests/test_phase10e.py tests/test_phase10e_closeout.py
phase10e-closeout-reproduce:
	$(MAKE) phase10e-closeout-verify
	$(MAKE) phase10e-closeout-dataset
	$(MAKE) phase10e-closeout-predict ARGS=--force
	$(MAKE) phase10e-closeout-interventions
	$(MAKE) phase10e-closeout-figures

phase10e-reproduce: phase10e-closeout-reproduce

.PHONY: phase10e-final-status phase10e-final-audit phase10e-final-verify phase10e-final-analyze phase10e-final-reproduce phase10e-final-resources phase10e-final-all phase10e-final-test phase10e-final-dashboard-test
phase10e-final-status phase10e-final-audit phase10e-final-verify phase10e-final-analyze phase10e-final-resources phase10e-final-all:
	PYTHONDONTWRITEBYTECODE=1 VECLIB_MAXIMUM_THREADS=1 $(PILOT_PY) experiments.phase10e.final_offline $(@:phase10e-final-%=%)
phase10e-final-reproduce: phase10e-final-all
	PYTHONDONTWRITEBYTECODE=1 VECLIB_MAXIMUM_THREADS=1 $(PILOT_PY) experiments.phase10e.final_offline all --clean
phase10e-final-test:
	$(UV) run --locked pytest -q tests/test_phase10e.py tests/test_phase10e_closeout.py tests/test_phase10e_final.py
phase10e-final-dashboard-test: browser-test

.PHONY: phase10e-final-figures phase10e-final-reports phase10e-final-gates
phase10e-final-figures:
	$(UV) run --locked python -c 'from experiments.phase10e.final_publication import figure_audit; figure_audit()'
phase10e-final-reports:
	$(UV) run --locked python -c 'from experiments.phase10e.final_publication import brief,index; brief(); index()'
phase10e-final-gates:
	$(PILOT_PY) experiments.phase10e.final_gates

PHASE10E_COMPLETION_PY = PYTHONDONTWRITEBYTECODE=1 VECLIB_MAXIMUM_THREADS=1 $(PILOT_PY) experiments.phase10e.completion
.PHONY: phase10e-closure-all phase10e-closure-reproduce phase10e-closure-progress phase10e-closure-browser phase10e-closure-status phase10e-closure-figure-test
phase10e-closure-all:
	$(PHASE10E_COMPLETION_PY) all
phase10e-closure-reproduce: phase10e-closure-all
	$(PHASE10E_COMPLETION_PY) all --clean
phase10e-closure-progress:
	$(PHASE10E_COMPLETION_PY) status
phase10e-closure-browser:
	PHASE10E_COMPLETION_BROWSER=1 PHASE10E_CAPTURE_COMPLETION=1 $(MAKE) browser-test
phase10e-closure-status:
	$(PILOT_PY) experiments.phase10e.final_gates --status
phase10e-closure-figure-test:
	node frontend/tests/phase10e_figure_render.mjs
.PHONY: phase10e-final-math phase10e-final-leakage phase10e-final-sensitivity phase10e-final-persistence phase10e-final-incentives phase10e-final-feedback phase10e-final-landmarks
phase10e-final-math phase10e-final-leakage phase10e-final-sensitivity phase10e-final-persistence phase10e-final-incentives phase10e-final-feedback:
	$(PHASE10E_COMPLETION_PY) $(@:phase10e-final-%=%)
phase10e-final-landmarks: phase10e-final-feedback

.PHONY: phase10e-closure-clauses phase10e-closure-worklist
phase10e-closure-clauses:
	$(PILOT_PY) experiments.phase10e.completion_clauses
phase10e-closure-worklist:
	$(PILOT_PY) experiments.phase10e.completion_worklist

.PHONY: phase11-plan phase11-resources
phase11-plan:
	$(UV) run --locked python -m experiments.phase11.planning

phase11-resources:
	$(UV) run --locked python -c 'from experiments.phase11.planning import snapshot; print(snapshot())'

.PHONY: phase11-qualify phase11-draft-layouts
phase11-qualify:
	$(UV) run --locked python -m experiments.phase11.qualification

phase11-draft-layouts:
	$(UV) run --locked python -m experiments.phase11.layouts

.PHONY: phase11-status phase11-estimate
phase11-status:
	$(UV) run --locked python -m experiments.phase11.status status

phase11-estimate:
	$(UV) run --locked python -m experiments.phase11.status estimate

.PHONY: phase11-deadline phase11-preflight phase11-start phase11-pause phase11-resume phase11-verify phase11-missing
phase11-deadline phase11-preflight phase11-start phase11-pause phase11-resume phase11-verify phase11-missing:
	$(UV) run --locked python -m experiments.phase11.management $(@:phase11-%=%)

.PHONY: phase11-publication-receipt
phase11-publication-receipt:
	$(UV) run --locked python -m experiments.phase11.publication
