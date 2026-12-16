# Foundation inventory

| File | Interface and behavior |
|---|---|
| backend/config.py | Settings reads SISYPHUS_PORT and SISYPHUS_DB. Rejects out-of-range ports. Defaults use the repository data directory. |
| backend/db.py | migrate(path) creates parent directories, obtains a SQLite write transaction and commits revision 1 once. Filesystem and newer-version errors abort startup. |
| backend/app.py | create_app(settings) runs the migration at startup and emits a JSON readiness event. GET /api/health returns status and schema_version. A static mount serves frontend/dist. Running the module binds loopback. |
| backend/contracts.py | Strict Pydantic records version observations, actions, outcomes, seeds and evaluator traces. Serialize trace.observation for the agent. Seeds, reachability and state hashes belong to audit. Unknown keys raise ValidationError. Only caller-approved visible board symbols belong in board. |
| frontend/index.html, frontend/src/main.tsx, frontend/src/style.css | HTML entry mounts a React status panel. It fetches health on load and manual refresh, reports request failure and cancels stale requests. CSS supplies the responsive layout. |
| frontend/package.json, frontend/package-lock.json, frontend/tsconfig.json | npm ci recreates the dependency tree. Build performs strict type checking followed by Vite bundling. |
| pyproject.toml, uv.lock, .python-version | Python 3.12 runtime and dev requirements, resolved package hashes and interpreter selection. |
| Makefile | setup installs both locks and builds the UI. start requires compiled assets. doctor prints versions and parsed settings. test runs synthetic tests and a production build. |
| tests/test_foundation.py | Uses a temporary SQLite database and synthetic trace. Exercises repeat migration, future revision rejection, health, serialization, input rejection and config bounds. |

Data flows from the browser to the health route and back to the status panel. The route reads the revision established during startup. The schema classes are reusable contracts for later games. The tracked empty directories reserve game, agent, solver, vault, diagnosis, research and experiment modules and local data storage.

## Phase 02 · Navigation feasibility

- agents/local.py constructs the visible prompt, posts to the fixed loopback server with a timeout, extracts usage and validates the chosen action against the legal list.
- experiments/navigation.py defines the visible number line and deterministic transitions. It runs independent model decisions and seeded random controls under identical action masks, logging each attempt and bounded retry to a new run directory.
- experiments/measure_local.py verifies the file digest before starting one server, measures startup, system swap and macOS process peak RSS, and stops the server when the benchmark ends.
- tests/test_navigation.py exercises terminal rules, illegal output retention, retry exhaustion and absence of fallback actions using synthetic responses.
