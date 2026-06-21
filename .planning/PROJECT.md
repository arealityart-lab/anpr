# ANPR Server (License Plate Recognition)

## What This Is

A CPU-efficient, portable server that recognizes Russian license plates from live camera video and drives gate/barrier access control. It ingests RTSP camera streams, runs an orchestrated ensemble of recognition models for higher accuracy, logs every access event with snapshot frames, and opens access-point controllers in real time for authorized vehicles. It is operated through a lite web console and a token-authenticated API.

## Core Value

Accurately recognize Russian license plates from live camera streams on commodity CPU hardware and reliably grant/deny access in real time.

## Requirements

### Validated

<!-- Shipped and confirmed valuable. -->

(None yet — ship to validate)

### Active

<!-- Current scope. Building toward these. Hypotheses until shipped. -->

- [ ] Ingest 1–4 RTSP camera streams concurrently on a single server
- [ ] Recognize Russian license plates from the video stream
- [ ] Orchestrate multiple recognition libraries/models as a configurable ensemble (one or several) to improve accuracy
- [ ] Configurable ensemble combination strategy (to be selected from research)
- [ ] Per-camera recognition zone (ROI) defined on a frame
- [ ] Dynamic camera exposure control to counter headlight overexposure
- [ ] Best-practice camera handling and video preprocessing
- [ ] Run efficiently CPU-only; portable / containerized deployment
- [ ] Lightweight local database of authorized plates with validity periods
- [ ] Access-event logging
- [ ] Save snapshot frames per recognition
- [ ] Time-based retention with auto-purge (default 30 days, configurable) for logs and frames
- [ ] On authorized + in-validity match, fire a real-time HTTP webhook/REST call to an access-point controller to open the gate
- [ ] Periodically upload logs to an external server (scheduled batch)
- [ ] Token-authenticated API to upload the authorized-plate list
- [ ] Token-authenticated API to export event logs
- [ ] Lite web UI: configure cameras, access-point controllers, and API token
- [ ] Lite web UI: view live recognition logs and saved frames
- [ ] Lite web UI: draw the recognition zone on a camera frame

### Out of Scope

<!-- Explicit boundaries. Includes reasoning to prevent re-adding. -->

- Full admin UI with dashboards and user roles — v1 is a lite operator console only
- MQTT and relay/GPIO controller outputs — v1 drives controllers via HTTP webhook/REST only; other adapters deferred
- Real-time per-event push to external systems — v1 uses scheduled batch log upload instead
- GPU acceleration — target is CPU-only commodity hardware
- Non-Russian plate formats — v1 is focused on Russian plates

## Context

- Greenfield project; no existing code.
- Recognition uses current/latest ANPR libraries and models; the specific stack and ensemble strategy will be determined by research.
- Cameras are IP cameras delivered over RTSP. Headlight overexposure at night is a known image-quality problem to solve via exposure control and preprocessing.
- Deployment is portable/containerized so the same image runs on either an on-prem Linux box or an edge device.
- Each server instance handles a small site (1–4 cameras); central aggregation happens by uploading logs to an external server.

## Constraints

- **Tech stack**: CPU-only — no GPU dependency — Must run on commodity hardware
- **Deployment**: Portable / containerized — Same artifact runs on-prem or edge
- **Performance**: Efficient with up to 4 concurrent RTSP streams on CPU — Real-time controller response required
- **Domain**: Russian license plate formats — Recognition tuned for these
- **Storage**: Lightweight local DB + local frame storage — Suited to small, portable installs
- **Security**: Token-authenticated API — Protects plate list and log access

## Key Decisions

<!-- Decisions that constrain future work. Add throughout project lifecycle. -->

| Decision | Rationale | Outcome |
|----------|-----------|---------|
| Multi-model orchestrated ensemble, configurable (1 or many) | Higher recognition accuracy than a single model; flexible per deployment | — Pending |
| Ensemble combination strategy deferred to research | Want best-practice ANPR approach, not a guess | ✓ Confidence-weighted voting (default) + grammar gate, implemented in Phase 2 |
| Recognition models: open-image-models YOLOv9-t detector + fast-plate-ocr CCT-XS-v2 "global" OCR, via fast-alpr (ONNX, CPU) | Tiny + ONNX-native + maintained; global model trained on ~500k Russian plates and emits Latin matching normalize(); nomeroff-net / EtokonE LPRNet as RU-specific ensemble members | ✓ Selected & wired 2026-06-21 (verify accuracy on labeled RU set) |
| Access-point controllers driven via HTTP webhook/REST only (v1) | Cleanest for portable/containerized deployments; avoids host hardware coupling | — Pending |
| Scale target 1–4 cameras per server | Small per-site footprint; central rollup via log upload | — Pending |
| Time-based retention, default 30 days (configurable) | Bounds disk use of logs/frames on portable boxes | — Pending |
| Lite web console (not full admin UI) for v1 | Cover config + monitoring without large UI scope | — Pending |
| Real-time controller open + periodic batch log upload | Fast access decisions locally; eventual central aggregation | — Pending |

## Evolution

This document evolves at phase transitions and milestone boundaries.

**After each phase transition** (via `/gsd-transition`):
1. Requirements invalidated? → Move to Out of Scope with reason
2. Requirements validated? → Move to Validated with phase reference
3. New requirements emerged? → Add to Active
4. Decisions to log? → Add to Key Decisions
5. "What This Is" still accurate? → Update if drifted

**After each milestone** (via `/gsd-complete-milestone`):
1. Full review of all sections
2. Core Value check — still the right priority?
3. Audit Out of Scope — reasons still valid?
4. Update Context with current state

---
*Last updated: 2026-06-21 after initialization*
