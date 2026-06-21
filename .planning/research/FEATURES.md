# Feature Research

**Domain:** ANPR / gate access-control server (Russian plates, CPU-only)
**Researched:** 2026-06-21
**Confidence:** MEDIUM

> ⚠️ **Tooling caveat:** Subagents were sandbox-blocked (no live competitor verification). Findings derive from established ANPR/access-control domain knowledge (Hikvision/Dahua LPR, Nedap, Survision, Vaxtor/Adaptive Recognition, Plate Recognizer, OpenALPR, Frigate, gate controllers like Paxton/Nortech).

## Feature Landscape

### Table Stakes (Users Expect These)

| Feature | Why Expected | Complexity | Notes |
|---------|--------------|------------|-------|
| RTSP ingest of 1–4 cams w/ auto-reconnect + per-cam health | A camera server that drops streams is unusable | MEDIUM | Reconnect + stalled-stream detection are part of "ingest", not extra |
| Plate detection + OCR with Russian normalization | Core function; RU plates use 12 Cyrillic letters that look like Latin | HIGH | Cyrillic↔Latin lookalike folding (А В Е К М Н О Р С Т У Х) |
| Three-way decision: allow / deny / **unknown** | Access control needs "not on list" as a real state | LOW | Unknown ≠ deny for logging/alerting |
| Authorized list with valid-from/valid-to windows | Validity periods were an explicit requirement | LOW | Evaluate at event time, timezone-correct |
| Sub-second real-time controller trigger (HTTP webhook) | Gate must open while the car is there | MEDIUM | Strict timeout; never block the recognition path |
| Per-camera ROI | Avoid reading adjacent lanes / parked cars | MEDIUM | Also cuts CPU (filter before OCR) |
| Dedup / debounce of repeated reads | Duplicate gate opens are unacceptable | MEDIUM | Per-plate, per-camera time window |
| Access-event logging (ts/plate/camera/decision/confidence) | Audit trail is the point of logs | LOW | — |
| Snapshot frame per event | Operators need visual proof | MEDIUM | Store on disk, path in DB |
| Time-based auto-purge (default 30d) | Bounded disk on portable boxes | LOW | Must not purge un-uploaded events |
| Token-authenticated API (upload list, export logs) | Stated requirement | LOW | Bearer token; protect both endpoints |
| Lite UI: config cameras/controllers/token + view logs/frames | Stated requirement | MEDIUM | Server-rendered, minimal |

### Differentiators (Competitive Advantage)

| Feature | Value Proposition | Complexity | Notes |
|---------|-------------------|------------|-------|
| Configurable 1..N multi-model ensemble | Higher accuracy on RU plates at night/angle | HIGH | Core differentiator; combination strategy = research/spike |
| Dynamic exposure control for headlight overexposure | Reads plates other systems lose to glare | HIGH | Depends on camera ONVIF imaging support |
| CPU-only portable single artifact | Most strong ANPR is GPU/cloud | MEDIUM | Deployment differentiator |
| Per-read confidence + tunable accept threshold | Operators tune false-accept vs reject | LOW | Surfaces ensemble confidence |
| Visual ROI drawing on a real frame | Easy setup vs config files | MEDIUM | UI canvas over a live snapshot |
| Idempotent/resumable batch log upload | Survives network outages without data loss | MEDIUM | Pairs with retention ordering constraint |
| Per-direction (entry/exit) camera labeling | Cleaner access logs | LOW | Metadata on camera |

### Anti-Features (Commonly Requested, Often Problematic)

| Feature | Why Requested | Why Problematic | Alternative |
|---------|---------------|-----------------|-------------|
| Full admin UI with RBAC/dashboards | "Looks professional" | Huge scope; not core value | Lite single-operator console (v1) |
| MQTT / relay / GPIO / Wiegand outputs | Integrate with any gate | Multiplies adapters + hardware coupling | HTTP webhook only (v1); add adapters later |
| Real-time per-event push to externals | "We want it live" | Backpressure/complexity | Scheduled batch upload (v1) |
| GPU acceleration | "Faster" | Breaks CPU-only portability | CPU inference + thread tuning |
| Multi-country plate grammar | "Future-proof" | Dilutes RU accuracy tuning | RU-only grammar gate (v1) |
| Make/model/color/speed recognition | "Nice extra" | Separate models, CPU cost | Out of scope |
| Continuous NVR recording | "Keep all video" | Storage explosion | Event snapshots only |
| Manual gate-open button in UI | "Convenient" | Physical-security + auth scope creep | Out of scope for v1 |

