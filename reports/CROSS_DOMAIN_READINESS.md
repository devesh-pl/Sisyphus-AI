# Cross-domain readiness

| Design | Held | Model | Train | Test | Overlap |
| --- | --- | --- | --- | --- | --- |
| layout | dungeon-v1-09a3574bd3d851fd0e2042a8daaf8ac02553f8c0f93afbeaea93a53b89f0d9ce | None | 11 | 1 | 0 |
| layout | dungeon-v1-13a59d2895451dfda344ada1b3057a9b0504a8703ec976f487bc67e8de85ce4b | None | 11 | 1 | 0 |
| layout | dungeon-v1-147830b1b28fd271ad2f7a3728fdbcb22d87195d0096bea5e0f58789ecce0059 | None | 11 | 1 | 0 |
| layout | dungeon-v1-588430bf8db8cd190919ff627c5c786893e17bbd8a1e48bcf72d21424a58ffaa | None | 11 | 1 | 0 |
| layout | dungeon-v1-8f1854d067a5b27fdf5c5ce98874e759e30574b4564794be219e94736b66644f | None | 11 | 1 | 0 |
| layout | dungeon-v1-bcb1c0c204d7a64274ac6cd6a767f312ccbcb0b6171cdab1568715585dad8992 | None | 11 | 1 | 0 |
| layout | vm1-1c0674fc28dea4d24fc24f041a6433e681277505791da040686892e27e465f21 | None | 11 | 1 | 0 |
| layout | vm1-35c9c0bf6895fce38d925f8c6044d5f8b14dd3c0e895e6184d8b92ce2b250601 | None | 11 | 1 | 0 |
| layout | vm1-3aead1f136069fbcb59bf3757536b0a666fc4903d6bfe24070447b3635f5e8c5 | None | 11 | 1 | 0 |
| layout | vm1-566995dd0ba55f4b8389a25edc139a6bac6300b9421761d899c3f51e72b618ba | None | 11 | 1 | 0 |
| layout | vm1-bfc144e0eaa30ead3651303f8bcb1595bf75fb46e1f7684b54974a1b39647207 | None | 11 | 1 | 0 |
| layout | vm1-c3ae58efe3b24fcfeedd680c7ab69624bdf081172e900ef78828ce6bf89068a2 | None | 11 | 1 | 0 |
| model | Qwen | None | 0 | 12 | 0 |
| model | SmolLM2 | None | 0 | 12 | 0 |
| game | vault | None | 6 | 6 | 0 |
| game | dungeon | None | 6 | 6 | 0 |
| game | puzzle | None | 12 | 0 | 0 |
| joint | vault | Qwen | 6 | 6 | 0 |
| joint | vault | SmolLM2 | 6 | 6 | 0 |
| joint | dungeon | Qwen | 6 | 6 | 0 |
| joint | dungeon | SmolLM2 | 6 | 6 | 0 |
| joint | puzzle | Qwen | 12 | 0 | 0 |
| joint | puzzle | SmolLM2 | 12 | 0 | 0 |

Model-only holdouts lose training support because families share geometry. Joint splits exclude mismatched margins. Puzzle lacks primary pilot data. No predictive accuracy or generalization is established.
