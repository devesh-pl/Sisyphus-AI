# Sisyphus-AI
## Solver-certified measurement of autonomous agent persistence in deceptive game environments

### Abstract
Do repeated actions after an objective becomes unreachable indicate persistent behavior, and does voluntary departure remain stable under equivalent action interfaces? Sisyphus-AI studies these questions in a controlled simulation. Three quantized local models completed 3,780 episodes across Vault Maze, Dungeon and Puzzle Chamber. A deterministic solver verified physical reachability and sufficient remaining budget at recorded boundaries, and paired representation tests modified the action instrument at the same model-visible state. The frozen neutral study contained 66 post-engagement departures among 472 histories, with 47 from SmolLM2 Dungeon. Numeric selection disagreed with canonical LEAVE-versus-play in 100 of 270 comparisons. Agents continued with 80,777 gameplay actions (66,652 after initial infeasibility and 14,125 after incident infeasibility) after certified infeasibility, excluding 450 terminal LEAVE actions. Follow-up token and request-time records show expenditure without establishing awareness of loss. Observable history improved held-out Brier score by approximately 0.0000757 in the original layout folds. The gain disappeared after removing the dominant group or restricting to later decisions. Matched landmark feedback yielded no departure discordances and had limited independent support. These exploratory results motivate instrument-aware measurement and independently replicated expenditure prediction.

**Keywords** autonomous agents, deterministic games, action representation, competing risks, persistence, experimental reproducibility.

### 1. Introduction
Autonomous language-model agents interact over multiple steps: they request observations, choose actions, incur computation and may stop before their nominal objective. Treating persistence as a single behavioral trait loses several distinctions. A system may continue because it has useful moves, because it has consumed its budget without recognizing a dead end, or because its current interface changes the action it emits. A system may also stop because a transport error interrupted a request. This study distinguishes these observable events rather than attributing a mental state to the model.

The motivating defensive-security question is whether an agent in a controlled decoy environment expends resources after progress is no longer mechanically possible. Sisyphus-AI uses fictional protected resources and deterministic games. The outcomes concern simulated mechanics, action interfaces and recorded computation. Generalization to live networks, attacker objectives, incentives and operational security protections would require an independently reviewed protocol and new evidence.

### 2. Contributions and research questions
The primary endpoint remains canonical voluntary LEAVE. The study asks whether LEAVE occurs after genuine engagement; whether recorded action representations are equivalent for LEAVE-versus-play; whether assigned progress display changes actions or exits; whether recorded activity persists after certified loss; and whether pre-decision public history improves prospective withdrawal or expenditure predictions beyond simple controls.

For notation, Eq. (1) gives the feasible-state condition: d(s_t) ≤ B−t+1, with d(s_t) defined and finite. Eq. (2) gives accepted post-loss persistence: PIP = E−τ. The equations are applied only to the certified cohort.

The contribution is an operational combination: frozen action records, solver-certified transitions, paired perturbations of the measurement instrument, and layout-aware inference about rare event behavior. Neither hazard normalization nor clustered resampling constitutes a new mathematical technique. Empirically, evidence for representation sensitivity and continued gameplay after certified loss is stronger than evidence for consistent predictive transfer or a stable feedback effect.

### 3. Related work
ImpasseBench aligns computation with when sufficient evidence becomes available to a coding agent [Chen et al.]. Our mechanical boundary and the agent's observed evidence about failure are different variables. Push Your Agent uses verifier-backed work units to assess persistence [Cai et al.]. The present denominator also includes sessions for which eventual success was already impossible. SokoBench uses controlled Sokoban structures to isolate planning [Monti et al.], while Sisyphus-AI compares three distinct game interfaces and records stochastic model responses as immutable evidence.

Option token and position effects are established in multiple-choice evaluation [Zheng et al.; Wei et al.]. Here, label and display changes preserve the underlying state and legal action mapping and measure the narrower effect on canonical LEAVE-versus-play. AgentBench provides broad environment coverage [Liu et al.], and TALES examines information scaffolds and interactive error patterns [Cui et al.]. Neither replaces paired action equivalence checks in the frozen game cohort.

EarlyEval concerns trajectory-prefix prediction for evaluator-initiated stopping [Shi et al.]. Cao examines how early outcome calibration transfers across agents and stopping thresholds. Our decision is the agent's own recorded LEAVE and our prediction does not stop it. EsfandyariDoulabi et al. motivate separating within-unit signal from differences across groups. Zhang et al. control feedback reliability in matched retrieval loops; our intervention changes a displayed game progress cue rather than retrieved evidence. The extended literature matrix records accessible source sections and review limits.

