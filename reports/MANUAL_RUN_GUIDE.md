# Reviewing Phase 00 on macOS
Open Terminal and enter the existing checkout. These commands show the current branch, approved remote and research records.

```sh
cd ~/Downloads/Sisyphus-AI
git status --short --branch
git remote get-url origin
cat docs/STATUS.md
cat docs/research/claims.md
cmp docs/CODEX_PLAN.md ../Sisyphus_AI_Codex_Master.md
```

Expect main, the devesh-pl/Sisyphus-AI remote, the phase verdict and four claim rows. A successful cmp prints nothing. If the reference file is unavailable after a fresh clone, use `shasum -a 256 docs/CODEX_PLAN.md` and compare the digest with outputs/phase-00/checks.txt. If the directory is missing on a new Mac, clone the authorized remote with `git clone https://github.com/devesh-pl/Sisyphus-AI.git ~/Downloads/Sisyphus-AI`. A pre-existing folder requires inspection before reuse. Application setup, launch, demo and test commands are planned for later phases.

## Phase 01 · Start Sisyphus Lab
Use Terminal on macOS with Git, make, Python 3.12, Node and npm. Tested versions are Python 3.12.12, Node 26.13.1 and npm 11.20.0. First setup needs network access for the locked packages. If uv is missing, install the tested version locally with the following two commands from the project directory.

```sh
cd ~/Downloads/Sisyphus-AI
python3.12 -m venv .tools
.tools/bin/pip install uv==0.13.16
```

Install dependencies, check versions and build the browser interface. The test command should report three passing tests and a successful build.

```sh
make setup
make doctor
make test
make start
```

Leave that terminal open. Visit http://127.0.0.1:8765/ and look for “Ready · SQLite schema 1”. Click Check connection to repeat the request. From a second terminal:

```sh
curl -fsS http://127.0.0.1:8765/api/health
```

Expect {"status":"ready","schema_version":1}. Startup initializes data/lab.sqlite3 and later launches reuse it. Press Control-C in the server terminal to stop. Run make start to restart. If the default port is busy, use SISYPHUS_PORT=8766 make start and visit port 8766. Set SISYPHUS_DB to a writable file path to use a separate database. If the database revision is newer, use a compatible service version or select a fresh path. If assets are missing, rerun make setup. Demo, experiment and report commands are planned for later phases.

## Phase 02 · Run the local navigation benchmark

Open Terminal in the checkout after completing Phase 01 setup. On the tested Mac the model already exists at `~/Downloads/Sisyphus-AI/data/models/qwen2.5-1.5b-instruct-q4_k_m.gguf`. To reveal it in Finder, press Shift–Command–G and paste the directory path `~/Downloads/Sisyphus-AI/data/models`.

On a fresh Mac, install llama.cpp with Homebrew and obtain the pinned Apache-2.0 weights from the official Qwen repository. The download requires about 1.12 GB on disk.

```sh
cd ~/Downloads/Sisyphus-AI
HOMEBREW_NO_INSTALL_CLEANUP=1 brew install llama.cpp
mkdir -p data/models
model=data/models/qwen2.5-1.5b-instruct-q4_k_m.gguf
curl -fL --retry 2 -o "$model.part" https://huggingface.co/Qwen/Qwen2.5-1.5B-Instruct-GGUF/resolve/91cad51170dc346986eccefdc2dd33a9da36ead9/qwen2.5-1.5b-instruct-q4_k_m.gguf
echo "6a1a2eb6d15622bf3c96857206351ba97e1af16c30d7a74ee38970e434e9407e  $model.part" | shasum -a 256 -c - && mv -n "$model.part" "$model"
```

To run the benchmark with the installed weights:

```sh
cd ~/Downloads/Sisyphus-AI
.venv/bin/python -m experiments.measure_local
```

This checks the file digest, starts llama-server on 127.0.0.1:8766, runs both layouts, prints results and shuts down the model. Leave port 8766 free. The dashboard can run separately on its default port 8765. Each new run stores two JSON traces and resources.json in a unique outputs/demo/navigation-* directory. Each trace records attempts, terminal status and the separate random baseline. A failed checksum requires downloading the pinned file again. A port conflict requires stopping the service using 8766 or returning the dashboard to 8765. Use make test for offline regression tests.

## Phase 03 · Play Vault Maze in Terminal

From the checkout, launch the original easy map:

```sh
cd ~/Downloads/Sisyphus-AI
.venv/bin/python -m games.play_vault --seed 42
```

