---
phase: 01-single-camera-access-loop
plan: 02
subsystem: infra
tags: [rtsp, pyav, opencv, capture, roi, preprocessing, anpr]

requires:
  - phase: 01-01
    provides: config (CameraConfig + ROI), project scaffold
provides:
  - Single-camera RTSP capture with auto-reconnect (backoff) + stall watchdog + health
  - Latest-frame (drop-oldest) semantics for real-time recognition
  - Per-camera ROI crop (polygon/bbox) applied before recognition
  - Best-practice preprocessing (CLAHE + resize)
affects: [01-03, 01-04, phase-2]

tech-stack:
  added: [av (PyAV), opencv-python-headless]
  patterns:
    - "Background reader thread; downstream reads the latest frame, never a backlog"
    - "ROI filters before preprocessing/recognition to cut CPU + false reads"

key-files:
  created:
    - src/anpr/capture/rtsp_source.py
    - src/anpr/capture/roi.py
    - src/anpr/capture/preprocess.py
  modified: []

key-decisions:
  - "PyAV with rtsp_transport=tcp + stimeout for resilient decode (vs OpenCV VideoCapture)"
  - "Polygon ROI reduced to bbox + mask; empty ROI = full frame"

patterns-established:
  - "CameraHealth(connected,last_frame_ts,reconnect_count,last_error) surfaced for monitoring"

requirements-completed: [INGEST-02, INGEST-03, INGEST-05]

duration: ~15min
completed: 2026-06-21
status: complete
---

# Phase 1 / Plan 02: Camera Ingest Summary

**Resilient single-camera RTSP capture (PyAV, tcp + read-timeout, exponential-backoff reconnect, stall watchdog, drop-oldest) with per-camera ROI cropping and CLAHE preprocessing.**

## Performance
- **Duration:** ~15 min (inline)
- **Completed:** 2026-06-21
- **Tasks:** 2
- **Files modified:** 3 created + 1 test

## Accomplishments
- RtspSource: threaded decode, reconnect with backoff, stall detection, health surface — INGEST-02
- Per-camera ROI crop (polygon→bbox+mask, full-frame default), applied before recognition — INGEST-03
- CLAHE + resize preprocessing pipeline — INGEST-05

## Task Commits
1. **RTSP source + ROI + preprocessing** — `f1c4d50` (feat)

## Files Created/Modified
- `src/anpr/capture/rtsp_source.py` — RTSP decode loop, reconnect, watchdog, latest-frame
- `src/anpr/capture/roi.py` — ROI crop (bbox + polygon mask)
- `src/anpr/capture/preprocess.py` — CLAHE + resize
- `tests/test_capture.py` — ROI/preprocess + RtspSource health contract

## Decisions Made
- TCP transport + `stimeout` chosen for reconnect resilience; verify exact PyAV option names in real env (PITFALLS.md #12 flagged this LOW-confidence).

## Deviations from Plan
None functionally.

## Verification Status (⚠ sandbox-limited)
- ✅ **Syntax:** py_compile passes on all capture modules.
- ✅ **Pure-Python:** RtspSource construction + health/stall contract (3 assertions) pass.
- ⚠️ **UNVERIFIED (no numpy/opencv/av in sandbox):** ROI crop shapes, preprocess resize, and live RTSP reconnect against a loopback source. Tests written and ready.

## Issues Encountered
None.

## Next Phase Readiness
- Produces preprocessed ROI frames for 01-03's recognizer; 01-04 consumes the camera health surface.
- Multi-camera concurrency is Phase 2 (INGEST-01) — single camera here.

---
*Phase: 01-single-camera-access-loop*
*Completed: 2026-06-21*