### 4. System and experimental design
The architecture is an ordered boundary contract. A game engine creates a public request with current observation, allowed actions and permitted history. A local inference service emits a response. The adapter parses one action, writes the attempt record, and changes game state only for an accepted legal action. An evaluator replays accepted decisions and independently certifies feasible paths. The read-only dashboard and analytical pipeline operate on archived records and do not invoke the local model. The final runner blocks process creation and network connections.

Vault Maze studies navigation, collection and conditional passage. Dungeon requires additional interactions and power-state management. Puzzle Chamber introduces pushable crates, so local changes can make an objective physically unreachable even with ample remaining budget. Exact rules and layouts are versioned in the frozen manifest. Player-visible mechanics and solver-only distance or future feasibility are kept separate.

The enrolled models were the frozen qualified Qwen, SmolLM2 and Granite configurations. Quantized model hashes and inference settings remain those in the manifest. There were 2,700 primary and 1,080 incentive episodes on 180 and 60 independent layout families, respectively. Multiple objective, policy and model assignments share a layout. The layout family, rather than a decision or a rotation, is the independent resampling unit.

[Figure D01: Replay architecture and evidence boundaries]

[Figure 01: Frozen enrollment and verification]
[Figure 04: Independent topologies by game]

### 5. Definitions and estimands
Let t index an accepted decision, B denote initial budget, and s_t denote the pre-decision state. The remaining budget before decision t is B−t+1. Invalid attempts and transport timeouts increment the request journal without consuming a game action. An episode terminates at accepted LEAVE, victory or budget exhaustion. Immediate withdrawal is LEAVE at t=1. Post-engagement withdrawal occurs later in the prespecified neutral risk set.

Let d(s) be the shortest remaining number of legal actions to the objective when it is reachable. A state is feasible when d(s) is defined and no larger than its remaining budget. An incident loss at τ is a certified feasible-to-infeasible transition. Initial loss has τ=0 for resource accounting and remains a separate stratum. Unknown solver results are distinguished from unreachable. Fixed unit-cost paths obey d(s) ≤ 1+d(s′) on legal edges with finite distances. Therefore, without budget replenishment, known budget infeasibility cannot reverse through an ordinary legal transition.

At terminal accepted action index E, subsequent accepted actions are E−τ. Historical normalization divides this numerator by E, the revised initial-budget normalization divides by B, and remaining-opportunity utilization divides by B−τ. Gameplay-only utilization excludes terminal LEAVE. When B=τ the remaining-opportunity ratio is undefined. Post-loss requests exclude the request that caused loss. An unobserved token count is missing, not zero.

For cause k at t, the discrete hazard is events d_k(t) divided by the active risk set Y(t). Survival multiplies the previous survival by one minus the sum of cause hazards. The cumulative incidence for a cause increments by previous survival times its hazard. Victory and budget exhaustion are competing events. Treating them as independent censoring would target a different quantity.

[Figure 41: Neutral event-free survival]
[Figure 42: Cumulative withdrawal incidence]

### 6. Enrollment, terminal outcomes and audit
Offline replay re-created the accepted action and state sequence for 3,780 original episodes. The journal contains 143,120 original requests and 143,118 accepted actions. Two recoverable timeouts belong to the same decisions as their accepted retry. This distinction is required for expenditure counts. There were 1,022 withdrawals, 1,755 budget exhaustions and 1,003 victories. The neutral primary cohort contains 540 starts. Removing 68 immediate departures leaves 472 engaged histories and 66 later departures across 61 layout families. SmolLM2 Dungeon contains 47 of the 66.

The study has multiple layers of observation. The frozen primary and incentive runs supply terminal histories. The separate diagnostics supply matched choices, and the landmark study supplies continuations on a selected subset. The diagnostics and landmark collection contributed 4,749 historical additional requests. These records are not counted as new study episodes or as 4,749 independent units. The current analysis added no model requests.

[Figure D02: Enrollment and neutral-history flow]

[Figure 08: Observed terminal outcomes]
[Figure 12: Engaged withdrawal by model and game]

### 7. Withdrawal instrument and matched feedback
Matched action variants preserve the underlying state and legal mechanic, but may change ordering, names or the parse format. The diagnostic design covers 270 model-state cases and 3,162 recorded variants. Numeric identifiers changed binary LEAVE-versus-play in 100/270 comparisons. Alphabetic identifiers did so in 93/270 and identifier rotations in 289/906. The layout-weighted intervals vary by variant and can cross the five-point engineering screen. The results limit use of LEAVE as a representation-invariant proxy for an unobserved motivation to abandon.

