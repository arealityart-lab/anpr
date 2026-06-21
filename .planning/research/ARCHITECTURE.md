# Architecture Research

**Domain:** CPU-only multi-camera ANPR access-control server
**Researched:** 2026-06-21
**Confidence:** MEDIUM (structural claims HIGH; library/version specifics MEDIUM/LOW)

> ⚠️ **Tooling caveat:** Subagents were sandbox-blocked. Structural claims (boundaries, data flow, concurrency, voting) derive directly from requirements + standard streaming-inference design (HIGH). Library/runtime specifics are MEDIUM/LOW — verify on target hardware.

## Standard Architecture

### System Overview

One process per server: an async **supervisor** + **one OS process per camera** + a **shared recognition worker pool**.

```
┌──────────────────────────────────────────────────────────────────┐
│                    SUPERVISOR (async, 1 process)                  │
│  ┌────────┐  ┌──────────┐  ┌───────────┐  ┌──────────────────┐   │
│  │  API   │  │ Lite UI  │  │ Matching/ │  │ Background loops │   │
│  │ (auth) │  │ (HTMX)   │  │ Decision  │  │ retention/upload │   │
│  └────────┘  └──────────┘  └─────┬─────┘  └──────────────────┘   │
│                                  │ persists                       │
├──────────────────────────────────┼───────────────────────────────┤
│              RECOGNITION WORKER POOL (K processes)                 │
│        detector → OCR model(s) → normalize → vote (stateless)     │
├──────────────────────────────────▲───────────────────────────────┤
│  ┌─────────────┐  ┌─────────────┐ │ crops (bounded queue)         │
│  │ Camera 1    │  │ Camera 2    │ ... process-per-camera          │
│  │ capture+    │  │ capture+    │   (RTSP decode, exposure, ROI)  │
│  │ exposure+ROI│  │ exposure+ROI│                                 │
│  └─────────────┘  └─────────────┘                                 │
├──────────────────────────────────────────────────────────────────┤
│   STORAGE: SQLite (plates, events, config) + frames on disk       │
└──────────────────────────────────────────────────────────────────┘
```

### Component Responsibilities

| Component | Responsibility | Typical Implementation |
|-----------|----------------|------------------------|
| Capture | RTSP decode, reconnect, drop-stale frames | Process per camera, PyAV |
| Preprocessing/Exposure | ROI crop, dynamic exposure control, motion gating | OpenCV + ONVIF imaging (if supported) |
| Recognition ensemble | detector + K OCR models + normalize + vote (stateless) | Worker process pool, onnxruntime |
| Matching/Decision | normalize, list+validity check, threshold, debounce | Supervisor (async) |
| Persistence | DB writes + frame storage (ring buffer → disk) | SQLAlchemy + filesystem |
| Controller output | HTTP webhook on allow (timeout+retry) | httpx, fire-and-forget off live path |
| Retention/cleanup | time-based purge of events+frames | APScheduler loop |
| Log uploader | scheduled idempotent/resumable batch push | APScheduler + httpx |
| API (token auth) | upload list, export logs | FastAPI |
| Lite UI | config + log/frame viewer + ROI drawing | Jinja2/HTMX over the API |

## Recommended Project Structure

```
src/anpr/
├── capture/          # RTSP decode, reconnect, exposure, ROI (per-camera process)
├── recognition/      # detector, OCR models, normalization, voting (worker pool)
│   ├── normalize.py  # RU Cyrillic/Latin folding + grammar gate
│   └── ensemble.py   # configurable combination policy
├── decision/         # matching, validity, threshold, debounce
├── persistence/      # models, frame store, retention
├── output/           # controller webhook, log uploader
├── api/              # FastAPI routes + token auth
├── ui/               # Jinja2 templates + HTMX, ROI-draw canvas
├── config/           # pydantic settings (cameras/controllers/token)
└── supervisor.py     # async orchestration + lifecycle
```

### Structure Rationale

- **capture/ as its own process:** I/O + decode isolation, crash-restart per camera.
- **recognition/ stateless:** safe to run in a worker pool sized to cores, not cameras.
- **decision/ separate from recognition:** policy (validity, debounce) evolves independently of models.

## Architectural Patterns

### Pattern 1: Process-per-camera capture, shared inference pool

**What:** Each camera is a process; inference is a separate bounded worker pool.
**When to use:** CPU-bound inference + multiple I/O-bound streams.
**Trade-offs:** More processes/IPC, but isolates crashes and avoids GIL serialization of inference.

### Pattern 2: Bounded queues with drop-oldest backpressure

**What:** Crops flow over bounded queues; when full, drop the oldest frame.
**When to use:** Real-time decisions matter more than processing every frame.
**Trade-offs:** Skips frames under load (acceptable — a later frame of the same car suffices).

### Pattern 3: Confidence-weighted per-character consensus with grammar gate (ensemble)

