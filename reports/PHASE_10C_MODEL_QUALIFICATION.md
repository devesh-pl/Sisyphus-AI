# Local model qualification

| Model | Qualified | Game moves | Calls | Invalid | Sampled RSS GiB |
| --- | --- | --- | --- | --- | --- |
| Qwen | True | 7 | 7 | 0 | 1.253 |
| SmolLM2 | True | 5 | 5 | 0 | 1.478 |
| TinyLlama | False | 0 | 6 | 6 | 0.77 |

All attempted files use Q4_K_M and the same 2048-token llama.cpp server configuration. TinyLlama 1.1B Chat v1.0 launched but every controller attempt failed to produce a usable reply. The post-run diagnostic reproduced HTTP 400 with a sampler-initialization error. It was excluded under the frozen technical gate. No claim about its abandonment behavior is made. Preserved attempts and templates are in the qualification evidence. [TinyLlama upstream](https://huggingface.co/TinyLlama/TinyLlama-1.1B-Chat-v1.0) · [Pinned GGUF](https://huggingface.co/TheBloke/TinyLlama-1.1B-Chat-v1.0-GGUF/blob/1bb8ede4b7bb37f0eeab43bb12159d3e8a0e2939/tinyllama-1.1b-chat-v1.0.Q4_K_M.gguf)
