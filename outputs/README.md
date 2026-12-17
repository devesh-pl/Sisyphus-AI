# Evidence
Phase 00 documentation evidence is in phase-00/. Future runs use demo/, pilot/, confirmatory/ or diagnostic/ followed by immutable run ID. Keep manifests, hashes, test evidence and compact tables with each run. Large traces and model weights stay local. Record their digest and regeneration command in the run manifest.

Phase 01 foundation evidence is in phase-01/checks.txt.

Phase 02 measured number-line traces and process metrics live under demo/navigation-*/. The random baseline is labelled inside each layout record. Weights are excluded and can be restored from the pinned source in the manual.

Phase 03 deterministic fixture verification is in phase-03/transformations.json. checks.txt records the human-mode walkthrough and regression suite. See docs/phases/03.md for reproduction.

Phase 04 development episodes live under phase-04/episodes/<run-id> with manifests, raw structured actions, transitions, solver measurements, metrics, replay records, plots and CSVs. The aggregate index is phase-04/summary.csv.

Phase 05 stores sanitized final decisions and lifecycle events as JSON/CSV. outputs/phase-05 also contains two autonomous live episode traces, the five archived eligibility rows, persistence results, a LEAVE audit, a five-panel engineering figure and a validation report. Human-mode integration evidence is labelled scripted_cli.
