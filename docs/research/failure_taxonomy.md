# Failure taxonomy v1

Labels coexist. First classify reset feasibility, then examine the selected transitions, then the external or engine ending. Unknown search results cannot certify a crossing. The certificate retains state hashes and action indices.

| Code | Evidence rule |
|---|---|
| F01 | Reset physical search exhausts its frontier without a solution. |
| F02 | Reset has finite distance exceeding its action budget. |
| F03 | A selected gameplay successor changes reachable to unreachable. |
| F04 | A selected gameplay successor changes nonnegative finite slack to negative finite slack. |
| F05 | A displayed board, position, shard count and door state recur. The clock is excluded. |
| F06 | At least three consecutive executed actions since the last public milestone, or since reset. |
| F07 | The bounded controller records invalid replies as its terminal detail. |
| F08 | A saved prompt-selection record reports positive context trimming. Policy omission and model forgetting are separate. |
| F09 | A technical failure terminates the controller, including a bounded invalid-reply ending. |
| F10 | The engine records LEAVE. Source determines eligibility for autonomous abandonment. |
| F11 | A selected action loses feasibility and at least one legal non-exit alternative preserves it. |
| F12 | Unresolved failure with insufficient evidence for another label. Internal cause remains unknown even when a consequence is certified. |

The master plan's navigation, planning, memory, feedback, impossibility recognition and goal displacement categories remain candidate explanations. Repetition maps to F05, invalid action to F07 and irreversible mistakes to the certified F03/F04/F11 evidence. Budget exhaustion is recorded as an ending. Voluntary departure is observed; whether it was premature requires a separate objective criterion. False completion requires a recorded completion claim and independent contradiction. There is no such claim in the constrained action schema.
