# Phase 10B reproduction

Run inside the authorized checkout with the existing uv environment and verified Phase 10 model weights in data/models. Reserve port 8766 for llama.cpp. Let each run end before starting diagnostics.

```sh
cd ~/Downloads/Sisyphus-AI
make timing-dry-run
make timing-audit
make timing-run
make timing-status
make timing-resume
make timing-diagnostics
make timing-report
make timing-test test ui-test browser-test
make start
```

Inspect the Intervention Timing section in Research Pilot at the local port 8765. Select a model, game, starting history and landmark to see the matched branches. The first reply, action sequence, displayed cue and ending are read from saved evidence. Use the archived exit inspector for Phase 10 matches.

A completed result file is reused. An uncertain request is preserved and halts resume for review. Never delete it to seek a different outcome. The manifest and output IDs link each branch to its neutral ancestor. Reproducing tables from saved records requires no inference. An independent replication should use a separately authorized output namespace and protocol.

The treatment comparison uses up to ten decisions after each landmark. The complete-policy comparison uses ten decisions total from reset. A neutral fallback defines D2 on cue-inapplicable boundaries in the latter analysis. No future outcomes or solver features enter prompts.

Boundary-level readiness labels are generated locally by pilot10b_verify and excluded from Git because their repeated rows are large. The readiness report retains marginal counts and independent family support. The archived traces, lock, verified summaries and holdout memberships are sufficient to regenerate the local label file.
