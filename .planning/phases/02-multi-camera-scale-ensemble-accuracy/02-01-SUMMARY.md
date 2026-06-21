---
phase: 02-multi-camera-scale-ensemble-accuracy
plan: 01
subsystem: infra
tags: [concurrency, worker-pool, threading, rtsp, supervisor, anpr]

requires:
  - phase: 01-single-camera-access-loop
    provides: RtspSource, crop/preprocess, Recognizer, DecisionEngine, config
provides:
  - Shared bounded drop-oldest recognition worker pool (CPU-sized)
  - Multi-camera Supervisor (≤4 cameras, per-camera isolation, single shared pool)
  - Phase-2 config (recognition_workers, queue_maxsize, ensemble, exposure)
affects: [02-02, 02-03, phase-3]

tech-stack:
  added: []
  patterns:
    - "One shared recognition pool for all cameras (never one pool per camera)"
    - "Bounded drop-oldest buffer: producers never block, no stale backlog"
    - "Per-camera capture + feeder isolation; one bad camera can't starve others"

key-files:
  created:
    - src/anpr/recognition/worker_pool.py
    - src/anpr/pipeline/supervisor.py
  modified:
    - src/anpr/config/settings.py

key-decisions:
  - "Thread pool (ONNX releases GIL during inference) with injectable recognizer_factory so it can swap to processes if a model holds the GIL"
  - "recognition_workers defaults to max(1, cpu_count-1); ONNX intra-op threads stay pinned to 1"

patterns-established:
  - "_BoundedDropOldest buffer reused for any backpressure point"

requirements-completed: [INGEST-01]

duration: ~15min
completed: 2026-06-21
status: complete
---

# Phase 2 / Plan 01: Multi-Camera Concurrency Summary

**One shared CPU recognition pool (bounded drop-oldest, sized to cores−1) fed by N isolated per-camera captures via a supervisor — scales the access loop to 1–4 cameras without per-camera pool fan-out.**

## Performance
- **Duration:** ~15 min (inline)
- **Completed:** 2026-06-21
- **Tasks:** 3
- **Files modified:** 2 created + 1 modified + 1 test

## Accomplishments
- Phase-2 config: recognition_workers, queue_maxsize, ensemble, exposure
- RecognitionWorkerPool: bounded drop-oldest input, workers build recognizer once, GIL-aware threading
- Supervisor: ≤4 cameras, one shared pool, per-camera capture+feeder isolation, aggregate health — INGEST-01

## Task Commits
1. **Config + worker pool + supervisor** — `feat(02): multi-camera concurrency ...`

## Files Created/Modified
- `src/anpr/recognition/worker_pool.py` — `_BoundedDropOldest` + `RecognitionWorkerPool`
- `src/anpr/pipeline/supervisor.py` — N captures → 1 pool → DecisionEngine, isolation + health
- `src/anpr/config/settings.py` — Phase-2 knobs (+ CombinationStrategy/EnsembleConfig/ExposureConfig)
- `tests/test_concurrency.py`

## Decisions Made
- Thread pool chosen (ONNX releases the GIL during `session.run`, so threads parallelize inference); `recognizer_factory` injection keeps a process-pool swap open.

## Deviations from Plan
None. (Settings also seeds ensemble/exposure config models so 02-02/02-03 never touch settings.py — as planned.)

## Verification Status (⚠ sandbox-limited)
- ✅ **Syntax:** py_compile on settings/worker_pool/supervisor/test_concurrency.
- ✅ **Pure-Python (actually ran, incl. live threads):** bounded drop-oldest buffer, non-blocking burst submit with drops, and a worker thread processing + callback — 3 tests pass.
- ⚠️ **UNVERIFIED (needs sqlalchemy/numpy/av):** Supervisor end-to-end (4 fake cameras → 1 pool → engine), per-camera isolation under a killed stream. Test contract written.

## Issues Encountered
None.

## Next Phase Readiness
- 02-02 (ensemble) and 02-03 (exposure) build on this; the pool consumes whichever recognizer `from_settings()` returns (single or ensemble) via the shared recognize() interface.

---
*Phase: 02-multi-camera-scale-ensemble-accuracy*
*Completed: 2026-06-21*
