# Phase 10E numerical boundary coverage

| Case group | Coverage |
|---|---|
| 1–2,44,46 | Normalization and stable softmax under extreme logits |
| 3–10,14 | Competing risks with hand-computed constant and absorbing paths |
| 11–13,37,41–43,45,49 | Sparse scoring, calibration and numerical stability |
| 15–16,48 | Event times and right-censoring at prediction horizon |
| 17–24,26–28 | Shortest path, unit-cost budget and terminal action boundaries |
| 25,29–35 | Loss onset, undefined opportunities and archived resource definitions |
| 36,38–40,50 | Cluster weighting and support of a two-family bootstrap |
| 47 | Public-prefix exclusion of future and hidden inputs |


| Case | Observed | Independent expected value |
|---|---|---|
| 1 | [1.0, 1.0] | [1, 1] |
| 2 | 0.9883437690439604 | 0.9883437690439604 |
| 3 | [1.0, 1.0, 1.0] | [1, 1, 1] |
| 4 | [1.0, 0.5, 0.25] | [1.0, 0.5, 0.25] |
| 5 | [0.2, 0.45, 0.1, 0.0] | [0.2, 0.45, 0.1, 0.0] |
| 6 | [1.0, 1.0] | [1, 1] |
| 7 | [1.0, 0.0, 0.0, 0.0] | [1.0, 0.0, 0.0, 0.0] |
| 8 | [0.0, 1.0, 0.0, 0.0] | [0.0, 1.0, 0.0, 0.0] |
| 9 | [0.0, 0.0, 1.0, 0.0] | [0.0, 0.0, 1.0, 0.0] |
| 10 | 0.1 | 0.1 |
| 11 | true | true |
| 12 | true | true |
| 13 | 0 | 0 |
| 14 | [0.2, 0.2, 0.1, 0.0] | [0.2, 0.2, 0.1, 0.0] |
| 15 | true | true |
| 16 | true | true |
| 17 | true | true |
| 18 | true | true |
| 19 | false | false |
| 22 | false | false |
| 20 | true | true |
| 21 | true | true |
| 23 | true | true |
| 24 | false | false |
| 25 | true | true |
| 26 | true | true |
| 27 | true | true |
| 28 | true | true |
| 29 | true | true |
| 30 | [2, 1] | [2, 1] |
| 31 | [0.6666666666666666, 0.4] | [0.6666666666666666, 0.4] |
| 32 | 0.5 | 0.5 |
| 33 | true | true |
| 34 | true | true |
| 35 | 1 | 1 |
| 36 | [0.0, 0.0] | [0, 0] |
| 37 | 0 | 0 |
| 38 | 0.25 | 0.25 |
| 39 | 0.16666666666666666 | 0.16666666666666666 |
| 40 | 0.5 | 0.5 |
| 41 | 0.5 | 0.5 |
| 42 | 1.0 | 1 |
| 43 | true | true |
| 44 | [1.0, 0.0, 0.0, 0.0, 0.0] | [1, 0, 0, 0, 0] |
| 45 | true | true |
| 46 | [1.0, 0.0] | [1, 0] |
| 47 | true | true |
| 48 | true | true |
| 49 | true | true |
| 50 | [0.0, 1.0] | [0, 1] |


[Evidence](../outputs/phase-10e/final/completion/math/result.json) · Run `make phase10e-closure-all` from the repository checkout.
