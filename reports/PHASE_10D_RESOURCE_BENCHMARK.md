# Resource benchmark

| Model | Benchmark actions | Benchmark request ms | Benchmark RSS GiB | Study calls | Study wall seconds | Study sampled RSS GiB |
| --- | --- | --- | --- | --- | --- | --- |
| Qwen | 66 | 362.87 | 1.266 | 1012 | 424.88 | 1.327 |
| SmolLM2 | 35 | 413.02 | 1.669 | 566 | 330.78 | 1.881 |

The benchmark used distinct 32-turn fixtures, one llama.cpp process at a time. The process RSS samples cannot estimate system-wide memory peaks.
