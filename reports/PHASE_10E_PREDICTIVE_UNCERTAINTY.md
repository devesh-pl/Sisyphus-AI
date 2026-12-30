# Paired uncertainty for held-out Phase 10E predictions

The frozen next-decision withdrawal analysis has 20,039 observations, 66 events and 180 independent layout families. B7 and B8 share the same four held-out partitions. Compute per-decision B7 loss minus B8 loss and resample layout families with replacement 10,000 times. Retain all decisions and model observations within selected families. Decision weighting and equal-family weighting answer different questions.

| Metric | Decision-weighted gain | 95% layout bootstrap interval | Equal-family gain | 95% interval |
|---|---:|---:|---:|---:|
| Brier score | 0.00007570 | 0.00004791–0.00010660 | 0.00012660 | 0.00006742–0.00019424 |
| Log loss | 0.00112969 | 0.00067508–0.00162777 | 0.00136453 | 0.00057037–0.00224888 |

The alternate grouped refit gives 0.00007872 Brier improvement. The fixed-prediction bootstrap intervals condition on fitted models. Overlapping training partitions and the same cohort limit interpretation. Excluding SmolLM2 Dungeon leaves 19 events and changes the Brier difference to −0.00000152. The improvement does not survive that exclusion.

Run `make phase10e-closeout-predict`. [Principal results](../outputs/phase-10e/closeout/predictions/principal.json) · [Refit](../outputs/phase-10e/closeout/predictions/grouped-refit.json) · [Sensitivity](../outputs/phase-10e/closeout/predictions/sensitivity.json)
