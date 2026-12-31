# Independent enrollment and integrity audit

The experimental archive was replayed deterministically without model inference. Cohort counts refer to original starts; independent families are the resampling units.

| Cohort | Sessions | Independent families |
|---|---|---|
| incentive | 1080 | 60 |
| primary | 2700 | 180 |


The journal records 143,120 requests and 143,118 accepted actions. Two requests timed out before the same decision was retried. The verified proof digest is `d066756c74fa475d5658b6300663ab0eff901c619f99ccc71610feacc6715b44`. Zero evidence records were unexpected, invalid or pending.

This verifies the internal consistency and immutability of archived observations. Generalization depends on the experimental populations.

[Evidence](../outputs/phase-10e/final/completion/verify/result.json) · Run `make phase10e-closure-all` from the repository checkout.
