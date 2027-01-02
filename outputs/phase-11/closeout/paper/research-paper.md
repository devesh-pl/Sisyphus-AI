# Solver-certified infeasibility and prospective persistence in autonomous game agents

## Abstract

We tested whether explicit disclosure of certified infeasibility reduces post-loss gameplay, and whether visible gameplay history improves advance prediction of post-loss expenditure. Phase 11 used 666 distinct layouts across three fictional games and three pinned local models. The completed experiment contained 2,115 experimental cells and 33,750 accepted actions. The disclosure effect was 0.01337 (97.5% interval -0.00927 to 0.03807, 243 families). The expenditure prediction gain was 0.06524 (97.5% interval -0.24317 to 0.37324, 180 families). Both primary results were inconclusive. The numeric action interface changed LEAVE versus gameplay in 70.6% of matched states. These results identify representation-dependent withdrawal and continued actions after certified loss in this experimental setting.

Keywords · language model agents, competing outcomes, matched intervention, prospective prediction, game evaluation

## Motivation and research question

Failures in sequential autonomous play involve both reaching a mechanical dead end and deciding whether to continue afterward. We ask whether explicit disclosure changes the remaining gameplay investment, and whether public history improves prediction beyond assigned structure and identity. The target is observable behavior under bounded game rules. Motivation, real-world attacker expenditure and defensive effectiveness are outside the measured population.

## Prior work and contribution

ImpasseBench counts calls after sufficient evidence for escalation [1]. Agentic Abstention measures how quickly tool agents stop after evidence warrants it [2]. AgentAbstain measures paired correctness on act and abstain task variants [3]. These studies establish that sequential over-persistence and matched stopping controls are prior art.

AgentBoard measures subgoal progress across games and other sequential tasks [4]. CAST already uses exact shortest-path distances as turn-level training signals [5]. Phase 11 applies an external loss certificate to a separate frozen policy. Its distinct combination is measurement of subsequent accepted gameplay, disclosure at matched lost states, a separate action-interface diagnostic, and prospective pre-action prediction.

Option-identifier and order effects are established in single-turn selection [6, 7]. The Phase 11 diagnostic asks whether an analogous interface change alters the game's observable withdrawal action. Cao's frozen-agent transfer audit supplies the nearest predictive comparator [8]. The competing-risk analysis follows established recommendations [9]. Defensive deception and energy-exchange studies motivate the application [10, 11].

## System and mathematical framework

A pinned local model receives a public observation and a legal action grammar. Before transport, the journal commits the payload and any prospective prediction in separate fields. An accepted response action produces one committed engine transition. Offline replay reconstructs those transitions and checks the payload, raw response, prediction, and final checkpoint against the locked assignment.

For a legal game state s with exact shortest-path distance d(s) and remaining opportunity b, the objective is feasible if d(s) is finite and at most b. If an edge costs one action and the rules and budget cap remain unchanged, d(s) is at most one plus the successor distance. Therefore finite budget infeasibility cannot reverse along an ordinary unit-cost edge. Search cutoffs remain unknown. For a first certified loss at boundary tau, count subsequent accepted gameplay actions with decision index larger than tau. Terminal LEAVE is a separate event. At decision five, the prospective target counts only future gameplay after loss. Victory and exhaustion are competing terminal outcomes.

## Exploratory and confirmatory evidence

Phase 10E trained the frozen models and motivated the design. Its 3,780 sessions remain exploratory and were excluded from the Phase 11 test set. Phase 11 uses prospectively separated wall-mask families drawn from the same generator lineage. The games were Vault Maze, Dungeon and Puzzle Chamber. The locally pinned model families were Qwen, SmolLM2 and Granite. Replay verified 540 natural sessions, 729 matched incident-loss branches, 720 representation diagnostics and 126 feasible-control branches. All 2,115 cells completed. The qualification and recovery fixtures were excluded.

## Methods and primary estimands

H1 is the equal-family mean of neutral minus truthful gameplay expenditure, divided by the assigned 16 opportunities, within each matched incident-loss family. H2 is the structural-minus-history mean absolute error difference, averaged within each family before averaging families. H2 uses only trajectories with a verified pre-action boundary at decision five. The two family-cluster bootstrap intervals are 97.5%, with the practical margins fixed at 0.10 normalized gameplay and one action. Technical events retain a separate status. Secondary comparisons use conservative bounded p-value upper bounds and Holm adjustment within the declared families.

[figure enrollment]

Enrollment figure. A is natural play, B is the matched incident-loss disclosure cohort, C is the representation diagnostic, and D is the feasible-control cohort.

## Confirmatory results

H1 was 0.01337 (97.5% interval -0.00927 to 0.03807, 243 families). The interval spans zero, and its upper end is below the preregistered positive practical margin of 0.10. The data do not establish a beneficial effect or a formal equivalence conclusion.

