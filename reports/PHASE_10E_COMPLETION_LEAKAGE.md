# Public-prefix provenance and held-out leakage checks

Before decision t, the B7/B8 encoder receives the static model and game assignments, initial and current budget, and selected public prefix features. The training fit uses labels only on the training rows. Solver outcomes and prospective targets remain outside encoded vectors.

| Fold | Held-out decisions | Held-out families | Overlap |
|---|---|---|---|
| 0 | 4114 | 45 | 0 |
| 1 | 6146 | 45 | 0 |
| 2 | 5079 | 45 | 0 |
| 3 | 4700 | 45 | 0 |


| Mutation | Preserved encoded vector or training output |
|---|---|
| trace | True |
| code | True |
| ending | True |
| terminal_reason | True |
| current_action | True |
| future_action | True |
| future_feedback | True |
| future_observation | True |
| length | True |
| final_score | True |
| tau | True |
| solver | True |
| hidden_state | True |
| feasibility | True |
| layout_id | True |
| family | True |
| session_id | True |
| checkpoint | True |
| file_order | True |
| intervention_result | True |
| test_batch_invariance | True |


Column mutation tests confirm exclusion of path identifiers, terminal outcomes and proposed future fields. A changed evaluation batch does not affect the trained normalization of the same record. Full transformed-topology alias enumeration remains a separate coverage requirement.

[Evidence](../outputs/phase-10e/final/completion/leakage/result.json) · Run `make phase10e-closure-all` from the repository checkout.
