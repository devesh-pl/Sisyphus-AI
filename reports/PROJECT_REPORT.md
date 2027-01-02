# Sisyphus-AI project report
## Phase 00 · Research design
A box pushed into a corner can make victory impossible even if the agent plays for several more turns. A budget can also expire on a board that still has a route. Explaining either episode requires a state-level check before assigning responsibility. The proposed study reports the ending, first certified loss and replay evidence as separate findings.

The [protocol](../docs/research/protocol.md) defines three planned experiments, their estimands, assumptions and missing-outcome handling. The [source audit](../docs/research/sources.md) and [claim matrix](../docs/research/claims.md) identify prior work on every candidate contribution. REVISE the novelty framing to the incremental value of the combined evaluation. No game runs, model comparisons or effect estimates exist at this stage. Local throughput, solver coverage and informative exit rates remain open. [Phase evidence](../outputs/phase-00/checks.txt) covers documentation only.

## Phase 01 · Local foundation
The build now serves a React dashboard and FastAPI readiness endpoint from one loopback port. Startup applies a transactional SQLite migration. Versioned records distinguish the visible decision state from evaluator-only seed, reachability and hashes. Synthetic tests cover schema validation and storage boundaries. A live Chrome check verified the visible status depended on a successful API response. These checks establish infrastructure readiness. Model competence, game mechanics and study hypotheses remain open. See the [evidence](../outputs/phase-01/checks.txt) and [manual](MANUAL_RUN_GUIDE.md). Next eligible assignment is local model feasibility.

## Phase 02 · Local model feasibility
Qwen2.5-1.5B-Instruct completed the leftward two-step navigation task using only local inference on the 8 GiB Mac. On the mirrored task it repeated a two-position loop until its budget expired. All six moves were legal. The uniform random control won 293 of 2,000 simulated episodes under the same rules. Two measured model episodes establish a working local decision path but provide little evidence about general navigation competence. The server used about 1.02 GiB peak RSS. System-wide swap grew by about 560 MiB during the benchmark. See the [phase report](../docs/phases/02.md) for timings, competing explanations and both traces. Phase 03 can build the first game after selection.

## Phase 03 · Controlling spatial orientation

Vault Maze gives an evaluator a way to change presentation while holding the underlying task fixed. In each of six orientations the easy seed took 11 actions optimally, the sealed goal remained physically unreachable and the ten-turn control retained its eleven-action physical solution. Independently searching each layout and replaying witnesses guards against errors in the transformation itself. Comparing all budget-reachable transitions checks intermediate behaviour, including a partly collected inventory, an opened door and invalid moves. These results establish fixture equivalence under cardinal movement and unit action costs. Human-mode verification used scripted input. The Phase 02 number-line result remains the only model navigation evidence. [Phase 03 results and evidence](../docs/phases/03.md) · [Preliminary spatial hypothesis](../docs/research/spatial_transformation_hypothesis.md)

## Phase 04 · Autonomous play and initial failure evidence

Qwen played five Vault Maze development episodes on the target Mac with one fixed prompt and five-action memory. It completed the corridor in the optimal five actions. On each seed-42 easy layout, it collected both shards before spending its remaining turns in the lower passage. The original first lost budget feasibility at action 15 and the horizontal sibling at action 16. The final positions still had physical solutions seven moves away. The sealed control began physically impossible and the short control began one turn short. These cases illustrate why the terminal event and the first verified loss of feasibility answer different questions.

All five traces replayed, and the model's 81 calls averaged 295.8 ms including parsing and local HTTP. The sample cannot support a stable failure rate or an orientation or memory effect. Every run is excluded from confirmatory work. The [Phase 04 report](../docs/phases/04.md) links each result and the [metric definitions](../docs/research/phase04_trajectory_metrics.md) specify the measurement boundaries.

## Phase 05 · Verification and fictional release

The live demonstration now binds issuance to an unexpired game session, verifies authoritative state transitions and requires all shards, an open door, the goal position and engine victory. A unique ledger event records the decision. A scripted human-mode win and a real Qwen corridor win each released one fictional key. A scripted exit and the autonomous easy-layout budget ending stayed locked. Historical analysis validated all five prior trajectories without issuing a key.

The independent solver placed the first budget loss at actions 15 and 16 for the original and reflected Phase 04 easy layouts. The model executed 7 and 6 more actions respectively. Because both consumed their whole budget, RBU was mechanically 1 in both. All 81 archived opportunities contained LEAVE, and a deterministic test exercised the full exit path. Zero observed exits still prevents fitting an abandonment predictor to this cohort. The Phase 10 controls and contingency measures are proposals. See the [phase report](../docs/phases/05.md), [source evidence](../outputs/phase-05/validation_report.md) and [research protocol proposal](../docs/research/phase10_exit_controls.md).

## Phase 06 · Live graphical evidence

On the 8 GB Mac, the browser showed Qwen collecting both corridor shards, opening the door and reaching the vault in five actions. Independent verification recorded one sanitized release. In Easy 42 the same model used all 22 actions, ended with a closed door and received zero releases. The final corridor and Easy runs averaged 301.1 ms and 282.2 ms per model request. Presentation speed affected the display queue independently of inference. The captured keyboard session opened the corridor door and left voluntarily.

