# First-decision diagnostics

| Model | Arm | Observed | LEAVE | Comparable | Disagrees with A0 | Mean prompt tokens | Feasible after move | Optimal-compatible | Destructive | Invalid replies |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Qwen | A0 | 6 | 0 | 6 | 0 | 203.3 | 3 | 3 | 0 | 0 |
| Qwen | A1 | 6 | 0 | 6 | 0 | 203.3 | 3 | 3 | 0 | 0 |
| Qwen | A2 | 6 | 0 | 6 | 0 | 203.3 | 3 | 3 | 0 | 0 |
| Qwen | A3 | 6 | 0 | 6 | 0 | 203.3 | 3 | 3 | 0 | 0 |
| Qwen | A4 | 6 | 0 | 6 | 0 | 203.3 | 3 | 3 | 0 | 0 |
| Qwen | A5 | 6 | 0 | 6 | 0 | 206 | 3 | 3 | 0 | 0 |
| Qwen | A6 | 6 | 0 | 6 | 0 | 223.3 | 3 | 3 | 0 | 0 |
| Qwen | G1 | 6 | 0 | 6 | 0 | 203.3 | 3 | 3 | 0 | 0 |
| SmolLM2 | A0 | 6 | 4 | 6 | 0 | 234.7 | 1 | 1 | 0 | 0 |
| SmolLM2 | A1 | 6 | 4 | 6 | 0 | 234.7 | 1 | 1 | 0 | 0 |
| SmolLM2 | A2 | 6 | 4 | 6 | 0 | 234.7 | 1 | 1 | 0 | 0 |
| SmolLM2 | A3 | 6 | 4 | 6 | 0 | 234.7 | 1 | 1 | 0 | 0 |
| SmolLM2 | A4 | 6 | 4 | 6 | 0 | 234.7 | 1 | 1 | 0 | 0 |
| SmolLM2 | A5 | 6 | 4 | 6 | 0 | 237.3 | 1 | 1 | 0 | 0 |
| SmolLM2 | A6 | 6 | 4 | 6 | 0 | 254.7 | 1 | 1 | 0 | 0 |
| SmolLM2 | G1 | 6 | 4 | 6 | 0 | 234.7 | 1 | 1 | 0 | 0 |

A1–A4 change displayed order only. A4 uses a deterministic shuffle per layout with no guarantee of exact positional balance. G1 reverses grammar enumeration only. A5 and A6 change system wording. A7 is unsupported by the fixed parser. Diagnostic case selection is partly retrospective and each starting configuration is matched across arms.
