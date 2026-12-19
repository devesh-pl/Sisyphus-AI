# Local event stream

Connect to `/api/lab/events?episode=<id>&after=<sequence>`. Every envelope includes the backend epoch, current episode ID, phase, configuration, immutable rows, a reset flag, events and the final cursor. A heartbeat also carries the cursor. An empty journal means no event has been published for that subscription interval.

Each event has a one-based sequence, session ID, episode ID, decision step and type. A start or action event includes the observable frame, its hash, remaining budget, legal actions, door and inventory. Accepted model actions include measured request seconds. A status event records a control boundary. An end event carries the terminal category and sanitized vault verdict. The raw synthetic value never enters this projection.

The session retains its journal for reconnect. If the requested episode changed or the cursor is ahead of the journal, the server replays from the beginning. The client also checks the epoch, ignores already applied sequences and reconnects from an empty cursor on gaps. It queues the full accepted frame sequence and advances a presentation cursor independently. Clicking a timeline action freezes inspection while arrivals continue. Follow latest returns to the presentation cursor. Restarting the backend ends its in-memory subscription epoch. Finalized episodes remain available through the archive.

Use `make ui-test` for duplicate, gap and replacement semantics. The browser suite closes a real WebSocket, observes the resumed cursor and compares received frames to a verified archive. [Session tests](../../tests/test_lab.py) · [Browser tests](../../frontend/tests/browser.mjs)
