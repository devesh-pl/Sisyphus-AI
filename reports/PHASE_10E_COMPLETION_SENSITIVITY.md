# B7 versus B8 sensitivity, calibration and transfer

Fifty-one sensitivity runs retain family-disjoint folds. An increase means lower Brier for the history model. The primary fixed-prediction interval is conditional on the recorded estimates, and the grouped refits change training or evaluation conditions explicitly.

| Scenario | Decisions | Events | Gain | 95% clustered interval |
|---|---|---|---|---|
| original | 20039 | 66 | +7.57007e-05 | +4.79104e-05 to +0.0001066 |
| balanced | 20039 | 66 | +0.000190807 | +9.59014e-05 to +0.000300324 |
| positive_weight_3 | 20039 | 66 | +0.000164927 | +0.000104469 to +0.000234232 |
| positive_weight_8 | 20039 | 66 | +0.00019859 | +0.000118291 to +0.000292 |
| ridge_0.003 | 20039 | 66 | +0.000186808 | +0.000107498 to +0.000278432 |
| ridge_0.01 | 20039 | 66 | +0.000156725 | +9.95705e-05 to +0.000221909 |
| ridge_0.1 | 20039 | 66 | +1.84627e-05 | +1.13963e-05 to +2.63786e-05 |
| ridge_0.3 | 20039 | 66 | +3.62888e-06 | +1.32205e-06 to +6.25438e-06 |
| prefix_1 | 20039 | 66 | -7.36307e-06 | -1.32244e-05 to -2.36247e-06 |
| prefix_3 | 20039 | 66 | +0.000195643 | +0.000139185 to +0.000260272 |
| prefix_5 | 20039 | 66 | +0.000149936 | +0.000105762 to +0.000201067 |
| prefix_10 | 20039 | 66 | +0.000128675 | +8.82304e-05 to +0.000175018 |
| after_2 | 19567 | 62 | +0.000192693 | +0.000122573 to +0.000273884 |
| after_5 | 18203 | 24 | -2.76072e-07 | -4.05468e-06 to +3.99228e-06 |
| after_10 | 16151 | 12 | -2.96165e-06 | -5.06912e-06 to -4.6562e-07 |
| horizon_3 | 20039 | 181 | +0.000855584 | +0.0005604 to +0.00117683 |
| horizon_5 | 20039 | 236 | +0.0013864 | +0.000950342 to +0.00184484 |
| horizon_10 | 20039 | 312 | +0.00214732 | +0.00152094 to +0.00279788 |
| leave_game_vault | 5530 | 16 | +1.28605e-05 | +3.24418e-06 to +2.63641e-05 |
| exclude_Qwen_vault | 17420 | 66 | +9.75244e-05 | +6.34982e-05 to +0.000136968 |
| exclude_SmolLM2_vault | 19632 | 56 | +5.57561e-05 | +3.26604e-05 to +8.11543e-05 |
| exclude_Granite_vault | 17535 | 60 | +9.33449e-05 | +6.0673e-05 to +0.000130246 |
| leave_game_dungeon | 7614 | 50 | +1.03726e-05 | +5.44297e-06 to +1.63466e-05 |
| exclude_Qwen_dungeon | 16755 | 63 | +0.000133333 | +8.32795e-05 to +0.000191346 |
| exclude_SmolLM2_dungeon | 19249 | 19 | -1.51944e-06 | -3.3429e-06 to +6.82774e-07 |
| exclude_Granite_dungeon | 16499 | 66 | +0.000100557 | +6.16733e-05 to +0.000146067 |
| leave_game_puzzle | 6895 | 0 | -2.90815e-06 | -9.3298e-06 to +1.84705e-06 |
| exclude_Qwen_puzzle | 17156 | 66 | +0.000109124 | +7.03009e-05 to +0.000152962 |
| exclude_SmolLM2_puzzle | 17515 | 66 | +0.00011063 | +7.20586e-05 to +0.000153247 |
| exclude_Granite_puzzle | 18551 | 66 | +8.96736e-05 | +5.7648e-05 to +0.000125345 |
| leave_model_Qwen | 8786 | 3 | -0.000124032 | -0.000170119 to -8.6227e-05 |
| leave_model_SmolLM2 | 3721 | 57 | -1.10196e-07 | -2.51251e-06 to +2.81073e-06 |
| leave_model_Granite | 7532 | 6 | -6.18517e-06 | -1.04304e-05 to -1.82492e-06 |
| feasible | 10383 | 36 | +6.0994e-05 | +3.21661e-05 to +9.47704e-05 |
| infeasible | 9656 | 30 | +7.89777e-05 | +3.08611e-05 to +0.000138365 |
| preloss | 8351 | 36 | +0.0001192 | +5.87998e-05 to +0.000191399 |
| postloss | 11688 | 30 | +5.58719e-05 | +2.49108e-05 to +9.30505e-05 |
| drop_repetition | 20039 | 66 | +1.9634e-06 | -6.4365e-06 to +9.53647e-06 |
| drop_progress | 20039 | 66 | +6.85922e-05 | +4.35764e-05 to +9.62897e-05 |
| drop_feedback | 20039 | 66 | +7.57007e-05 | +4.79104e-05 to +0.0001066 |
| drop_action_history | 20039 | 66 | +3.27231e-06 | -5.27761e-06 to +1.15921e-05 |
| drop_state_history | 20039 | 66 | +6.64193e-05 | +4.17473e-05 to +9.42525e-05 |
| drop_decision_index | 20039 | 66 | +7.87629e-05 | +5.0159e-05 to +0.000110622 |
| drop_budget | 20039 | 66 | +9.31422e-05 | +6.10545e-05 to +0.000129622 |
| drop_interaction | 20039 | 66 | -1.52507e-05 | -4.11795e-05 to +1.05202e-05 |
| rotate_labels_within_family | 20039 | 66 | -7.5442e-06 | -9.73685e-06 to -5.37243e-06 |
| rotate_history_within_family | 20039 | 66 | -8.73664e-06 | -1.54477e-05 to -2.5589e-06 |
| shuffle_training_history | 20039 | 66 | +7.85296e-06 | +1.33731e-06 to +1.43742e-05 |
| training_prevalence | 20039 | 66 | +0 | +0 to +0 |
| alternative_partition | 20039 | 66 | +7.74361e-05 | +4.96869e-05 to +0.000108938 |
| exclude_high_influence_layout | 20007 | 65 | +6.85513e-05 | +4.37069e-05 to +9.67031e-05 |


The class-weighted runs undo the training prior perturbation before scoring. They are sensitivity analyses, not an operating calibration policy. The permutation controls disturb training labels or history without viewing held-out labels. Reported gradient norms reveal differences in optimizer residuals. Single-class or sparse transfer sets do not support general discrimination.

[Evidence](../outputs/phase-10e/final/completion/sensitivity/result.json) · Run `make phase10e-closure-all` from the repository checkout.
