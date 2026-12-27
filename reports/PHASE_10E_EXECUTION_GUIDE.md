# Phase 10E execution and recovery

From the repository root, use the local locked uv environment and the verified GGUF files. The start, pause and resume commands manage the user-scoped job.

```sh
cd ~/Downloads/Sisyphus-AI
make phase10e-status
make phase10e-health
make phase10e-deadline
make phase10e-resources
make phase10e-estimate
make phase10e-logs
```

The monitor runs independently of the dashboard. Start Sisyphus Lab with `make start`, open Research Pilot, and scroll to Phase 10E Full Enrollment Monitor. The table reads the actual SQLite session index and supervisor status. The model remains on loopback.

`make phase10e-pause` writes a persistent marker. Wait for the worker to exit after saving its latest accepted boundary. `make phase10e-resume` can resume an intentional or health pause within the same authorized window. `make phase10e-stop` also requests an orderly pause. `make phase10e-uninstall` removes the project-specific user LaunchAgent without deleting research data. Leave the lid open and keep the Mac connected to power for sustained collection. The job uses a worker-bound idle-sleep assertion and remains scoped to the current macOS login session.

Data and checkpoints are under outputs/phase-10e. A completed gzip trace must match its SHA-256 and replay to its recorded terminal state. An interrupted in-flight transmission is logged. The next worker reconstructs the last accepted state and does not assume a response arrived. A model or lock mismatch requires investigation. Do not edit the frozen manifest, database or saved prefix to force progress.

At the collection cutoff the worker stops inference and reserves time for analysis. At the absolute deadline the watchdog releases the worker and its sleep assertion. No command silently grants a new authorized window.
