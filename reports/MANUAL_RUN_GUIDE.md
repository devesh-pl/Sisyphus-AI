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
