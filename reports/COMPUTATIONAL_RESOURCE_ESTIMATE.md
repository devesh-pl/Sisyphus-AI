# Computational cost

| Family | Calls | Mean request s | Mean startup s | Total wall s | Sampled RSS GiB | Prompt tokens | Completion tokens | Illustrative hours | Illustrative trace MiB |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Qwen | 480 | 0.37 | 1.325 | 249.6 | 1.286 | 102483 | 2938 | 3.01 | 38.7 |
| SmolLM2 | 246 | 0.477 | 1.221 | 159.3 | 1.581 | 57434 | 1838 | 3.6 | 38.8 |

{'trace_bytes': 1364701, 'graph_bytes': 1120427, 'index_bytes': 2080768, 'free_bytes': 45837496320}

RSS is sampled after individual requests. Illustrative hours extrapolate 21,600 decisions and 2,160 cold starts on one family. Costs exclude a third-family qualification, evaluator cost and larger retry rates.