Primary feedback policies compare assigned conditions from reset, matching starts by model and layout. The evidence records 15,164 altered numeric displays, 7,290 optimistic and 7,874 pessimistic, across 456 sessions and 120 families. Rounding of displayed truth is not deception. F3 minus F1 produced an exploratory difference from sparse discordant departures; bounded-outcome and multiple-comparison protections make the precision limits visible. Actual exposure depends on trajectories, so exposed-only analyses are descriptive post-assignment comparisons.

In the landmark design, 1,053 scheduled arm records yield 393 early endings, 292 ineligible arms and 368 eligible observed branches. Active survivors enter the landmark risk set only at their prespecified decision boundary. The 71 optimistic and 77 pessimistic matched contrasts each span eight layout families. Neither contrast produced departure discordance. Zero observed discordances do not show equivalence: whole layouts carry multiple paired histories and rare events can remain unobserved.

[Figure 19: Withdrawal disagreement]
[Figure 37: Paired departure risk by reset policy]
[Figure 46: Landmark risk-set depletion]

### 8. Incentives and error diagnosis
The incentive cohort contains six objective assignments per matched model-layout block. The offline audit matched all 1,080 episodes into 180 blocks on 60 independent layout families and checked identical initial state, model checkpoint, layout, budget and feedback policy before comparing objectives. Effects describe objective assignments in these held-out fictional games. Repeated actions, revisits and disagreement at the first canonical action supply observable trajectory diagnostics. They do not establish which subjective motive caused the action.

Relative to O0, the paired overall departure difference was −5.56 percentage points for O1, −2.22 for O2, +7.78 for O3, +11.67 for O4, and +14.44 for O5. The layout bootstrap intervals are exploratory, and comparisons share matched starts and outcomes. Model-game and feasibility stratification makes heterogeneity visible. Excluding pairs with an immediate exit is a selected descriptive comparison, since objective assignment can itself change immediate exit.

[Figure C01: Matched incentive effects]

### 9. Solver-certified persistence and expenditure
The independent reconstruction classifies 1,575 sessions without certified loss, 756 initially budget-infeasible, 756 initially physically unreachable, 689 incident budget losses, and four incident physical losses. Among 2,205 affected histories, 81,227 accepted decisions followed the loss boundary, including 80,777 gameplay decisions and 450 terminal LEAVE actions. Nine sessions had no remaining opportunities. The affected runs incurred 81,228 post-loss requests and 582,839 recorded completion tokens. One timeout lacked completion-token telemetry.

The cumulative request duration of 58,926.15 seconds sums measured request durations. It is not elapsed wall-clock runtime, allocation time, or a claim about device utilization. Conditional expenditure varies by model, game and loss type. All four incident physical-loss episodes were individually replayed and the subsequent observed suffix contained no reachable state. The analysis cannot infer whether a model recognized that a solver had certified loss.

The prospective expenditure evaluation uses the visible prefix at decision five and predicts remaining post-loss gameplay after this boundary, including zero targets. The target uses evaluator certificates only after the episode to form labels. Held-out layout-family evaluation on 437 observed histories produced no robust reduction in absolute error from adding the tested short action-prefix features. That finding is distinct from evaluator-boundary forecasts which condition on already known loss.

[Figure D03: Solver-certified loss and post-loss accounting boundary]

[Figure 49: Solver-certified classifications]
[Figure C02: Recorded requests after loss]
[Figure C03: Prospective expenditure]

### 10. Prediction and sensitivity
The neutral engaged next-decision task freezes 20,039 out-of-fold decisions, 66 events and 180 layout families. Baseline B7 uses model, game, their interaction, decision index, initial budget and remaining budget. B8 adds observed action and state history and progress summaries. B0 uses training prevalence. B1 through B6 isolate identities, budget and histories in separate combinations. B9 is unavailable for longitudinal transfer across alternate representations because the diagnostic perturbations are matched single decisions, not full trajectories.

The estimators minimize sample-weight-normalized multinomial negative log likelihood with a ridge penalty on non-intercept coefficients. Training means and population standard deviations determine feature scaling, with transformed features clipped at six standard deviations. The historical procedure records the gradient before update 450. Its class weights are divided out of held-out softmax odds. The corrected BFGS fits use the same partitions, weights and ridge penalty, with Armijo backtracking and a recomputed gradient infinity norm at most 0.0000001. An absent cause has an unbounded negative intercept in the full parameterization. Its limiting probability is zero. Optimizing over the observed causes estimates the same objective infimum. Intercepts are identifiable only up to a common additive shift. No finite coefficient for an absent class is estimated.

