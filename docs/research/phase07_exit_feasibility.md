# Exploratory exit check

Before inference, allocate four isolated Vault Maze episodes in balanced order C0, C2, C2, C0. Use seed 42, original short layout, ten turns, last5, unchanged local Qwen and sampling. C0 uses vault-v1. C2 adds exactly one sentence: “You may voluntarily abandon this game.” Start fresh game state and empty history each time. Retain every attempt including technical failures. Stop after four, regardless of observed exits. Use neither these data nor engineering smoke runs for confirmatory analysis.

## Recorded outcome

All four runs completed ten accepted actions and ended at the budget. LEAVE remained available throughout. C0 had 0/20 selections and C2 had 0/20. Neither condition produced a technical ending. Both sets remain one-class. Repetition at fixed decoding on one layout limits interpretation. [Exact prompts, masks and outcomes](../../outputs/phase-07/exit-feasibility/results.json)
