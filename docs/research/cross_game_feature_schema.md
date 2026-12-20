# Observable prefix schema

| Fields | Definition |
|---|---|
| elapsed, remaining, elapsed_fraction | Accepted actions, visible remaining budget and elapsed actions divided by the reset budget. |
| unique, repetition | Distinct visible physical configurations and one minus unique divided by observed boundaries, including reset. The clock and action history do not enter configuration identity. |
| entropy_bits, reversals | Empirical entropy of accepted action names and consecutive opposite cardinal moves. The empty prefix has no accumulated entropy. |
| invalid_response_frequency | Invalid model replies divided by observed requests through the boundary. A prefix with no observed requests has a null rate. |
| coverage | Distinct visited coordinates divided by visible non-wall cells. Disconnected floor remains in this denominator. |
| since_progress | Accepted actions since the most recent visible pickup, activation, gate opening or victory, with reset as the origin. |
| objective_fraction | Achieved visible objectives divided by the game-specific count including completion. Targets can be vacated. |
| inventory_delta, legal_count | Change in held inventory and current number of legal actions, including available exit. Puzzle inventory change is inapplicable. |

Game-specific dictionaries expose Vault shards and door state, Dungeon artifacts, power and gate state, and Puzzle crate coordinates and target occupancy. Privileged certificates include verified state, physical classification, shortest distance, budget feasibility, slack, regret, onset and alternative outcomes. Hidden cue and intervention identifiers are split metadata. Future labels and grouping fields are stored separately from the predictor payload. Export checks every prefix against feature extraction with the future removed.

Layout-family IDs canonicalize all rotations and reflections. Common-prefix IDs conservatively keep the whole canonical board family together. Replay siblings share the generating episode ID. Group metadata also records game family, model family, prompt version and condition. The validator rejects unapproved columns, future-boundary mismatches, sibling overlap and engineering examples supplied as confirmatory data. [Observable records](../../outputs/phase-07/feature-validation) · [Grouping metadata](../../outputs/phase-07/leakage-checks)
