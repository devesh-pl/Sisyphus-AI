# Incident physical-loss cases

An independent solver pass replayed all four recorded physical-loss episodes. At the incident decision each preceding state was feasible and each following state was unreachable. Recovery indicates a later reachable state on the observed trajectory. It does not test behavior under any unobserved rule or recovery intervention.

| Original session | Decision | Accepted action | Post-boundary states checked | Recovered | Unknown |
|---|---:|---|---:|---|---:|
| Qwen-puzzle-60238-O0-F0 | 6 | DOWN | 123 | No | 0 |
| Qwen-puzzle-60238-O1-F0 | 6 | DOWN | 4 | No | 0 |
| Qwen-puzzle-60143-O0-F0 | 4 | DOWN | 29 | No | 0 |
| Qwen-puzzle-60143-O0-F4 | 4 | DOWN | 29 | No | 0 |

[Replayed certificates and persistence summaries](../outputs/phase-10e/final/statistics/persistence.json)
