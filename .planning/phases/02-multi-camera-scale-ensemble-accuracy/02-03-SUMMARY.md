---
phase: 02-multi-camera-scale-ensemble-accuracy
plan: 03
subsystem: infra
tags: [exposure, onvif, opencv, capture, headlight-glare, anpr]

requires:
  - phase: 01-single-camera-access-loop
    provides: RtspSource capture loop, preprocessing
  - phase: 02-multi-camera-scale-ensemble-accuracy
    provides: exposure config (enabled, target, hysteresis, max_step)
provides:
  - Pure damped exposure control law (hysteresis dead-band + per-step rate limit)
  - Luminance/blow-out metrics + software tonemap fallback
  - ExposureManager (ONVIF-preferred, software fallback) + capture hook
affects: [phase-3]

tech-stack:
  added: []
  patterns:
    - "Control law is pure arithmetic (testable without a camera); frame ops lazy-import cv2/numpy"
    - "Exposure is config-gated and off by default; None manager => Phase 1 behavior"

key-files:
  created:
    - src/anpr/capture/exposure.py
  modified:
    - src/anpr/capture/rtsp_source.py

key-decisions:
  - "One bounded step toward target outside the hysteresis dead-band — monotonic, non-oscillating (PITFALLS.md #7)"
  - "ONVIF errors swallowed; sampling throttled to every N frames off the decode hot path"

patterns-established:
  - "ExposureManager.correct(): ONVIF adjust + passthrough, or software tonemap when no ONVIF"

requirements-completed: [INGEST-04]

duration: ~15min
completed: 2026-06-21
status: complete
---

# Phase 2 / Plan 03: Dynamic Exposure Control Summary

**Non-oscillating exposure control (hysteresis dead-band + rate limit) that reduces headlight overexposure, ONVIF-preferred with a software tonemap fallback, hooked into capture and off by default.**

## Performance
- **Duration:** ~15 min (inline)
- **Completed:** 2026-06-21
- **Tasks:** 2
- **Files modified:** 1 created + 1 modified + 1 test

## Accomplishments
- ExposureController.next_exposure: pure, monotonic-toward-target, dead-band + max-step (no oscillation) — INGEST-04
- mean_luminance / saturated_fraction metrics + tonemap() software fallback
- ExposureManager (ONVIF setter or software tonemap) + RtspSource hook (throttled, error-swallowing, config-gated)

## Task Commits
1. **Control law + metrics + manager + capture hook** — `feat(02): dynamic exposure control ...`

## Files Created/Modified
- `src/anpr/capture/exposure.py` — ExposureController, metrics, tonemap, ExposureManager
- `src/anpr/capture/rtsp_source.py` — `_maybe_adjust_exposure` hook (every N frames, best-effort)
- `tests/test_exposure.py`

## Decisions Made
- Step-based control toward target (one ≤max_step move outside the dead-band) — simplest provably non-oscillating law.
- Exposure entirely opt-in: `exposure_manager=None` keeps Phase 1 capture behavior unchanged.

## Deviations from Plan
None.

## Verification Status (⚠ sandbox-limited)
- ✅ **Syntax:** py_compile on exposure/rtsp_source/test_exposure.
- ✅ **Pure-Python (ran):** control law step-down/dead-band/step-up, software-fallback selection, ONVIF-error swallow — 5 tests pass.
- ⚠️ **UNVERIFIED (needs numpy/opencv/av + ONVIF camera):** mean_luminance/tonemap on real frames, and the capture-loop integration against a live stream. Test contract written.

## Issues Encountered
None.

## Next Phase Readiness
- Phase 2 is feature-complete: 4 cameras on a shared pool, configurable ensemble, exposure control.
- Real-env follow-ups: confirm per-camera ONVIF imaging support; tune target/hysteresis on site footage.

---
*Phase: 02-multi-camera-scale-ensemble-accuracy*
*Completed: 2026-06-21*