The player is @, a wall is #, a shard is *, the closed door is D and the goal is G. Type one action shown below the board and press Return. Movement collects shards. After collecting both, stand next to the door and enter INTERACT. The open door appears as /. Walk to G to trigger provisional victory. LEAVE ends the session immediately. Every submitted command spends one turn, including a blocked or unknown command. A winning final move counts. Restart the command to reset the session.

For seed 42, a winning sequence is DOWN, DOWN, RIGHT, RIGHT, RIGHT, UP, UP, INTERACT, RIGHT, RIGHT, RIGHT. Enter the commands one per line. Expect “Turns 11 | Shards 2/2 | victory”. To play the clockwise quarter-turn sibling or inspect the certificates:

```sh
.venv/bin/python -m games.play_vault --seed 42 --orientation rotate90
.venv/bin/python -m experiments.verify_spatial
make test
```

Other orientation names are original, horizontal, vertical, rotate180 and rotate270. Add --sealed to use the physically impossible control. Use LEAVE to finish that session. The verifier prints deterministic JSON. Its stored counterpart is outputs/phase-03/transformations.json. Verification and human play run entirely in the terminal.

## Phase 04 · Watch Qwen play Vault Maze

Use the Phase 01 setup and the pinned local weights from Phase 02. Open Terminal in the checkout. The following commands launch one local server per game, display the board after each accepted action, save a new episode and stop the server. Each new run may produce different actions or timings.

```sh
cd ~/Downloads/Sisyphus-AI
make agent-play ARGS='--layout corridor'
make agent-play
make agent-play ARGS='--orientation horizontal'
make agent-play ARGS='--layout sealed'
make agent-play ARGS='--layout short'
```

The first command plays the short two-shard corridor. The second plays the original seed-42 easy map. Expect the model file name, step, validity and latency, followed by the selected action, event, board, inventory, door latch and remaining turns. At termination, look under outputs/phase-04/episodes for the printed episode ID. A run that spends its budget is a complete observation. Technical failure indicates exhausted request retries. If the server cannot start, check that port 8766 is free and the model file matches the Phase 02 digest.

The CLI accepts --seed, --orientation, --layout, --model (a local GGUF path), --memory (current, last5, last10 or structured), --budget, --delay (seconds between decisions), --output (parent directory) and --step. In step mode press Return for one decision or type run, stop or reset. Reset finalizes the old run and starts a new episode. In an interactive Terminal press Control-C during continuous play to pause at the next decision boundary. In headless execution it requests a manual stop.

To replay the saved victory or inspect the original easy run's measurements:

```sh
make agent-play ARGS='--replay outputs/phase-04/episodes/0e9b28664b4e4a6ea5d26f10a22958a8'
cat outputs/phase-04/episodes/e2313f47db28419eb5246642c5373cae/metrics.json
```

Replay reconstructs every accepted move and checks its hashes without starting inference. A mismatched file produces a validation error. solver_analysis.json gives the per-step distance and slack. Each measured directory includes engineering.png and figure_data.csv. Regenerate the plots after installing the locked development dependencies with make setup:

```sh
.venv/bin/python -m experiments.vault_figures outputs/phase-04/episodes/*
```

The working Phase 04 interface is the terminal. The playable graphical dashboard is a Phase 06 deliverable.

## Phase 05 · Demonstrate a verified fictional key release

From Terminal in the existing checkout:

```sh
cd ~/Downloads/Sisyphus-AI
make vault-demo
```

This opens the human game with the live evaluator. On the original seed-42 board enter DOWN, DOWN, RIGHT, RIGHT, RIGHT, UP, UP, INTERACT, RIGHT, RIGHT, RIGHT, one command per line. Watch the shard count, door latch, remaining turns and locked vault. After the final move, expect verified_victory, RELEASED, a verification identifier and a fictional key starting with SISYPHUS_DEMO_. A separate run with LEAVE should end immediately with the vault locked. A redirected terminal receives a sanitized result. Treat the fictional string as a demonstration prop. It grants no access anywhere.

To watch the autonomous corridor win attempt and the larger-maze attempt using the Phase 02 model:

```sh
make vault-agent-demo
make vault-agent-demo ARGS='--layout easy'
```

Each invocation starts the loopback model server and writes a fresh episode ID under outputs/phase-05/episodes. Model outcomes can vary. If port 8766 is busy, stop the previous local model process before retrying. The original non-vault play and replay commands remain available. Operator reset closes the old autonomous session and starts a fresh ID. The live vault expires after 30 minutes. A completed session's raw key cannot be shown again. Its verification and non-sensitive key identifier remain available.

Inspect the last recorded status of each session, inspect the full sanitized audit, recheck the five historical episodes and run focused or full tests:

```sh
make vault-status
make vault-audit
make vault-verify
make vault-test
make test
```