## Feature Dependencies

```
RTSP ingest
    └──requires──> ROI/preprocess
                       └──requires──> detection + OCR
                                          └──requires──> RU normalization
                                                             └──requires──> matching (list + validity)
                                                                                └──requires──> dedup/debounce
                                                                                                   └──requires──> controller webhook + logging

batch log upload ──must-precede──> retention purge   (correctness)
ROI ──filters-before──> OCR                            (CPU + accuracy)
ensemble ──enhances──> detection + OCR
```

### Dependency Notes

- **Normalization must precede matching AND dedup:** inconsistent normalization silently breaks both.
- **Dedup must precede webhook + logging:** prevents duplicate gate opens and log spam.
- **Batch upload must precede retention purge for an event:** otherwise auto-purge can delete un-uploaded events. This is a correctness constraint to design into retention from day one.
- **ROI filters before OCR:** cuts CPU and false reads — matters on CPU-only.

## MVP Definition

### Launch With (v1)

- [ ] RTSP ingest (1 cam) + reconnect — without ingest there is nothing
- [ ] Detection + OCR + RU normalization + grammar gate — core recognition
- [ ] Authorized list + validity + allow/deny/unknown — the access decision
- [ ] Dedup/debounce — prevents duplicate opens
- [ ] Controller HTTP webhook — delivers the core value (gate opens)
- [ ] Event logging + snapshots + retention — audit + bounded disk
- [ ] Token API (upload list, export logs) — stated requirement
- [ ] Lite UI (config + log/frame viewer + ROI drawing) — stated requirement

### Add After Validation (v1.x)

- [ ] Multi-camera (2–4) + concurrency model — once single-camera loop is proven
- [ ] Configurable multi-model ensemble — after single-model baseline works
- [ ] Dynamic exposure control — after recognition feedback exists to tune it
- [ ] Idempotent batch log upload to external server — after logging is stable

### Future Consideration (v2+)

- [ ] Additional controller adapters (MQTT/relay) — when a deployment needs them
- [ ] Real-time event push — if an integrator requires it

## Feature Prioritization Matrix

| Feature | User Value | Implementation Cost | Priority |
|---------|------------|---------------------|----------|
| RTSP ingest + reconnect | HIGH | MEDIUM | P1 |
| Recognition + RU normalization | HIGH | HIGH | P1 |
| Matching + validity + decision | HIGH | LOW | P1 |
| Dedup/debounce | HIGH | MEDIUM | P1 |
| Controller webhook | HIGH | MEDIUM | P1 |
| Logging + snapshots + retention | HIGH | MEDIUM | P1 |
| Token API | HIGH | LOW | P1 |
| Lite UI + ROI drawing | HIGH | MEDIUM | P1 |
| Multi-camera concurrency | HIGH | HIGH | P2 |
| Ensemble | MEDIUM | HIGH | P2 |
| Exposure control | MEDIUM | HIGH | P2 |
| Batch log upload | MEDIUM | MEDIUM | P2 |

## Competitor Feature Analysis

| Feature | Typical Commercial ANPR | Frigate/OSS | Our Approach |
|---------|-------------------------|-------------|--------------|
| Recognition | GPU/cloud, multi-country | Single model, GPU-leaning | CPU ensemble, RU-tuned |
| Access control | Built-in relay/Wiegand | DIY automations | HTTP webhook to controller |
| ROI setup | Vendor UI | Config file | Visual draw-on-frame |
| Retention | Configurable | Configurable | Time-based, upload-safe purge |

## Sources

- ANPR/access-control domain knowledge (commercial + OSS) — MEDIUM confidence
- ⚠️ No live competitor verification this run — verify export formats, controller payload conventions, and anti-passback expectations during planning

---
*Feature research for: ANPR access-control server (Russian plates)*
*Researched: 2026-06-21*
