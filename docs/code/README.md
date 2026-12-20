# Foundation inventory

| File | Interface and behavior |
|---|---|
| backend/config.py | Settings reads SISYPHUS_PORT and SISYPHUS_DB. Rejects out-of-range ports. Defaults use the repository data directory. |
| backend/db.py | migrate(path) creates parent directories, obtains a SQLite write transaction and commits revision 1 once. Filesystem and newer-version errors abort startup. |
| backend/app.py | create_app(settings) runs the migration at startup and emits a JSON readiness event. GET /api/health returns status and schema_version. A static mount serves frontend/dist. Running the module binds loopback. |
| backend/contracts.py | Strict Pydantic records version observations, actions, outcomes, seeds and evaluator traces. Serialize trace.observation for the agent. Seeds, reachability and state hashes belong to audit. Unknown keys raise ValidationError. Only caller-approved visible board symbols belong in board. |
| frontend/index.html, frontend/src/main.tsx, frontend/src/style.css | HTML mounts the React evaluator console. The graphical frontend inventory below covers navigation, state subscriptions and responsive styling. |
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

## Phase 03 · Game and evaluator interfaces

| File | Inputs, outputs and failure handling |
|---|---|
| games/vault_maze.py | fixture(seed, sealed, budget) creates immutable v1 geometry. Layout validates symbols, dimensions, required tiles and budget. initial and legal_actions construct the start and current mask. advance returns a new State and event, rejects play after termination and charges invalid actions. Game wraps reset, step and trusted same-layout checkpoints. |
| games/spatial.py | transform(layout, name) returns oriented geometry and a Mapping describing vectors, positions, actions and full dynamic state. Name must be one of ORIENTATIONS. |
| games/play_vault.py | render formats the visible board. main reads commands from stdin until a terminal event or end-of-input. Start with python -m games.play_vault. |
| solvers/vault_maze.py | solve(rows) accepts validated ASCII geometry and returns the shortest witness or exhaustive failure plus expanded-state count. Result.classification compares physical distance with the supplied budget. |
| experiments/verify_spatial.py | verify_geometry checks tile bijection and adjacency. verify_graph checks action masks and transitions from each active state. verify_family independently solves all orientations and replays viable witnesses. manifest builds the complete deterministic certificate set and fails on discrepancies. |
| tests/test_vault_maze.py | Regresses seed behaviour, action and budget rules, snapshot replay, rotation direction, exhaustive transition checks, certificates, alternate seeds and board boundaries. |

The CLI calls only the game engine and transform module. The independent solver accepts map rows on the evaluator side. The [manual](../../reports/MANUAL_RUN_GUIDE.md) shows the normal entry point and [fixture records](../../outputs/phase-03/transformations.json) show example outputs.

## Phase 04 · Autonomous gameplay

See the [module inventory and artifact contract](vault_agent.md) for the local decision path, operator controls, memory rules, replay and independent evaluation.

## Phase 05 · Completion and release

[Live service, audit schema and evaluator interfaces](demo_vault.md) · [Independent verifier, archive evaluation and persistence metrics](completion_verifier.md)

## Phase 06 · Graphical evaluator

The [frontend inventory](frontend.md) lists the source files, controls and browser checks. See the [renderer](game_renderer.md), [WebSocket contract](websocket.md), [session manager](session_manager.md), [verified archive](replay_viewer.md) and [behaviour measures](behaviour_dashboard.md) for inputs, outputs, ownership and error handling. The backend and frontend share the same loopback origin.

## Phase 07 · Three-game interface

See the [registry](game_registry.md), [Dungeon](dungeon.md), [Puzzle Chamber](puzzle_chamber.md) and [reference search](independent_solvers.md). The [feature schema](../research/cross_game_feature_schema.md), [failure labels](../research/failure_prediction_targets.md) and [action evaluator](../research/action_regret.md) document the offline pipeline.

## Phase 08 · Research data and replay

The [database inventory](experiment_database.md), [export and testing guide](dataset_export.md) and [explorer implementation](dataset_explorer.md) document the migration, archive importer, estimands, feature boundaries, CLI, figures and UI entry points. [Decision 0009](../decisions/0009-engineering-dataset.md) records the choice of immutable source material and transactional projections.
