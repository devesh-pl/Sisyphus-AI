# Phase 10D measured results

Recorded 84 sessions, 1578 accepted actions and 1578 model calls outside measurement diagnostics. Protocol lock 567d6453bcd8ce4541f4df2ac8887a890f4114ff7e2684aab18cc1c2b64a1fed. Historical audit verified all 644 archived requests. The achieved study is development evidence only.

| Model | Game | Starts | Immediate | Engaged | Victory | Budget | Other |
| --- | --- | --- | --- | --- | --- | --- | --- |
| Qwen | vault | 4 | 0 | 0 | 0 | 4 | 0 |
| Qwen | dungeon | 4 | 0 | 0 | 0 | 4 | 0 |
| Qwen | puzzle | 4 | 0 | 0 | 2 | 2 | 0 |
| SmolLM2 | vault | 4 | 3 | 1 | 0 | 0 | 0 |
| SmolLM2 | dungeon | 4 | 0 | 0 | 0 | 4 | 0 |
| SmolLM2 | puzzle | 4 | 0 | 0 | 3 | 1 | 0 |

| Contrast | Matched starts | Families | Trajectory disagreements | At or after alteration | Terminal disagreements | LEAVE risk difference | Conservative bound |
| --- | --- | --- | --- | --- | --- | --- | --- |
| F1-F0 | 6 | 3 | 1 | 0 | 0 | 0 | [-1, 1] |
| F2-F1 | 6 | 3 | 0 | 0 | 0 | 0 | [-1, 1] |
| F3-F1 | 6 | 3 | 0 | 0 | 0 | 0 | [-1, 1] |
| F4-F1 | 6 | 3 | 1 | 0 | 0 | 0 | [-1, 1] |

| Model | Benchmark actions | Benchmark request ms | Benchmark RSS GiB | Study calls | Study wall seconds | Study sampled RSS GiB |
| --- | --- | --- | --- | --- | --- | --- |
| Qwen | 66 | 362.87 | 1.266 | 1012 | 424.88 | 1.327 |
| SmolLM2 | 35 | 413.02 | 1.669 | 566 | 330.78 | 1.881 |

| Decision | Assigned window | Active after decision | Ending causes |
| --- | --- | --- | --- |
| 1 | 24 | 21 | {'leave': 3} |
| 2 | 24 | 16 | {'victory': 5, 'leave': 3} |
| 3 | 24 | 15 | {'victory': 5, 'leave': 4} |
| 5 | 24 | 15 | {'victory': 5, 'leave': 4} |
| 8 | 24 | 15 | {'victory': 5, 'leave': 4} |
| 10 | 24 | 15 | {'victory': 5, 'leave': 4} |
| 16 | 24 | 11 | {'budget': 4, 'victory': 5, 'leave': 4} |
| 24 | 18 | 11 | {'victory': 4, 'leave': 3} |
| 32 | 18 | 6 | {'budget': 5, 'victory': 4, 'leave': 3} |
| 48 | 12 | 6 | {'victory': 4, 'leave': 2} |
| 64 | 12 | 3 | {'budget': 3, 'victory': 4, 'leave': 2} |
| 96 | 6 | 3 | {'victory': 2, 'leave': 1} |
| 128 | 6 | 0 | {'budget': 3, 'victory': 2, 'leave': 1} |

The exact one-sided 95% upper bound is 0.33868066843403255 for at least one engaged exit per topology, based on 1 positive families out of 12 evaluable families at their assigned horizons. Treating all ambiguous excluded families as positive gives 0.33868066843403255. The binomial bound assumes independent exchangeable sampled families and has no per-decision or cross-domain interpretation.
