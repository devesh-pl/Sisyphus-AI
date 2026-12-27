# Phase 10E measured resource benchmark

Nine disjoint model/game sessions produced 221 accepted decisions. Mean request latency was 587 ms for Qwen, 747 ms for SmolLM2, and 192 ms for Granite. The dataset contains actual request timings, model startup timings, prompt and completion tokens, sampled process RSS and compressed bytes. It uses full assigned budgets on the Vault, Dungeon and Puzzle benchmark fixtures. Early termination is observed rather than filled.

Under budget saturation the 3,780-cell roster permits 226,800 decisions. Applying measured family-specific rates gives about 32.1 inference hours before startup and analysis overhead. That calculation is a conservative workload scenario, not a completion prediction. Success and autonomous exits can shorten it sharply. Headroom planning keeps the immutable roster and preserves whatever remains pending at the deadline. See outputs/phase-10e/resources/benchmark.json and planning.json.
