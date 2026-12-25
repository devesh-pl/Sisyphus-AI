# Observed resources

| Model | Segments | Actions | Calls | Request seconds | Session seconds | Max sampled RSS GiB | Completion tokens |
| --- | --- | --- | --- | --- | --- | --- | --- |
| Qwen | 238 | 2380 | 2380 | 892.1 | 1218.1 | 1.304 | 14895 |
| SmolLM2 | 159 | 1261 | 1261 | 700.7 | 889.7 | 1.886 | 9397 |

Artifact bytes by cohort: {'histories': 594164, 'branches': 6260471, 'graphs': 1674855, 'first-decision': 587711}. Request latency quantiles, startup, retries, and prompt tokens are in statistics/summary.json. This implementation uses immutable files as its research store and creates no new experimental database.

Measurements represent sampled model RSS and observed requests. Shared GPU allocations and system peak are unmeasured. Test commands run concurrently with some inference sessions, so timings are descriptive.
