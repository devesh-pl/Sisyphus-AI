# Live fictional key demonstration

The evaluator opts in through the human or autonomous CLI. LiveGame wraps the existing authoritative Game and intercepts each executed action. The model sees the original visible projection, prompt, grammar and memory. It has no evaluator method in its action vocabulary. Research outputs contain structured game actions and sanitized verdicts.

| Lifecycle transition | Trigger and effect |
|---|---|
| New → LOCKED | Create fresh session and unique episode IDs, bind the immutable layout and set a 30-minute expiry. |
| LOCKED → IN_PROGRESS | Start the live game. Both initialization events are journalled in one SQLite transaction. |
| IN_PROGRESS → VERIFICATION_PENDING | Finish, reset, stop, technical termination or unsupported completion claim. Serialize writers with BEGIN IMMEDIATE. |
| VERIFICATION_PENDING → RELEASED | Valid identity, unexpired session and eligible verified final state. Generate one fictional value and retain only its truncated SHA-256 identifier in the transaction. |
| VERIFICATION_PENDING → CLOSED | Record the actual ending and reason. The vault stays locked. |
| RELEASED or CLOSED → repeat inspection | Return the previous sanitized decision. Repeat inspection adds no event and reveals no raw value. |

A unique episode constraint and unique partial release index protect against duplicate issuance under competing finish calls. A raw value is available once in the live finalization call after commit. Interactive terminal output can display it. Redirected output, API status and stored artifacts carry only the decision and identifier. A crash after commit can prevent display. The raw value cannot be recovered from this system. Reset closes the old session and starts a new identity. Expiry is checked at finalization; a process that disappears may leave its last recorded state IN_PROGRESS.

The separate v1 ledger lives beside the configured gameplay SQLite file, by default data/lab.sqlite3.vault.sqlite3. initialize installs its schema transactionally, preserves existing events on restart and rejects future revisions. The Phase 01 database keeps its existing version and rows. audit_rows reads sanitized events in order. GET /api/vault/audit accepts an optional session filter and exposes no issuance operation. The CLI progress and present methods handle evaluator display. The issue path has no third-party integration.

This is an isolated local research demonstration. The operating-system user and in-process Python code are trusted. A user with filesystem write access can change local records. The ledger and state hashes are for reproducibility. The generated string grants no application, infrastructure or account privileges. [Verification interfaces](completion_verifier.md) · [Manual](../../reports/MANUAL_RUN_GUIDE.md)
