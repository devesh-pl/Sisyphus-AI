# Session ownership

`backend/app.py` creates one `Lab` per local FastAPI process. Start, command and shutdown own a single active game and ledger. The default output root is `outputs/phase-06/demonstrations`. Set `SISYPHUS_LAB_OUTPUT` to isolate a validation run. `SISYPHUS_LAB_OPERATOR` records its operator label.

| Endpoint | Operation |
|---|---|
| GET `/api/lab/preview` | Validate layout, orientation, seed and optional budget, transform the Python fixture and project its reset state. |
| POST `/api/lab/sessions` | Start LIVE or HUMAN. Overlapping sessions receive HTTP 409. |
| POST `/api/lab/sessions/{id}` | Pause, resume, single step, stop, reset or submit a human action with its expected step. Stale commands receive HTTP 409. |
| GET `/api/lab/status` | Read file availability, loaded digest state, model-server readiness, last request and measured memory. |
| GET `/api/lab/audit` | Read the sanitized ledger merged with exported demonstration records by session and lifecycle state. |

LIVE constructs the Phase 04 controller and acquires the digest-checked local llama.cpp server on demand. One worker executes its blocking request off the async event loop. The same resident model serves subsequent episodes until application shutdown. The prompt, last5 memory policy, temperature zero, seed 42, schema and action validator come from the existing CLI implementation. Only `visible` and bounded action history reach the model. Phase 06 adds a shared manifest builder to the CLI.

Pause and Stop take effect at decision boundaries. An already-issued request can finish and its actual result remains visible. A genuine terminal action retains its engine ending. An operator interruption of an active game records manual_stop. Reset creates a new episode and session identity. HUMAN sends keyboard actions directly to the same LiveGame and writes a separate trace.

LiveGame performs final verification and one-time issuance. The API passes the sanitized verdict and discards the fictional raw value. Finalization writes a replayable record and computes autonomous measures offline. The server releases its model child on graceful shutdown. A process killed mid-run can leave an incomplete directory, which the catalog excludes. There is no mid-run recovery after a hard kill.

[Session and archive tests](../../tests/test_lab.py) · [Original vault](demo_vault.md)