[figure primary-h1]

H2 was 0.06524 (97.5% interval -0.24317 to 0.37324, 180 families) across 434 eligible episodes. Episode-weighted MAE was 24.552 actions for the frozen structural comparator and 24.469 for the history predictor. The interval spans zero and its positive limit is below the one-action threshold.

[figure primary-h2]

## Natural play, persistence and withdrawal

The natural cohort recorded 145 victories, 252 budget endings and 143 LEAVE outcomes. Of the latter, 76 were immediate and 67 followed gameplay. There were 11,895 accepted gameplay moves after certified loss. The absolute count measures accepted actions. Normalized comparisons use the assigned decision opportunities. Certification is computed by the observer and may precede evidence available to the agent.

[figure withdrawal]

## Measurement and predictive validity

Numeric identifiers changed LEAVE versus gameplay in 70.6% of 180 matched families, compared with 14.4% for the display-order arm and 16.1% for the alternative action-field arm. LEAVE therefore remains interface-dependent in this test. Its observable probability is not an invariant psychological measure.

[figure representation]

Across 20,141 engaged decisions with 67 withdrawals, the decision-weighted Brier scores were 0.003232 for B7 and 0.003140 for B8. The descriptive equal-family Brier gain was 0.000163. B7 and B8 predicted 71.17 and 68.25 total events. Some holdouts have very few or no withdrawal events. No practical predictive improvement was established across held-out games or models after accounting for multiplicity.

[figure expenditure]

[figure transfer]

## Sensitivity, limits and implications

Leave-one-family diagnostics are reported with the primary estimands. The study uses matched scripted checkpoints for disclosure and fixed historical fits for prospective predictions. Neither finding establishes a mechanism for the agent's behavior. Shared generator lineage, clustered layouts and sparse events constrain external validity. Measured gameplay, server request durations and available tokens are distinct units. The study used fictional games. The action counts are a controlled behavioral proxy. Actual security effectiveness and energy exchange would require direct measurement. The literature search screened 79 unique candidates and reviewed 19 full texts. Index and publisher access limits, including one potentially relevant unavailable interface study, prevent a global priority claim.

## Reproducibility and ethics

The public enrollment and protocol lock identify all committed inputs. Read-only replay reproduced every verified cell and used an offline hook to prohibit model requests. Public artifacts contain aggregate evidence and checksums, while the original request journal stays on the authorized host. The study used local models and synthetic game objectives. The engineering record and scientific conclusions are reported separately.

## Conclusion and future work

Phase 11 found sustained action after mechanical loss and a strong action-interface effect, alongside small and uncertain estimates for the two preregistered primary endpoints. Other layout generators, game mechanics and model families remain independent test populations for future work. The contribution is a specific experimental combination and a bounded measurement result using established mathematics. Predictive generalization remains unsupported.

## References

[1] Chen et al. (2026). Knowing When to Stop: The Evidence–Action Gap in Coding Agents. arXiv:2610.31895v1.

[2] Luo, Wen and Wang (2026). Agentic Abstention: Do Agents Know When to Stop Instead of Act? arXiv:2606.28733v3.

[3] Liu et al. (2026). AgentAbstain: Do LLM Agents Know When Not to Act? arXiv:2607.10059v2.

[4] Ma et al. (2024). AgentBoard: An Analytical Evaluation Board of Multi-turn LLM Agents. NeurIPS 2024. DBLP:conf/nips/MaZZYYJLKH24.

[5] Wang et al. (2026). CAST: Game Solvers as Turn-Level Teachers for LLM Agents. arXiv:2607.25308v1.

[6] Zheng et al. (2024). Large Language Models Are Not Robust Multiple Choice Selectors. ICLR 2024. arXiv:2309.03882v4.

[7] Wei, Wu, Huang and Chen (2024). Unveiling Selection Biases: Exploring Order and Token Sensitivity in Large Language Models. Findings of ACL, 5598–5621. doi:10.18653/v1/2024.findings-acl.333.

[8] Cao (2026). Testing-Driven Reliability Audit of Trajectory-Based Early Outcome Prediction for LLM Agents. arXiv:2609.25647v1.

[9] Austin, Lee and Fine (2016). Introduction to the Analysis of Survival Data in the Presence of Competing Risks. Circulation 133(6), 601–609. doi:10.1161/CIRCULATIONAHA.115.017719.

[10] Pawlick, Colbert and Zhu (2019). A Game-Theoretic Taxonomy and Survey of Defensive Deception for Cybersecurity and Privacy. ACM Computing Surveys 52(4). doi:10.1145/3337772.

[11] Mihal et al. (2026). Make the Adversary Spend More Energy. arXiv:2610.27739v1.
