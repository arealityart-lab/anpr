# Roadmap: ANPR Server (License Plate Recognition)

## Overview

A vertical-MVP build. Phase 1 stands up the full single-camera access loop — recognize a Russian plate, decide allow/deny/unknown against an authorized list with validity, open the gate via webhook, and log the event with a snapshot — all CPU-only in a portable container behind a token API. Phase 2 scales to 1–4 concurrent cameras and raises accuracy with a configurable model ensemble and dynamic exposure control. Phase 3 makes it operable: retention, external log upload, and the lite web console (config, log/frame viewing, ROI drawing).

## Phases

- [ ] **Phase 1: Single-Camera Access Loop** - Recognize, decide, open the gate, and log — end to end on one camera
- [ ] **Phase 2: Multi-Camera Scale & Ensemble Accuracy** - 1–4 concurrent cameras, configurable ensemble, exposure control
- [ ] **Phase 3: Operations & Web Console** - Retention, external log upload, and the lite operator UI

## Phase Details

### Phase 1: Single-Camera Access Loop
**Goal**: Deliver a working end-to-end access loop on a single camera — a Russian plate in the recognition zone is recognized, matched against an authorized list with validity windows, opens the gate via a real-time HTTP webhook when allowed, and is logged with a snapshot frame — running CPU-only in a portable container behind a token-authenticated API.
**Mode:** mvp
**Depends on**: Nothing (first phase)
**Requirements**: DEPLOY-01, DEPLOY-02, EVENT-04, API-01, API-02, API-03, INGEST-02, INGEST-03, INGEST-05, RECOG-01, RECOG-04, RECOG-05, ACCESS-01, ACCESS-02, ACCESS-03, ACCESS-04, EVENT-01, EVENT-02
**Success Criteria** (what must be TRUE):
  1. A live RTSP camera stream is processed and Russian plates within the configured recognition zone are read with a confidence score.
  2. A read matching an authorized, in-validity plate fires a real-time HTTP webhook to the configured controller; non-matching reads resolve to deny or unknown and do not.
  3. Every read is logged (timestamp, plate, camera, decision, confidence) with a saved snapshot frame in the local database, and repeated reads of the same vehicle are deduped.
  4. The authorized-plate list can be uploaded and event logs exported via the token-authenticated API; requests without a valid token are rejected.
  5. The server runs CPU-only as a portable container with no GPU dependency.
**Plans**: TBD (~3–4 plans)

Plans:
- [x] 01-01: App skeleton, config, SQLite + models, token-authenticated API (upload list / export logs)
- [x] 01-02: Single-camera RTSP ingest with reconnect, ROI, and preprocessing
- [x] 01-03: Recognition core — detection + OCR + RU normalization + grammar gate + confidence/threshold
- [x] 01-04: Decision (list + validity + allow/deny/unknown + dedup), controller webhook, event logging + snapshots, containerization

### Phase 2: Multi-Camera Scale & Ensemble Accuracy
**Goal**: Run 1–4 RTSP cameras concurrently within the per-read latency budget on CPU, and improve recognition accuracy with a configurable multi-model ensemble and dynamic exposure control for headlight overexposure.
**Mode:** mvp
**Depends on**: Phase 1
**Requirements**: INGEST-01, INGEST-04, RECOG-02, RECOG-03
**Success Criteria** (what must be TRUE):
  1. The server processes up to 4 RTSP cameras concurrently within the per-read latency budget on CPU (process-per-camera + shared inference pool, no CPU starvation).
  2. Recognition runs a configurable ensemble of one or more models, with the combination strategy selectable in config.
  3. Ensemble recognition measurably improves plate accuracy over the single-model baseline on a reference test set.
  4. Dynamic exposure control reduces headlight overexposure and recovers plates the baseline loses to glare.
**Plans**: TBD (~2 plans)

Plans:
- [x] 02-01: Multi-camera concurrency model (process-per-camera, shared worker pool, bounded drop-oldest queues, thread pinning) + Phase-2 config
- [x] 02-02: Configurable multi-model ensemble + selectable combination strategy
- [x] 02-03: Dynamic exposure control (ONVIF + software tonemap fallback, hysteresis/rate-limit)

### Phase 3: Operations & Web Console
**Goal**: Make the server operable and survivable on a portable box — time-based retention with upload-safe purging, scheduled idempotent log upload to an external server, and a lite web console to configure cameras/controllers/token, view recognition logs and saved frames, and draw the recognition zone on a frame.
**Mode:** mvp
**Depends on**: Phase 2
**Requirements**: EVENT-03, INTEG-01, UI-01, UI-02, UI-03, UI-04, UI-05, UI-06
**Success Criteria** (what must be TRUE):
  1. Logs and snapshot frames older than the configured retention (default 30 days) are automatically purged, and un-uploaded events are never deleted.
  2. The server periodically uploads logs to the configured external server, resuming without duplication after a simulated outage.
  3. An operator can configure cameras, access-point controllers, and the API token from the web UI.
  4. An operator can view live recognition logs and saved frames in the web UI.
  5. An operator can draw the recognition zone on a camera frame in the web UI.
**Plans**: TBD (~2–3 plans)

Plans:
- [x] 03-01: Time-based retention/cleanup with upload-safe ordering + scheduled idempotent external log upload
- [x] 03-02: Lite web console — configure cameras/controllers/token, view logs + frames
- [x] 03-03: ROI drawing on a camera frame in the UI

## Progress

**Execution Order:**
Phases execute in numeric order: 1 → 2 → 3

| Phase | Plans Complete | Status | Completed |
|-------|----------------|--------|-----------|
| 1. Single-Camera Access Loop | 4/4 | Executed (unverified in sandbox) | 2026-06-21 |
| 2. Multi-Camera Scale & Ensemble Accuracy | 3/3 | Executed (unverified in sandbox) | 2026-06-21 |
| 3. Operations & Web Console | 3/3 | Executed (unverified in sandbox) | 2026-06-21 |
