# Presenting Sisyphus Lab

## Open the console

On the prepared Mac, open Terminal and enter the following. Keep this terminal running.

```sh
cd ~/Downloads/Sisyphus-AI
make start
```

Open [Sisyphus Lab](http://127.0.0.1:8765/). Look for the connected stream indicator. The Overview maze is an engine preview. The counter includes recorded demonstrations. On a fresh checkout, complete the dependency and model setup in the [manual](MANUAL_RUN_GUIDE.md) first.

![Overview with the engine preview](../outputs/phase-06/screenshots/01-overview-1440.png)

## Show one live local decision

1. Open [Live Arena](http://127.0.0.1:8765/#live). Select Qwen2.5, Corridor, Original and seed 42. Leave the action budget at its fixture default.
2. Enable **Start paused**, then select **Start agent**. This starts the digest-checked model on demand. Choose **Single step** and watch the actual action, inventory and measured request time change. Select another step or **Resume**. The expand icon enters fullscreen. Press Escape to leave fullscreen.
3. A corridor completion requires both shards, INTERACT next to the door and arrival at the goal. At verified victory the console displays the release state. Open [Vault Inspector](http://127.0.0.1:8765/#vault) and select the autonomous session to see its lifecycle and sanitized key ID. A run can end differently on another installation.

![Actual corridor victory and verified release](../outputs/phase-06/screenshots/07-victory-1440.png)

## Show the failed run and its evidence

1. Return to Live Arena. Select **Easy**, **Original**, seed **42**, default budget **22**. Turn off **Start paused**, then select **Start agent**. The timeline keeps the actual outcome. Stop closes an operator-interrupted episode.
2. Open [Experiment History](http://127.0.0.1:8765/#history) and click **Replay** in the row for the run you just watched. For a repeatable classroom example select the Phase 04 Easy seed-42 budget ending from the episode menu. **REPLAY** identifies a recording. The backend verifies the trace before showing its frames.
3. Click **Jump to failure landmark**. In the historical Easy episode the board at step 15 has seven turns remaining and the shortest continuation costs eight actions. Select **Actual vs optimal** and drag to the end. Cyan follows the recorded actions and dashed violet shows the BFS witness.
4. Open [Behaviour Analysis](http://127.0.0.1:8765/#behaviour) and select **Solution slack**. Choose a bar to inspect a boundary. Compare the horizontal sibling. Budget loss moves to step 16. Both episodes finish at step 22. The records cannot establish whether the agent recognized infeasibility.

![Archived Easy failure landmark](../outputs/phase-06/screenshots/12-landmark-1440.png)

## Try the controls yourself

Open [Human Playground](http://127.0.0.1:8765/#human), choose Corridor and click **Start human session**. Press Left twice, E, then Left twice. The door opens after the two pickups and the final move enters the vault. WASD and arrows move. E or Space interacts. **Leave maze** spends an action on voluntary exit. **Stop** records operator interruption. Human keyboard sessions and scripted CLI fixtures are engineering demonstrations. The captured keyboard verification used Playwright to press real keys.

[Episode Replay](http://127.0.0.1:8765/#replay) and [System Status](http://127.0.0.1:8765/#system) work with the same backend. The five original Phase 04 episodes, two Phase 05 Qwen runs and finalized graphical traces are selectable. Scripted Phase 05 fixtures appear in the audit timeline. Live sessions may issue one fictional key following verification. Replay reads the original confirmation. End the presentation with Control-C in the terminal to release the model.

## Phase 07 · Three environments

Open Human Playground and inspect the Environment selector. The following captures came from actual scripted keyboard sessions in Chrome.

![Vault Maze Easy](../outputs/phase-07/screenshots/vault.png)

**The Dungeon.** In the tutorial move right twice to collect both artifacts, right onto the switch, then interact twice to power the switch and open the adjacent door. Move right twice to win. The Easy layout places these dependencies in connected rooms.

![Dungeon Easy](../outputs/phase-07/screenshots/dungeon.png)

**Puzzle Chamber.** In Easy, press Left, Up, Right, Right to get behind the crate and push it onto the target. Restart and push Up immediately to produce the irreversible case. The public game can continue after the deadlock. The offline solver verifies that the target is unreachable.

![Puzzle Chamber Easy](../outputs/phase-07/screenshots/puzzle.png)

Compare these demonstrations with the [real Puzzle run](http://127.0.0.1:8765/#replay/2882ad8665484e0d930f1e7a62d31f75). The Qwen Dungeon attempt had no accepted moves. When presenting the figures, identify scripted witnesses, real model traces and counterfactual continuations separately. [Engineering evidence](../docs/phases/07.md)

## Phase 08 · Inspect a technical termination

Run `make dataset-import`, then `make start`. In [Dataset Explorer](http://127.0.0.1:8765/#dataset), choose Dungeon, Tutorial, autonomous, Phase 7 and technical_failure. Select either original episode. Decision attempts shows two LEFT replies at boundary zero. Transitions has zero rows. Open episode replay to inspect the reset board. Select Phase 8 to compare the separate grammar traces. Use Prediction targets to inspect risk-set flags and Privileged evaluation to inspect independent distance and slack.

![Two rejected replies in the dataset explorer](../outputs/phase-08/screenshots/dungeon-attempts.png)

![Engineering target availability](../outputs/phase-08/screenshots/target-availability.png)

## Phase 09 · Three explanations

Use the Failure Diagnosis filters to show Vault Easy's finite slack crossing, Puzzle Easy's stranded crate and Dungeon Tutorial's two rejected replies before any move. Inspect mathematical alternatives and then expand model-generated interventions for the observed CF5 ordering contrast. [Browser capture](../outputs/phase-09/screenshots/puzzle-decision.png) · [Matched branch evidence](COUNTERFACTUAL_VALIDATION.md)

## Phase 10 · Exploratory feasibility

Phase 10 completed 24 common histories and 54 matched follow-up branches. Six voluntary departures occurred before feedback and zero during follow-up. The scientific decision is REVISE. See reports/PHASE_10_RESEARCH_REPORT.md, reports/PHASE_10_FEASIBILITY_DECISION.md and reports/PHASE_10_REPRODUCIBILITY.md. All Phase 10 evidence is excluded from confirmatory evaluation.

## Phase 10B · Intervention timing

See PHASE_10B_RESEARCH_REPORT.md for measured landmark risk sets and PHASE_10B_FEASIBILITY_DECISION.md for scientific status. The Research Pilot page includes Intervention Timing and Abandonment. Follow PHASE_10B_REPRODUCIBILITY.md to inspect or reproduce saved evidence. Historical Phase 10 forensics establish six first-decision exits in SmolLM2 Vault. Their absence from delayed feedback risk sets applies to the earlier cohort.

## Phase 10D

Use the Phase 10D reproduction guide for the read-only dashboard, historical feedback reconciliation, versioned evidence and complete-policy analysis. The new resource and action-representation experiments are exploratory. Full scientific enrollment and empirical predictive validity remain separate gates.

## Phase 10E evaluator monitor

Open Research Pilot and find Phase 10E Full Enrollment Monitor. Inspect real enrollment, current accepted decision, policy cohorts, remaining authorized time and storage. Use the Phase 10E execution guide to reproduce worker status independently of the browser. The dashboard does not start inference or alter the watchdog.