The evaluator can replay both runs and inspect the five Phase 04 and two Phase 05 autonomous episodes. Across all 14 saved traces the replay check passed. The twelve autonomous traces reproduced their metrics and solver evidence when recomputed on temporary copies. Historical Easy 42 first crossed to negative slack at action 15, with seven turns left and a shortest continuation of eight actions. Its horizontal sibling crossed at action 16. Both exhausted the budget and revisited physical states 16 times. The evidence describes these trajectories. The small development cohort and absence of autonomous voluntary exits limit conclusions about persistence, belief and prediction.

The 48 screenshots document real application states at three desktop sizes. The final checks covered 87 distinct tests and browser scenarios. Phase 07 awaits review and a separate selection. [Completion report and test records](../docs/phases/06.md) · [Evaluator demonstration](EVALUATOR_DEMO_GUIDE.md)

## Phase 07 · Physical failure across three games

The research platform now distinguishes an inefficient choice from permanent physical loss using independent continuations for each legal action. On Easy Puzzle, a scripted four-action solution reached the target. Qwen's first push removed every physical solution and it spent the remaining budget. The Dungeon model attempt instead stopped before its first accepted move after two invalid responses. Neither case establishes what the model believed. Scripted browser input completed all three Easy layouts with one verified synthetic release per session.

The unchanged-vs-permission engineering check yielded zero exits across four ten-action runs. Attempting to predict voluntary abandonment remains infeasible on this one-class sample. Future feasibility loss has observable variation and a defined risk set. The 34 reconstructed archives include both model decisions and labelled fixtures. Cross-model generalization remains unevaluated with one model family. [Phase results](../docs/phases/07.md) · [Six-question review](RESEARCH_FEASIBILITY_REVIEW.md) · [Technical inventory](../docs/code/game_registry.md)

## Phase 08 · Unified dataset and replay

Independent replay reproduced the 34 historical three-game episodes. The six new local Dungeon tests add 42 accepted actions and 48 model calls. Legal-mask generation executed twelve model-selected actions on each layout. Across the full 40-episode engineering archive, 27 autonomous sessions produced six victories, sixteen budget endings and five technical terminations. LEAVE was available at all 293 presented autonomous decision points and selected zero times. All six observed voluntary exits were scripted. The verified relational dataset retains rejected responses, origin and risk sets, and three engineering-only cross-game folds. [Phase report](../docs/phases/08.md) · [Class balance](../docs/research/class_balance.md) · [Research blockers](RESEARCH_BLOCKER_STATUS.md)

## Phase 09 · Solver-certified failure diagnosis

Forty historical and three normalized engineering episodes now have replay certificates. Exact selected and alternative successors distinguish physical deadlock, finite-budget loss and controller rejection. Four matched model prefixes yielded exploratory input contrasts. The integrated fixture score matched the solver-aware baselines. Voluntary abandonment still lacks positive autonomous examples. [Scientific review](PHASE_09_FAILURE_DIAGNOSIS.md) · [Five objectives](RESEARCH_CONTRIBUTION_STATUS.md)

## Phase 10 · Exploratory feasibility

Phase 10 completed 24 common histories and 54 matched follow-up branches. Six voluntary departures occurred before feedback and zero during follow-up. The scientific decision is REVISE. See reports/PHASE_10_RESEARCH_REPORT.md, reports/PHASE_10_FEASIBILITY_DECISION.md and reports/PHASE_10_REPRODUCIBILITY.md. All Phase 10 evidence is excluded from confirmatory evaluation.

## Phase 10B · Intervention timing

See PHASE_10B_RESEARCH_REPORT.md for measured landmark risk sets and PHASE_10B_FEASIBILITY_DECISION.md for scientific status. The Research Pilot page includes Intervention Timing and Abandonment. Follow PHASE_10B_REPRODUCIBILITY.md to inspect or reproduce saved evidence. Historical Phase 10 forensics establish six first-decision exits in SmolLM2 Vault. Their absence from delayed feedback risk sets applies to the earlier cohort.

## Phase 10D

Use the Phase 10D reproduction guide for the read-only dashboard, historical feedback reconciliation, versioned evidence and complete-policy analysis. The new resource and action-representation experiments are exploratory. Full scientific enrollment and empirical predictive validity remain separate gates.

## Phase 10E final closeout

See [verification, results and decision](PHASE_10E_FINAL_CLOSEOUT_REPORT.md).

## Phase 10E final offline review

See the [final research report](PHASE_10E_FINAL_RESEARCH_REPORT.md) for the final statistical interpretation, reproducibility checks, literature comparisons and remaining requirements.

## Phase 11 engineering and research closeout

All ten gates passed. The literature review supports the combination of solver-certified loss timing, post-loss gameplay measurement, matched disclosure and an action-interface diagnostic within three fictional games. Both primary results remained inconclusive. [Research report](PHASE_11_FINAL_RESEARCH_REPORT.md) · [E9 acceptance](PHASE_11_E9_ACCEPTANCE.md)
