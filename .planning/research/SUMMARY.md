# Project Research Summary

**Project:** ANPR Server (License Plate Recognition)
**Domain:** CPU-only multi-camera ANPR access-control server (Russian plates)
**Researched:** 2026-06-21
**Confidence:** MEDIUM

> ⚠️ **Tooling caveat:** Research subagents were sandbox-blocked (no WebSearch/WebFetch/Write). This summary and the underlying STACK/FEATURES/ARCHITECTURE/PITFALLS docs were authored by the orchestrator from the agents' returned drafts + domain knowledge. **All library versions are UNVERIFIED — pin against live PyPI in Phase 1.** Structural/architectural findings are high-confidence; library/version specifics are MEDIUM/LOW.

## Executive Summary

This is a portable, CPU-only ANPR access-control server: it pulls 1–4 RTSP camera streams, recognizes Russian license plates with an orchestrated ensemble of lightweight ONNX models, matches reads against an authorized list with validity windows, and opens a gate via an HTTP webhook — while logging every event with a snapshot frame and shipping logs to an external server. Experts in this space build the recognition core as a **stateless detector → OCR → normalization → grammar-gate → vote** pipeline, and crucially treat **normalization and a Russian-plate grammar gate as the dominant accuracy lever** (often more impactful than raw model quality on constrained plates).

The recommended approach is a single Python process acting as an async **supervisor** (API, UI, matching, persistence, background loops), **one OS process per camera** for RTSP capture/exposure/ROI, and a **shared inference worker pool** sized to CPU cores (not one-per-camera). Communication is over bounded, drop-oldest queues so real-time gate decisions never stall behind frame processing, the controller webhook, or log upload.

The biggest risks are operational, not algorithmic: RTSP streams dying without reconnect, CPU saturation from over-parallel inference, duplicate gate opens from un-deduped reads, retention purging un-uploaded events (data loss), and false-accepts in access control. Each maps cleanly to a phase below.

## Key Findings

### Recommended Stack

Python + ONNX-based recognition on CPU, served by FastAPI, persisted in SQLite, packaged as a multi-arch Docker image. Frames live on disk (never as DB BLOBs).

**Core technologies:**
- Python 3.11 + onnxruntime (CPU): recognition runtime — fast on CPU, per-op thread control
- fast-plate-ocr + open-image-models detector: lightweight ONNX plate detect+OCR, RU-capable
- FastAPI + Uvicorn + Jinja2/HTMX: token API + lite server-rendered UI (no SPA build)
- SQLite + SQLAlchemy + Alembic: lightweight local store + migrations
- PyAV + opencv-python-headless: robust RTSP decode + preprocessing
- Docker (debian-slim, multi-arch): portable artifact (avoid Alpine, avoid onnxruntime-gpu)

*(All versions UNVERIFIED — pin in Phase 1.)*

### Expected Features

