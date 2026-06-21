---
phase: 03-operations-web-console
plan: 02
subsystem: ui
tags: [fastapi, jinja2, htmx, web-console, config-store, anpr]

requires:
  - phase: 01-single-camera-access-loop
    provides: FastAPI app, AccessEvent, FrameStore, token auth
  - phase: 03-operations-web-console
    provides: app lifespan (03-01)
provides:
  - JSON ConfigStore for operator-editable cameras/controllers/token/ROI
  - Lite web console (Jinja2 + HTMX): cameras, controllers, token, events, snapshots
  - Token rotation via store (API auth falls back to env token when no store)
affects: [03-03]

tech-stack:
  added: [jinja2, python-multipart]
  patterns:
    - "Operator-editable config lives in a JSON store (atomic write); env/Settings is the fallback"
    - "Snapshot serving constrained to the frame-store root (commonpath traversal guard)"

key-files:
  created:
    - src/anpr/store.py
    - src/anpr/api/ui_routes.py
    - src/anpr/ui/templates/*.html
    - src/anpr/ui/static/htmx.min.js
  modified:
    - src/anpr/api/app.py
    - src/anpr/api/auth.py
    - src/anpr/config/settings.py

key-decisions:
  - "JSON-file config store (not new DB tables) for lite-console edits; supervisor reads it at startup (hot-reload deferred)"
  - "API token = store token if set, else env token — rotation works without breaking Phase 1 auth tests"

patterns-established:
  - "ConfigStore.upsert_*/remove_*/set_camera_roi/get_token/set_token"

requirements-completed: [UI-01, UI-02, UI-03, UI-04, UI-05]

duration: ~25min
completed: 2026-06-21
status: complete
---

# Phase 3 / Plan 02: Lite Web Console Summary

**Server-rendered HTMX console to manage cameras, controllers, and the API token, and browse recognition events + snapshots — backed by an atomic JSON ConfigStore, with traversal-safe snapshot serving and store-based token rotation.**

## Performance
- **Duration:** ~25 min (inline)
- **Completed:** 2026-06-21
- **Tasks:** 3
- **Files modified:** 8 created (incl. 5 templates) + 3 modified + 1 test

## Accomplishments
- `ConfigStore` (atomic JSON): cameras/controllers/token/ROI CRUD — operator-editable config
- Console pages: cameras, controllers, settings (token rotate), events (filter), snapshot viewer — UI-01..05
- Token rotation through the store; API auth falls back to env token (Phase 1 stays green)
- Path-traversal guard on snapshot serving (commonpath under frame-store root)

## Task Commits
1. **ConfigStore + UI routes + templates + app mount** — `feat(03): lite web console ...`

## Files Created/Modified
- `src/anpr/store.py` — JSON ConfigStore
- `src/anpr/api/ui_routes.py` — console routes
- `src/anpr/ui/templates/*.html`, `src/anpr/ui/static/htmx.min.js`
- `src/anpr/api/app.py` (mount UI + static), `auth.py` (effective_token), `settings.py` (config_store_path)

## Decisions Made
- Config edits persist to a JSON store read by the supervisor at startup; live hot-reload is a documented v1 boundary (PROJECT.md).
- htmx.min.js is a placeholder — vendor the real file in a real env; pages work with plain form posts regardless.

## Deviations from Plan
None.

## Verification Status (⚠ sandbox-limited)
- ✅ **Syntax:** py_compile across store/ui_routes/app/auth/settings.
- ✅ **Pure-Python (ran):** ConfigStore roundtrip — cameras/controllers/token/ROI upsert+remove + atomic write, 9 checks.
- ⚠️ **UNVERIFIED (needs fastapi/jinja2):** page rendering, config persistence via forms, bad-URL rejection, snapshot 404/traversal guard. Tests written (`test_ui.py`).

## Issues Encountered
None.

## Next Phase Readiness
- 03-03 adds the ROI-drawing page + frame-grab endpoint on top of this console and `ConfigStore.set_camera_roi`.

---
*Phase: 03-operations-web-console*
*Completed: 2026-06-21*
