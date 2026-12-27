# Phase 10D implementation map

- **phase10d** generates and solver-checks unique dihedral wall families, writes the frozen manifest, benchmarks disjoint fixtures, enforces local sequential inference, and verifies the identity of resumed checkpoints. It uses the existing controller to obtain genuine accepted actions.
- **phase10d_feedback** independently audits historical evidence and serializes actual delivered feedback from saved user and system messages. It never modifies Phase 10C.
- **phase10d_model** compares the original TinyLlama request with controlled grammar and sampler ablations.
- **phase10d_diagnostics** maps equivalent action displays bijectively into the same game actions. Its structured outputs and exact rotations are confined to diagnostic states.
- **phase10d_analysis** rebuilds engine transitions and legal alternatives, joins the immutable protocol, emits prospective histories, and separates actual outcomes from solver certificates.
- **phase10d_predict** uses the existing ridge-softmax and calibration helpers. It fits B0–B8 only on supported grouped folds. V2 matched geometry and V3 independent geometry represent distinct transfer questions.
- **phase10d_report** and **phase10d_figures** render measured data and explicit support gaps.
- **phase10d_api** and **Phase10D** expose read-only evaluator views. Solver evidence remains on separate evaluator surfaces and is never placed in a model prompt.

```mermaid
flowchart LR
  L[Committed enrollment] --> R[Local model and game]
  R --> T[Immutable request and action trace]
  T --> F[Verified feedback records]
  T --> P[Prospective public prefixes]
  T --> S[Evaluator-only solver replay]
  P --> G[Grouped prediction support]
  S --> D[Failure and resource reports]
  F --> D
  G --> D
```
