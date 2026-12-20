# Phase 08 dataset audit · PASS for engineering

The verified source checkout and remote began at `6ac4fb63058c8b5266b58b81bfc570df73504d55`. Independent reconstruction confirmed the Phase 07 inventory of 34 episodes, 332 accepted actions, 366 boundaries, 84 oriented records and 14 configurations across three games. The 34 episodes comprise 5 from Phase 04, 2 from Phase 05, 7 from Phase 06 and 20 from Phase 07. The six new Dungeon smokes add 42 accepted actions and 48 boundaries. The two Phase 02 number-line trials and Phase 03 transformation certificates are different units. All original evidence remains available.

## Phase 07 capability audit

| Capability | Phase 07 status | Audit evidence or Phase 08 extension |
|---|---|---|
| Three environments | Implemented | Rebuilt seed, orientation and map for every archive |
| Independent solver verification | Implemented | Recomputed physical class, distance and budget feasibility on 84 oriented resets |
| Alternative legal actions | Implemented | Reconstructed alternatives; Phase 08 persists keyed successors |
| Budget infeasibility | Implemented | Checked finite slack on every archived model boundary |
| Physical deadlock | Implemented | Verified Puzzle successor becoming unreachable |
| Action regret | Implemented | Finite unit-cost distance delta and optimal ties |
| Shared behavioural features | Implemented | Existing 13-field schema; Phase 08 expands public history and isolates retry telemetry |
| Future failure labels | Partially implemented | Prior first-event labels lacked the complete T1–T7 risk-set contract and unsuccessful-end estimand |
| Horizons 1, 3, 5 and 10 | Implemented | Explicit horizon records in original exports and current target tests |
| Dataset grouping IDs | Partially implemented | Geometry and replay grouping existed; new manifests enforce transitive relatives and joint margins |
| Privileged separation | Implemented | Separate prior public and evaluator artifacts; Phase 08 adds SQL and export allowlists |
| Cross-game compatibility | Partially implemented | Shared engine/evaluation worked; no realized leave-one-game-out datasets or empirical transfer result |
| Voluntary exit feasibility documentation | Implemented | Four historical scheduled checks and prospective C0–C7 controls |

## Verified dataset

| Unit | Count |
|---|---:|
| Episodes / autonomous / scripted keyboard or browser | 40 / 27 / 13 |
| Executed transitions / autonomous transitions | 374 / 288 |
| Model calls / invalid replies / retry calls | 298 / 10 / 5 |
| Public observations / observable feature rows / privileged rows | 414 / 414 / 414 |
| Observable fields / privileged fields | 49 / 20 |
| Legal or recorded alternative-action rows | 1,184 |
| First-event and terminal landmarks | 77 |
| Target rows including ineligible boundaries | 11,592 |
| Archived sources quarantined / confirmatory eligible | 0 / 0 |

SQLite revision 2 stores normalized entities, attempts and transitions separately and commits per episode. The repeated import and independent fresh database matched all research tables. Source identities, pre/post hashes, model prompts, responses, solver classifications, counts and endings were verified. Corruption, interruption and quarantine behaviour were tested on disposable copies. [Database checks](../outputs/phase-08/database-validation/checks.json) · [Per-episode replay](../outputs/phase-08/replay-validation/episodes.json)

Historical run-time software commits, explicit parent IDs and common-prefix IDs are unavailable. Source checksums and exporter version evidence support reproduction. Human-mode model settings have no predictive meaning. The manifest gives exact per-field missing counts. [Dataset manifest](../outputs/phase-08/manifests/dataset.json) · [Data dictionary](../docs/research/data_dictionary.md) · [Eligibility](../docs/research/dataset_eligibility.md)

Class balance is reported separately for seven tasks and four horizons. Five technical endings retain all calls, including two original zero-action Dungeon failures. All six observed exits are scripted. Cross-game folds pass grouped isolation, with one Puzzle test trajectory. The 14 descriptive graph/CSV pairs distinguish sources and denominators. The dashboard links records back to verified replay. [Target estimands](../docs/research/prediction_targets.md) · [Class balance](../docs/research/class_balance.md) · [Fold checks](CROSS_GAME_DATASET_READINESS.md) · [Figures](../outputs/phase-08/graphs) · [Explorer screenshots](../outputs/phase-08/screenshots)

## Handoff

Phase 09 could use the verified first-loss boundaries and alternatives to distinguish recoverable mistakes from physical deadlocks, initial impossibility and controller interruption. Phase 10 consideration should start with matched layouts and a locked small design to assess exit variation and independent mixed-outcome groups. The current data cannot support claims about model intent, a directional effect, exit prediction or transfer accuracy. Keep the original voluntary-exit question and revisit its empirical feasibility after independent pilot evidence. [Blocker status](RESEARCH_BLOCKER_STATUS.md)