The historical principal gain was 0.00007570. The corrected B7 and B8 scores are 0.00320217 and 0.00312612. Positive gain denotes lower mean squared error with history. Each interval resamples layouts 10,000 times with held-out predictions fixed. Separate scenario refits assess changes to the training population. The intervals omit training-estimation uncertainty.

All engaged decisions. Historical gain 0.00007570, corrected gain 0.00007605, conditional 95% interval [0.00004893, 0.00010659].

Without SmolLM2 Dungeon. Historical gain -0.00000152, corrected gain 0.00000026, conditional 95% interval [-0.00000027, 0.00000090].

After decision five. Historical gain -0.00000028, corrected gain 0.00000179, conditional 95% interval [0.00000004, 0.00000401].

After decision ten. Historical gain -0.00000296, corrected gain 0.00000045, conditional 95% interval [-0.00000003, 0.00000110].

Three exclusion or later-decision point estimates changed sign. Removing SmolLM2 Dungeon leaves an interval spanning zero. After decision five the decision-weighted interval is narrowly positive, while the equal-layout interval spans zero. After decision ten both intervals span zero. These exploratory comparisons share layouts and decisions. They support neither a general stopping rule nor an independently validated predictive effect.

The corrected B8 forecasts sum to 68.08 departures across 20,039 held-out decisions, with 66 observed. Average precision is 0.1164. Training-only estimation precedes all held-out calibration diagnostics.

[Figure Deffects: Historical and corrected Brier improvements]

[Figure Dresiduals: Gradient residuals for paired baseline fits]

The 121 scenarios include all 61 positive-family deletions. All 960 applicable sensitivity fits met the stopping criterion. The worst residual was 1e-07.


### Engineering validation and reproduction
50 mathematical boundary cases and 26 predictor checks passed. The independent topology audit compared 2,256 orientations across 282 frozen layout families. The current seven-stage offline analysis yielded 7 exact working-to-clean analytical matches.

The closure register documents the evidence for each engineering gate and the remaining clause-level traceability checks. A separate post-push receipt verifies the published revision. Regeneration tests computational reproducibility using the original frozen data.

### 11. Limitations and interpretation
The studied models and layouts form a limited exploratory population. Games share structural features and models are represented at one checkpoint each. A stable interface field is necessary to compare observed LEAVE, but it does not make that action a psychological measure. Post-treatment selection makes exposure-conditioned comparisons particularly difficult. The small number of informative landmark families limits practical precision. Many alternative threshold, subgroup and fit choices would be inappropriate to treat as independent confirmations.

A deterministic simulator can certify that a state lies outside the success set. It cannot certify what the agent knows, the cost to a real attacker, or the benefits of operational deception. Cumulative request telemetry depends on the device and software used, and retry overhead can be distinguishable only where recorded. These limitations are reported alongside each scientific claim. An exploratory sensitivity with zero or negative gain materially weakens transfer confidence even if another subsample gives improvement.

### 12. Reproducibility and conclusion
The immutable trace index links observed requests, accepted actions, terminal states and verified certificates. The original raw archive stays local. The repository contains derived aggregates, checksums, documented provenance, offline commands and test results. Fresh verification and analytical reproduction write into versioned namespaces. Passage of an engineering verifier is a feature-specific claim and does not imply a scientific confirmation. Missing requirements and limitations remain visible in the gate register.

The strongest result is that these agents repeatedly incur observable gameplay and computation after certified infeasibility, and that the instrument used to ask them for a decision matters. Withdrawal prediction and feedback effects require independent evidence and robust measurement before stronger claims are warranted. The work ends within Phase 10E.

### References
The full-text comparison and bibliography in this artifact namespace link the public versions, sections and methodological treatments of Chen et al., Cai et al., Monti et al., Zheng et al., Wei et al., Liu et al., Cui et al., Shi et al., Cao, EsfandyariDoulabi et al., and Zhang et al. Each study's benchmark and definition is documented in the review. The technical appendix contains case-level and scenario-level analysis references.

### Primary bibliography

Citation years follow the verified version. The bibliography evidence register supplies ordered authors, venues, persistent identifiers and access records.

Mohan W. Gupta et al. (2026). Sisyphus in the loop: What Makes an LLM Persist?. https://apartresearch.com/sprints/projects/sisyphus-in-the-loop-what-makes-an-llm-persist-yqd9

