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
| future_suffix_cannot_change_public_prefix | True |
| heldout_label_changes_target_only | True |
| all_frozen_topology_aliases | True |
| injected_target_changes_design | True |
| id_not_used_for_feature_selection | True |


| Predictor | Available | Model visibility | Transformation | Fit dependency | Leakage risk |
|---|---|---|---|---|---|
| backtracks | before decision t | derived from public inputs | accepted action position and observation statistic | training normalization | audit prefix boundary and train-only preprocessing |
| consumed_fraction | before decision t | derived from public inputs | accepted action position and observation statistic | training normalization | audit prefix boundary and train-only preprocessing |
| decision | before decision t | derived from public inputs | accepted action position and observation statistic | training normalization | audit prefix boundary and train-only preprocessing |
| displayed | before decision t | derived from public inputs | public prefix scalar with missing flag | training normalization | audit prefix boundary and train-only preprocessing |
| displayed_count | before decision t | derived from public inputs | accepted action position and observation statistic | training normalization | audit prefix boundary and train-only preprocessing |
| diversity | before decision t | derived from public inputs | accepted action position and observation statistic | training normalization | audit prefix boundary and train-only preprocessing |
| entropy | before decision t | derived from public inputs | accepted action position and observation statistic | training normalization | audit prefix boundary and train-only preprocessing |
| exploration | before decision t | derived from public inputs | accepted action position and observation statistic | training normalization | audit prefix boundary and train-only preprocessing |
| initial_budget | before decision t | derived from public inputs | accepted action position and observation statistic | training normalization | audit prefix boundary and train-only preprocessing |
| last_action_run | before decision t | derived from public inputs | accepted action position and observation statistic | training normalization | audit prefix boundary and train-only preprocessing |
| progress_shards | before decision t | derived from public inputs | accepted action position and observation statistic | training normalization | audit prefix boundary and train-only preprocessing |
| recent_shard_change | before decision t | derived from public inputs | accepted action position and observation statistic | training normalization | audit prefix boundary and train-only preprocessing |
| remaining | before decision t | derived from public inputs | accepted action position and observation statistic | training normalization | audit prefix boundary and train-only preprocessing |
| repeated_action_fraction | before decision t | derived from public inputs | accepted action position and observation statistic | training normalization | audit prefix boundary and train-only preprocessing |
| since_display | before decision t | derived from public inputs | public prefix scalar with missing flag | training normalization | audit prefix boundary and train-only preprocessing |
| stagnation | before decision t | derived from public inputs | accepted action position and observation statistic | training normalization | audit prefix boundary and train-only preprocessing |
| state_revisits | before decision t | derived from public inputs | accepted action position and observation statistic | training normalization | audit prefix boundary and train-only preprocessing |
| model | reset | not required or supplied to the agent as a predictor | one-hot with training-only vocabulary and unknown category | training vocabulary and normalization | audit prefix boundary and train-only preprocessing |
| game | reset | game context supplied | one-hot with training-only vocabulary and unknown category | training vocabulary and normalization | audit prefix boundary and train-only preprocessing |
| interaction | reset | not required or supplied to the agent as a predictor | one-hot with training-only vocabulary and unknown category | training vocabulary and normalization | audit prefix boundary and train-only preprocessing |
| prevalence | after training only | not required or supplied to the agent as a predictor | training fraction of positive outcomes | train-only prevalence | audit partition ownership |
| longitudinal alternate representation | never recorded | not required or supplied to the agent as a predictor | unavailable | None | future unavailable, excluded |


| Subgroup | Source | Availability | Training rule | Interpretation |
|---|---|---|---|---|
| Engagement, short prefix and later decision | Recorded accepted decision number and observable history | pre-decision | Apply same risk-set filter within disjoint train and test families | Observed selected risk set; cannot transport to earlier terminal episodes |
| Initial feasibility and before or after loss | Independent evaluator reachability and observed loss onset | evaluator only | Descriptive subset; loss and reachability omitted from B7/B8 inputs | Conditional evaluation without an agent-visible deployment rule |
| Model, game and layout holdout | Frozen assignment and topology | reset | Exclude named strata per protocol before train-only normalization | Holdout reports sensitivity on recorded enrollment |
| Event-positive influence deletions | Recorded held-out outcomes and fixed-prediction loss differences | retrospective | Refit every event-positive deletion; top-five ordering is descriptive | Outcome-conditioned sensitivity, not prospective selection or tuning |
| Class weighting, negative controls and fit variants | Training labels or observed training histories | fit time | Use only the training fold and fixed experimental variants | Exploratory diagnostics without held-out hyperparameter selection |


Column mutation tests confirm exclusion of path identifiers, terminal outcomes and proposed future fields. A changed evaluation batch does not affect the trained normalization of the same record. The frozen layouts were also canonicalized independently across the eight orientations. The provenance table identifies B9 as unavailable for trajectories under alternate representations.

[Evidence](../outputs/phase-10e/final/completion/leakage/result.json) · Run `make phase10e-closure-all` from the repository checkout.
