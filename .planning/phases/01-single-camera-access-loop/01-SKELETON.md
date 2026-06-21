# Walking Skeleton — ANPR Server (License Plate Recognition)

**Phase:** 1
**Generated:** 2026-06-21

## Capability Proven End-to-End

A single RTSP frame flows through the full stack — captured → recognized (placeholder recognizer in the skeleton, real in 01-03) → matched against an authorized plate with a validity window → logged as an access event with a saved snapshot → and an allow decision fires a controller webhook — all reachable through the token-authenticated API and runnable via one documented `docker compose up` command.

## Architectural Decisions

| Decision | Choice | Rationale |
|---|---|---|
| Language/runtime | Python 3.11 | Dominant CV/ANPR ecosystem; ONNX + OpenCV + FastAPI all first-class (STACK.md) |
| Inference runtime | onnxruntime (CPU) | CPU-only target; per-op thread control to avoid starvation. Versions UNVERIFIED — pin in 01-01 |
| Web framework | FastAPI + Uvicorn | Async, token-auth-friendly, OpenAPI; also serves the Phase 3 lite UI |
| Data layer | SQLite + SQLAlchemy + Alembic | Lightweight embedded DB for portable single-site installs; migrations from day one |
| Frame storage | Files on disk, path+metadata in DB | Never store frames as BLOBs (PITFALLS.md #8) |
| RTSP decode | PyAV (real in 01-02) | Robust reconnection vs raw OpenCV VideoCapture |
| Controller output | HTTP webhook (httpx), off the live path | v1 drives controllers via HTTP only (PROJECT.md decision) |
| Deployment | Docker, debian-slim, multi-arch | Portable artifact; avoid Alpine (musl breaks CV wheels) |
| Directory layout | `src/anpr/<component>/` feature folders | Matches ARCHITECTURE.md component boundaries |

## Stack Touched in Phase 1

- [x] Project scaffold (FastAPI app, build, ruff/black, pytest) — 01-01
- [x] Routing — token-authenticated API routes (upload list, export logs) — 01-01
- [x] Database — real read AND write (authorized plates + access events) — 01-01
- [x] One real end-to-end interaction — frame → recognize → match → log → webhook — 01-01 (stub recognizer/webhook), real in 01-02/01-03/01-04
- [x] Deployment — documented `docker compose up` running the full stack locally — 01-01

## Out of Scope (Deferred to Later Slices)

- Multiple concurrent cameras + CPU concurrency model → Phase 2 (INGEST-01)
- Multi-model ensemble + combination strategy → Phase 2 (RECOG-02/03)
- Dynamic exposure control → Phase 2 (INGEST-04)
- Retention auto-purge, external log upload → Phase 3 (EVENT-03, INTEG-01)
- Web UI (config, log/frame viewer, ROI drawing) → Phase 3 (UI-01..06)
- The recognition skeleton in 01-01 uses a placeholder recognizer; the real detector+OCR lands in 01-03.

## Subsequent Slice Plan

- **01-02:** Real single-camera RTSP ingest (reconnect, stall watchdog), ROI, preprocessing.
- **01-03:** Real recognition core — detection + OCR + RU normalization + grammar gate + confidence/threshold.
- **01-04:** Decision (authorized list + validity + allow/deny/unknown + dedup) + real controller webhook + event logging/snapshots.
- **Phase 2:** Multi-camera scale + ensemble accuracy + exposure control.
- **Phase 3:** Operations (retention, log upload) + lite web console.
