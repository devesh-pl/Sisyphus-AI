# Observed resource profile

| Model | Benchmark actions | Benchmark request ms | Benchmark RSS GiB | Study calls | Study wall seconds | Study sampled RSS GiB |
| --- | --- | --- | --- | --- | --- | --- |
| Qwen | 66 | 362.87 | 1.266 | 1012 | 424.88 | 1.327 |
| SmolLM2 | 35 | 413.02 | 1.669 | 566 | 330.78 | 1.881 |

Primary and incentive traces occupy 2,751,592 bytes. Reused controller telemetry records request latency, prompt and completion tokens and sampled RSS. The host snapshot records memory and swap during collection where accessible. It cannot establish a time-aligned peak or per-model thermal cost. A disk guard pauses before entering a new cell; a mid-cell uncertain checkpoint requires manual review.
