---
phase: 02-multi-camera-scale-ensemble-accuracy
plan: 02
subsystem: recognition
tags: [ensemble, voting, onnxruntime, russian-plates, anpr]

requires:
  - phase: 01-single-camera-access-loop
    provides: Recognizer, RecognitionResult, normalize()+grammar gate, PlateOcr per-char confidence
  - phase: 02-multi-camera-scale-ensemble-accuracy
    provides: ensemble config (model_paths, strategy)
provides:
  - Pure combine() merging N RecognitionResults via 4 strategies + grammar gate
  - EnsembleRecognizer (1..N members) with the shared recognize() interface
  - build_recognizer(settings) factory: single-model parity vs ensemble
affects: [02-01, phase-3]

tech-stack:
  added: []
  patterns:
    - "combine() is pure (RecognitionResults in/out) — strategy compared as string so it's testable without config/onnx"
    - "Single configured model => plain Recognizer (no regression); N => EnsembleRecognizer"

key-files:
  created:
    - src/anpr/recognition/ensemble.py
  modified:
    - src/anpr/recognition/recognizer.py

key-decisions:
  - "confidence_weighted_voting does per-position weighted vote over the modal-length candidates (recovers correct plate when each model misses a different char)"
  - "unanimous never accepts on disagreement (high-precision gate for high-security sites)"
  - "consensus is always RU-normalized + grammar-gated before acceptance"

patterns-established:
  - "Ensemble is a drop-in for recognize(); worker pool / decision engine unchanged"

requirements-completed: [RECOG-02, RECOG-03]

duration: ~18min
completed: 2026-06-21
status: complete
---

# Phase 2 / Plan 02: Configurable Ensemble Summary

**Configurable 1..N model ensemble with four selectable combination strategies (confidence-weighted voting default, highest-confidence, unanimous, majority), grammar-gated consensus, and a factory that keeps single-model behavior identical to Phase 1.**

## Performance
- **Duration:** ~18 min (inline)
- **Completed:** 2026-06-21
- **Tasks:** 2
- **Files modified:** 1 created + 1 modified + 1 test

## Accomplishments
- Pure `combine()` over RecognitionResults: 4 strategies + RU normalization/grammar gate — RECOG-03
- `EnsembleRecognizer` running N members behind the shared recognize() interface — RECOG-02
- `build_recognizer(settings)` factory: single-model = Phase 1 parity, N = ensemble (pool/engine unchanged)

## Task Commits
1. **combine() strategies + EnsembleRecognizer + factory** — `feat(02): configurable ensemble ...`

## Files Created/Modified
- `src/anpr/recognition/ensemble.py` — combine() + EnsembleRecognizer
- `src/anpr/recognition/recognizer.py` — build_recognizer() factory
- `tests/test_ensemble.py`

## Decisions Made
- Strategy compared as a string value so the module imports without the pydantic config and combine() is fully unit-testable in isolation.
- Weighted voting operates per-position over modal-length candidates — recovers the correct plate when models disagree on different characters.

## Deviations from Plan
None. (Per-position weighting uses each model's aggregate confidence as the weight; per-character confidences from PlateOcr remain available for a future refinement.)

## Verification Status (⚠ sandbox-limited)
- ✅ **Syntax:** py_compile on ensemble/recognizer/test_ensemble.
- ✅ **Pure-Python (ran):** all four strategies + weighted-voting recovery + grammar-gate rejection — 7 assertions pass.
- ⚠️ **UNVERIFIED (needs onnxruntime + models):** member recognition + the single-vs-ensemble factory wiring against real models; accuracy delta vs single-model baseline on a reference set.

## Issues Encountered
None.

## Next Phase Readiness
- The pool's recognizer_factory can now be `build_recognizer` to run the ensemble across cameras.
- Real-env: pin + checksum each ensemble model; measure accuracy uplift on a labeled RU set.

---
*Phase: 02-multi-camera-scale-ensemble-accuracy*
*Completed: 2026-06-21*