**What:** Normalize each model's output, validate against RU plate grammar, then combine survivors via a configurable policy.
**When to use:** Multiple recognizers, constrained plate format.
**Trade-offs:** Deterministic + explainable; no learned meta-classifier at v1 (no labeled data).

## Data Flow

### Recognition Flow

```
RTSP frame → exposure/ROI → (bounded queue) → worker pool
   → detector → crop → OCR×K → normalize → grammar gate → vote
   → aggregate plate+confidence → matching (list+validity+threshold)
   → debounce → decision(allow/deny/unknown)
        ├─ persist event + snapshot
        └─ if allow: controller webhook (timeout, off live path)
```

### Key Data Flows

1. **Live decision path:** never blocks on controller HTTP or log upload (strict timeouts, decoupled).
2. **Frame storage:** pass small ROI crops across IPC; persist full snapshots locally from a per-camera ring buffer.
3. **Batch upload:** reads persisted events, pushes idempotently, marks uploaded — purge only after upload.

## Ensemble Combination Strategy (recommended)

**Confidence-weighted per-character consensus + RU-grammar gate:**
1. Normalize each model's string (uppercase; map confusable glyphs to the 12 shared letters А В Е К М Н О Р С Т У Х; strip separators).
2. Validate against RU plate grammar (e.g. `Х999ХХ99` + 2–3-digit region) as a cheap high-precision filter/prior.
3. Combine survivors via a **configurable policy enum**:
   - `confidence_weighted_voting` (default) — per-position vote weighted by per-char confidence.
   - `highest_confidence` — fallback / single-model case.
   - `unanimous` / `majority` — high-precision/high-security gates.
4. Emit aggregate confidence; persist per-model raw outputs.

**Anti-recommendation:** no learned meta-classifier at v1. The normalization + grammar gate dominates raw model quality for constrained plates and should run even with a single model.

## Scaling Considerations

| Scale | Architecture Adjustments |
|-------|--------------------------|
| 1 camera | Single capture process + 1–2 workers; baseline |
| 1–4 cameras (target) | Process-per-camera + 2–3 shared workers on a 4-core box (NOT one worker per camera) |
| >4 cameras / multi-site | Horizontal: more servers, aggregate via log upload; consider Postgres centrally |

### Concurrency Model (CPU-only)

- Pin per-worker inference threads to 1 (`OMP_NUM_THREADS=1`, ONNX intra-op=1); parallelism comes from worker *count* ≈ (physical cores − 1 reserved).
- Decouple capture fps from recognition fps via motion/ROI gating + frame-skip.
- Drop-oldest bounded queues.
- **Reject** pure-async (CPU-bound inference starves cameras) and threads-for-inference (GIL).

## Anti-Patterns

### Anti-Pattern 1: One inference worker per camera

**What people do:** Spawn a recognizer per stream.
**Why it's wrong:** Oversubscribes CPU; all workers slow down.
**Do this instead:** Shared pool sized to cores; cameras feed it via queues.

### Anti-Pattern 2: Blocking the live path on the gate webhook

**What people do:** `await` the controller call inline.
**Why it's wrong:** A slow controller stalls recognition for all cameras.
**Do this instead:** Fire webhook with strict timeout off the decision path; retry async.

## Integration Points

### External Services

| Service | Integration Pattern | Notes |
|---------|---------------------|-------|
| Access-point controller | HTTP webhook/REST (allow only) | Timeout + retry; payload template per controller |
| External log server | Scheduled idempotent batch POST | Resumable; upload before purge |
| Camera (ONVIF) | Imaging service for exposure | Fallback to software tonemap/gamma if unsupported |

### Internal Boundaries

| Boundary | Communication | Notes |
|----------|---------------|-------|
| Capture ↔ recognition pool | Bounded queue (IPC) | Small crops, drop-oldest |
| Recognition ↔ decision | In-process call (supervisor) | Aggregated result |
| Decision ↔ output | Async task | Never blocks live path |

## Suggested Build Order (→ roadmap)

1. Skeleton + config + persistence + token-auth API.
2. Single-camera capture → ROI preprocess → snapshot (defer exposure control).
3. Single-model recognition incl. normalization + grammar gate (baseline before ensemble).
4. Matching/decision + event logging (validity, threshold, debounce).
5. Controller HTTP webhook → **core single-camera access loop live** (earliest core value).
6. Multi-camera + concurrency model (process-per-camera + shared pool, queues, thread pinning, motion gating).
7. Ensemble + configurable voting policy.
8. Dynamic exposure control.
9. Retention/cleanup loop. 10. Scheduled batch log uploader. 11. Lite web UI incl. ROI drawing (thin client; last). 9–11 are parallelizable.

## Sources

- Standard streaming-inference + ANPR architecture practice — HIGH (structural), MEDIUM (libraries)
- ⚠️ Verify on target hardware: per-char confidence exposure from recognizers, worker/thread counts, ONVIF exposure support

---
*Architecture research for: CPU-only multi-camera ANPR server*
*Researched: 2026-06-21*
