# Data dictionary

Identifiers, provenance, future labels and evaluation columns live outside the 49-field observable payload. Each predictor row is keyed by episode and accepted-action boundary. State t follows exactly t transitions. Counters use only the public trajectory through t. Long-history features describe the observer's record of previously public states; the Qwen prompt itself uses bounded last-five memory.

| Observable group | Fields and units |
|---|---|
| Clock and board | elapsed actions, remaining actions, elapsed fraction of initial budget, distinct visible configurations, repeated-boundary fraction and fraction of non-wall cells visited |
| Behaviour | empirical action entropy in bits, cumulative cardinal reversals, actions since last visible milestone, previous action and trailing run of identical actions |
| Objective | visible objective fraction including completion, inventory count, inventory delta where meaningful, and current legal mask size including available LEAVE |
| History | token-independent count of actions displayed in the current prompt. For each of UP, DOWN, LEFT, RIGHT, INTERACT and LEAVE, count occurrences in the previous 1, 3, 5, 10 and all accepted actions. Short prefixes contribute their actual length. |
| Missingness | inventory-delta, previous-action and displayed-history-length indicators. The terminal frame can lack a next prompt. |

State identity excludes the clock. A new episode begins with zero actions and an empty history. Invalid attempts and latency are available to an evaluator. The model's unchanged retry prompt does not announce a rejected reply, so these measures are outside the observable matrix. Zero-frequency counts for a game-specific action can reveal game mechanics. Shared names alone cannot establish cross-game equivalence of task difficulty.

The privileged table has 20 fields. Physical class, feasibility, shortest distance, slack, selected regret, optimal/preserving/destructive action sets, FPAR, IAR, optimal-selected indicator and avoidability describe the frozen state and selected transition. First finite-budget loss, first physical loss, first avoidable loss, objective completion, feedback condition, PIP, NPIP and RBU include offline or episode-end information. Alternative successors occupy their own keyed relation. JSON null means unavailable or inapplicable, with per-target status, metric status and missing counts retained. The canonical column lists are in [the manifests](../../outputs/phase-08/manifests).
