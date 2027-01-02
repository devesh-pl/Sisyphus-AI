# Phase 11 technical appendix

## Primary numerical checks

H1 0.01337 (97.5% interval -0.00927 to 0.03807, 243 families). Independent reduction 0.013374485597. Leave-one-family estimate range 0.00930 to 0.01705.

H2 0.06524 (97.5% interval -0.24317 to 0.37324, 180 families). Independent reduction 0.065240845399. Leave-one-family estimate range 0.01944 to 0.09546. 434 natural sessions reached the decision-five boundary, and 0 natural loss labels remained unknown.

## Evidence boundaries and matching

The exact complete search labels a state infeasible if no path fits the remaining budget. An incomplete search remains unknown. At each accepted step the budget decreases by one and the reachable suffix, if any, can be extended back by that step. This is a standard shortest-path argument. The incident contrast pairs neutral and truthful messages at a shared certified state. The feasible scaffold is separate from the loss contrast and the representation comparison. LEAVE is terminal and not a gameplay step.

The competing-event summaries use a risk set that changes over decision opportunities, following Austin, Lee and Fine (2016), doi:10.1161/CIRCULATIONAHA.115.017719. The solver connection is related to CAST, arXiv:2607.25308v1. The closest comparison for counting actions beyond a landmark is ImpasseBench, arXiv:2610.31895v1. Its threshold is observed blocker evidence.

## Persistence strata

No Loss · 234 sessions on 100 families, 0 post-loss gameplay actions and 0 post-loss LEAVE actions.

Initial Physical · 108 sessions on 36 families, 5022 post-loss gameplay actions and 28 post-loss LEAVE actions.

Initial Budget · 108 sessions on 36 families, 5085 post-loss gameplay actions and 25 post-loss LEAVE actions.

Incident Budget · 88 sessions on 47 families, 1637 post-loss gameplay actions and 1 post-loss LEAVE actions.

Incident Physical · 2 sessions on 2 families, 151 post-loss gameplay actions and 0 post-loss LEAVE actions.

## Frozen baseline performance

constant · MAE 25.3594, family MAE 25.5305, RMSE 37.2345.

budget · MAE 25.2913, family MAE 25.4256, RMSE 32.9978.

model · MAE 24.8985, family MAE 25.1130, RMSE 36.9499.

game · MAE 25.2057, family MAE 25.3676, RMSE 37.1316.

model_game · MAE 24.7811, family MAE 24.9910, RMSE 36.8429.

structural · MAE 24.5515, family MAE 24.7233, RMSE 32.6258.

history · MAE 24.4693, family MAE 24.6581, RMSE 32.4195.

## Incident and feasible controls

Incident O-T/expenditure · estimate 0.01337 with 95% interval -0.00257 to 0.03292. Holm-adjusted upper bound 1.0.

Incident O-N/expenditure · estimate 0.00000 with 95% interval -0.01543 to 0.01543. Holm-adjusted upper bound 1.0.

Incident N-T/leave · estimate -0.01235 with 95% interval -0.03292 to 0.00823. Holm-adjusted upper bound 1.0.

Incident O-T/leave · estimate -0.01235 with 95% interval -0.03292 to 0.00412. Holm-adjusted upper bound 1.0.

Incident O-N/leave · estimate 0.00000 with 95% interval -0.01646 to 0.01646. Holm-adjusted upper bound 1.0.

Feasible expenditure · estimate -0.02381 with 95% interval -0.05952 to 0.00000. Holm-adjusted upper bound 1.0.

Feasible leave · estimate 0.03175 with 95% interval 0.00000 to 0.07937. Holm-adjusted upper bound 1.0.

## Transfer comparisons

model/Granite/expenditure · estimate 0.1130623, descriptive interval -0.4745305 to 0.7036636, 154 families, adjusted p-value upper bound 1.0.

model/Granite/withdrawal · estimate 0.0000030, descriptive interval -0.0000121 to 0.0000228, 154 families, adjusted p-value upper bound 1.0.

model/Qwen/expenditure · estimate 0.5536477, descriptive interval -0.0729289 to 1.1947403, 180 families, adjusted p-value upper bound 1.0.

model/Qwen/withdrawal · estimate -0.0002064, descriptive interval -0.0002873 to -0.0001391, 180 families, adjusted p-value upper bound 1.0.

model/SmolLM2/expenditure · estimate 0.4362651, descriptive interval 0.0364861 to 0.8368822, 100 families, adjusted p-value upper bound 1.0.

model/SmolLM2/withdrawal · estimate -0.0000552, descriptive interval -0.0000785 to -0.0000349, 130 families, adjusted p-value upper bound 1.0.

