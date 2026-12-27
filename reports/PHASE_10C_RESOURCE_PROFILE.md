# Measured resources

| Family | Sessions | Calls | Wall seconds | Request seconds | Mean request ms | Max sampled RSS GiB |
| --- | --- | --- | --- | --- | --- | --- |
| Qwen | 60 | 404 | 235.9 | 155.2 | 384.17 | 1.293 |
| SmolLM2 | 60 | 240 | 194.71 | 129.07 | 537.8 | 1.759 |

Primary traces occupy 1,308,508 bytes. RSS is sampled process residency, with system-level peak and thermal metrics unverified. Resuming refuses uncertain in-flight requests and the runner pauses before a cell when disk falls below 1 GiB.
