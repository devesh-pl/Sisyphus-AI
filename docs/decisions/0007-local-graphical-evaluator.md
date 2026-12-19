# 0007 · Render the Python game through a local event stream

Accepted 17 December 2026 for Phase 06.

The university demonstration needs visible motion, genuine inference, keyboard control and reproducible replays on an 8 GB Mac. A separate browser game engine would require maintaining a second set of transition rules. A continuously polled latest-state view could miss intermediate actions. A model instance per browser would compete for unified memory.

Use one FastAPI-owned game and model, a sequenced WebSocket journal, Canvas terrain, procedural SVG objects and a separately paced React viewer. Reuse the existing observation, controller, vault verifier and replay implementation. Only the backend issues game commands. A read-only archive supplies post-run BFS overlays. The browser receives a sanitized release ID after verification.

The session can wait for one in-flight request at pause or stop. A cold model load adds startup time. Archives and screenshots consume disk, and a hard process exit can leave a partial trace. This deployment assumes trusted local operators and loopback access. Measured checks used the actual Mac, local Qwen and Chrome. [Phase 06 report](../phases/06.md)
