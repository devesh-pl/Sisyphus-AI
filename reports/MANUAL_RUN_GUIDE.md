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
