# Use a separate makefile so the original collection Makefile remains sealed.
PY := .venv/bin/python -B
.PHONY: phase11-status phase11-verify phase11-missing phase11-resources phase11-report phase11-reproduce
phase11-status:
	$(PY) -m experiments.phase11.closeout_evidence status
phase11-verify:
	$(PY) -m experiments.phase11.management verify
phase11-missing:
	$(PY) -m experiments.phase11.management missing
phase11-resources:
	$(PY) -c 'from experiments.phase11.planning import snapshot; print(snapshot())'
phase11-report:
	$(PY) -m experiments.phase11.figures
	$(PY) -m experiments.phase11.reporting
phase11-reproduce:
	$(PY) -m experiments.phase11.closeout --clean
	$(PY) -m experiments.phase11.figures --directory outputs/phase-11/closeout-clean
	$(PY) -m experiments.phase11.reporting --directory outputs/phase-11/closeout-clean
	$(PY) -m experiments.phase11.closeout_evidence compare
