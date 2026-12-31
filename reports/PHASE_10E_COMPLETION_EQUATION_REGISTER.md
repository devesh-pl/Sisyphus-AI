# Phase 10E equations and domains

At decision $t$, the remaining action budget is $B-t+1$ for $1 ≤ t ≤ B$. The success distance belongs to the nonnegative integers for known reachable states. Feasibility requires distance ≤ remaining budget. An unknown search result remains unresolved.

For per-decision total terminal hazard $h_t$ and cause-specific hazard $h_{kt}$, survival is $S_t=S_{t-1}(1-h_t)$ and cause-specific cumulative incidence is $F_{kt}=F_{k,t-1}+S_{t-1}h_{kt}$. With $S_0=1$ and $F_{k0}=0$, $S_t+Σ_k F_{kt}=1$ for normalized probabilities.

With observed ending action E and onset τ, PIP is E−τ. Original NPIP divides by E, revised NPIP divides by B, and remaining budget utilization divides by B−τ if positive. Gameplay-only PIP excludes terminal LEAVE. Request and missing-telemetry rules are separate from accepted-action accounting.

Case 50 uses the independent support of two draws from Bernoulli family totals 0 and 1. The 2.5th and 97.5th percentiles are 0 and 1. Numerical checks use absolute tolerance 1e−9 and relative tolerance 1e−7.

[Evidence](../outputs/phase-10e/final/completion/math/result.json) · Run `make phase10e-closure-all` from the repository checkout.
