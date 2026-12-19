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
