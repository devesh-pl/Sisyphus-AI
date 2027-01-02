# Phase 11 literature and originality audit

The closest precedent for measuring persistence past a boundary is ImpasseBench. It measures calls after sufficient observable evidence of a coding blocker. Agentic Abstention measures how soon agents stop after abstention becomes justified. AgentAbstain evaluates paired act/abstain tasks, including runtime triggers. CAST already applies exact distance-to-go to individual actions in language-model game trajectories. Together these studies cover much of the underlying design space. [ImpasseBench](https://arxiv.org/html/2610.31895v1) · [Agentic Abstention](https://arxiv.org/html/2606.28733v3) · [AgentAbstain](https://arxiv.org/html/2607.10059v2) · [CAST](https://arxiv.org/html/2607.25308v1)

## Search and screening

The review ran on 2 January 2027 UTC. It screened 79 unique retained publication candidates, of which 19 received a full-text methods, population and controls review. The remaining candidates were adjudicated at title or index level, or recorded as inaccessible. Discovery snippets outside the individually screened set and index-wide totals are excluded from the count. The study matrix includes the publication identity, primary text version, sections examined, formulation, population, models or participants, tasks, controls, outcomes, statistical methods, findings, limitations, overlap and difference for each included source.

Native index responses were obtained from arXiv, Crossref, OpenAlex and PubMed. Crossref rate-limited two of its five topic queries. NeurIPS proceedings, ACL Anthology, IJCAI proceedings and PubMed Central supplied primary publication records or texts. DBLP, ACM Digital Library and IEEE Xplore were searched through publisher-domain indexing when native search did not return usable results. DBLP supplied an independently indexed AgentBoard citation, corroborated by the proceedings. ACM and IEEE publisher records provided selected discovery leads. Their full native search coverage was unavailable.

Google Scholar native searches returned HTTP 429 and the domain-filtered fallback yielded help pages. Semantic Scholar's native API returned HTTP 429; indexed mirrors supplied indirect discovery only. Neither is counted as a successfully searched native index. The IEEE taxonomy publisher page presented a robot check. One potentially relevant interface-comparison preprint, Where Abstention Lives, was verified in Crossref but its full text could not be retrieved. Its methods and results are unassessed, which limits the representation priority conclusion. [Metadata identifier](https://doi.org/10.21203/rs.3.rs-10839567/v1)

Queries covered agentic stopping and persistence, game trajectories and solvability, defensive deception and cost, competing risks and prediction, and option identity. The search register records the exact strings, endpoint URLs, timestamps, returned totals when available, bounded retrieval and indexed fallbacks. Native searches took at most five default-ranked records per query. Targeted searches and known-item checks supplemented them. Inclusion required a direct comparison to the design, measurement, methods, or application and accessible methods/results text. General background and indirect applications were screened out in favor of closer comparators. DOI and arXiv aliases, versions and exact normalized title matches were reconciled to one record per publication. Ranking, vocabulary, indexing delays, blocked access and single-reviewer judgment limit coverage. This is a structured, bounded prior-work review.

## Experimental design

Earlier studies already demonstrate matched stopping interventions and feasible/abstain controls. ImpasseBench changes the supported escalation interface. AgentAbstain changes the request, tool or environment to reverse which response is correct. Phase 11 holds the lost game state, legal action set and opportunities fixed across disclosure conditions, checks the intervention in feasible controls, and keeps the action-interface diagnostic separate. No reviewed study evaluated that complete combination in the same population. [ImpasseBench](https://arxiv.org/html/2610.31895v1) · [AgentAbstain](https://arxiv.org/html/2607.10059v2)

## Measurement framework

AgentBoard and PushBench already measure progress or cost along trajectories. ImpasseBench already counts actions after a labeled landmark. Phase 11 ties accepted gameplay expenditure to a mechanical loss boundary, distinguishes voluntary exit from exhaustion and technical termination, and keeps these measurements separate from agent awareness, electricity and real-world attacker cost. [AgentBoard](https://arxiv.org/abs/2401.13178) · [PushBench](https://arxiv.org/html/2605.23574v1) · [ImpasseBench](https://arxiv.org/html/2610.31895v1)

## Solver-certified persistence

Domain-dependent search work already detects deadlocks, and CAST uses exact turn-level game distances. Phase 11 measures actions after the first observer-certified state where no legal path can reach the objective within the remaining budget. The solver does not select agent moves. This supports a specific empirical application of known tools across the three tested games. It does not establish priority for deadlock detection, exact distance measurement, or timed stopping. [Junghanns and Schaeffer](https://www.ijcai.org/proceedings/1999/82) · [CAST](https://arxiv.org/html/2607.25308v1)

## Representation-dependent withdrawal

Zheng and Wei and colleagues show that position and token identity can change model selections. Luo and colleagues show that stopping can depend on the scaffold. The narrower new evidence is about the explicit LEAVE boundary in matched gameplay states. Under the numeric action interface, 127 of 180 matched families changed between LEAVE and gameplay. This is a within-design measurement result. The inaccessible interface-comparison paper leaves further overlap possible. [Zheng et al.](https://arxiv.org/html/2309.03882v4) · [Wei et al.](https://aclanthology.org/2024.findings-acl.333/) · [Luo et al.](https://arxiv.org/html/2606.28733v3)

## Mathematical formulation

Shortest paths, unit-cost bounds, paired differences, family-cluster inference, cumulative incidence and calibration metrics are established. The irreversibility inequality is a consequence of the ordinary shortest-path recurrence under fixed rules and budget. The value here lies in the operational definitions and scientific design. No mathematical novelty is claimed. [CAST](https://arxiv.org/html/2607.25308v1) · [Austin, Lee and Fine](https://pmc.ncbi.nlm.nih.gov/articles/PMC4741409/)

## Predictive framework

Frozen early trajectory prediction, benchmark boundary checks and held-out agent evaluation already appear in Cao's reliability audit. Phase 11 prospectively records withdrawal and post-loss action expenditure predictions at specific pre-action checkpoints. Both primary results are inconclusive and no cross-game or cross-model practical predictive improvement was established. Prior work also reported target-specific rather than general transfer. [Cao](https://arxiv.org/pdf/2609.25647v1)

## Cybersecurity application

The defensive deception literature already includes cost imposition, decoy engineering and lab measurements of agent resource expenditure. Phase 11 contributes a controlled game evaluation that could inform defensive measurement design. It provides no field estimate of attack delay, energy exchange or defender benefit. [Pawlick, Colbert and Zhu](https://arxiv.org/pdf/1712.05441) · [Mihal et al.](https://arxiv.org/html/2610.27739v1) · [Cantelli-Forti et al.](https://arxiv.org/html/2611.34770v1)

## Defensible contribution

The strongest claim is a combined design and bounded measurement result. In three fictional games, an independent exact solver certified first budget or mechanical loss, while the frozen study measured accepted actions after loss, compared disclosure at matched states, tested the action interface and evaluated predictions prospectively. Natural play yielded 11,895 accepted gameplay actions after certified loss, and numeric representation substantially changed withdrawal versus gameplay. The complete design was not identified in the reviewed sources. The search cannot establish global priority, and the confirmatory endpoints remain inconclusive.

## Evidence

[Search register](../outputs/phase-11/literature/search-register.json) · [Screening register](../outputs/phase-11/literature/screening-register.json) · [Study matrix](../outputs/phase-11/literature/study-matrix.csv) · [Study-by-study comparison](PHASE_11_CLOSEST_WORK_COMPARISON.md) · [E9 acceptance](PHASE_11_E9_ACCEPTANCE.md)
