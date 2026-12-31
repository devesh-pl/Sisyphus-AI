# Mathematical and numerical boundary validation

The suite evaluates unit-cost feasibility, competing-event recursions, transport accounting, denominator handling, normalized action probabilities, grouped intervals, identity of observed-prefix features and rare-event scoring.

| Case | Observed | Expected |
|---|---|---|
| 3 | [1.0, 1.0, 1.0] | [1, 1, 1] |
| 17 | true | true |
| 19 | false | false |
| 24 | false | false |
| 28 | true | true |
| 29 | true | true |
| 31 | [0.6666666666666666, 0.4] | [0.6666666666666666, 0.4] |
| 35 | 1 | 1 |
| 46 | [1.0, 0.0] | [1, 0] |
| 49 | true | true |


Budget-recovery rejection follows from unit cost and the shortest-path inequality. It is separate from solver uncertainty. Physical transition certificates are replayed independently from the four observed incident branches.

[Evidence](../outputs/phase-10e/final/completion/math/result.json) · Run `make phase10e-closure-all` from the repository checkout.