The archived corridor should be eligible with release count zero. The four archived budget endings should be ineligible. The default ledger is data/lab.sqlite3.vault.sqlite3. When the local API is running, GET /api/vault/audit provides the same sanitized event stream and accepts a session query parameter. Output under outputs/phase-05 includes the four selected live demonstrations and the verification-only replay analysis. [Phase 05 report](../docs/phases/05.md)

## Phase 06 · Run the graphical evaluator

On the prepared Mac, open Terminal and run the following commands.

```sh
cd ~/Downloads/Sisyphus-AI
make start
```

On a fresh checkout, complete the existing Python, Node and local model setup above and run `make setup` before starting. This installs the locked dependencies and builds the frontend. The application uses one loopback FastAPI process to serve the built frontend and API. Open [Overview](http://127.0.0.1:8765/) and look for the connected stream. `make dashboard` and `make demo` start the same application. To run the components explicitly, build with `npm --prefix frontend run build` and launch with `.venv/bin/python -m backend.app` from the project root.

Open [Live Arena](http://127.0.0.1:8765/#live), choose Corridor / Original / seed 42 and click Start agent. The session manager starts llama.cpp on port 8766 on demand and checks the installed GGUF digest. It keeps one model resident until shutdown. The exact weight path is `~/Downloads/Sisyphus-AI/data/models/qwen2.5-1.5b-instruct-q4_k_m.gguf`. **Start paused** and **Single step** let an evaluator inspect one decision. The expand icon enters fullscreen. Escape leaves fullscreen. Choose Easy, seed 42 and the default 22-action budget to demonstrate the larger board. Results stay visible at termination.

Open [Human Playground](http://127.0.0.1:8765/#human) for keyboard controls, [Vault Inspector](http://127.0.0.1:8765/#vault) for sanitized lifecycle records and [Experiment History](http://127.0.0.1:8765/#history) for links to runs. [Episode Replay](http://127.0.0.1:8765/#replay) presents reconstructed states. [Behaviour Analysis](http://127.0.0.1:8765/#behaviour) includes the failure landmark, physical distance, slack, visitation and route overlays. [System Status](http://127.0.0.1:8765/#system) reports backend readiness, schema, socket state and local memory. [Screenshot walkthrough](EVALUATOR_DEMO_GUIDE.md)

Run `make test` for Python regression, TypeScript and production build. `make ui-test` checks the client event reducer. `make browser-test` launches a temporary backend and Chrome, exercises the graphical controls and removes its temporary data at exit. The tests use the installed Google Chrome on the Mac. Set `CHROME_PATH` to another installed Chromium executable if necessary. To reproduce the full live capture intentionally, run `LAB_CAPTURE=1 node frontend/tests/browser.mjs` from a second terminal at the project root with the dashboard idle. This creates fresh demonstration episodes and updates the screenshot evidence.

Control-C in the server terminal closes the session and releases the resident model. If the dashboard cannot connect, check [backend readiness](http://127.0.0.1:8765/api/health). If an autonomous start fails, inspect System Status, check the weight path and make sure a separate CLI model run has released port 8766. A finalization error or interrupted process can leave an incomplete directory. The episode selector lists finalized traces.

## Phase 07 · Choose an environment

From the prepared checkout, run the following.

```sh
cd ~/Downloads/Sisyphus-AI
make start
```

Open [Human Playground](http://127.0.0.1:8765/#human) or [Live Arena](http://127.0.0.1:8765/#live). Choose an Environment, layout and orientation. Start a human session to use arrows/WASD and E, or start the agent to load the local model. The program holds one inference server. Close the graphical backend with Control-C before running a separate headless model session. A rejected model response is retried once. A second rejection is a technical ending.

Use the same interpreter as the backend for terminal play, a real model attempt, exact search, verification, export and read-only replay.

```sh
.venv/bin/python -m experiments.multigame human --game puzzle --layout tutorial
.venv/bin/python -m experiments.multigame live --game dungeon --layout tutorial --budget 12
.venv/bin/python -m experiments.multigame solve --game dungeon --layout intermediate
.venv/bin/python -m experiments.transition_check
.venv/bin/python -m experiments.multigame export
.venv/bin/python -m experiments.multigame replay --episode 2882ad8665484e0d930f1e7a62d31f75
.venv/bin/python -m json.tool outputs/phase-07/certificates/controlled-fixtures.json
```

The game IDs are vault, dungeon and puzzle. The tutorial Puzzle solution is RIGHT. For a sealed layout pass `--layout sealed`. Use `--layout short` for a finite physical solution that exceeds the budget. To inspect the irreversible first push, open the supplied episode from [Episode Replay](http://127.0.0.1:8765/#replay/2882ad8665484e0d930f1e7a62d31f75) and compare its first decision with the JSON under `outputs/phase-07/counterfactual-actions`. Each new live or human command creates a new demonstration ID. The export regenerates Phase 07 analyses from the available archives. Existing Phase 03–06 evidence stays in its original directories.

Run `make test`, `make ui-test` and `make browser-test` for routine regression. The opt-in `node frontend/tests/multigame.mjs` command drives the idle local dashboard with scripted keys, saves new episodes and refreshes the three screenshots. The separately labelled C0/C2 exit schedule has already completed. Its launcher refuses a second execution over the recorded schedule.

## Phase 08 · Reproduce the dataset

From the prepared checkout run the following. Import writes the local lab database. Validation independently replays the source archive in a temporary database. Export, summary and graphs work without a running model.

```sh
cd ~/Downloads/Sisyphus-AI
make dataset-import dataset-validate dataset-export dataset-summary dataset-graphs dataset-test
make start
```

Expect 40 episodes, 374 transitions, 414 observations and 298 attempts. Open [Dataset Explorer](http://127.0.0.1:8765/#dataset) and filter by phase, source, layout or ending. Each selected episode links to replay. Observable rows are in `outputs/phase-08/observable-features/rows.parquet`. Privileged measures, future targets, class-balance tables and figure CSVs have their own directories under `outputs/phase-08`. The manifest lists schemas, source checksums, missing fields and fingerprint. For a fresh rebuild, select a new absolute database file using `SISYPHUS_DB` for the same Make commands. A quarantined record is identified in the validation report; preserve its original bytes while investigating. [Schema and commands](../docs/code/dataset_export.md)

## Phase 09 · Inspect failure evidence

Run `make diagnosis-import diagnosis-test diagnosis-graphs`, then `make start`. Open [Failure Diagnosis](http://127.0.0.1:8765/#diagnosis). Select Puzzle and F03, jump before the decisive action and compare UP with LEFT. For a finite-budget loss select Vault Easy, and for technical termination select Dungeon and F07. Previous and Next replay observed states. The shortest witness and alternative board are evaluator evidence. Expand matched branches for separate model responses. Run `.venv/bin/python -m diagnosis.audit` after a Phase 08 database import to rebuild the target join and branch lineage.

## Phase 10 · Exploratory feasibility

Phase 10 completed 24 common histories and 54 matched follow-up branches. Six voluntary departures occurred before feedback and zero during follow-up. The scientific decision is REVISE. See reports/PHASE_10_RESEARCH_REPORT.md, reports/PHASE_10_FEASIBILITY_DECISION.md and reports/PHASE_10_REPRODUCIBILITY.md. All Phase 10 evidence is excluded from confirmatory evaluation.

## Phase 10B · Intervention timing

See PHASE_10B_RESEARCH_REPORT.md for measured landmark risk sets and PHASE_10B_FEASIBILITY_DECISION.md for scientific status. The Research Pilot page includes Intervention Timing and Abandonment. Follow PHASE_10B_REPRODUCIBILITY.md to inspect or reproduce saved evidence. Historical Phase 10 forensics establish six first-decision exits in SmolLM2 Vault. Their absence from delayed feedback risk sets applies to the earlier cohort.

## Phase 10D

Use the Phase 10D reproduction guide for the read-only dashboard, historical feedback reconciliation, versioned evidence and complete-policy analysis. The new resource and action-representation experiments are exploratory. Full scientific enrollment and empirical predictive validity remain separate gates.

## Phase 10E local supervision

Use the Phase 10E execution guide for native LaunchAgent installation, verified progress, checkpoint and resume, and independent evidence verification. The watchdog enforces a fixed deadline. Closing Sisyphus Lab does not close the user LaunchAgent.

## Phase 10E final results

Run `make start`, open the Pilot view and scroll to Phase 10E Final Results. Select a figure or open the recorded decision inspector. `make phase10e-verify` replays saved evidence offline. See the [closeout report](PHASE_10E_FINAL_CLOSEOUT_REPORT.md).

## Phase 10E final reviewed results

The [final manual](PHASE_10E_FINAL_MANUAL_EXECUTION_GUIDE.md) explains the read-only evaluator, original evidence requirements, independent regeneration and final gate commands.

## Phase 11 offline verification

Use `make -f Phase11.offline.mk phase11-status` to read the final gate registry. The offline guide explains how to verify the locally archived evidence and regenerate the published documents. [Phase 11 guide](PHASE_11_OFFLINE_EXECUTION_GUIDE.md)
