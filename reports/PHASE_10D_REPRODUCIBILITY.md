# Reproduce Phase 10D

Use the authorized checkout, installed GGUF files matching the locked checksums, and the existing uv environment. Keep port 8766 reserved for one local llama.cpp process.

```sh
cd ~/Downloads/Sisyphus-AI
make phase10d-audit
make phase10d-status
make phase10d-test
make phase10d-reproduce
make start
```

Open Research Pilot and scroll to Phase 10D Measurement and Long-Horizon Study. Filter by model, game, budget, policy, objective, topology or ending. Select an episode and compare its measured requests and canonical actions with the matched neutral arm when present. Solver evidence is available only in its evaluator section.

The reproduction target reconstructs the feedback correction, engine replays, predictions subject to the event gates, reports and figures from saved evidence. It does not run a model. The prospective feature export is generated locally and ignored in Git. Inference preparation commands include phase10d-qualify, phase10d-diagnostics, phase10d-benchmark, phase10d-smoke, and phase10d-freeze. Never overwrite the locked roster for a new study.

Use `make phase10d-resume` only for an interrupted run belonging to the same committed fingerprint. A compatible checkpoint replays accepted actions. An uncertain in-flight request remains a blocker and must be investigated without silently resampling it.
