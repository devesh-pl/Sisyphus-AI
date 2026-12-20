# Dungeon autonomous gameplay · RESOLVED

At reset the original Tutorial public board was `@AAXDG`. The player was at [0,0], x increased to the right, and the ordered legal mask was RIGHT, LEAVE. The vocabulary-v1 generator also permitted UP, DOWN, LEFT and INTERACT. Both raw replies were `{"name":"LEFT"}`. The parser rejected each reply against the current mask. The retry reused the same prompt with deterministic settings and the controller stopped after the second rejection. The server reported 155 prompt tokens and six completion tokens per call, within its 2,048-token context. Initial history was empty and context trimming was zero. The trace and replay support a model–mask mismatch. No parser, coordinate or engine defect was identified in that termination. [Original trace](../outputs/phase-07/demonstrations/a8fc867caf544044b867297d2996774e)

The six new engineering sessions used seed 42, last-five history, the original Dungeon instruction, temperature zero and a twelve-action budget. The baseline uses the complete vocabulary grammar and post-generation mask validation. Legal-mask-v1 replaces only the request's enum with the ordered current public mask. LEAVE remains available at every active decision. Qwen selects the response in both conditions. Replay and solver evaluation run offline.

| Layout | Grammar | Accepted / calls | Invalid / retries | Mean request ms | Last milestone | Ending |
|---|---|---:|---:|---:|---:|---|
| Tutorial | vocabulary-v1 | 0 / 2 | 2 / 1 | 335.1 | None | Technical |
| Tutorial | legal-mask-v1 | 12 / 12 | 0 / 0 | 344.9 | 1 | Budget |
| Easy | vocabulary-v1 | 2 / 4 | 2 / 1 | 393.0 | 2 | Technical |
| Easy | legal-mask-v1 | 12 / 12 | 0 / 0 | 359.3 | 2 | Budget |
| Intermediate | vocabulary-v1 | 4 / 6 | 2 / 1 | 386.6 | None | Technical |
| Intermediate | legal-mask-v1 | 12 / 12 | 0 / 0 | 361.2 | None | Budget |

Tutorial started seven actions from victory. Under the mask, Qwen collected one artifact, then moved back and forth. Its first finite budget loss occurred at action 6. Easy and Intermediate required 18 and 20 actions at reset. The cap made victory infeasible in both configurations from the outset. None of the six trajectories created a physical deadlock. The engineering criterion of genuine autonomous legal execution passed on all three layouts under the constrained policy. The single run per cell, fixed execution order and shared warm server limit performance comparisons. [Raw decisions and transitions](../outputs/phase-08/dungeon-smoke) · [Paired measurements](../outputs/phase-08/reports/dungeon-results.json)
