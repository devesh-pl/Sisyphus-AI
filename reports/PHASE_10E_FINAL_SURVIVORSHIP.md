# Phase 10E survivor population and estimands

The full-policy comparison targets matched model and layout starts. The landmark comparison targets pairs among survivors with an eligible policy intervention. The 36 frozen histories and 1,053 possible branch assignments were fixed before collection. Of those assignments, 393 followed prior endings, 292 failed intervention eligibility and 368 were collected. A branch assignment is not an additional independent layout.

```mermaid
flowchart TD
    A["All matched starts"] --> B["Full-policy outcomes from reset"]
    A --> C["At a preset landmark"]
    C --> D["Prior victory, exit or exhaustion"]
    C --> E["Still active and within budget"]
    E --> F["Valid progress cue for this arm"]
    E --> G["Ineligible cue or budget"]
    F --> H["Paired post-landmark decisions"]
```

Terminal events compete within each budget's neutral risk set. Conditional landmark effects cannot be applied to the reset cohort without assumptions about survivor selection and intervention eligibility. Exactly zero departures differed within the matched branches. The contrast-specific eight layout families give limited precision even when the observed within-pair differences are all zero. Reproduction uses the [frozen branch record](../outputs/phase-10e/closeout/landmarks/summary.json), [neutral survival output](../outputs/phase-10e/closeout/analyses/survival.json) and [final extended statistics](../outputs/phase-10e/final/statistics/results.json).
