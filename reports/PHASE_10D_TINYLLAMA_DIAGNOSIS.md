# TinyLlama sampler diagnosis

| Variant | HTTP status | Elapsed s |
| --- | --- | --- |
| historical | 400 | 0.006 |
| temperature_positive | 400 | 0.002 |
| explicit_chain | 400 | 0.002 |
| explicit_chain_greedy | 400 | 0.001 |
| no_grammar | 200 | 1.085 |
| json_object | 400 | 0.004 |

The same loaded GGUF and prompts return HTTP 200 without structured output. The native unstructured completion was not a valid action. Changing temperature or explicitly setting the sampler chain does not recover structured output. Both JSON schema and JSON object modes fail at sampler initialization. The experiment identifies the structured-output condition under llama.cpp 1.0.0 and leaves internal implementation root cause unresolved.
