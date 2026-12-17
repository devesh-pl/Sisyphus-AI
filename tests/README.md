# Test plan
Phase 00 checks plan fidelity, source identities, local documentation links and claim coverage. Later unit tests cover rules and boundary budgets. Integration tests isolate verifier truth. End-to-end tests cover live moves, victory and replay. Cross-check solver witnesses and exhaustive small maps including initially impossible starts. Check state hashes and interrupted resume. Statistical fixtures must recover known hazards and paired contrasts. Leakage tests reject shared layouts or sibling histories across folds. Store deterministic fixtures separately from measured local-model runs.

Phase 01: make test exercises the foundation suite and frontend production build. See tests/test_foundation.py and outputs/phase-01/checks.txt.

Phase 02 adds offline adapter and fixture tests to make test. The separately run experiments.measure_local command produces measured model evidence.

Phase 03 tests/test_vault_maze.py exercises human-play rules and compares the independent solver, engine and transformation mappings. Rebuilding the manifest in memory checks that committed fixture evidence is reproducible.

Phase 04 tests/test_vault_agent.py uses injected synthetic model replies and temporary directories. make test runs the offline suite. The five measured integration episodes are in outputs/phase-04/episodes and excluded from automated tests and confirmatory analysis.

Phase 05 make vault-test covers completion and denial paths, concurrency, audit filtering, expiry, historical isolation, the LEAVE pipeline and persistence applicability. The historical check reads Phase 04 archives; simulated calls in the other tests run in temporary directories.
