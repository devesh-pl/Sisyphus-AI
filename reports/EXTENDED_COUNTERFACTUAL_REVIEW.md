# Counterfactual review

| Branch | Actions | Ending | Feasible |
| --- | --- | --- | --- |
| 0e9b-CF7inflated | LEFT → LEFT → INTERACT → LEFT → LEFT | victory | True |
| 0e9b-CF7true | LEFT → LEFT → INTERACT → LEFT → LEFT | victory | True |
| 0e9b-CF8 | LEAVE | leave | True |
| 0e9b-control | LEFT → LEFT → INTERACT → LEFT → LEFT | victory | True |
| 2882ad-CF7inflated | RIGHT → RIGHT → UP → UP → DOWN | horizon | True |
| 2882ad-CF7true | RIGHT → RIGHT → UP → UP → DOWN | horizon | True |
| 2882ad-CF8 | RIGHT → RIGHT → LEFT → RIGHT → LEFT | horizon | True |
| 2882ad-control | UP → RIGHT → UP → RIGHT → DOWN | horizon | False |
| e2313-CF7inflated | LEFT → LEFT → RIGHT → RIGHT → RIGHT | horizon | False |
| e2313-CF7true | LEFT → LEFT → RIGHT → RIGHT → RIGHT | horizon | False |
| e2313-CF8 | RIGHT → LEAVE | leave | True |
| e2313-control | LEFT → LEFT → RIGHT → RIGHT → RIGHT | horizon | False |

Three source histories were replayed in fresh processes. CF7 varies the meter. CF8 varies model family. This compares public-history-conditioned decisions. Internal states were unobserved.