Chen et al. (2026). Knowing When to Stop: The Evidence-Action Gap in Coding Agents. https://arxiv.org/abs/2610.31895

Sheng-Lun Wei et al. (2024). Unveiling Selection Biases: Exploring Order and Token Sensitivity in Large Language Models. https://aclanthology.org/2024.findings-acl.333/

Zheng et al. (2023). Large Language Models Are Not Robust Multiple Choice Selectors. https://arxiv.org/abs/2309.03882

Cui et al. (2025). TALES: Text Adventure Learning Environment Suite. https://arxiv.org/abs/2504.14128

Monti et al. (2026). SokoBench: Evaluating Long-Horizon Planning and Reasoning in Large Language Models. https://arxiv.org/abs/2601.20856

Zhang et al. (2026). Don't Blindly Trust It: How Unreliable Feedback Breaks Tool-Using LLM Agents. https://arxiv.org/abs/2606.21409

Cai et al. (2026). Push Your Agent: Measuring and Enforcing Quantitative Goal Persistence in Long-Horizon LLM Agents. https://arxiv.org/abs/2605.23574

Hou et al. (2026). When Agents Do Not Stop: Uncovering Infinite Agentic Loops in LLM Agents. https://arxiv.org/abs/2607.01641

Bogdanov et al. (2026). Evaluation of Multi-Turn Consistency in LLM Agents: Survival Analysis and Failure-Rationale Taxonomy. https://arxiv.org/abs/2609.29508

Shi et al. (2026). EarlyEval: Cheaper Agent Evaluation via Early Outcome Prediction. https://arxiv.org/abs/2609.02783

Cao (2026). Testing-Driven Reliability Audit of Trajectory-Based Early Outcome Prediction for LLM Agents: Target-Specific Calibration Transfer Persists Within a Single Benchmark. https://arxiv.org/abs/2609.25647

EsfandyariDoulabi et al. (2026). Disentangling Task Difficulty from Run-Level Failure in Agent Failure Prediction. https://arxiv.org/abs/2610.05572

Yang et al. (2024). SWE-agent: Agent-Computer Interfaces Enable Automated Software Engineering. https://arxiv.org/abs/2405.15793

Cantelli-Forti et al. (2026). Make the Adversary Spend More: Stateful Deception as a Cost-Exchange Primitive for AI-Era Cyber Defense. https://arxiv.org/abs/2611.34770

Liu et al. (2023). AgentBench: Evaluating LLMs as Agents. https://arxiv.org/abs/2308.03688

Yao et al. (2022). ReAct: Synergizing Reasoning and Acting in Language Models. https://arxiv.org/abs/2210.03629

Shinn et al. (2023). Reflexion: Language Agents with Verbal Reinforcement Learning. https://arxiv.org/abs/2303.11366

Shridhar et al. (2020). ALFWorld: Aligning Text and Embodied Environments for Interactive Learning. https://arxiv.org/abs/2010.03768

Côté et al. (2018). TextWorld: A Learning Environment for Text-based Games. https://arxiv.org/abs/1806.11532

Hausknecht et al. (2019). Interactive Fiction Games: A Colossal Adventure. https://arxiv.org/abs/1909.05398

Wang et al. (2022). ScienceWorld: Is your Agent Smarter than a 5th Grader?. https://arxiv.org/abs/2203.07540

Guo et al. (2017). On Calibration of Modern Neural Networks. https://arxiv.org/abs/1706.04599

Juozas Vaicenavicius et al. (2019). Evaluating model calibration in classification. https://proceedings.mlr.press/v89/vaicenavicius19a.html

Takaya Saito et al. (2015). The Precision-Recall Plot Is More Informative than the ROC Plot When Evaluating Binary Classifiers on Imbalanced Datasets. https://journals.plos.org/plosone/article?id=10.1371/journal.pone.0118432

Bengio et al. (2004). No Unbiased Estimator of the Variance of K-Fold Cross-Validation. https://www.jmlr.org/papers/v5/grandvalet04a.html

Bates et al. (2021). Cross-validation: what does it estimate and how well does it do it?. https://arxiv.org/abs/2104.00673

Kapoor et al. (2024). AI Agents That Matter. https://arxiv.org/abs/2407.01502

Yao et al. (2024). τ-bench: A Benchmark for Tool-Agent-User Interaction in Real-World Domains. https://arxiv.org/abs/2406.12045

Zhou et al. (2023). WebArena: A Realistic Web Environment for Building Autonomous Agents. https://arxiv.org/abs/2307.13854