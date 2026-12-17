# 0004 · 17 December 2026 · Vault Maze orientation controls

Phase 02 raised a question about spatial presentation. Generating six independent mazes would confound orientation with layout difficulty. Derive each sibling from a single rectangular board using an integer coordinate bijection. Horizontal reflection reverses columns, vertical reflection reverses rows and positive rotations are clockwise in screen coordinates.

In v1, entering a shard cell collects it. All shards enable a single adjacent-door INTERACT. The door stays open. LEAVE and every attempted action cost one turn. A blocked command preserves position. Victory takes priority if the goal is reached on the last turn. Reset restores the initial closed-door state. This keeps an exhaustive independent search tractable on the fixture topology. Reusing engine transitions in the solver was considered and would share implementation errors. The independent BFS instead parses raw ASCII and uses its own bitmask representation.

Use a SHA-256 of oriented rows as the map ID. Budget belongs to the configuration so a short-budget control and the easy map share a geometry ID. Retain the original ID and seed to group siblings. Evidence is in the [Phase 03 report](../phases/03.md). Supersedes no prior decision.
