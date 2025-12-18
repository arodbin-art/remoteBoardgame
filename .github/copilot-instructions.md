# Copilot / AI Agent Instructions

Overview
- This repo is a small Flask-based in-memory card manager (server) plus two simple frontends. See [app.py](app.py) and the demo frontends [cardgui.html](cardgui.html) and [cardgui2.html](cardgui2.html).

Big picture
- Server: `app.py` hosts a single-process Flask app (CORS enabled) serving a JSON API on `http://localhost:5000/api`.
- Frontend(s): `cardgui.html` is the working UI that calls the server endpoints; `cardgui2.html` is a local demo/experiment using interact.js without the server.
- State model: in-memory dictionaries/lists in `app.py`: `cards` (id -> card), `stack` (list of card ids, top->bottom indices 0..n-1), `next_id`, and `undo_history` snapshots.

Key endpoints and behaviors (authoritative source: `app.py`)
- `GET /api/state` — returns `{ cards: [...], stack: [...] }` where `cards` are ordered by `stack`.
- `POST /api/add_card` — body `{type: string}`; server adds card with incremental integer id and returns the created card.
- `POST /api/update_position` — body `{id, x, y}` updates card coordinates; `id` must exist (int).
- `POST /api/turn_in` — body `{ids: [int,...]}` removes multiple cards from `stack`: server computes `instructions` (items with `stack_index`, `id`, `type`) sorted descending by `stack_index` to avoid shift errors and returns new state.
- `POST /api/remove_card`, `POST /api/undo`, `POST /api/reset` — behavior is in `app.py`; `undo` uses snapshots created by `snapshot_state()`.

Project-specific conventions & pitfalls
- Stack indexing: `stack_index` = 0 is the top (first) element; many operations rely on removing by index order — maintain that invariant when changing stack logic.
- Snapshot/undo: `snapshot_state()` pushes deep copies of `cards` and `stack` (and `next_id`) into `undo_history`. Call `snapshot_state()` before any mutating multi-step operation that should be undoable (e.g., `turn_in`).
- ID types: IDs are integers everywhere. Frontend sometimes uses `dataset` strings; ensure you `parseInt()` on input before sending to server.
- Frontend: `cardgui.html` uses `interact.js` (CDN) and sends fetch requests to the Flask API. `cardgui2.html` is purely client-side and useful as a reference for selection/drag patterns.

Developer workflows
- Run the server locally:
```bash
python app.py
```
The server binds to `0.0.0.0:5000` with `debug=True` in the current file.
- Open `cardgui.html` in the browser (served from file:// is fine) — it expects the server at `http://localhost:5000`.
- No tests or build tooling present. When changing server code, keep behavior of API payloads stable or update frontends accordingly.

Examples (useful payloads)
- Add a card: `POST /api/add_card` body `{ "type": "wood" }`
- Update position: `POST /api/update_position` body `{ "id": 3, "x": 120.0, "y": 200.0 }`
- Turn in several: `POST /api/turn_in` body `{ "ids": [5,2] }` — server returns `instructions` sorted by stack_index descending.

Integration notes
- `interact.js` is included via CDN in both HTML files — do not remove without replacing its drag API.
- CORS is enabled globally in `app.py` via `flask_cors.CORS(app)` to allow file:// served frontends to call the API.

Editing guidance for agents
- Preserve the JSON shapes used by the frontends when modifying endpoints (see examples above).
- If you change the stack ordering or element semantics, update `recompute_stack_indices()` and all callers (`turn_in`, `remove_card`, `add_card`) together.
- For multi-card removal, follow the existing pattern: compute indices, sort descending, remove, then `recompute_stack_indices()`.

If anything in this file is unclear or you'd like more explicit examples (e.g., exact response bodies or line pointers), tell me which area to expand.