**Must have (table stakes):**
- RTSP ingest (1–4) with reconnect + per-camera health
- Detection + OCR + RU normalization + grammar gate
- Authorized list with validity windows; allow/deny/**unknown** decision
- Per-camera ROI; dedup/debounce; sub-second controller webhook
- Event logging + snapshots + time-based retention (default 30d)
- Token API (upload list, export logs); lite UI (config + log/frame viewer + ROI draw)

**Should have (competitive):**
- Configurable 1..N multi-model ensemble
- Dynamic exposure control for headlight overexposure
- CPU-only portable single artifact; tunable accept threshold; idempotent batch log upload

**Defer (v2+):**
- Extra controller adapters (MQTT/relay/GPIO), real-time per-event push, multi-country plates, vehicle attribute recognition

### Architecture Approach

Async supervisor + process-per-camera + shared inference pool, bounded drop-oldest queues, live decision path decoupled from webhook/upload. Ensemble = **confidence-weighted per-character consensus with RU-grammar gate**, combination strategy a configurable policy enum (`confidence_weighted_voting` default, `highest_confidence`, `unanimous`/`majority`).

**Major components:**
1. Capture (per-camera) — RTSP decode, reconnect, exposure, ROI
2. Recognition pool — detector + OCR + normalize + vote (stateless)
3. Matching/decision — list + validity + threshold + debounce
4. Persistence + retention — DB + disk frames + purge
5. Output — controller webhook + scheduled idempotent log uploader
6. API + lite UI

### Critical Pitfalls

1. **RTSP death without reconnect** — per-camera reconnect + stall watchdog
2. **CPU saturation** — shared pool sized to cores, pin threads to 1, motion/ROI gating
3. **Duplicate gate opens** — dedup/debounce before webhook + logging
4. **Retention purges un-uploaded events** — upload-before-purge ordering by design
5. **False-accept in access control** — tunable threshold + grammar gate + min-confidence for allow

## Implications for Roadmap

Granularity is **coarse** (config) and mode is **vertical MVP** — favor a small number of broad phases, with the earliest delivering a working single-camera access loop (core value).

### Phase 1: Foundation & Recognition Core (single-camera access loop)
**Rationale:** Everything depends on skeleton + config + persistence + auth; deliver core value (a gate opening for a known plate) as early as possible.
**Delivers:** App skeleton, config, SQLite + models, token API, single-camera RTSP ingest + reconnect, ROI, single-model detection+OCR + RU normalization + grammar gate, matching + validity + dedup, controller HTTP webhook, event logging + snapshots.
**Addresses:** All P1 table-stakes for one camera.
**Avoids:** RTSP death, duplicate opens, validity/timezone bugs, RU homoglyph mismatch, token security.

### Phase 2: Multi-Camera Scale & Accuracy (concurrency + ensemble + exposure)
**Rationale:** Once the single-camera loop works, scale to 1–4 cameras on CPU and raise accuracy.
**Delivers:** Process-per-camera + shared worker pool, bounded queues, thread pinning, motion gating; configurable multi-model ensemble + voting policy; dynamic exposure control.
**Uses:** onnxruntime thread controls, OpenVINO/YOLO-ONNX optional ensemble members.
**Avoids:** CPU saturation, false-accept/reject, exposure oscillation.

### Phase 3: Operations & Console (retention, upload, lite UI)
**Rationale:** Make it operable and survivable on a portable box.
**Delivers:** Time-based retention/cleanup with upload-safe ordering, scheduled idempotent batch log upload to external server, lite web UI (config cameras/controllers/token, view logs + frames, draw ROI on a frame).
**Avoids:** Disk growth, purge-before-upload data loss, upload backpressure.

### Phase Ordering Rationale

- Build order is dependency-driven: skeleton/auth/persistence first, single-model baseline before ensemble, single-camera before multi-camera concurrency.
- Core value (gate opens for authorized plate) lands in Phase 1, not at the end.
- Retention + log-upload share the upload-before-purge correctness constraint and sit together in Phase 3; UI is a thin client over already-built APIs, so it comes last.

### Research Flags

Phases likely needing deeper research/spike during planning:
- **Phase 1:** Russian plate normalization — exact GOST grammar + Cyrillic/Latin homoglyph set (verify); confirm recognizer libs expose per-character confidence.
- **Phase 2:** Ensemble combination strategy — spike voting policies on a real RU plate set; benchmark worker/thread counts on target hardware; confirm ONVIF exposure support per camera.

Phases with standard patterns:
- **Phase 3:** retention, scheduled upload, server-rendered UI are well-trodden.

## Confidence Assessment

| Area | Confidence | Notes |
|------|------------|-------|
| Stack | MEDIUM | Choices sound; versions UNVERIFIED, pin in Phase 1 |
| Features | MEDIUM | Strong domain basis; competitor specifics unverified |
| Architecture | HIGH | Derives from requirements + standard streaming-inference design |
| Pitfalls | MEDIUM | Domain-grounded; a few items (GOST grammar, RTSP flags) need verification |

**Overall confidence:** MEDIUM

### Gaps to Address

- **Library versions:** pin against live PyPI/GitHub in Phase 1 before locking the stack.
- **RU plate grammar + homoglyph list:** verify exact GOST format during Phase 1 normalization work.
- **Per-character confidence availability:** confirm chosen recognizers expose it; else fall back to `highest_confidence`/`unanimous`.
- **Log export schema / controller payload conventions:** confirm with the integrator/target controllers during planning.
- **ONVIF exposure support:** verify on target cameras; software tonemap fallback otherwise.

## Sources

### Secondary (MEDIUM confidence)
- ANPR/access-control domain knowledge (Plate Recognizer, Frigate, fast-plate-ocr ecosystem, commercial LPR + gate controllers)
- Standard streaming-inference architecture practice

### Tertiary (LOW confidence)
- All specific version numbers (no live verification this run)
- Exact RU/GOST plate grammar + homoglyph set, RTSP/FFmpeg timeout flags

---
*Research completed: 2026-06-21*
*Ready for roadmap: yes*
