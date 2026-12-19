# Episode archive and replay

`backend/lab_archive.py` indexes finalized episode directories with generated hexadecimal IDs under the Phase 04, 05 and configured graphical run roots. The browser lists them through GET `/api/lab/episodes`. GET `/api/lab/episodes/{id}` resolves only an indexed ID and returns reconstructed frames.

For autonomous records the original replay verifier reconstructs the observation and bounded history at each boundary, checks accepted responses and every transition hash, and validates the ending. For keyboard records the vault verifier checks the action stream against the bound layout and final state. A replay mismatch produces an error. Opening an archive uses a fresh in-memory Game and read-only artifact access. It requires neither a model process nor a live vault capability.

Playback controls index those returned frames, including initial step zero. The range and buttons move exactly one boundary or jump directly to a step. History links use `/#replay/<episode-id>`. Reference and actual routes share the transformed coordinate system. The reference includes stationary interactions. The dashed route describes one shortest initial solution. It is unavailable on a physically unreachable board. The heatmap counts visits to cells through the cursor. Physical-state repetition additionally accounts for inventory and door state.

Historical Phase 05 scripted CLI entries have audit records. Select them in Vault Inspector. The Phase 05 Qwen episodes have full replay traces. [Replay regression and isolation tests](../../tests/test_lab.py)
