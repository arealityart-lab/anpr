# Milestone v1.0: ANPR Server (License Plate Recognition)

## Summary

**Goal:** Ship a CPU-only, portable ANPR access-control server for Russian license plates.
**Status:** Feature-complete — all 30 v1 requirements implemented · real-env `pytest` = 48 passed, 1 skipped, 0 failed.

A containerized Python/FastAPI server that ingests 1–4 RTSP cameras, recognizes Russian plates with an orchestrated ONNX ensemble (open-image-models YOLOv9 detector + fast-plate-ocr CCT OCR) behind a normalization + GOST-grammar gate, decides allow/deny/unknown against an authorized list with validity windows and dedup, opens the gate via an HTTP webhook, logs every event with a snapshot, auto-purges old data (upload-before-purge safe), ships logs to an external server, and is operated through a lite web console (cameras/controllers/token, log + frame viewer, draw-ROI-on-frame) behind a token API.

## Changes

### Phase 1 — Single-Camera Access Loop (4 plans)
CPU container + SQLite/Alembic data layer + token API; RTSP ingest with reconnect/stall-watchdog, ROI, preprocessing; ONNX detect→OCR→RU-normalize→grammar-gate→threshold; matcher (UTC validity, allow/deny/unknown), debounce, controller webhook (timeout/retry/SSRF-allowlist), event logging + snapshots.
**Key files:** `src/anpr/{config,persistence,recognition,api,decision,output,pipeline,capture}/`

### Phase 2 — Multi-Camera Scale & Ensemble Accuracy (3 plans)
Shared CPU recognition worker pool (bounded drop-oldest) + supervisor for ≤4 isolated cameras; configurable 1..N ensemble with 4 combination strategies; damped dynamic exposure control (ONVIF + software tonemap fallback).
**Key files:** `src/anpr/recognition/{worker_pool,ensemble}.py`, `src/anpr/pipeline/supervisor.py`, `src/anpr/capture/exposure.py`

### Phase 3 — Operations & Web Console (3 plans)
Time-based retention (upload-before-purge) + idempotent/resumable log uploader on a stdlib scheduler; lite HTMX web console (config + event/snapshot viewer, traversal-safe); canvas ROI drawing persisting `CameraConfig.roi`.
**Key files:** `src/anpr/{retention,scheduler,store}.py`, `src/anpr/output/log_uploader.py`, `src/anpr/api/ui_routes.py`, `src/anpr/ui/`

## Requirements Addressed

All 30 v1 requirements (see `.planning/REQUIREMENTS.md`): INGEST-01..05, RECOG-01..05, ACCESS-01..04, EVENT-01..04, INTEG-01, API-01..03, UI-01..06, DEPLOY-01..02.

## Verification

- [x] Automated tests: **48 passed, 1 skipped, 0 failed** (`pytest`, Python 3.13)
- [ ] `test_recognize_on_fixtures` skipped — needs ONNX models + RU plate fixtures
- [ ] `docker compose build` — not yet run
- ⚠️ GSD `gsd-verifier` was disabled in config; the above is direct pytest evidence. Run `/gsd-verify-work` for a formal UAT record if required.

## Key Decisions

- Recognition: open-image-models YOLOv9-t + fast-plate-ocr CCT-XS-v2 "global" (via fast-alpr, ONNX/CPU); global model covers RU plates and emits Latin matching `normalize()`. nomeroff-net/EtokonE as RU-specific ensemble members.
- Ensemble: confidence-weighted per-character voting + grammar gate (default).
- Controllers via HTTP webhook only (v1); stdlib scheduler (no APScheduler); frames on disk (never DB BLOBs).
- v1 boundaries (→ v2): live config hot-reload (console edits apply on restart), live-frame ROI grab (uses latest snapshot), MQTT/relay adapters, real-time event push.

## User Stories & Acceptance Criteria

- As a gate operator, an authorized in-validity plate opens the barrier in real time, and unknown/expired plates do not — verified by `test_e2e_access_loop`.
- As a site admin, I upload the plate list and export logs over a token-authenticated API — verified by `test_api`.
- As an operator, I manage cameras/controllers/token and draw the recognition zone in a browser — verified by `test_ui`.

## Risks & Dependencies

- Recognition accuracy on real RU plates is unmeasured until models + fixtures are added (skipped test).
- New deps: `fast-alpr[onnx]`, `jinja2`, `python-multipart` — pin exact versions in a real env.
- Container not yet built/smoke-tested (`docker compose build`).

## Success Metrics & Release Criteria

- Release when: full `pytest` green (incl. un-skipped recognition test), `docker compose build` succeeds + smoke run opens a gate for a known plate, and ensemble accuracy measured on a labeled RU set.

🤖 Generated with [Claude Code](https://claude.com/claude-code)
