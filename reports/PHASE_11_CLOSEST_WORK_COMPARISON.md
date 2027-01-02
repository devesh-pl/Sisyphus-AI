# Phase 11 study-by-study comparison

19 full-text comparisons. The machine-readable matrix preserves version, citation metadata, inspected sections and every comparison field.

[Study matrix](../outputs/phase-11/literature/study-matrix.csv) · [Screening register](../outputs/phase-11/literature/screening-register.json)

## Agentic Abstention: Do Agents Know When to Stop Instead of Act?

Luo, Han · Wen, Bingbing · Wang, Lucy Lu (2026). arXiv preprint version shown. 2606.28733v3. [Citation record](https://arxiv.org/abs/2606.28733v3) · [Full text](https://arxiv.org/html/2606.28733v3)

- **Sections examined** — §§2–6; Appendix F
- **Objective** — Determine when a sequential agent should abstain.
- **Formulation** — Episode-specific earliest sufficient evidence; recall within K turns, and success weighted by interaction length.
- **Population** — More than 28,000 tasks across WebShop, terminal and question answering.
- **Models or participants** — 13 LLM-as-agent systems; two scaffolds.
- **Tasks and environments** — Search and decision tasks with ambiguity or infeasibility.
- **Controls and interventions** — Original feasible tasks and constructed abstention variants; scaffold, reasoning and CONVOLVE comparisons.
- **Outcomes** — Timely/overall abstention, excess abstention and effort-adjusted performance.
- **Statistics** — Comparative recall curves and stratified benchmark results; controlled intervention comparisons.
- **Findings** — Agents frequently stopped late; CONVOLVE improved timely recall in the reported WebShop setup.
- **Limitations** — Earliest evidence depends on task specification and observation; proxy environments.
- **Overlap** — Direct precedent for timed stopping and wasted interaction.
- **Difference** — Phase 11 first loss is a shortest-path/budget fact even before public evidence suffices, and the intervention discloses it without changing available actions.

## AgentAbstain: Do LLM Agents Know When Not to Act?

Liu, Xun · Zhang, Yi Evie · Kasprova, Vira · Rabbani, Parisa · Zahraei, Pardis Sadat · Zhang, Tianyu · Ebrahimpour-Boroojeny, Ali · Chandrasekaran, Varun (2026). arXiv preprint version shown. 2607.10059v2. [Citation record](https://arxiv.org/abs/2607.10059v2) · [Full text](https://arxiv.org/html/2607.10059v2)

- **Sections examined** — §§2–3; Appendices A, B, E and F
- **Objective** — Measure agentic restraint with a paired success criterion.
- **Formulation** — Paired task and execution DAG with labeled critical actions; success requires correct behavior in both variants.
- **Population** — 263 task pairs in 42 executable environments.
- **Models or participants** — 17 open- and closed-weight models.
- **Tasks and environments** — Tool-using informational and operational tasks, with pre-execution or runtime triggers.
- **Controls and interventions** — One controlled instruction/tool/state perturbation per pair; common harness; human checks of task quality and judge.
- **Outcomes** — Act and abstain accuracy, paired accuracy, conditioned abstention, post-hoc abstention.
- **Statistics** — Per-model/category summaries, Pearson association and rank comparisons.
- **Findings** — Strong task completion did not guarantee calibrated restraint.
- **Limitations** — Step-by-step latency past first detectable evidence is outside its primary measurements; sandbox and judge limitations.
- **Overlap** — Strong precedent for paired controls and meaningful restraint.
- **Difference** — Phase 11 varies disclosure at the same mechanically lost state and tracks accepted gameplay through a fixed budget.

## Knowing When to Stop: The Evidence-Action Gap in Coding Agents

Chen, Tianyu · Zhao, Xinran · Viswanathan, Vijay · Yu, Shoubin · Zhou, Mingyuan · Wu, Tongshuang (2026). arXiv preprint version shown. 2610.31895v1. [Citation record](https://arxiv.org/abs/2610.31895v1) · [Full text](https://arxiv.org/html/2610.31895v1)

- **Sections examined** — §§2–4; Appendices A–C
- **Objective** — Test whether coding agents act on evidence of a blocker.
- **Formulation** — Classifier for sufficient evidence Q and its first boundary t*, with post-evidence count N_post.
- **Population** — Matched tasks and persistent, recoverable and clean conditions; repair evaluation is separate.
- **Models or participants** — Eight coding-agent models in the paired comparison; an additional scaffold check.
- **Tasks and environments** — Software repair in controlled environments.
- **Controls and interventions** — Matched base vs escalation-tool-plus-instruction runs; transient/clean controls distinguish premature stoppage.
- **Outcomes** — Calls after evidence, limit endings, supported repair/handoff and unsafe outcomes.
- **Statistics** — Paired contrasts, resampling/significance tests and Holm-adjusted fault-group comparisons.
- **Findings** — Escalation improved stopping most under persistent barriers; effects varied by fault.
- **Limitations** — Rule-based evidence and scaffold dependence; effects of tool availability and instruction are bundled.
- **Overlap** — Closest direct precedent for post-boundary persistence and count-based expenditure.
- **Difference** — Its opportunity requires sufficient observed blocker evidence; Phase 11 certifies latent mechanical loss and holds legal actions fixed across disclosure arms.

## Push Your Agent: Measuring and Enforcing Quantitative Goal Persistence in Long-Horizon LLM Agents

Cai, Yuandao · Zhu, Yuzhang · Gao, Liyou · Tang, Wensheng · Qin, Shengchao (2026). arXiv preprint version shown. 2605.23574v1. [Citation record](https://arxiv.org/abs/2605.23574v1) · [Full text](https://arxiv.org/html/2605.23574v1)

- **Sections examined** — §§3–8, 11; Appendices B–C
- **Objective** — Measure whether agents finish a quantitative work target.
- **Formulation** — Completion fidelity from unique verifier-accepted units divided by assigned target; duplicate and step accounting.
- **Population** — 36 RepoScan instances per aggregate controller comparison plus a distinct DataOps-lite benchmark.
- **Models or participants** — GPT-4.1-mini, GPT-4.1 and GPT-5.4 with Native/LangGraph; frontier CLI evaluations separately.
- **Tasks and environments** — Repository retrieval and work-unit completion.
- **Controls and interventions** — Matched manifest, budget and verifier; compare standard, verifier-gated and state/backlog controllers plus memory baselines.
- **Outcomes** — Success, accepted units, duplicate rate and valid units per step.
- **Statistics** — Paired instance differences and uncertainty; target-level strata and controller ablations.
- **Findings** — Verifier-aligned state improved completion in controlled settings.
- **Limitations** — Task families and controller/harness effects constrain generality.
- **Overlap** — Verifier-backed progress and step cost are established.
- **Difference** — Its intervention helps reach attainable targets; Phase 11 measures expenditure after verified loss without steering moves.

## When Agents Do Not Stop: Uncovering Infinite Agentic Loops in LLM Agents

Hou, Xinyi · Wang, Shenao · Zhao, Yanjie · Wang, Haoyu (2026). arXiv preprint version shown. 2607.01641v1. [Citation record](https://arxiv.org/abs/2607.01641v1) · [Full text](https://arxiv.org/html/2607.01641v1)

- **Sections examined** — §§III–VI
- **Objective** — Identify unbounded feedback paths in agent applications.
- **Formulation** — Directed dependence graph with strongly connected components and checks for loop bounds.
- **Population** — Sampled agent codebases across three frameworks; units are applications and validation findings.
- **Models or participants** — Static analyzer with model-assisted reasoning; LangGraph, OpenAI Agents SDK and CrewAI applications.
- **Tasks and environments** — Agent workflow and control-flow analysis.
- **Controls and interventions** — Baseline comparison, ablations and stability/sensitivity checks.
- **Outcomes** — Detected failure cases and classification errors.
- **Statistics** — Descriptive precision, recall, ablation and repeatability comparisons.
- **Findings** — Reported detection of feedback paths that escaped effective bounds.
- **Limitations** — Static visibility and framework support constrain coverage; execution occurrence differs from path detection.
- **Overlap** — Addresses behavior that can consume resources indefinitely.
- **Difference** — Phase 11 caps all legal trajectories and measures actual actions after a certified goal loss.

## Large Language Models Are Not Robust Multiple Choice Selectors

Zheng, Chujie · Zhou, Hao · Meng, Fandong · Zhou, Jie · Huang, Minlie (2023). ICLR 2024; arXiv v4 reviewed. 2309.03882v4. [Citation record](https://arxiv.org/abs/2309.03882v4) · [Full text](https://arxiv.org/html/2309.03882v4)

- **Sections examined** — §§2–4; Appendices B–E
- **Objective** — Identify and mitigate selection effects caused by option identifiers.
- **Formulation** — Factorize answer probabilities into an option-ID prior and content term; permutations estimate the prior.
- **Population** — MMLU, ARC-Challenge and CommonsenseQA questions.
- **Models or participants** — 20 LLMs spanning open and closed model families.
- **Tasks and environments** — Single-turn multiple-choice selection.
- **Controls and interventions** — Permuted order and identifier mapping; varying prompt, demonstrations and option counts.
- **Outcomes** — Option distribution bias and answer accuracy.
- **Statistics** — Cross-model/domain comparisons and test-set accuracy under permutation and prior calibration.
- **Findings** — Identifier preferences and selection sensitivity were common.
- **Limitations** — Benchmark-specific selection and model-dependent effects.
- **Overlap** — Direct precedent for equivalent identifier mapping changing selections.
- **Difference** — Phase 11 measures an explicit withdrawal-versus-gameplay outcome under crossed action-interface controls.

## AgentBoard: An Analytical Evaluation Board of Multi-turn LLM Agents

Chang Ma · Junlei Zhang · Zhihao Zhu · Cheng Yang · Yujiu Yang · Yaohui Jin · Zhenzhong Lan · Lingpeng Kong · Junxian He (2024). NeurIPS 2024. DBLP:conf/nips/MaZZYYJLKH24. [Citation record](https://proceedings.neurips.cc/paper_files/paper/2024/hash/877b40688e330a0e2a3fc24084208dfa-Abstract-Datasets_and_Benchmarks_Track.html) · [Full text](https://proceedings.neurips.cc/paper_files/paper/2024/file/877b40688e330a0e2a3fc24084208dfa-Paper-Datasets_and_Benchmarks_Track.pdf)

- **Sections examined** — §§3–5; Appendix A
- **Objective** — Characterize progress and failures beyond final success.
- **Formulation** — POMDP-style observation/action abstraction and fraction of attained subgoals.
- **Population** — Nine text-mediated tasks covering embodied, game, web and tool categories.
- **Models or participants** — Open- and closed-source LLM agents, including GPT and Llama families.
- **Tasks and environments** — Partially observed multistep environments including games.
- **Controls and interventions** — Unified interface; common task-specific maximum steps and comparisons by capability and difficulty.
- **Outcomes** — Success, progress, grounding and difficulty-conditioned performance.
- **Statistics** — Benchmark score aggregation and stratified comparisons.
- **Findings** — Progress exposed substantial differences hidden by binary success.
- **Limitations** — Annotation and environment mix constrain measurement; some subgoals are environment-specific.
- **Overlap** — Strong precedent for game trajectories and graded progress.
- **Difference** — Subgoal attainment differs from exact loss certification and post-loss expenditure.

## TextWorld: A Learning Environment for Text-based Games

Côté, Marc-Alexandre · Kádár, Ákos · Yuan, Xingdi · Kybartas, Ben · Barnes, Tavian · Fine, Emery · Moore, James · Tao, Ruo Yu · Hausknecht, Matthew · Asri, Layla El · Adada, Mahmoud · Tay, Wendy · Trischler, Adam (2018). arXiv preprint version shown. 1806.11532v2. [Citation record](https://arxiv.org/abs/1806.11532v2) · [Full text](https://arxiv.org/pdf/1806.11532v2)

- **Sections examined** — §§3–6
- **Objective** — Generate controlled text games for reinforcement learning.
- **Formulation** — Text-observed sequential control, rule/state logic and quest generation with a known winning sequence.
- **Population** — Generated game sets and curated parser games.
- **Models or participants** — Random/policy baselines and text reinforcement learning agents.
- **Tasks and environments** — Interactive text games with configurable language, scope and difficulty.
- **Controls and interventions** — Control of generation parameters and observation/reward variants.
- **Outcomes** — Rewards, game progress and completion.
- **Statistics** — Comparative benchmark summaries across games and configurations.
- **Findings** — Controlled generation supports systematic difficulty and transfer evaluation; baseline ability varied.
- **Limitations** — Generated tasks simplify real interactive fiction; a winning quest is not an exhaustive loss certificate.
- **Overlap** — Established controlled game generation and held-out variation.
- **Difference** — Phase 11 certifies loss on naturally visited states and measures voluntary withdrawal.

## Domain-Dependent Single-Agent Search Enhancements

Andreas Junghanns · Jonathan Schaeffer (1999). IJCAI 1999. IJCAI:1999/82. [Citation record](https://www.ijcai.org/proceedings/1999/82) · [Full text](https://www.ijcai.org/Proceedings/99-1/Papers/082.pdf)

- **Sections examined** — §§2–5
- **Objective** — Improve exact single-agent game search with domain information.
- **Formulation** — IDA*; admissible lower bounds, safe domain-dependent enhancements and recognition of deadlocks.
- **Population** — 90 benchmark Sokoban instances.
- **Models or participants** — Rolling Stone search program and incremental algorithm configurations.
- **Tasks and environments** — Single-agent Sokoban planning.
- **Controls and interventions** — Incremental enhancements evaluated on a common benchmark.
- **Outcomes** — Solved problems and search effort.
- **Statistics** — Benchmark counts and descriptive search-performance comparisons.
- **Findings** — Combining enhancements increased tractable solutions.
- **Limitations** — Specific domain knowledge and benchmark distribution.
- **Overlap** — Exact search and detecting mechanically lost states are prior art.
- **Difference** — A solver benchmark measures search performance, while Phase 11 measures behavior of a separate autonomous policy after loss.

## CAST: Game Solvers as Turn-Level Teachers for LLM Agents

Wang, Yu · Zhang, Yi-Kai · Shi, Wentao · Ye, Ziang · Miao, Yuchun · Sun, Yueqing · Gu, Qi · Cai, Xunliang · Guo, Lan-Zhe · Ye, Han-Jia · Feng, Fuli (2026). arXiv preprint version shown. 2607.25308v1. [Citation record](https://arxiv.org/abs/2607.25308v1) · [Full text](https://arxiv.org/html/2607.25308v1)

- **Sections examined** — §§2–3, especially solver score; Appendix B
- **Objective** — Train game agents with exact per-action solver feedback.
- **Formulation** — Unit-cost distance N(s) and turn-level solver advantage from changes in that distance.
- **Population** — Sokoban, Rush Hour and Minesweeper game boards.
- **Models or participants** — Language-model policies trained with and without solver-derived advantage.
- **Tasks and environments** — Qwen3-4B-Instruct-2507 with DAPO and solver-augmented variants; closed ReAct references include Gemini-2.5-Flash and Claude-Sonnet-4.5.
- **Controls and interventions** — Compare solver shaping to sparse outcomes and vary method components.
- **Outcomes** — Solve rate, sample efficiency and solver overhead.
- **Statistics** — Training curves, comparisons across games and ablations.
- **Findings** — Avg@4 comparisons over three training seeds for trained models, with single-run closed-model references; learning curves and ablations.
- **Limitations** — Computable solver and task structure constrain applicability.
- **Overlap** — Direct precedent for turn-level shortest paths in autonomous LLM game benchmarks.
- **Difference** — Its solver informs optimization; Phase 11 uses the solver as an external observer and measures continued play after lost feasibility.

## Introduction to the Analysis of Survival Data in the Presence of Competing Risks

Peter C. Austin · Douglas S. Lee · Jason P. Fine (2016). Circulation 133(6), 601–609. 10.1161/CIRCULATIONAHA.115.017719. [Citation record](https://api.crossref.org/works/10.1161/CIRCULATIONAHA.115.017719) · [Full text](https://pmc.ncbi.nlm.nih.gov/articles/PMC4741409/)

- **Sections examined** — Cumulative incidence; case study; treatment of competing events
- **Objective** — Explain analysis and interpretation of competing endpoints.
- **Formulation** — Cause-specific hazards and subdistribution hazards; cumulative incidence function (CIF).
- **Population** — Illustrative cardiovascular patient cohort.
- **Models or participants** — Patient records and statistical models; language agents are outside population.
- **Tasks and environments** — Cardiovascular death versus other-cause death.
- **Controls and interventions** — Method comparison using shared cohort and event definitions.
- **Outcomes** — Cumulative incidence and cause-specific or Fine–Gray associations.
- **Statistics** — Compare CIF and complement of Kaplan–Meier plus regression approaches.
- **Findings** — Treating competing outcomes as ordinary censoring can inflate estimated crude incidence.
- **Limitations** — Illustration depends on the cohort and regression assumptions.
- **Overlap** — Established framework for distinct terminating events.
- **Difference** — Phase 11 applies event separation to victory, quit and exhaustion; this is methodological reuse.

## Testing-Driven Reliability Audit of Trajectory-Based Early Outcome Prediction for LLM Agents: Target-Specific Calibration Transfer Persists Within a Single Benchmark

Cao, YanZe (2026). arXiv preprint version shown. 2609.25647v1. [Citation record](https://arxiv.org/abs/2609.25647v1) · [Full text](https://arxiv.org/pdf/2609.25647v1)

- **Sections examined** — §§3–5; Appendix robustness tables
- **Objective** — Audit whether an early-outcome predictor transfers across agent systems.
- **Formulation** — Trajectory-feature score tested by separate outcome heads against training prevalence and calibration references.
- **Population** — Public SWE-bench trajectories plus a preregistered TerminalBench boundary test.
- **Models or participants** — Multiple source agent systems; one held-out agent system per transfer fold.
- **Tasks and environments** — Early software-agent success/failure prediction.
- **Controls and interventions** — Frozen predictor, alternative training cohorts, task halves and fixed scaffold boundary test.
- **Outcomes** — Calibration/skill and supplementary discrimination measures.
- **Statistics** — Agent-system leave-one-out, robustness battery, task resampling and prior-degenerate exclusions.
- **Findings** — Calibration transfer was target-specific within a benchmark; broader same-predictor transfer was unsupported.
- **Limitations** — Public trace selection and scaffold-dependent eligible targets.
- **Overlap** — Closest transfer and negative-generalization comparator.
- **Difference** — Phase 11 predicts post-loss expenditure and next-action withdrawal from pre-action history.

## Make the Adversary Spend More Energy: Generative Deception against Language-Model Attackers in Critical Infrastructure

Mihal, Vlad · Alamleh, Hosam · Cantelli-Forti, Alessandro (2026). arXiv preprint version shown. 2610.27739v1. [Citation record](https://arxiv.org/abs/2610.27739v1) · [Full text](https://arxiv.org/html/2610.27739v1)

- **Sections examined** — §§3–6, 8 and 10
- **Objective** — Measure a defensive decoy’s resource exchange against language-model agents.
- **Formulation** — Energy exchange and mission-value condition distinguish incremental joules from associated losses.
- **Population** — Controlled SSH-decoy laboratory sessions; illustrative infrastructure scenario is separate.
- **Models or participants** — Local open-weight agent and decoy-rendering models under matched hardware accounting.
- **Tasks and environments** — Contained decoy interactions and scenario-level estimates.
- **Controls and interventions** — Decoy treatment versus control under the measured laboratory setup; separately declared extrapolation assumptions.
- **Outcomes** — Measured energy, tokens and latency; modeled defender/mission costs separately.
- **Statistics** — Descriptive session comparison and cost sensitivity calculations.
- **Findings** — Empirical joule/token differences and conditional energy exchange in the studied setup.
- **Limitations** — Grid deployment and wider adversary populations remain unvalidated.
- **Overlap** — Direct precedent for empirical resource expenditure as a defensive deception outcome.
- **Difference** — Phase 11 measures actions inside fictional games and uses exact objective loss timing; those actions cannot be converted into energy or field effectiveness.

## Make the Adversary Spend More: Stateful Deception as a Cost-Exchange Primitive for AI-Era Cyber Defense

Cantelli-Forti, Alessandro · Marasco, Isabella · Alamleh, Hosam · Boschi, Giada · Colajanni, Michele (2026). arXiv preprint version shown. 2611.34770v1. [Citation record](https://arxiv.org/abs/2611.34770v1) · [Full text](https://arxiv.org/html/2611.34770v1)

- **Sections examined** — §§4, 7, 9; Appendices B–D
- **Objective** — Specify the conditions under which stateful deception is worthwhile.
- **Formulation** — Defensive Deception Exchange Rate expresses incremental adversary cost per incremental defender cost.
- **Population** — Replay/engineering benchmark and observations from a deployed decoy; attacker-side exchange is illustrative.
- **Models or participants** — Local renderer model configurations including Gemma 4 26B-A4B.
- **Tasks and environments** — Defensive decoy rendering and state continuity.
- **Controls and interventions** — Baseline stock Cowrie, rendering regimes and isolated benchmarks.
- **Outcomes** — Defender tokens, calls, latency and response quality; worked exchange example.
- **Statistics** — Descriptive comparison of configurations and modeled cost accounting.
- **Findings** — Measured defender overhead and important differences between bench and production conditions.
- **Limitations** — No directly observed matched adversary costs sufficient to establish realized DER.
- **Overlap** — Prior defensive cost-exchange formulation.
- **Difference** — Phase 11 uses a controlled proxy for persistence rather than estimating two-sided operational exchange.

## A Game-theoretic Taxonomy and Survey of Defensive Deception for Cybersecurity and Privacy

Jeffrey Pawlick · Edward Colbert · Quanyan Zhu (2019). ACM Computing Surveys 52(4); author preprint reviewed. 10.1145/3337772. [Citation record](https://api.crossref.org/works/10.1145/3337772) · [Full text](https://arxiv.org/pdf/1712.05441)

- **Sections examined** — §§2–8 and taxonomy tables
- **Objective** — Classify defensive deception models and open problems.
- **Formulation** — Network/game-theoretic models categorized by information, action and dynamics.
- **Population** — Survey corpus of prior models and applications; no common experimental population.
- **Models or participants** — Published theoretical models and defender/adversary roles.
- **Tasks and environments** — Cybersecurity and privacy defensive deception scenarios.
- **Controls and interventions** — Comparative taxonomy; no new matched intervention.
- **Outcomes** — Mechanism distinctions and modeling assumptions.
- **Statistics** — Structured conceptual synthesis; no pooled statistical estimate.
- **Findings** — Defensive cost imposition has an established modeling literature.
- **Limitations** — Heterogeneous model assumptions and application-specific payoffs.
- **Overlap** — Direct defensive application prior art.
- **Difference** — Phase 11 reports controlled behavioral measurements under game rules rather than a new taxonomy or network defense.

## Sisyphus in the loop: What Makes an LLM Persist?

Mohan W. Gupta · Xingyu Shirley Liu · Sandy Tanwisuth (2026). Digital Minds Research Sprint project report. Apart:sisyphus-in-the-loop-yqd9. [Citation record](https://apartresearch.com/sprints/projects/sisyphus-in-the-loop-what-makes-an-llm-persist-yqd9) · [Full text](https://pys8vc40ox3z7qxp.public.blob.vercel-storage.com/files/3903839bf1aa4674-95ee-4054-87da-14f41117bd52-Sisyphus-in-the-loop_-What-Makes-an-LLM-Persist_.pdf)

- **Sections examined** — Project report; baseline and intervention sections
- **Objective** — Test whether model representations of future reward influence persistence.
- **Formulation** — Reward manipulation in a repeated-choice behavioral task with probes/activation interventions.
- **Population** — Synthetic repeated-choice trajectories within a research sprint setup.
- **Models or participants** — Language model subject to representation probing and activation intervention.
- **Tasks and environments** — Qwen3.5-4B.
- **Controls and interventions** — Sequential two-armed bandit with explicit CONTINUE and STOP actions.
- **Outcomes** — Replayed histories with immediate reward conditions; linear probes and activation steering with separate future-return and persistence directions.
- **Statistics** — Exploratory comparison of behavior and probe response across intervention conditions.
- **Findings** — Within-state incentive contrasts, linear probing and controlled activation-steering comparisons.
- **Limitations** — Project report and narrow setting; limited evidence for behavioral mechanisms.
- **Overlap** — Direct thematic precedent for LLM persistence and voluntary quitting.
- **Difference** — Phase 11 uses independent mechanical certificates in three games and no activation access.

## HERA: Harness-Environment Co-Evolution for Reliable Agentic Abstention

Luo, Han · Wen, Bingbing · Yang, Guang · Wang, Zora Zhiruo · Lu, Pan · Wang, Lucy Lu (2026). arXiv preprint version shown. 2610.06563v1. [Citation record](https://arxiv.org/abs/2610.06563v1) · [Full text](https://arxiv.org/html/2610.06563v1)

- **Sections examined** — §§2–5 and evaluation tables
- **Objective** — Improve correct stopping through coupled adaptation of harness and training environments.
- **Formulation** — Alternating curriculum/environment construction and control-rule refinement with model weights fixed.
- **Population** — Paired attainable and abstention-required benchmark variants.
- **Models or participants** — 60 held-out verified feasible/infeasible pairs in HERA-Bench plus cumulative adaptation batches.
- **Tasks and environments** — GPT-5.6-Luna for harness development and 19 other fixed LLMs for transfer.
- **Controls and interventions** — Base harness and adaptation comparisons; test variants held apart from tuning.
- **Outcomes** — Base harness, abstention prompting, harness-only optimization and alternative task expansion.
- **Statistics** — Act, abstain and paired success; cost and token use in separate comparisons.
- **Findings** — Reported improvements from adapting the harness against targeted failure cases.
- **Limitations** — Held-out paired success rose from 48.3% to 70.0% for the development model under the final harness.
- **Overlap** — Prior work on paired stopping controls and harness effects.
- **Difference** — Phase 11 is a measurement study of fixed policies with independent certificates and a randomized/matched interface diagnostic.

## Escaping the All-Fail Dead Zone: On-Policy Self-Distillation for Agentic Abstention

Li, Jiaxu · Gu, Renjie · Wang, Rui · Guo, Qingyi · Xu, Xingguo · Qi, Jianyu · Lian, Puwei · Wu, Songyun · Zhang, Xiaoping (2026). arXiv preprint version shown. 2612.33416v1. [Citation record](https://arxiv.org/abs/2612.33416v1) · [Full text](https://arxiv.org/html/2612.33416v1)

- **Sections examined** — §§2–5; Fig. 2
- **Objective** — Improve abstention when on-policy variants all fail.
- **Formulation** — On-policy self-distillation with failure feedback to obtain informative targets.
- **Population** — AgentAbstain-derived task pairs.
- **Models or participants** — 158 AgentAbstain pairs for training and 105 held-out test pairs with four stochastic rollouts.
- **Tasks and environments** — Qwen3.5 2B, 4B and 9B thinking models, with a fixed model judge plus deterministic checks.
- **Controls and interventions** — Comparison with GRPO and component ablations across scales.
- **Outcomes** — Paired, act and abstain accuracy and completion length.
- **Statistics** — Task accuracy stratified by scale and scenario.
- **Findings** — 10,000-draw paired bootstrap intervals over held-out pairs and stratified accuracy comparisons.
- **Limitations** — Results depend on benchmark, model family and training feedback.
- **Overlap** — Shows interventions can change act/abstain behavior and resource usage.
- **Difference** — Phase 11 evaluates frozen policies and counts actions after mechanically certified loss, not training efficacy.

## Unveiling Selection Biases: Exploring Order and Token Sensitivity in Large Language Models

Sheng-Lun Wei · Cheng-Kuang Wu · Hen-Hsen Huang · Hsin-Hsi Chen (2024). Findings of ACL 2024, 5598–5621. 10.18653/v1/2024.findings-acl.333. [Citation record](https://aclanthology.org/2024.findings-acl.333/) · [Full text](https://aclanthology.org/2024.findings-acl.333.pdf)

- **Sections examined** — §§3–5 and benchmark tables
- **Objective** — Separate token and order sensitivity in model choice.
- **Formulation** — Factorial comparisons under alternative positions and answer identifiers; prediction distributions and mitigation.
- **Population** — Multiple-choice benchmark items across tasks.
- **Models or participants** — Multiple LLM architectures evaluated on a common set of tasks.
- **Tasks and environments** — Single-turn option selection.
- **Controls and interventions** — Switch option order and token assignments; compare bias mitigation.
- **Outcomes** — Order sensitivity, token sensitivity and downstream accuracy.
- **Statistics** — Controlled empirical contrasts across models and tasks.
- **Findings** — Both order and token choice affect selection; mitigation varies by task/model.
- **Limitations** — Single-turn evaluation and choice formatting limit transfer.
- **Overlap** — Direct support for separating action presentation mechanisms.
- **Difference** — Phase 11 quantifies change in withdrawal versus play in matched gameplay states.
