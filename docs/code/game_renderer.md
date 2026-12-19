# Vault Maze renderer

The Canvas 2D floor and original SVG assets share a 40-unit tile grid. Wall faces, fasteners, a diamond shard, warning-striped door, green vault, start brackets, directional robot and route strokes are drawn locally. The board viewport scales with the transformed row and column counts, including the five-by-one corridor and its one-by-five rotation. The origin is the upper left.

`Board` accepts the engine's layout rows, reconstructed or live frames, and a selected frame index. The immutable rows locate the start, goal and door even when the robot covers them. The frame board determines the visible shards. The frame's inventory, door, position and event drive pickup effects, sliding door panels, the robot transform and invalid-action feedback. The display faces the last cardinal action. Reduced-motion settings shorten decorative transitions.

`Floor` repaints tile seams when dimensions change. The renderer consumes completed actions. Playback speed controls the interval between presentation frames. A separate outcome strip keeps the terminal board inspectable. Optional replay props draw the BFS reference, visitation counts, first infeasibility and final position.

The six preview orientation tests compare geometry and coordinates with Python. Browser checks compare received frame hashes with the archive and inspect keyboard positions, collection, interaction, victory, exhaustion and replay seeking. See the [capture inventory](../../outputs/phase-06/browser-tests/results.json).
