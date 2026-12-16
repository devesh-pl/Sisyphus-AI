# Source audit · 16 December 2026
The supplied 24-page proposal, originality audit and research map informed the questions. Their bibliography is a starting list. The search covered the named titles, direct arXiv IDs and an additional query combining Sokoban, solver, first irreversible mistake and agent attribution. Inclusion required direct overlap with a claim in the protocol. This targeted review cannot establish priority.

## Preprint records
Opened each primary abstract and matched its title and submission date. ImpasseBench is the benchmark in the second record. Dates below are first submissions. Formal publication status and splits omitted by abstracts remain unverified.

- [Adaptive LLM-Driven Honeypots vs. LLM-Driven Attackers: Does Narrative Coherence Improve Deception?](https://arxiv.org/abs/2611.22589). 17 Nov 2026.
- [Knowing When to Stop: The Evidence-Action Gap in Coding Agents](https://arxiv.org/abs/2610.31895). 22 Oct 2026.
- [Evaluation of Multi-Turn Consistency in LLM Agents: Survival Analysis and Failure-Rationale Taxonomy](https://arxiv.org/abs/2609.29508). 26 Aug 2026.
- [Disentangling Task Difficulty from Run-Level Failure in Agent Failure Prediction](https://arxiv.org/abs/2610.05572). 4 Oct 2026.
- [Push Your Agent: Measuring and Enforcing Quantitative Goal Persistence in Long-Horizon LLM Agents](https://arxiv.org/abs/2605.23574). 22 May 2026.
- [When Agents Do Not Stop: Uncovering Infinite Agentic Loops in LLM Agents](https://arxiv.org/abs/2607.01641). 2 Jul 2026.
- [Testing-Driven Reliability Audit of Trajectory-Based Early Outcome Prediction for LLM Agents: Target-Specific Calibration Transfer Persists Within a Single Benchmark](https://arxiv.org/abs/2609.25647). 22 Sep 2026.
- [Make the Adversary Spend More: Stateful Deception as a Cost-Exchange Primitive for AI-Era Cyber Defense](https://arxiv.org/abs/2611.34770). 25 Nov 2026.
- [Don't Blindly Trust It: How Unreliable Feedback Breaks Tool-Using LLM Agents](https://arxiv.org/abs/2606.21409). 19 Jun 2026.
- [EarlyEval: Cheaper Agent Evaluation via Early Outcome Prediction](https://arxiv.org/abs/2609.02783). 2 Sep 2026.
- [SokoBench: Evaluating Long-Horizon Planning and Reasoning in Large Language Models](https://arxiv.org/abs/2601.20856). 28 Jan 2026.

## Other primary records

- [Tracebit, Agents Play Games](https://agentic.tracebit.com/agents-play-games/), December 2026, industry experiment. Separate game and baseline batches measure engagement. Selection into a difficult level limits inference from conditional dwell time.
- [Gupta, Liu and Tanwisuth](https://apartresearch.com/sprints/projects/sisyphus-in-the-loop-what-makes-an-llm-persist-yqd9), 2026 sprint submission. Incentives and voluntary stopping in a bandit setting overlap with the replay design. The supplied audit describes held-out states from a single model. Exact split counts were not independently checked.
- [INESIA CTF evaluation](https://www.sgdsn.gouv.fr/files/files/Publications/CTF%20evaluation_0.pdf), 2026 government report, pp. 9–11. Ten curated challenges and three models illustrate task difficulty and heterogeneous success. The endpoint differs from voluntary game exit.
- [Li et al., difficulty-aware churn](https://jiayuli-997.github.io/files/KDD2021-LiJY-Churn_Prediction.pdf), KDD 2021 conference paper. Personalized difficulty contributes features to human churn prediction. Inactivity over time has a different observation mechanism from an explicit exit.
- [Junghanns and Schaeffer, IJCAI 1999](https://ijcai.org/proceedings/1999/82), peer-reviewed proceedings. Search enhancements and unreachable Sokoban deadlocks predate agent studies.
- [LatentSpaces Labs, Sokoban study](https://latentspaceslabs.com/research/sokoban-llm-bench.html), December 2026 independent technical report. Tracks remaining solver distance and reports turns to deadlock across model and prompt conditions. Direct overlap with the proposed turning-point display.

## Method and baseline checks
2611.22589 compares engagement across four coherence conditions. 2611.34770 measures defender-side costs and leaves adversary-side measurement open. Neither gives a benchmark value for a game cue. 2609.29508 fits hazards to reward claims and audits rationale categories. 2605.23574 checks distinct verified work units under different controllers. 2607.01641 detects unbounded feedback paths by static analysis, a different unit from repeated legal moves. ImpasseBench aligns actions to sufficient evidence of an external blocker. Evidence becoming visible can follow physical loss of reachability or never occur.

2606.21409 already matches faithful, misleading and absent observations in QA. EarlyEval uses calibrated classifiers and can terminate evaluation. 2610.05572 compares pooled and within-task discrimination against task difficulty. 2609.25647 audits leave-one-agent-out calibration and uses a second benchmark as a boundary check. SokoBench isolates planning with simplified Sokoban puzzles. Multiple models in a benchmark alone provide no evidence of generalization to unseen families. No identical joint split was verified for the proposed exit outcome. Missing split details are unknown.
