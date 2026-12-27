# Reproduce Phase 10E evidence

The experiment takes its model identities, cell assignment, geometry, objective, budget, policy, deadlines and program hashes from the committed manifest. Each accepted and rejected reply has its original request, model response, decision clock, parsed action, and delivered cue. Journal records and terminal gzip traces have distinct roles. The durable database is local operational state and remains outside Git.

```sh
make phase10e-audit
make phase10e-test
make phase10e-status
make phase10e-verify
```

Verify reads immutable gzip artifacts and checks hashes, exact request reconstruction and terminal engine state. It reports outstanding rows explicitly. During the authorized analysis window `make phase10e-reproduce` regenerates analyses from evidence without model inference. The running supervisor handles the cutoff and automatic first analysis. Once the authorized window ends, do not start a new run without explicit authorization. Timed-out derived analyses remain pending.
