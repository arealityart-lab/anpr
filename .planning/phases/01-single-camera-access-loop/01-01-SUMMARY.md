---
phase: 01-single-camera-access-loop
plan: 01
subsystem: infra
tags: [fastapi, sqlalchemy, alembic, sqlite, docker, onnxruntime, pydantic, anpr]

requires: []
provides:
  - CPU-only containerized FastAPI app scaffold (debian-slim, no GPU)
  - SQLite data layer (AuthorizedPlate w/ validity windows, AccessEvent) + Alembic migration
  - Token-authenticated API (upload plate list, export event logs)
  - Canonical RU plate normalization + GOST grammar gate (shared by API + recognizer)
  - On-disk FrameStore (no DB BLOBs) and walking-skeleton end-to-end pipeline
affects: [01-02, 01-03, 01-04, phase-2, phase-3]

tech-stack:
  added: [fastapi, uvicorn, sqlalchemy, alembic, pydantic-settings, httpx, onnxruntime, opencv-python-headless, av]
  patterns:
    - "Single canonical normalize() shared by API upload + recognition"
    - "Frames on disk; only path stored in DB"
    - "Engine/session factory via init_engine + session_scope context manager"
    - "onnx intra-op threads pinned to 1 (parallelism via worker count in Phase 2)"

key-files:
  created:
    - src/anpr/config/settings.py
    - src/anpr/persistence/{db,models,frame_store}.py
    - src/anpr/recognition/normalize.py
    - src/anpr/api/{app,auth,routes,schemas}.py
    - src/anpr/pipeline/skeleton.py
    - migrations/versions/0001_initial.py
    - Dockerfile, docker-compose.yml, pyproject.toml
  modified: []

key-decisions:
  - "Pinned conservative dependency versions; MUST re-pin against live PyPI in a real env (STACK.md versions were UNVERIFIED)"
  - "RU grammar gate encodes the private-vehicle format only; confirm full GOST series in real env"
  - "Constant-time bearer-token compare; token never logged"

patterns-established:
  - "session_scope() transactional context manager for all DB writes"
  - "Walking-skeleton placeholders carry explicit TODO(plan) markers at the recognition/decision/output seams"

requirements-completed: [DEPLOY-01, DEPLOY-02, EVENT-04, API-01, API-02, API-03]

duration: ~25min
completed: 2026-06-21
status: complete
---

# Phase 1 / Plan 01: Walking Skeleton Summary

**CPU-only FastAPI+SQLite ANPR scaffold with token API, Alembic schema, canonical RU plate normalization, and an end-to-end skeleton pipeline (frame→match→log→snapshot→webhook stub).**

## Performance
- **Duration:** ~25 min (inline execution)
- **Completed:** 2026-06-21
- **Tasks:** 4
- **Files modified:** 23 created

## Accomplishments
- Containerized CPU-only project scaffold (Dockerfile debian-slim, compose, pyproject) — DEPLOY-01/02
- SQLite data layer with validity-window plates + access events + initial Alembic migration — EVENT-04
- Token-authenticated API: upload plate list + export logs, 401 on bad/missing token — API-01/02/03
- Canonical RU normalization + grammar gate (12-glyph Cyrillic↔Latin folding), shared by API and recognizer
- Walking-skeleton pipeline proving the full stack with TODO-marked seams for 01-03/01-04

## Task Commits
1. **Tasks 1–4 (scaffold, data layer, token API, skeleton pipeline)** — `528e252` (feat)

(Executed inline as one commit because subagents are sandbox-blocked from Write; in a normal run each task commits atomically.)

## Files Created/Modified
- `src/anpr/config/settings.py` — typed config (token, db, frames, threshold, retention, cameras, controllers)
- `src/anpr/persistence/{db,models,frame_store}.py` — engine/session, ORM models, on-disk frames
- `src/anpr/recognition/normalize.py` — RU homoglyph folding + GOST grammar validation
- `src/anpr/api/{app,auth,routes,schemas}.py` — FastAPI app, bearer auth, plate/event routes
- `src/anpr/pipeline/skeleton.py` — end-to-end skeleton with placeholder recognizer/matcher/webhook
- `migrations/` — Alembic env + initial schema; `Dockerfile`/`docker-compose.yml`/`pyproject.toml`
- `tests/` — normalize (pure), persistence, api, skeleton e2e

## Decisions Made
- Conservative pinned versions — re-pin against live PyPI in a real env (STACK.md was UNVERIFIED).
- Grammar gate covers the private-vehicle format `L DDD LL RR[R]`; extend for other GOST series later.

## Deviations from Plan
None functionally — but see Verification Status: this sandbox has no pip/Docker, so only syntax + pure-Python tests ran.

## Verification Status (⚠ sandbox-limited)
- ✅ **Syntax:** `python3 -m py_compile` passes on all 23 modules.
- ✅ **Pure-Python tests:** RU normalize/grammar suite — 5/5 assertions pass (homoglyph folding, mixed-script equivalence, separator/case stripping, valid set, invalid set).
- ⚠️ **UNVERIFIED (no pip/Docker/models in sandbox):** `docker compose build/up`, `alembic upgrade head`, FastAPI auth + upload/export round-trip (`tests/test_api.py`), data-layer tests (`tests/test_persistence.py`), skeleton e2e (`tests/test_skeleton_e2e.py`). All are written and ready to run where the deps install.

## Issues Encountered
None — environment limitations documented above.

## Next Phase Readiness
- Foundation ready for 01-02 (capture) and 01-03 (recognition) in wave 2; they plug into the skeleton's seams.
- A real environment must run the full test suite + `docker compose build` before trusting this plan as verified.

---
*Phase: 01-single-camera-access-loop*
*Completed: 2026-06-21*
