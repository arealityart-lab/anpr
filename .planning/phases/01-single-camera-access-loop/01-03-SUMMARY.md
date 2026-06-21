---
phase: 01-single-camera-access-loop
plan: 03
subsystem: recognition
tags: [onnxruntime, ocr, detection, ctc, russian-plates, normalization, anpr]

requires:
  - phase: 01-01
    provides: normalize() + grammar gate, config (model paths, threshold, threads)
  - phase: 01-02
    provides: preprocessed ROI frames
provides:
  - ONNX plate detector (CPU, threads pinned to 1)
  - ONNX plate OCR with CTC greedy decode + aggregate/per-char confidence
  - Recognizer wiring detect→OCR→normalize→grammar gate→accept threshold
affects: [01-04, phase-2]

tech-stack:
  added: [onnxruntime]
  patterns:
    - "Single canonical normalize()+grammar gate dominates accuracy; runs even with one model"
    - "onnx intra/inter-op threads pinned to 1 (worker-count parallelism in Phase 2)"
    - "RecognitionResult carries confidence + valid_grammar + accepted for the matcher"

key-files:
  created:
    - src/anpr/recognition/detector.py
    - src/anpr/recognition/ocr.py
    - src/anpr/recognition/recognizer.py
  modified: []

key-decisions:
  - "CTC greedy decode with blank+digits+12 RU letters alphabet; adapt to chosen model I/O in real env"
  - "Recognizer exposes per-char confidences to enable Phase 2 confidence-weighted ensemble voting"

patterns-established:
  - "Model glue (pre/post-process) isolated per model; weights provided via config paths"

requirements-completed: [RECOG-01, RECOG-04, RECOG-05]

duration: ~18min
completed: 2026-06-21
status: complete
---

# Phase 1 / Plan 03: Recognition Core Summary

**CPU ONNX detect→OCR pipeline with RU Cyrillic/Latin normalization, GOST grammar gate, and a tunable accept threshold, replacing the skeleton placeholder.**

## Performance
- **Duration:** ~18 min (inline)
- **Completed:** 2026-06-21
- **Tasks:** 2 (Task 1 normalize+grammar landed in 01-01 as the shared module)
- **Files modified:** 3 created + 1 test + fixtures dir

## Accomplishments
- PlateDetector: ONNX inference, threads pinned to 1, box post-processing — RECOG-01
- PlateOcr: ONNX OCR + CTC greedy decode, aggregate + per-char confidence — RECOG-05
- Recognizer: detect→OCR→normalize→grammar gate→threshold → RecognitionResult — RECOG-04
- Reused the single canonical normalize() shared with the API (no second implementation)

## Task Commits
1. **Detector + OCR + Recognizer** — committed in this plan's feat commit (see git log `feat(01): recognition core`)

## Files Created/Modified
- `src/anpr/recognition/detector.py` — ONNX plate detector + box decode
- `src/anpr/recognition/ocr.py` — ONNX OCR + CTC greedy decode + confidence
- `src/anpr/recognition/recognizer.py` — pipeline + accept rule
- `tests/test_recognition.py`, `tests/fixtures/plates/README.md`

## Decisions Made
- Per-char confidence surfaced so Phase 2 can do confidence-weighted voting; fallback to highest_confidence/unanimous if a chosen model lacks it.
- Model pre/post-processing matches common conventions (640² detector input, 128×32 OCR) — adapt to the actual chosen models in a real env.

## Deviations from Plan
None functionally. normalize()/grammar gate (plan Task 1) was implemented in 01-01 as the shared module and is reused here.

## Verification Status (⚠ sandbox-limited)
- ✅ **Syntax:** py_compile passes on detector/ocr/recognizer.
- ✅ **Pure-Python:** recognizer accept-rule + shared-normalization (3 assertions) pass; full normalize suite green (5/5).
- ⚠️ **UNVERIFIED (no onnxruntime/models/images in sandbox):** detector/OCR inference, CTC decode against real logits, and recognition on plate fixtures. Tests + fixtures contract written; add models + sample images in real env.

## Issues Encountered
None.

## Next Phase Readiness
- 01-04 consumes RecognitionResult (normalized_plate, confidence, accepted) for the access decision.
- Real-env follow-ups: pin model sources/versions + checksums; confirm per-char confidence availability; verify exact GOST grammar.

---
*Phase: 01-single-camera-access-loop*
*Completed: 2026-06-21*
