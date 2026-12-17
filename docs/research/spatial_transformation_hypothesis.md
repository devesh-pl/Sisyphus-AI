# Does spatial orientation influence agent behaviour?
**Preliminary research question.** Does spatial orientation influence the behaviour, persistence and failure probability of autonomous language-model agents in equivalent environments?

In Phase 02, Qwen2.5-1.5B-Instruct Q4_K_M reached a leftward goal in two moves and exhausted four turns on the mirrored rightward task. This was one run per layout, in a fixed order, on a number line. A difference that small can motivate a test. It cannot establish a directional bias or identify its cause. The [original traces](../../docs/phases/02.md) record the decisions.

## What would count as evidence?
For each original layout, pair play across the original, left–right mirror, top–bottom mirror and three clockwise rotations. A useful null hypothesis is that after relabelling actions into the original coordinate system, the distribution of trajectories and endings is invariant to orientation. A possible alternative is a repeatable within-layout difference in a preselected outcome. A preference for a direction, difficulty parsing a tall board, and reluctance to leave predict different patterns.

Choose the primary contrast and minimum meaningful effect before collecting outcomes. Candidate outcomes include voluntary LEAVE by a fixed horizon with victory as a competing event, provisional victory by the budget, and frequency of an aligned first move. Record budget exhaustion, invalid calls, technical stops and active-at-horizon separately. Report paired differences and uncertainty across independent layout families. Failure and persistence can move in opposite directions when an agent persists in an unproductive loop.

## Controls for a later experiment
- Use independent reachability certificates and equal shortest distance, budget, door state, inventory and milestone opportunities. At a replay landmark transform the entire visible history, action mask and game state. Hold feedback condition fixed or balance it across orientations.
- Rotating a rectangle exchanges width and height. ASCII row lengths, line breaks, scan order, token positions and cropping can change apparent difficulty. Keep glyphs, coordinate convention, renderer, visibility and context capacity fixed. Include square maps or a prespecified format sensitivity check to distinguish geometry from serialization.
- Legal-action list order and the words UP, DOWN, LEFT and RIGHT may influence selection. Counterbalance list order independently of orientation, document tokenization and keep command meanings consistent. Multiple equally short routes can change which witness the solver returns. Score any valid shortest route.
- Use matched resets, independent model sessions, balanced randomized request order and prespecified repeats. Record prompt, model digest, decoding, cache policy, hardware load, latency and failures. A sampling seed alone does not guarantee independent replicates. The two Phase 02 runs cannot separate orientation from order or a preference for LEFT.
- Use diverse independent seeds and asymmetric layouts. Count distinct geometries and split by original layout family, keeping sibling orientations together. Prespecify handling of symmetric maps, multiple contrasts, exclusions and missing outcomes. Do not treat turns or transformed siblings as independent maps.
- Limit conclusions to the tested models, observation format and game rules. If effects depend on label order or vanish on held-out families, report that dependence. An imprecise estimate remains inconclusive.

Phase 03 supplies the [fixture certificates](../../outputs/phase-03/transformations.json). This question is a draft for later study design and has no Phase 03 model outcomes.
