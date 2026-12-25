# Phase 10B implementation

pilot10b.py freezes the selected topology families and restores each neutral parent prefix through the original game engine. The Phase 10 controller owns isolated runtimes, writes checkpoints, and refuses to repeat an uncertain inference. pilot10b_audit.py reconstructs Phase 10 departures using accepted raw replies and authoritative replay where the originating primary layouts are known. pilot10b_analysis.py separates conditional feedback contrasts from complete policies and preserves missing outcomes. pilot10b_diagnostics.py displays reordered actions independently of grammar enumeration. A7 is unavailable because the production parser uses fixed action identifiers. G1 reverses only grammar enumeration. Tests cover eligible cues, layout groups, competing exits, sparse contrasts, and legal action ordering. The read-only timing_api router exposes records to the Timing evaluator component and has no model-facing routes.

```mermaid
flowchart LR
  P[Locked roster] --> N[Neutral common episode]
  N --> L[Landmark and eligibility]
  L --> D0[Neutral continuation]
  L --> D1[Truthful continuation]
  L --> D2[Inflated continuation when applicable]
  N --> R[Read-only replay verification]
  D0 --> R
  D1 --> R
  D2 --> R
  R --> S[Conditional and policy summaries]
  R --> T[Grouped target readiness]
```

Public observations flow from the engine to the model. The saved branch outcomes and decision boundaries flow separately to the verifier. The target readiness export has no inference callback.
