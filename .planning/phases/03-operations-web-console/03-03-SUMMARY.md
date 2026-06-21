---
phase: 03-operations-web-console
plan: 03
subsystem: ui
tags: [roi, canvas, html, web-console, anpr]

requires:
  - phase: 01-single-camera-access-loop
    provides: capture.crop (ROI consumer), FrameStore
  - phase: 03-operations-web-console
    provides: web console + ConfigStore.set_camera_roi (03-02)
provides:
  - validate_polygon (pure ROI validation)
  - Frame-grab endpoint (latest snapshot as drawing background)
  - Canvas polygon-draw page + ROI-save endpoint persisting CameraConfig.roi
affects: []

tech-stack:
  added: []
  patterns:
    - "Saved ROI is the exact (x,y) list capture.crop() consumes (draw == recognize)"

key-files:
  created:
    - src/anpr/ui/templates/roi.html
    - src/anpr/ui/static/roi_draw.js
  modified:
    - src/anpr/capture/roi.py
    - src/anpr/api/ui_routes.py
    - tests/conftest.py

key-decisions:
  - "Frame-grab serves the most recent snapshot for the camera; live-capture grab needs the supervisor (deferred, v1 boundary)"
  - "ROI validated server-side (>=3 in-bounds integer points) before persisting"

patterns-established:
  - "capture.validate_polygon shared by the ROI-save endpoint"

requirements-completed: [UI-06]

duration: ~15min
completed: 2026-06-21
status: complete
---

# Phase 3 / Plan 03: ROI Drawing Summary

**Operators draw a recognition-zone polygon on a camera frame in the browser and save it; the persisted (x,y) list is exactly what capture.crop() applies — closing the last v1 requirement.**

## Performance
- **Duration:** ~15 min (inline)
- **Completed:** 2026-06-21
- **Tasks:** 2
- **Files modified:** 2 created + 3 modified

## Accomplishments
- `validate_polygon` (pure): >=3 in-bounds integer points
- Frame-grab route (latest snapshot as canvas background)
- `roi.html` + `roi_draw.js` canvas drawing; ROI-save endpoint persists to `CameraConfig.roi` — UI-06
- conftest now isolates the config store per test

## Task Commits
1. **validate_polygon + frame-grab + ROI page/save** — `feat(03): ROI drawing ...`

## Files Created/Modified
- `src/anpr/capture/roi.py` — validate_polygon (+ exported)
- `src/anpr/api/ui_routes.py` — /ui/roi, /ui/frame/{id}, POST /ui/roi/{id}
- `src/anpr/ui/templates/roi.html`, `src/anpr/ui/static/roi_draw.js`
- `tests/conftest.py` — ANPR_CONFIG_STORE_PATH per test

## Decisions Made
- The drawing background is the latest stored snapshot; a true live-frame grab requires a handle to the running supervisor (documented v1 boundary).

## Deviations from Plan
None.

## Verification Status (⚠ sandbox-limited)
- ✅ **Syntax:** full-tree py_compile clean.
- ✅ **Pure-Python (ran):** validate_polygon (5 cases) + ROI save→store round-trip (crop-compatible shape).
- ⚠️ **UNVERIFIED (needs fastapi/jinja2):** the /ui/roi page, frame-grab serving, and the save route's 200/400/404 paths. Tests written (`test_validate_polygon`, `test_save_roi_route`).

## Issues Encountered
None.

## Next Phase Readiness
- All 8 Phase-3 requirements delivered → with Phases 1–2, all 30 v1 requirements are now implemented. v1 feature-complete (pending full real-env verification + Docker build).

---
*Phase: 03-operations-web-console*
*Completed: 2026-06-21*
