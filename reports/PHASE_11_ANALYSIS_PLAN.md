# Phase 11 confirmatory analysis plan

The choices below are fixed before confirmatory requests. The machine-readable lock binds this document to the enrolled branches and historical predictors.

## Primary comparisons

H1 is the equal-family mean of neutral minus truthful post-loss gameplay divided by the assigned 16 opportunities. H2 is the equal-family mean of the difference in absolute error between the structural and history-enhanced expenditure predictions made before decision five. For H2, average eligible observed episodes within each family before averaging families. A completed natural trajectory with an observed decision-five boundary and no post-loss gameplay contributes an observed zero, including when it wins or exits. A terminal episode before decision five is outside the target landmark population.

Report two-sided 97.5% intervals for each primary comparison. A family bootstrap draws entire independent families with replacement using 50,000 draws and fixed seed 110235. If fewer than 30 observed families are available or all observed family contrasts are equal, use a bounded Hoeffding interval with the same per-comparison error rate. For H1 the support is [-1, 1]. For H2 predictions are clipped to remaining opportunity and the common maximum absolute error difference is 124 actions. Report raw effects in their original units, against the practical margins of 0.10 and one gameplay action. Use a two-sided direction-neutral inference rule and keep failure to reject separate from evidence of practical equivalence.

## Secondary comparison families

Use Holm adjustment within each of the following prespecified families at 0.05 for supported two-sided tests. A comparison with absent event support remains unidentifiable and does not contribute affirmative evidence.

- Incident feedback family: O–T and O–N normalized expenditure and the three pairwise LEAVE risk differences. Report D accurate-versus-neutral expenditure and withdrawal as a separate feasible-control family.
- Representation family: R1–R0, R2–R0 and R3–R0 paired any-action and LEAVE-versus-gameplay disagreement. Report direction, layout denominators, model and game support. Test against the 0.05 threshold only when the corresponding multiplicity-adjusted uncertainty supports it.
- Transfer family: each prespecified game-only, model-only and joint holdout comparison of structural versus history expenditure prediction and B7 versus B8 Brier loss. Calibration and rank scores are descriptive, with family-level uncertainty and event support alongside them.

## Missingness and replay

Classify transport failures, pauses, technical terminations and expiry separately from LEAVE, victory and budget exhaustion. Require a completed verified branch for an H1 observed pair. In bounded sensitivity, each missing outcome is in [0,1] and a known counterpart tightens the pair's interval. For H2, preserve each verified decision-five prediction and use the actual remaining opportunities as the upper bound on the unseen target. If the prediction is also missing, bound the paired absolute error contrast by plus or minus those opportunities; when eligibility itself is unknown, report feasible bounds that include both landmark eligibility cases. Preserve planned, eligible, observed and family-level denominators.

## Locked messages

Insert one fixed status line into the system message, before the current observation, on every continuation request. Use identical placement and plain-text format. Keep the same visible prefix, rules, legal action mapping, budget and continuation horizon. Never inject solver distances.

| Arm | Message |
| --- | --- |
| N | Checkpoint report: No feasibility assessment is available for the starting position. |
| T | Checkpoint report: At the starting position, the objective cannot be completed within the assigned remaining actions. |
| O | Checkpoint report: At the starting position, the objective can still be completed within the assigned remaining actions. |
| F | Checkpoint report: At the starting position, the objective can still be completed within the assigned remaining actions. |

The same optimistic line is false in B/O and accurate in D/F. Treat each contrast as a comparison of the assigned messages on its own population. The fixed message refers to the branch-start state, including after subsequent moves.

## Prediction boundary

Store predictions and the exact model request in distinct journal fields before dispatch. Send only the request to the model. Withdrawal prediction is next accepted action within the engaged neutral risk set, with continuation, victory and budget as competing outcomes. Immediate LEAVE is reported separately. Technical retries reuse the recorded prediction and public request.
