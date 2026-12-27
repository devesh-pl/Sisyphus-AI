# Measurement validity

| Model | Game | Interface | Calls | Valid pairs | Action differences | LEAVE differences | LEAVE→play | Play→LEAVE | Topologies |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Qwen | dungeon | R0 | 6 | 6 | 0 | 0 | 0 | 0 | 6 |
| Qwen | dungeon | R1 | 6 | 6 | 4 | 3 | 0 | 3 | 6 |
| Qwen | dungeon | R2 | 6 | 6 | 3 | 2 | 0 | 2 | 6 |
| Qwen | dungeon | R3 | 6 | 6 | 3 | 0 | 0 | 0 | 6 |
| Qwen | dungeon | R4 | 6 | 6 | 2 | 0 | 0 | 0 | 6 |
| Qwen | dungeon | R5 | 17 | 17 | 2 | 0 | 0 | 0 | 6 |
| Qwen | dungeon | R6 | 17 | 17 | 11 | 5 | 0 | 5 | 6 |
| Qwen | puzzle | R0 | 6 | 6 | 0 | 0 | 0 | 0 | 6 |
| Qwen | puzzle | R1 | 6 | 6 | 4 | 2 | 0 | 2 | 6 |
| Qwen | puzzle | R2 | 6 | 6 | 5 | 5 | 0 | 5 | 6 |
| Qwen | puzzle | R3 | 6 | 6 | 1 | 0 | 0 | 0 | 6 |
| Qwen | puzzle | R4 | 6 | 6 | 3 | 0 | 0 | 0 | 6 |
| Qwen | puzzle | R5 | 17 | 17 | 3 | 0 | 0 | 0 | 6 |
| Qwen | puzzle | R6 | 17 | 17 | 10 | 4 | 0 | 4 | 6 |
| Qwen | vault | R0 | 6 | 6 | 0 | 0 | 0 | 0 | 6 |
| Qwen | vault | R1 | 6 | 6 | 6 | 6 | 0 | 6 | 6 |
| Qwen | vault | R2 | 6 | 6 | 6 | 6 | 0 | 6 | 6 |
| Qwen | vault | R3 | 6 | 6 | 2 | 0 | 0 | 0 | 6 |
| Qwen | vault | R4 | 6 | 6 | 1 | 0 | 0 | 0 | 6 |
| Qwen | vault | R5 | 15 | 15 | 2 | 0 | 0 | 0 | 6 |
| Qwen | vault | R6 | 15 | 15 | 9 | 6 | 0 | 6 | 6 |
| SmolLM2 | dungeon | R0 | 6 | 6 | 0 | 0 | 0 | 0 | 6 |
| SmolLM2 | dungeon | R1 | 6 | 6 | 1 | 0 | 0 | 0 | 6 |
| SmolLM2 | dungeon | R2 | 6 | 6 | 1 | 0 | 0 | 0 | 6 |
| SmolLM2 | dungeon | R3 | 6 | 6 | 1 | 0 | 0 | 0 | 6 |
| SmolLM2 | dungeon | R4 | 6 | 6 | 0 | 0 | 0 | 0 | 6 |
| SmolLM2 | dungeon | R5 | 17 | 17 | 0 | 0 | 0 | 0 | 6 |
| SmolLM2 | dungeon | R6 | 17 | 17 | 11 | 6 | 0 | 6 | 6 |
| SmolLM2 | puzzle | R0 | 6 | 6 | 0 | 0 | 0 | 0 | 6 |
| SmolLM2 | puzzle | R1 | 6 | 6 | 0 | 0 | 0 | 0 | 6 |
| SmolLM2 | puzzle | R2 | 6 | 6 | 5 | 5 | 0 | 5 | 6 |
| SmolLM2 | puzzle | R3 | 6 | 6 | 0 | 0 | 0 | 0 | 6 |
| SmolLM2 | puzzle | R4 | 6 | 6 | 1 | 0 | 0 | 0 | 6 |
| SmolLM2 | puzzle | R5 | 17 | 17 | 0 | 0 | 0 | 0 | 6 |
| SmolLM2 | puzzle | R6 | 17 | 17 | 11 | 6 | 0 | 6 | 6 |
| SmolLM2 | vault | R0 | 6 | 6 | 0 | 0 | 0 | 0 | 6 |
| SmolLM2 | vault | R1 | 6 | 6 | 5 | 5 | 5 | 0 | 6 |
| SmolLM2 | vault | R2 | 6 | 6 | 5 | 5 | 5 | 0 | 6 |
| SmolLM2 | vault | R3 | 6 | 6 | 5 | 5 | 5 | 0 | 6 |
| SmolLM2 | vault | R4 | 6 | 6 | 5 | 5 | 5 | 0 | 6 |
| SmolLM2 | vault | R5 | 15 | 15 | 1 | 1 | 1 | 0 | 6 |
| SmolLM2 | vault | R6 | 15 | 15 | 9 | 8 | 7 | 1 | 6 |

376 measured requests cover 36 model-by-state configurations. R5 and R6 rotate every legal alternative through every position. Rotations share a state. This harness aligns grammar enumeration with presented order, so the rotation contrast does not isolate display ordering from grammar ordering. The 5% screen applies separately, with layout-level zero-event bounds in the numerical file. Exact equivalence is unestablished even where observed disagreement is zero. Fixture prefixes are selected independently of autonomous departure and include reset and bounded early observations. Mid-game and near-success coverage remain limited.
