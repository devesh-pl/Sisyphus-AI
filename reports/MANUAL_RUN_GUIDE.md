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
