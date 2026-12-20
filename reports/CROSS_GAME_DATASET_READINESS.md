# Cross-game dataset readiness · PARTIALLY_RESOLVED

The three held-out-game manifests assign whole autonomous episodes. All 13 scripted episodes are excluded. Observable, privileged and outcome tables share episode and boundary keys; the predictor matrix has 49 allowlisted fields. Snapshots, transformations and derived alternatives inherit the episode assignment.

| Train games | Test game | Train / test episodes | Train / test groups | Related groups in both |
|---|---|---:|---:|---:|
| Vault Maze, Dungeon | Puzzle Chamber | 26 / 1 | 6 / 1 | 0 |
| Vault Maze, Puzzle Chamber | Dungeon | 19 / 8 | 4 / 3 | 0 |
| Dungeon, Puzzle Chamber | Vault Maze | 9 / 18 | 4 / 3 | 0 |

Validation includes geometry under rotations and reflection, cross-mechanic wall/floor topology, shared state hashes and available lineage. Synthetic tests challenge prefixes, replay ancestry and transitive siblings, joint held-out margins and empty one-model training folds. Existing archives lack explicit parent and common-prefix declarations. The conservative family grouping supplies a guard for the known archives.

The Puzzle test cell contains one autonomous trajectory. The complete archive uses one model family and zero autonomous LEAVE outcomes. This supports exercising dataset plumbing. Transfer accuracy, cross-model generalization and within-layout exit discrimination remain unmeasured. Future collection needs multiple families, layouts and outcome variation per held-out cell. [Fold manifests](../outputs/phase-08/leakage-checks) · [Dataset split rules](../docs/research/data_leakage_prevention.md)
