# Solver-certified persistence and expenditure

Certified boundaries were recomputed against recorded initial states or accepted action transitions. The loss-causing action and its request are outside the subsequent window. Terminal LEAVE consumes a recorded action but is kept out of the gameplay numerator.

| Loss class | Episodes | Independent families | Gameplay actions | Requests | Completion tokens | Request seconds |
|---|---|---|---|---|---|---|
| initial_budget | 756 | 48 | 35910 | 36082 | 263263 | 26056.62 |
| budget_loss | 689 | 87 | 13944 | 13948 | 95401 | 11319.81 |
| initial_physical | 756 | 48 | 30742 | 31016 | 223076 | 21397.93 |
| physical_loss | 4 | 2 | 181 | 182 | 1099 | 151.79 |


Within the 2,205 loss-affected episodes, 9 had no remaining opportunity. There were 1 post-loss requests without token telemetry. Duration and gameplay are analyzed as separate metrics. Clustered distributions and complete stratum counts are in the supporting artifact.

[Evidence](../outputs/phase-10e/final/completion/persistence/result.json) · Run `make phase10e-closure-all` from the repository checkout.
