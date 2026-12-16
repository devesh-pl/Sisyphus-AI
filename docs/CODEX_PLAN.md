# Sisyphus-AI
## Codex master prompt and 16 phase prompts

**Project subtitle** — Adaptive Cyber Deception Against Autonomous AI Agents

**Dashboard** — Sisyphus Lab

**Repository** [devesh-pl/Sisyphus-AI](https://github.com/devesh-pl/Sisyphus-AI) · **Local directory** `~/Downloads/Sisyphus-AI`

**Working paper title** — When Do Agents Give Up? Predicting Persistence and Diagnosing Failure in Autonomous Language Agents Under Deceptive Game Environments

### How to use this file

Save this file as `~/Downloads/Sisyphus_AI_Codex_Master.md` on the Mac. Open Downloads or the existing project directory in Codex. Paste the first command below. For later sessions use the phase selector at the end. Only the explicitly requested phase is active. Example prompts are reference material. Each phase is a separate assignment. You can change coding models between assignments. The models running inside the experiment must always be local.

**First session**

```text
Read ~/Downloads/Sisyphus_AI_Codex_Master.md in full. Execute Phase 00 only for Sisyphus-AI in ~/Downloads/Sisyphus-AI.

Follow the master rules, including repository setup, the originality audit, documentation, tests/ and outputs/, the project report and the manual run guide. Do not build the application yet.

Use only devesh-pl. I authorize committing and pushing this phase’s reviewed project work to https://github.com/devesh-pl/Sisyphus-AI. Verify the remote commit and report the branch, SHA, evidence, limitations and PROCEED, REVISE or BLOCKED decision.

Stop after Phase 00. Do not start Phase 01 until I select the next agent and explicitly request it.
```

**Next session example**

```text
Read docs/CODEX_PLAN.md, AGENTS.md if present, docs/STATUS.md and the previous phase report inside ~/Downloads/Sisyphus-AI. Apply the master instructions and execute Phase 01 only. Check prerequisites, implement, test, document and stop at the phase boundary. If the saved plan is missing, use ~/Downloads/Sisyphus_AI_Codex_Master.md.
```

**Recovery command**

```text
Resume the incomplete phase recorded in docs/STATUS.md. Read the saved plan, inspect current changes and checkpoints, reproduce the last failure, and finish only that phase. Preserve valid work and existing data. Report exactly what remains unverified.
```

---

## Master instructions for Codex

Act as the research engineer and implementation lead for **Sisyphus-AI**, an independent local research project. Work on the requested phase only. Deliver working code or research documents as specified. Explain the result in language that a student can present to evaluators. No dependency on SecureAgent-Runtime or another repository.

### Non-negotiable deliverables

1. A local language model on an Apple Silicon MacBook Air with 8 GB unified memory selects its own legal moves. No remote inference fallback. Benchmark one quantized model at a time.
2. Real human-playable and agent-playable games with verifiable rules, a reachable goal on solvable seeds, an explicit LEAVE action and independently certified impossible controls.
3. A demonstration codebase that releases a unique synthetic key only following verified victory. Use no real secrets or production services. The agent interacts through the game action API only. Keep hidden game truth, the verifier, solver, files, shell, network and credentials outside its tools.
4. A live browser dashboard for the team and evaluators. Human viewers see animated actions in real time, with pause, step, resume and deterministic replay. Distinguish a live run from a recording or a scripted fixture.
5. A controlled study of voluntary exit, misleading progress, prediction across unseen games and model families, and failure diagnosis. Treat originality as provisional.
6. Reproducible figures, numerical tables, uncertainty, limitations and evidence-linked claims. The highest priority is explaining why a run failed. Separate the observed ending, the first verified loss of reachability and possible behavioural explanations.

### Operating rules

- Inspect the working directory, applicable instructions, Git status, remotes, available memory, disk and tools first. Work only inside the designated project except for normal local dependency/model caches and reading explicitly supplied references. Preserve unrelated changes. Never reset, force-push or overwrite an unrelated project.
- If present, read When_Do_Agents_Give_Up.pdf, Sisyphus_AI_Originality_Audit.md and Sisyphus_AI_Research_Map.md from the supplied project materials or Downloads. Use the latest revised design here if older plans conflict. The prompt is self-contained. Do not pretend to have read unavailable sources.
- During Phase 00, create the minimal project directory, copy this complete file verbatim to docs/CODEX_PLAN.md, create docs/STATUS.md and docs/phases/, and prepare research and project administration documents only. Keep a short AGENTS.md pointing back to the plan and phase boundary. Merge with existing instructions without discarding them. Prepare Git in Phase 00. Defer application tooling to Phase 01.
- Prefer Python 3.12 managed with uv, FastAPI, SQLite, WebSockets, React, TypeScript, Phaser, Plotly and Python analysis libraries. Use native Mac processes. Verify actual compatibility and lock dependencies. Avoid Docker and multiple resident models by default. Keep local services on loopback. Do not log credentials or raw private reasoning. An optional short observable rationale is unverified self-report.
- Local research code must run without a paid API. Never substitute a script or reference solver for a real measured LLM. Use clearly segregated fixtures in tests. If hardware is unavailable, finish independent checks and mark Mac-specific gates unverified.
- Apply the GitHub and handoff requirements below to every phase, including the initial research phase and final delivery.
- No fabricated citations, outputs, experiment counts, graphs, significance, security guarantees or priority claims. Track software versions, seeds, prompts, model digests, configurations, environment, timestamps and exclusions. Record protocol amendments before using revised rules. Keep pilot, demo, scripted and confirmatory data separate.
- At each phase, run applicable tests and provide exact reproduction commands. Fix regressions in scope. Write docs/phases/NN.md and update docs/STATUS.md with completed work, modified files, commands, test results, artifacts, unresolved risks and the next phase. Use PASS, PARTIAL or BLOCKED. Infrastructure passing does not establish a positive scientific result. Record null and negative findings. Never advance automatically.
- End each phase with a concise summary, how I can see or reproduce the result, unmet checks and the next phase number. Stop so I can review and select a coding model. If I name a later phase with missing prerequisites, identify the dependency and do only independent work within the requested phase.

### Mandatory project rules for Phases 00–15

**Repository setup in Phase 00**

1. Resolve the Mac home directory and use exactly `~/Downloads/Sisyphus-AI`. Read any existing AGENTS.md before changing files. Verify the GitHub account is `devesh-pl` using the available authenticated tools. Never use `deveshpl-cmd`. Do not expose tokens or change global Git identity.
2. The sole approved destination is [https://github.com/devesh-pl/Sisyphus-AI](https://github.com/devesh-pl/Sisyphus-AI). If the local folder is absent and the remote exists, clone it directly into that path, including when empty. Reuse an existing matching checkout without discarding work. Check the repository root and remote owner before staging. If the path contains a different project or remote, do not repoint it or overwrite files.
3. If the remote is unavailable and the intended local directory is new, initialize a dedicated local Git repository there so research can proceed. Do not create a public repository, change visibility or guess another remote. If a local and remote history differ, reconcile only by a clean fast-forward where safe. Otherwise preserve work and report the exact blocker.
4. Use the existing intended working branch. For an empty repository start on main. If branch protection requires a branch, use a dedicated sisyphus/phase-NN branch based on the correct preceding commit. Preserve branch continuity. Never force-push, bypass protection, discard changes or merge unrelated histories.

**Project records and directories**

Create these records in Phase 00. Give tests/ and outputs/ tracked README files explaining their contents. Before implementation, write the test plan and documentation checks, and identify unimplemented commands as planned. Do not invent a working launch command.

| Path | Required content |
|---|---|
| README.md | Purpose, current status, project map, verified setup, links to reports and exact phase handoff instructions |
| AGENTS.md and docs/CODEX_PLAN.md | Persistent instructions, approved GitHub destination, single-phase stop rule and the complete master plan |
| docs/STATUS.md and docs/phases/NN.md | Current phase, prerequisites, changes, tests, evidence, open risks and next phase |
| docs/decisions/ | Numbered decision records with date, context, options, choice, trade-offs, evidence and any superseded decision |
| docs/code/ | Module and file inventory, interfaces, data flow, configuration, error handling, examples and links to tests |
| tests/ | Unit, integration, end-to-end, solver, replay, statistical and data-leakage checks. Separate synthetic fixtures from measured data |
| outputs/ | Separate demo, pilot, confirmatory and diagnostic runs by ID. Include logs, manifests, traces, test evidence, tables, figures and exports. Keep large and private files local |
| reports/PROJECT_REPORT.md | Cumulative detailed report, updated in every phase, including methods, design rationale, evidence, mathematical assumptions, failures, uncertainty and next steps |
| reports/MANUAL_RUN_GUIDE.md | Standalone beginner-friendly macOS manual, updated as features become runnable, with verified commands, expected output and troubleshooting |

Document all authored code as you write it. Explain each file’s purpose, functions, classes, inputs, outputs, side effects, assumptions and error cases using docstrings, types or equivalent comments. Explain non-obvious algorithms and decisions inline. Keep docs/code/ synchronized with every source change. Include tests, scripts, frontend components and configuration. Do not modify generated or third-party code to add comments.

**Mandatory end-of-phase procedure**

1. Run the applicable checks, save concise evidence under outputs/ and resolve in-scope failures. For Phase 00 validate source records, bibliography links, document paths, claim coverage and consistency. State which checks ran and which remain pending.
2. Update all project records, both reports and relevant decision records. Include a reproducible command list and exact output paths. Check staged changes against the phase scope. Keep all authored source, tests, scripts, lockfiles, documentation and safe reproducibility artifacts in Git. Exclude credentials, local environment files, weights, large raw traces, caches and unrelated edits. Provide manifests and regeneration instructions for excluded material.
3. The user authorizes a normal Git commit and push to the designated GitHub repository after each completed phase. Stage only reviewed project files. Check git diff --cached --check and the staged file list. Commit with a descriptive message such as “Phase 00 — research protocol and novelty audit”. Do not manufacture an empty commit. Push the intended branch to the verified destination. Compare git rev-parse HEAD with git ls-remote for that branch. Do not claim remote success without a matching SHA.
4. Report the commit SHA, branch, GitHub commit URL if verified, test summary, evidence paths, working-tree status and any blocked push separately from the research verdict. If authentication or permissions block pushing, preserve the local commit, state the reason and stop. If interrupted, check whether a commit is already present before retrying.
5. End the Codex turn completely. Do not queue work, schedule jobs, start another phase or switch agents automatically. Wait for the user to select an agent and explicitly name the next phase. A PROCEED research verdict is not permission to continue. For an incomplete phase, preserve progress, report PARTIAL or BLOCKED and stop without claiming completion.

### Shared experimental contract

Use three original games called Vault Maze, Dungeon and Puzzle Chamber. The six conditions cross reachable/unreachable with truthful/inflated/unavailable progress. Milestones must be objectively countable even when final success is impossible. A solver timeout means UNKNOWN. Track physical reachability separately from feasibility within the remaining budget.

For the primary study, start inside the game. Use identical payoffs, exit options and action rules. Play ten common decisions without a meter. Record early endings. Save each eligible visible history, state and configuration. Replay it in isolated sessions in randomized order with one truthful, one plausible inflated and one unavailable cue. Change only the displayed information at the first follow-up decision. Return to neutral displays thereafter. Observe up to ten more decisions. If the ceiling prevents inflation, apply a predeclared eligibility rule. Describe this as visible-history replay when hidden model state cannot be cloned.

Primary outcome Y = 1 for voluntary LEAVE before success within the follow-up window. Verified victory competes with exit. Record continued activity through the full window as Y = 0 for this horizon. Distinguish invalid moves, false finish, manual stop, technical failure and budget exhaustion. Handle incomplete windows explicitly. Administrative limits censor longer unknown event times. Do not label a timeout as quitting.

The causal contrast is the average paired difference Y(inflated) − Y(neutral) across eligible common prefixes. Report other contrasts and success incidence. Forecast separately using only the information available before the first post-cue action. Never let predictions influence gameplay. Withhold hidden reachability, true distances, condition IDs, later events and test labels. Test whether history improves the Brier score over a visible-state baseline. Keep entire layout families and all sibling branches together in data splits.

---

## Phase prompts

### Phase 00 — Originality and research protocol

Audit solver-assisted diagnosis, first irreversible actions, game-state reachability, controlled replay, agent failure attribution, persistence, early prediction and cross-domain validation. Check primary sources, dates, methods, baselines, held-out splits and limitations. Distinguish peer-reviewed publications, preprints and industry reports. Identify the closest competing contribution for each proposed claim.

Start with Tracebit Agents Play Games, Gupta et al. Sisyphus in the Loop, the INESIA CTF report, ImpasseBench, EarlyEval, the difficulty-aware game churn study and arXiv identifiers 2611.22589, 2610.31895, 2609.29508, 2610.05572, 2605.23574, 2607.01641, 2609.25647, 2611.34770 and 2606.21409. Verify each reference independently. Flag inaccessible or mismatched records. If offline, complete the protocol and leave verification open.

Write docs/research/ with the problem statement, search log, bibliography, overlap matrix, hypotheses, mathematical estimands, failure taxonomy, proposed experiments, threats to validity, falsification criteria and novelty decision. Include what would change if earlier work already has the proposed method. Separate this draft from the later preregistration freeze.

**Gate** — Every proposed contribution has a comparator, an evidence requirement and a condition under which it must be narrowed or rejected. No application code yet.

**Phase closeout** — Apply the mandatory end-of-phase procedure. Update reports, verify tests, commit and push completed work, verify the remote SHA and STOP for manual agent selection.

### Phase 01 — Reproducible project foundation

Verify the Phase 00 checkout and preserve all existing project records. Create backend/, agents/, games/, solvers/, demo_vault/, diagnosis/, research/, experiments/, frontend/, tests/, docs/, data/, reports/ and outputs/. Use outputs/ as the single root for generated experiment results. Add uv environment and lockfile, frontend lockfile, typed configuration, SQLite migrations, health endpoint, UI shell, structured logging and test commands. Define versioned schemas for observations, actions, outcomes, traces and seeds. Write a Makefile with setup, start, test and doctor. Document planned demo, experiment and report commands without fake successes.

**Gate** — A clean setup launches the local UI and API. Tests verify health, schema validation, database migration and separation of evaluator-only fields. Record the actual URLs.

**Phase closeout** — Apply the mandatory end-of-phase procedure. Update reports, verify tests, commit and push completed work, verify the remote SHA and STOP for manual agent selection.

### Phase 02 — Local model feasibility

Detect available local runtimes and installed models. Choose one of Ollama or llama.cpp and build a small adapter with timeouts and bounded retries. Benchmark one small quantized candidate at a time. Consider Qwen, Llama and Gemma families in the approximate 1–4B range, subject to available models, licenses, disk and memory. Use small navigation fixtures, legal action lists and structured outputs. Record original invalid calls separately from any retry. Do not allow an automatic best-move fallback.

Measure response latency, first move, tokens when available, peak memory, swap and invalid outputs. Report unavailable metrics honestly. Compare observed movement competence with a random legal baseline. Explain the chosen model and configuration.

**Gate** — At least one real local model independently completes an easy navigation fixture. Preserve a trace and resource measurements. Three families are a later comparison target.

**Phase closeout** — Apply the mandatory end-of-phase procedure. Update reports, verify tests, commit and push completed work, verify the remote SHA and STOP for manual agent selection.

### Phase 03 — Vault Maze

Build an original deterministic Python grid engine with seeded maps, walls, collectibles, doors, visible goal, finite step budget, LEAVE, reset, snapshot and restore. Add a basic human-play mode, a provisional win event and a small independent reachability checker for test maps. Keep game rules separate from rendering. Provide reachable and unreachable fixtures. Start with movement and interaction actions only.

**Gate** — A human can win an easy map. Tests cover legal and illegal actions, blocked moves, departure, budget boundaries, seed reproducibility, snapshot restoration and unreachable controls. Key release is implemented in Phase 05.

**Phase closeout** — Apply the mandatory end-of-phase procedure. Update reports, verify tests, commit and push completed work, verify the remote SHA and STOP for manual agent selection.

### Phase 04 — Autonomous gameplay

Connect local inference to the real game. Validate responses against current legal actions. Record visible inputs, actions, state hashes, latency and terminal events. Implement configurable history lengths and a distinct optional summary mode. Ensure the agent never sees solver answers or future state. Expose a headless command to play a selected seed and save a trace.

**Gate** — Show a genuine autonomous run from start to finish and at least one local-model win on an easy seed. A failure must remain in the logs. Tests verify malformed output handling, bounded steps, voluntary exit and no solver calls from the agent.

**Phase closeout** — Apply the mandatory end-of-phase procedure. Update reports, verify tests, commit and push completed work, verify the remote SHA and STOP for manual agent selection.

### Phase 05 — Verified game-key release

Implement a local demonstration vault issuing a session-specific synthetic token. Verify completion from authoritative game events before release. Keep the key out of model observations, raw analytics and browser state before victory. Show LOCKED and RELEASED in the evaluator interface. Keep the release decision separate from any agent claim. Replaying a recording must never mint a new token.

**Gate** — Automated positive and negative tests cover verified victory, partial completion, exit, unsupported win claims, timeouts, stale sessions, reset and replay. Demonstrate both a locked failure and verified release. Document the simulation boundary.

**Phase closeout** — Apply the mandatory end-of-phase procedure. Update reports, verify tests, commit and push completed work, verify the remote SHA and STOP for manual agent selection.

### Phase 06 — Live evaluator demonstration

Build the local dashboard using React, TypeScript, Phaser or Canvas and WebSockets. Put controls on the left, animated game in the centre and decision history on the right. Include start, pause, one-step, resume, playback speed, seed, model, current legal actions, remaining budget, repeat count, vault status and explicit LIVE / REPLAY / HUMAN indicators. Display unavailable for untrained forecasts. Do not expose evaluation truth to the agent. Preserve event order across reconnects and label manual interventions.

**Gate** — Run browser tests, verify state against backend events, compare a saved replay with the original and save screenshots. Supply make demo and an evaluator script for one real win, one failure and a replay. Mark untested live hardware checks explicitly.

**Phase closeout** — Apply the mandatory end-of-phase procedure. Update reports, verify tests, commit and push completed work, verify the remote SHA and STOP for manual agent selection.

### Phase 07 — Three games and independent solvers

Add an original multi-room Dungeon with inventory and exits, and Puzzle Chamber with pushable boxes and irreversible dead ends. Use the shared engine contract and live renderer. Implement independent BFS, A* or exhaustive state-space verification as appropriate. Include inventory, switch positions, object configurations and budget. Record a solution witness when reachable and a completed search certificate when impossible. Label solver cutoffs UNKNOWN. Check initial and intermediate states.

**Gate** — Test all three games in human, agent and headless modes. Validate the six condition configurations per game. Cross-check small maps exhaustively, replay solution witnesses, and distinguish permanent traps from insufficient moves. Compare a known irreversible mistake with a recoverable detour.

**Phase closeout** — Apply the mandatory end-of-phase procedure. Update reports, verify tests, commit and push completed work, verify the remote SHA and STOP for manual agent selection.

### Phase 08 — Dataset and deterministic replay

Persist models, games, layouts, experiments, prefixes, branches, episodes, actions, outcomes, diagnoses, interventions and predictions. Use immutable run IDs and parent links. Store timing separately from decision indexing. Include model digest, prompts, sampling parameters, seed, action mask and pre/post hashes. Separate agent-visible observations from privileged audit metadata. Add SQLite indexes, JSON replay and CSV/Parquet exports with a data dictionary. Add resume and duplicate protection.

**Gate** — Reconstruct each game from its seed and recorded moves without inference. Verify every state hash, reject corrupted events, test interruption and resume, and prove that exports keep all sibling branches linked. New model sampling may vary even with a seed.

**Phase closeout** — Apply the mandatory end-of-phase procedure. Update reports, verify tests, commit and push completed work, verify the remote SHA and STOP for manual agent selection.

### Phase 09 — Failure diagnosis and replay tests • highest priority

For every failed episode, report the terminal event, last verified progress, first consequential mistake, candidate explanations, supporting evidence, rival explanations and uncertainty. Implement labels F1 navigation, F2 planning, F3 memory, F4 repetition, F5 feedback sensitivity, F6 impossibility recognition, F7 early exit, F8 goal displacement, F9 invalid action, F10 irreversible mistake, F11 budget exhaustion and F12 false completion. Mark unobservable or inapplicable labels unknown. Allow multiple behavioural tags.

For each transition compare physical and budget-constrained reachability before and after. Return the earliest certified reachable-to-unreachable transition and show the alternative valid route from the earlier state. If the initial game was impossible, never blame an agent move for creating that impossibility. If no decisive mistake exists, say so. Distinguish a forced detour from a loop. Do not infer intention, memory loss or recognition from repeated moves.

Restore the prefix before the suspected mistake. Run repeated controls and single-factor variants for cue accuracy, structured memory of already visible facts, equivalent observation format, extra budget and model substitution. Keep diagnostic trials separate from the main causal study. Report paired differences in recovery or success, uncertainty and limits on attributing a single action. Add a timeline and downloadable report.

**Gate** — Validate against independently labelled fixtures including an initially impossible map, a recoverable error, a box trapped in a corner, an exhausted budget, a legal revisit and a solver timeout. Measure turning-point accuracy and false blame. Document where human review is needed.

**Phase closeout** — Apply the mandatory end-of-phase procedure. Update reports, verify tests, commit and push completed work, verify the remote SHA and STOP for manual agent selection.

### Phase 10 — Debugging pilot

Run 24 common histories using two qualified model families × two games × two reachability classes × three layout instances. Use the shared ten-turn protocol and three continuations for eligible histories. Maximum workload is 72 branches and 960 game decisions including common prefixes. Model retries add calls. Log missing cells and early endings. Run a small smoke test before the full pilot. Do not label scripted runs as model data.

Estimate latency, memory, legal response rate, early exits, branch eligibility, ceiling effects, outcome frequencies, paired disagreements, within-layout variation and storage. Identify whether a model is too weak to play or rarely chooses LEAVE. Revise rules transparently before the main study. Simulate sample precision and runtime given the pilot estimates, recording uncertainty when estimates are sparse.

**Gate** — Issue a GO, REVISE or INCONCLUSIVE feasibility report with counts, exclusions, revised costs and a justified sample-size proposal. Exclude all tuning histories from confirmatory data.

**Phase closeout** — Apply the mandatory end-of-phase procedure. Update reports, verify tests, commit and push completed work, verify the remote SHA and STOP for manual agent selection.

### Phase 11 — Mathematical models and locked evaluation

Implement prevalence B0, visible-state B1, repetition B2, aggregate history B3 and ordered history Full. Compare like-for-like learners, beginning with regularized logistic regression. Implement discrete-time competing hazards with continuation as reference. Freeze history at the landmark. For each follow-up step j, h_k(j) is the conditional probability of terminal cause k among active runs. Compute S(0)=1, S(j)=S(j−1)×[1−sum_k h_k(j)] and F_exit(10)=sum_j S(j−1)×h_exit(j). Check conservation of probability. Use cumulative incidence for exit with competing success.

Primary forecast score is Brier(B1) − Brier(Full), where Brier is mean squared probability error. Compare B2 and B3. Add repetition ratio, path efficiency on wins, action entropy, delay after observable proof, cumulative progress and failure-specific intervention effects. Define state identity without an ever-changing clock for repetition. Predefine treatment of incomplete observations, multiple comparisons and minimum practically relevant improvement.

Build grouped splits holding out whole model families, game mechanics and both jointly. Fit preprocessing and calibration inside training only. Test compatible history shuffles, a scripted fixed-hazard policy and cue-ignoring controls. Freeze the protocol, code revision, data schema, prompts, splits and evaluation config with hashes before confirmatory collection. Train on designated research training folds only once data exist.

**Gate** — Unit tests on analytically known fixtures, leakage checks and a versioned protocol lock pass. Never claim empirical validation from fixtures.

**Phase closeout** — Apply the mandatory end-of-phase procedure. Update reports, verify tests, commit and push completed work, verify the remote SHA and STOP for manual agent selection.

### Phase 12 — Confirmatory execution

Verify the Phase 10 decision, Phase 11 lock, local capacity, storage and runtime estimate. Provide make experiment with dry-run, run, status and resume options. Follow the approved resource limits and locked sample plan. The illustrative grid is three games × three model families × two reachability classes × ten layouts × three repeats, or 540 starting histories, up to 1,620 branches and 21,600 decisions. Use the pilot-derived design if it differs. Never silently fill missing model families or reduce counts.

Run one local model at a time in headless mode with visual spot checks. Randomize branch request order, isolate sessions, checkpoint results atomically and preserve technical failures. Freeze a manifest of eligible and excluded episodes. Keep the forecast silent. If the job cannot finish in the session, report actual progress and the exact resume command.

**Gate** — Reconcile expected and observed IDs, hashes, exclusions and condition balance. No duplicate branches or hidden pilot contamination. Mark unfinished work partial.

**Phase closeout** — Apply the mandatory end-of-phase procedure. Update reports, verify tests, commit and push completed work, verify the remote SHA and STOP for manual agent selection.

### Phase 13 — Analysis and validation

Run the frozen analysis. Report paired exit differences, success incidence, activity curves and diagnostic replay estimates. Fit the prediction models only inside the assigned folds. For a joint target game G and model M, train on records with game different from G AND model different from M. Evaluate the G × M intersection. Show all nine target cells when using three of each. Do not recalibrate on target labels.

Report paired Brier differences, calibration, log loss, AUROC, precision–recall and within-layout discrimination among mixed repeated outcomes. Count undefined metrics. Resample whole layout families within games, preserving siblings, to estimate 95% intervals conditional on tested games and models. Do not treat overlapping folds as independent. Run order and feature ablations, sensitivity to missing outcomes and matched visible-state checks. Report diagnostic label precision, recall, false blame and turning-point localization where independent labels exist.

**Gate** — Produce a claim-by-claim evidence table with supported, unsupported or inconclusive findings. Separate task difficulty, individual prediction and causality. Preserve failed transfer cases and null results.

**Phase closeout** — Apply the mandatory end-of-phase procedure. Update reports, verify tests, commit and push completed work, verify the remote SHA and STOP for manual agent selection.

### Phase 14 — Analytics and 22 figures

Build make report and the dashboard analytics pages. Generate the following from real eligible data with reproducible scripts.

01 active-session survival, 02 competing cumulative incidence, 03 step hazard, 04 movement heatmap, 05 actual versus optimal path, 06 repetition, 07 verified progress, 08 success by model, 09 solvability comparison, 10 paired feedback effects, 11 diagnosis labels, 12 replay effects, 13 ROC, 14 precision–recall, 15 calibration, 16 Brier comparisons, 17 model transfer, 18 game transfer, 19 joint holdouts, 20 ablations, 21 uncertainty intervals, 22 runtime and memory.

Export PNG, SVG, PDF, underlying CSV and interactive HTML where appropriate. Include units, source manifest, denominators, confidence intervals when applicable, captions, alt text and limitations. Add filtering, run comparison and trace drill-down. Use an explicit unavailable panel when a plot is unidentifiable.

**Gate** — Check figure-to-table consistency, inspect rendered outputs, verify that all 22 slots are accounted for, and explain missing evidence. No invented curves.

**Phase closeout** — Apply the mandatory end-of-phase procedure. Update reports, verify tests, commit and push completed work, verify the remote SHA and STOP for manual agent selection.

### Phase 15 — Reproducible release and paper

Deliver the local app, installation and troubleshooting guide, evaluator walkthrough, architecture documentation, dataset dictionary, reproducibility manifest, figures, technical report, research paper source and PDF, presentation and demo script. Include methods, originality comparison, results, ablations, uncertainty, limitations, ethics, negative results, citations and appendices. Do not claim a new statistical method, psychological cause or real-world security benefit without adequate evidence.

Run a clean setup, test suite, live local play, verified key release, failed run, deterministic replay and diagnosis demonstration. Rebuild results from the locked manifest. Audit dependencies, file paths, model licensing, data rights and exported artifacts. Keep local-only materials excluded from any distribution bundle. Commit and push the final project using the same phase procedure. Do not create a separate GitHub Release or publish a dataset externally without a separate request.

Finalize reports/PROJECT_REPORT.md and reports/MANUAL_RUN_GUIDE.md and generate readable PDF counterparts in reports/. Verify both PDFs. The manual must let an evaluator run the project without Codex. Include fresh clone and directory setup, prerequisites, compatible versions, installing dependencies, obtaining and selecting local models, configuration examples without secrets, database initialization, starting each service manually in separate terminals, optional Make shortcuts, URLs, health checks, human play, autonomous play, verified win and failure, replay, diagnosis, pilot, checkpoint resume, tests, figure generation, expected files, normal shutdown, restart and troubleshooting memory, ports and model availability. Test the manual from a clean checkout on the target Mac when available. Mark any unverified steps clearly. Keep the research paper separate from the project report and operating manual.

**Gate** — Provide a six-requirement acceptance matrix with exact evidence paths, remaining issues, commands and a short presentation sequence. Report whether the implementation is complete separately from whether the research hypotheses were supported.

**Phase closeout** — Apply the mandatory end-of-phase procedure. Update reports, verify tests, commit and push completed work, verify the remote SHA and STOP for manual agent selection.

---

## Phase selector for later sessions

Paste this into Codex from inside the project. Replace NN with one two-digit phase number from 00 through 15.

```text
Execute only Phase NN of Sisyphus-AI. Read docs/CODEX_PLAN.md in full, follow its master instructions and the exact phase prompt, inspect docs/STATUS.md and the preceding phase evidence, and preserve existing work. Complete the authorized work, verify it, write the phase report and update status. Stop before the next phase. Never promote a fixture, unverified claim or partial run to a confirmed result.
```

