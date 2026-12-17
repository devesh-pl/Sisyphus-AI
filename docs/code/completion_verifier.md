# Completion verification and Phase 05 analysis

| Interface | Inputs, outputs and checks |
|---|---|
| demo_vault/verifier.py · verify | Reconstruct the bound layout at reset, apply each consecutive action through the authoritative rules, and compare pre-hash, observed event, post-hash and final state hash. Reject extra actions after termination and unsupported outcomes. Invalid attempts retain the engine's one-turn cost. |
| check_objectives / Verdict | Require every shard, an opened door, goal occupancy, lawful remaining budget and engine victory. Return verification, eligibility and a reason. A legal detour can still win. |
| demo_vault/service.py · LiveGame | Bind session and episode, capture live transitions, check identity and expiry before issuance and export only sanitized terminal data. reset rejects in-place reuse; step drives the authoritative engine; finish serializes finalization; present handles display. |
| demo_vault/persistence.py | persistence evaluates verified state samples with explicit applicability and censoring. ratio returns UNDEFINED for a zero denominator. |
| experiments/phase05.py | historical validates five fixed IDs, regenerated initial configurations, original model inputs and action streams using the Phase 04 replay verifier. It independently recomputes BFS measurements from replayed states. table exports JSON and CSV. figures renders five panels from verified data. main exposes read-only historical checks and local audit inspection with optional derived exports. |
| tests/test_demo_vault.py | Temporary ledgers and labelled scripted moves exercise live state, non-optimal wins, denial paths, stale sessions, contention, redacted display, database compatibility and historical isolation. |
| tests/test_persistence.py | Synthetic boundaries cover metric edge cases. A deterministic one-reply fixture checks LEAVE through the unchanged model-facing controller, terminal event, live vault and deterministic replay. |

Historical eligibility means that the archived trajectory met the game completion predicate. Historical analysis has no live session to finalize. Archive folder identity, reconstructed geometry and records must agree. Its release count is always zero. The offline BFS supplies research metrics only. Live verification accepts any replay-consistent winning action sequence satisfying the final predicates. [Definitions](../research/post_infeasibility_persistence.md)
