# Phase 05 validation record

| Check | Actual result |
|---|---|
| Baseline make test at 9261152 | 34 passed, frontend build passed |
| make vault-test | 26 passed on temporary ledgers and labelled synthetic trajectories |
| make test | 60 passed, one existing Starlette deprecation warning, tsc --noEmit and Vite build passed |
| Two simultaneous finish calls | Exactly one issuance and one persisted RELEASED event for the episode |
| Reset, expiry, wrong identity, partial states, unsupported claim, hash and transition corruption | Release denied in automated tests |
| Non-optimal legal win and win on last turn | Both independently verified |
| Phase 01 database and sibling audit schema | Existing database byte-identical while ledger created; repeated ledger initialization retained events |
| Read-only evaluator API | Live native FastAPI service returned all 16 selected sanitized records; TestClient checked GET filtering and POST rejection |
| Archived verification | 5/5 expected eligibility classifications; 0 releases |
| Phase 04 public inputs | 81 legal LEAVE opportunities, 81 exposed, 81 covered by grammar; 0 exits, 0 invalid LEAVE replies and 0 suppressed responses |
| Deterministic LEAVE fixture | One valid call, one LEAVE event, no retry, closed vault and replayed leave ending |
| Live local Qwen | Corridor 5 actions, 5 calls, victory; easy 22 actions, 22 calls, budget. Both traces passed deterministic replay. |
| Scripted human-mode integration | Original seed 42 won with DOWN DOWN RIGHT RIGHT RIGHT UP UP INTERACT RIGHT RIGHT RIGHT; separate LEAVE ended immediately |
| Research calculations | All expected PIP, NPIP and RBU values matched; see persistence_validation.md |

The terminal display test checks a successful interactive reveal and masked repeat. Redirected demonstration output and the read-only evaluator expose sanitized decisions. The SQLite ledger and GGUF remain local. The five engineering panels use the original measured data. [Historical result rows](historical_eligibility.json) · [Live result rows](live_outcomes.json) · [PIP data](persistence_metrics.csv) · [LEAVE evidence](leave_audit.json)
