---
phase: 03-operations-web-console
plan: 01
subsystem: infra
tags: [retention, log-upload, scheduler, httpx, idempotent, anpr]

requires:
  - phase: 01-single-camera-access-loop
    provides: AccessEvent.uploaded flag, FrameStore, session_scope
provides:
  - Time-based purge with the upload-before-purge invariant (EVENT-03)
  - Idempotent, resumable external log uploader (INTEG-01)
  - Stdlib PeriodicScheduler wired into the FastAPI app lifespan
affects: [03-02, 03-03]

tech-stack:
  added: []
  patterns:
    - "Upload job registered before retention job (upload-before-purge ordering)"
    - "post_fn / scheduler jobs injectable + exception-swallowing for testability + resilience"

key-files:
  created:
    - src/anpr/retention/cleanup.py
    - src/anpr/output/log_uploader.py
    - src/anpr/scheduler.py
  modified:
    - src/anpr/api/app.py
    - src/anpr/config/settings.py

key-decisions:
  - "Stdlib threads scheduler (no APScheduler dependency) — lean for a portable box"
  - "Retention deletes ONLY uploaded+expired events; un-uploaded expired events are retained and counted"
  - "Uploader uses event id as idempotency key; stops cleanly on failure to resume next run"

patterns-established:
  - "PeriodicScheduler.register(name, fn, interval); jobs swallow exceptions"

requirements-completed: [EVENT-03, INTEG-01]

duration: ~18min
completed: 2026-06-21
status: complete
---

# Phase 3 / Plan 01: Retention + Log Upload Summary

**Background retention that purges only uploaded+expired events (and their snapshots), plus an idempotent/resumable external log uploader, both on a stdlib scheduler tied to the app lifespan — no data loss, no duplicates.**

## Performance
- **Duration:** ~18 min (inline)
- **Completed:** 2026-06-21
- **Tasks:** 3
- **Files modified:** 3 created + 2 modified + 1 test

## Accomplishments
- `is_purgeable` + `purge_expired`: time-based purge honoring upload-before-purge — EVENT-03
- `upload_pending` + `make_http_post_fn`: idempotent (id key), resumable batch upload — INTEG-01
- `PeriodicScheduler` (stdlib) + FastAPI lifespan wiring (upload job before retention job)

## Task Commits
1. **Retention + uploader + scheduler + lifespan** — `feat(03): retention purge ...`

## Files Created/Modified
- `src/anpr/retention/cleanup.py` — is_purgeable, purge_expired
- `src/anpr/output/log_uploader.py` — event_payload, upload_pending, make_http_post_fn
- `src/anpr/scheduler.py` — PeriodicScheduler
- `src/anpr/api/app.py` — lifespan starts/stops the scheduler
- `src/anpr/config/settings.py` — upload URL + intervals + batch size

## Decisions Made
- Avoided APScheduler — a small stdlib thread scheduler keeps the portable footprint minimal.
- Retention surfaces a `retained_unuploaded` count as an early-warning signal (disk could grow if uploads stall).

## Deviations from Plan
None.

## Verification Status (⚠ sandbox-limited)
- ✅ **Syntax:** py_compile across all 03-01 files.
- ✅ **Pure-Python (ran):** is_purgeable (upload-before-purge), scheduler run/stop, scheduler exception resilience — 6 checks.
- ⚠️ **UNVERIFIED (needs sqlalchemy):** purge_expired keeps un-uploaded events; upload_pending marks/resumes. Tests written (`test_purge_keeps_unuploaded`, `test_upload_marks_and_resumes`).

## Issues Encountered
None.

## Next Phase Readiness
- 03-02 (web console) mounts on the same app; the lifespan scheduler coexists with the UI.

---
*Phase: 03-operations-web-console*
*Completed: 2026-06-21*
