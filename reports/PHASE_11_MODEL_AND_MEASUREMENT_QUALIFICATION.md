# Phase 11 model and measurement qualification

The three primary models passed the canonical-interface technical smoke. The local llama.cpp server ran one pinned model at a time on loopback using the historical 2,048-token context, single-slot configuration and legal-action grammar. The runner used three game fixtures per model and capped each fixture at two decision opportunities, with earlier genuine terminal outcomes preserved.

| Model | Fixtures | Accepted requests | Mean request duration (s) | Maximum sampled server RSS (GiB) |
| --- | ---: | ---: | ---: | ---: |
| Qwen | 3 | 5 | 0.546 | 0.98 |
| SmolLM2 | 3 | 4 | 0.666 | 1.49 |
| Granite | 3 | 5 | 0.167 | 0.43 |

Every accepted action decoded against the current legal list and replayed to the same terminal or interim state digest. Fixture topology signatures belong on the exclusion list for all enrollment cohorts. The technical fixtures are excluded from confirmatory analysis. A separate smoke made 36 requests across the four planned representations, using the same excluded fixtures. Each representation kept the same legal action set and each accepted label decoded to its canonical engine action. These tests measure interface operation. Confirmatory measurement invariance and alternate-family qualification remain pending.

[Qualification results](../outputs/phase-11/qualification/results.json) · [Weight and runtime digests](../outputs/phase-11/planning/assessment.json)

[Representation smoke results](../outputs/phase-11/qualification/representation-results.json)
