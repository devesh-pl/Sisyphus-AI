# Evaluator application

FastAPI serves the compiled React application and its API from the same loopback origin. Vite builds the TypeScript sources. The URL fragment selects the view, which allows direct links to an episode without a server-side route rewrite.

| File | Responsibility |
|---|---|
| `frontend/src/main.tsx` | Header, navigation, overview, history, audit ledger and system status. Retrieves health, session metadata and finalized records. |
| `frontend/src/lab.ts` | API records, JSON requests, stale-read suppression and ordered WebSocket subscription. |
| `frontend/src/Arena.tsx` | Configures live and human sessions, sends operator commands, buffers recorded frames and exposes the decision inspector. |
| `frontend/src/Board.tsx` and `Floor.tsx` | Render immutable terrain and the observable state in one coordinate system. |
| `frontend/src/Evidence.tsx` | Opens an archive, seeks checked frames and renders evaluator-only measures. |
| `frontend/src/style.css` and `frontend/index.html` | Responsive layout, fullscreen styling, motion preferences and application entry. |
| `frontend/tests/stream.mjs` | Exercises duplicate delivery, gaps, replacement sessions and backend epochs with Node's test runner. |
| `frontend/tests/browser.mjs` | Uses Playwright and actual Chrome. Ordinary mode exercises an isolated keyboard session and archived data. Capture mode adds local autonomous decisions, measurements and screenshots. |
| `frontend/tests/isolated.py` | Launches the built app on a temporary loopback port with a temporary ledger and demonstration root for `make browser-test`. |

All pages share a stream connection. A network error leaves the last received frames visible while the client reconnects. API reads report server errors. Controls use the episode ID and decision boundary to reject stale actions. The browser stores its view state in memory. The run-mode selector is the Live Arena or Human Playground navigation entry.

[Rendering](game_renderer.md) · [Streaming](websocket.md) · [Session ownership](session_manager.md) · [Replay](replay_viewer.md) · [Measurements](behaviour_dashboard.md)
