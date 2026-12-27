# Cross Game Transfer

| Fold | Train | Test | Train exits | Test exits | Family overlap | Status |
| --- | --- | --- | --- | --- | --- | --- |
| V4/vault | 16 | 5 | 0 | 1 | 0 | INSUFFICIENT_EVENTS |
| V5/vault/Qwen | 8 | 4 | 0 | 0 | 0 | INSUFFICIENT_EVENTS |
| V5/vault/SmolLM2 | 8 | 1 | 0 | 1 | 0 | INSUFFICIENT_EVENTS |
| V4/dungeon | 13 | 8 | 1 | 0 | 0 | INSUFFICIENT_EVENTS |
| V5/dungeon/Qwen | 5 | 4 | 1 | 0 | 0 | INSUFFICIENT_EVENTS |
| V5/dungeon/SmolLM2 | 8 | 4 | 0 | 0 | 0 | INSUFFICIENT_EVENTS |
| V4/puzzle | 13 | 8 | 1 | 0 | 0 | INSUFFICIENT_EVENTS |
| V5/puzzle/Qwen | 5 | 4 | 1 | 0 | 0 | INSUFFICIENT_EVENTS |
| V5/puzzle/SmolLM2 | 8 | 4 | 0 | 0 | 0 | INSUFFICIENT_EVENTS |

V2 explicitly uses matched geometry. V3 and V5 require independent topology margins. Excluded models never enter the evaluation roster. A nonempty split without positive events is insufficient for transfer.
