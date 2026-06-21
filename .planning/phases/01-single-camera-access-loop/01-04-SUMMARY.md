---
phase: 01-single-camera-access-loop
plan: 04
subsystem: api
tags: [access-control, webhook, httpx, debounce, validity, event-log, anpr]

requires:
  - phase: 01-01
    provides: models, frame store, session_scope, config
  - phase: 01-02
    provides: capture (frames for the real pipeline)
  - phase: 01-03
    provides: RecognitionResult (normalized plate, confidence, accepted)
provides:
  - Matcher with UTC validity windows + allow/deny/unknown + min-confidence gate
  - Per-(plate,camera) debounce gating webhook fan-out
  - Controller HTTP webhook (timeout + retry, off live path, URL allowlist/SSRF guard)
  - Event logging + snapshot per read; real single-camera pipeline runner
affects: [phase-2, phase-3]

tech-stack:
  added: [httpx]
  patterns:
    - "Log every read; fire webhook only on allow + non-duplicate"
    - "Controller fired in a background thread — live path never blocks"
    - "Default deny/unknown; allow requires listed + in-validity + confident"

key-files:
  created:
    - src/anpr/decision/{matcher,debounce,engine}.py
    - src/anpr/output/controller.py
    - src/anpr/persistence/event_log.py
    - src/anpr/pipeline/runner.py
  modified: []

key-decisions:
  - "Low-confidence read on a listed plate => deny, never allow (false-accept guard)"
  - "Validity evaluated in UTC; AuthorizedPlate.is_valid_at coerces naive SQLite datetimes to UTC"
  - "Controller URL allowlist enforced at construction (SSRF guard)"

patterns-established:
  - "DecisionEngine.process(result, frame, camera_id) is the single decision entrypoint"
  - "pipeline/runner.py supersedes skeleton.py for the real capture→recognize→decide loop"

requirements-completed: [ACCESS-01, ACCESS-02, ACCESS-03, ACCESS-04, EVENT-01, EVENT-02]

duration: ~20min
completed: 2026-06-21
status: complete
---

# Phase 1 / Plan 04: Decision & Output Summary

**Single-camera access loop completed: UTC-safe validity matching with allow/deny/unknown + min-confidence gate, per-plate/camera debounce, off-live-path controller webhook with timeout/retry + SSRF allowlist, and an access event + snapshot logged for every read.**

## Performance
- **Duration:** ~20 min (inline)
- **Completed:** 2026-06-21
- **Tasks:** 4
- **Files modified:** 6 created + 2 tests

## Accomplishments
- Matcher: authorized-list + UTC validity window + min-confidence → allow/deny/unknown — ACCESS-01/02
- Debouncer: per-(plate,camera) window gates webhook fan-out (no double opens) — ACCESS-03
- Controller: httpx webhook, strict timeout + bounded retry, fired off the live path, URL allowlist — ACCESS-04
- Event logging + snapshot per read; real capture→recognize→decide pipeline runner — EVENT-01/02

## Task Commits
1. **Matcher, debounce, controller, event log + engine + runner** — `feat(01): decision engine ...`

## Files Created/Modified
- `src/anpr/decision/matcher.py` — decide()/match() (pure decision + DB lookup)
- `src/anpr/decision/debounce.py` — Debouncer
- `src/anpr/decision/engine.py` — DecisionEngine.process (log always, webhook on allow+emit)
- `src/anpr/output/controller.py` — webhook client + url_allowed SSRF guard
- `src/anpr/persistence/event_log.py` — log_event + snapshot
- `src/anpr/pipeline/runner.py` — real CameraPipeline (supersedes skeleton)
- `tests/test_decision.py`, `tests/test_e2e_access_loop.py`

## Decisions Made
- Logging is independent of webhook/debounce so the audit trail is always complete.
- Webhook runs in a background thread; the recognition path returns immediately (PITFALLS.md DoS guard).

## Deviations from Plan
None functionally. The real pipeline lives in `runner.py`; `skeleton.py` is retained as the architectural lock (no longer on the live path).

## Verification Status (⚠ sandbox-limited)
- ✅ **Syntax:** py_compile passes on the entire codebase.
- ✅ **Pure-Python:** Debouncer dedup (4 assertions) + controller URL allowlist/SSRF (4 assertions) pass.
- ⚠️ **UNVERIFIED (no sqlalchemy/numpy/httpx in sandbox):** matcher decide() against ORM plates, full e2e access loop (allow + log + snapshot; unknown + no webhook), and live webhook delivery. Tests written and ready.

## Issues Encountered
None.

## Next Phase Readiness
- Phase 1 access loop is feature-complete and committed; needs a real env (pip + Docker + ONNX models + RTSP/camera) to run the full suite and `docker compose build`.
- Phase 2 builds on this: multi-camera concurrency (INGEST-01), configurable ensemble (RECOG-02/03), exposure control (INGEST-04).

---
*Phase: 01-single-camera-access-loop*
*Completed: 2026-06-21*