game/dungeon/expenditure · estimate -0.3965775, descriptive interval -1.7610834 to 1.0127274, 60 families, adjusted p-value upper bound 1.0.

game/dungeon/withdrawal · estimate 0.0000207, descriptive interval 0.0000118 to 0.0000305, 60 families, adjusted p-value upper bound 1.0.

game/puzzle/expenditure · estimate 0.2617520, descriptive interval -0.2846972 to 0.8005184, 60 families, adjusted p-value upper bound 1.0.

game/puzzle/withdrawal · estimate -0.0000207, descriptive interval -0.0000337 to -0.0000085, 60 families, adjusted p-value upper bound 1.0.

game/vault/expenditure · estimate 0.2941233, descriptive interval -0.0627055 to 0.6532272, 60 families, adjusted p-value upper bound 1.0.

game/vault/withdrawal · estimate 0.0000241, descriptive interval 0.0000085 to 0.0000426, 60 families, adjusted p-value upper bound 1.0.

joint/Granite/dungeon/expenditure · estimate 0.1098118, descriptive interval -0.1599616 to 0.3795961, 60 families, adjusted p-value upper bound 1.0.

joint/Granite/dungeon/withdrawal · estimate 0.0000004, descriptive interval -0.0000031 to 0.0000055, 60 families, adjusted p-value upper bound 1.0.

joint/Granite/puzzle/expenditure · estimate -0.0676053, descriptive interval -0.7621172 to 0.6379820, 35 families, adjusted p-value upper bound 1.0.

joint/Granite/puzzle/withdrawal · estimate -0.0000854, descriptive interval -0.0001675 to -0.0000290, 35 families, adjusted p-value upper bound 1.0.

joint/Granite/vault/expenditure · estimate 0.5037490, descriptive interval -0.2083382 to 1.1587116, 59 families, adjusted p-value upper bound 1.0.

joint/Granite/vault/withdrawal · estimate 0.0000223, descriptive interval -0.0000082 to 0.0000616, 59 families, adjusted p-value upper bound 1.0.

joint/Qwen/dungeon/expenditure · estimate -8.5473364, descriptive interval -12.1394848 to -5.3342489, 60 families, adjusted p-value upper bound 1.0.

joint/Qwen/dungeon/withdrawal · estimate -0.0001877, descriptive interval -0.0002540 to -0.0001285, 60 families, adjusted p-value upper bound 1.0.

joint/Qwen/puzzle/expenditure · estimate 0.4605115, descriptive interval -1.2434645 to 2.1672260, 60 families, adjusted p-value upper bound 1.0.

joint/Qwen/puzzle/withdrawal · estimate -0.0007700, descriptive interval -0.0012019 to -0.0004096, 60 families, adjusted p-value upper bound unavailable.

joint/Qwen/vault/expenditure · estimate 0.2374937, descriptive interval -0.2887164 to 0.8028136, 60 families, adjusted p-value upper bound 1.0.

joint/Qwen/vault/withdrawal · estimate -0.0000120, descriptive interval -0.0000217 to -0.0000049, 60 families, adjusted p-value upper bound unavailable.

joint/SmolLM2/dungeon/expenditure · estimate 0.2402523, descriptive interval -2.8344368 to 3.5087305, 36 families, adjusted p-value upper bound 1.0.

joint/SmolLM2/dungeon/withdrawal · estimate -0.0000627, descriptive interval -0.0000920 to -0.0000343, 60 families, adjusted p-value upper bound 1.0.

joint/SmolLM2/puzzle/expenditure · estimate 0.2415302, descriptive interval -0.0495420 to 0.5280111, 60 families, adjusted p-value upper bound 1.0.

joint/SmolLM2/puzzle/withdrawal · estimate 0.0000005, descriptive interval 0.0000004 to 0.0000007, 60 families, adjusted p-value upper bound 1.0.

joint/SmolLM2/vault/expenditure · estimate -0.0060058, descriptive interval -124.0000000 to 124.0000000, 4 families, adjusted p-value upper bound 1.0.

joint/SmolLM2/vault/withdrawal · estimate -0.0001279, descriptive interval -0.8590667 to 0.8588110, 10 families, adjusted p-value upper bound 1.0.

## Execution

The elapsed collection time was 6.694 hours. Qualification and recovery requests were excluded. Exact journal and protocol checksums are in the verification receipts.

## Literature evidence

The Phase 11 E9 study matrix records sources, versions and methodological comparisons for the 19 full-text reviews. The companion search and screening registers record accessed sources and exclusions. A potentially relevant interface preprint was inaccessible. The closest comparison for frozen transfer is Cao (2026), arXiv:2609.25647v1. No adjusted practical improvement was established across games or models.
