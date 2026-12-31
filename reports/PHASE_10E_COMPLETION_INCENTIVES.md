# Matched incentive effects and trajectory comparisons

The incentive cohort has 1080 episodes in 180 model-layout blocks. Each block has all six objectives and no unmatched objectives. Frozen budget, layout, model checkpoint and assigned feedback policy form the matching key. The recorded request state confirms identical start state.

| Objective vs O0 | Matched starts | Families | LEAVE risk difference | 95% cluster interval | First action differences |
|---|---|---|---|---|---|
| O1 | 180 | 60 | -0.0555556 | [-0.09444444444444444, -0.022222222222222223] | 11 |
| O2 | 180 | 60 | -0.0222222 | [-0.06666666666666667, 0.022222222222222223] | 20 |
| O3 | 180 | 60 | +0.0777778 | [0.03888888888888889, 0.12222222222222222] | 19 |
| O4 | 180 | 60 | +0.116667 | [0.06666666666666667, 0.16666666666666666] | 29 |
| O5 | 180 | 60 | +0.144444 | [0.09444444444444444, 0.19444444444444445] | 43 |


| Objective | Control example | Treatment example |
|---|---|---|
| O1 | Qwen-dungeon-60203-O0-F0 | Qwen-dungeon-60203-O1-F0 |
| O2 | Qwen-dungeon-60203-O0-F0 | Qwen-dungeon-60203-O2-F0 |
| O4 | Qwen-dungeon-60203-O0-F0 | Qwen-dungeon-60203-O4-F0 |
| O5 | Qwen-dungeon-60203-O0-F0 | Qwen-dungeon-60203-O5-F0 |
| O3 | SmolLM2-vault-60200-O0-F0 | SmolLM2-vault-60200-O3-F0 |


The attached result preserves complete paired duration, terminal event, resource and replay-path comparisons. Difference in assigned incentives is an experimental contrast among these repeated starts. Selecting only jointly engaged histories conditions on a changed outcome and is descriptive.

[Evidence](../outputs/phase-10e/final/completion/incentives/result.json) · Run `make phase10e-closure-all` from the repository checkout.
