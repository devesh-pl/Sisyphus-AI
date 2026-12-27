# Phase 10C reproducibility

Run from the authorized checkout with the existing uv lock. The two active GGUF files and the rejected candidate are under data/models. Verify their digests against the prospectively committed protocol and qualification manifests. Use a single loopback server on port 8766.

```sh
make phase10c-audit
make phase10c-status
make phase10c-reproduce
make phase10c-test
make start
```

Open Research Pilot and scroll to Phase 10C Research. Filter by policy and group, select a record, and compare its public moves with the matched neutral record. Expand the separate evaluator solver evidence. The full calibration and split summaries can be regenerated using saved traces. The boundary-level feature and label file is generated locally and omitted from Git because it is derived.

For an interrupted locked run use `make phase10c-resume`. Incomplete uncertain inference files remain locally for review. Successful runs are reused. The code checks that the protocol manifest is already present at Git HEAD. `make phase10c-qualify`, `make phase10c-layouts`, `make phase10c-plan`, `make phase10c-freeze` and `make phase10c-smoke` are the preparatory operations. Do not overwrite historical qualification templates or the committed protocol when designing a replication. Use a separate versioned roster instead.
