# Requirements: ANPR Server (License Plate Recognition)

**Defined:** 2026-06-21
**Core Value:** Accurately recognize Russian license plates from live camera streams on commodity CPU hardware and reliably grant/deny access in real time.

## v1 Requirements

Requirements for initial release. Each maps to roadmap phases.

### Camera Ingest

- [ ] **INGEST-01**: Server ingests 1–4 RTSP camera streams concurrently
- [ ] **INGEST-02**: Each camera stream auto-reconnects and detects stalled streams (per-camera health)
- [ ] **INGEST-03**: Operator can define a per-camera recognition zone (ROI)
- [ ] **INGEST-04**: Server dynamically adjusts camera exposure to counter headlight overexposure
- [ ] **INGEST-05**: Server applies best-practice camera handling and video preprocessing

### Recognition

- [ ] **RECOG-01**: Server recognizes Russian license plates from the video stream
- [ ] **RECOG-02**: Server runs multiple recognition libraries/models as a configurable ensemble (one or several)
- [ ] **RECOG-03**: Operator can configure the ensemble combination strategy via config
- [ ] **RECOG-04**: Server normalizes plate reads (Cyrillic/Latin folding) and validates against Russian plate grammar
- [ ] **RECOG-05**: Server exposes per-read confidence and supports a tunable accept threshold

### Access Decision

- [ ] **ACCESS-01**: Server stores authorized plates with validity periods (valid-from / valid-to)
- [ ] **ACCESS-02**: Server decides allow / deny / unknown per read, evaluated at event time
- [ ] **ACCESS-03**: Server dedups/debounces repeated reads of the same vehicle
- [ ] **ACCESS-04**: On an authorized + in-validity match, server fires a real-time HTTP webhook to an access-point controller

### Events & Storage

- [ ] **EVENT-01**: Server logs every access event (timestamp, plate, camera, decision, confidence)
- [ ] **EVENT-02**: Server saves a snapshot frame per recognition
- [ ] **EVENT-03**: Server auto-purges logs and frames on a configurable time-based retention (default 30 days)
- [ ] **EVENT-04**: Server uses a lightweight local database for plates, events, and config

### Integration

- [ ] **INTEG-01**: Server periodically uploads logs to an external server (scheduled, idempotent/resumable; never purges un-uploaded events)

### API

- [ ] **API-01**: API requires token authentication
- [ ] **API-02**: Client can upload the authorized-plate list via the API
- [ ] **API-03**: Client can export event logs via the API

### Web UI

- [ ] **UI-01**: Operator can configure cameras in the web UI
- [ ] **UI-02**: Operator can configure access-point controllers in the web UI
- [ ] **UI-03**: Operator can configure the API token in the web UI
- [ ] **UI-04**: Operator can view live recognition logs in the web UI
- [ ] **UI-05**: Operator can view saved frames in the web UI
- [ ] **UI-06**: Operator can draw the recognition zone on a camera frame in the web UI

### Deployment

- [ ] **DEPLOY-01**: Server runs CPU-only with no GPU dependency
- [ ] **DEPLOY-02**: Server is portable / containerized (multi-arch image)

## v2 Requirements

Deferred to future release. Tracked but not in current roadmap.

### Integration

- **INTEG-02**: Additional controller output adapters (MQTT, relay/GPIO)
- **INTEG-03**: Real-time per-event push to external systems (webhook/websocket stream)

## Out of Scope

Explicitly excluded. Documented to prevent scope creep.

| Feature | Reason |
|---------|--------|
| Full admin UI with dashboards and user roles (RBAC) | v1 is a lite single-operator console; large scope |
| MQTT / relay / GPIO controller outputs (v1) | v1 drives controllers via HTTP webhook only; other adapters deferred to v2 |
| Real-time per-event push (v1) | v1 uses scheduled batch log upload instead |
| GPU acceleration | Target is CPU-only commodity hardware |
| Non-Russian / multi-country plate formats | v1 is tuned for Russian plates |
| Vehicle attribute recognition (make/model/color/speed) | Out of core value; extra CPU cost |
| Continuous NVR video recording | Event snapshots only; avoids storage explosion |
| Manual gate-open button in operator UI | Physical-security + auth scope creep |

## Traceability

Which phases cover which requirements. Updated during roadmap creation.

| Requirement | Phase | Status |
|-------------|-------|--------|
| DEPLOY-01 | Phase 1 | Pending |
| DEPLOY-02 | Phase 1 | Pending |
| EVENT-04 | Phase 1 | Pending |
| API-01 | Phase 1 | Pending |
| API-02 | Phase 1 | Pending |
| API-03 | Phase 1 | Pending |
| INGEST-02 | Phase 1 | Pending |
| INGEST-03 | Phase 1 | Pending |
| INGEST-05 | Phase 1 | Pending |
| RECOG-01 | Phase 1 | Pending |
| RECOG-04 | Phase 1 | Pending |
| RECOG-05 | Phase 1 | Pending |
| ACCESS-01 | Phase 1 | Pending |
| ACCESS-02 | Phase 1 | Pending |
| ACCESS-03 | Phase 1 | Pending |
| ACCESS-04 | Phase 1 | Pending |
| EVENT-01 | Phase 1 | Pending |
| EVENT-02 | Phase 1 | Pending |
| INGEST-01 | Phase 2 | Pending |
| INGEST-04 | Phase 2 | Pending |
| RECOG-02 | Phase 2 | Pending |
| RECOG-03 | Phase 2 | Pending |
| EVENT-03 | Phase 3 | Pending |
| INTEG-01 | Phase 3 | Pending |
| UI-01 | Phase 3 | Pending |
| UI-02 | Phase 3 | Pending |
| UI-03 | Phase 3 | Pending |
| UI-04 | Phase 3 | Pending |
| UI-05 | Phase 3 | Pending |
| UI-06 | Phase 3 | Pending |

**Coverage:**
- v1 requirements: 30 total
- Mapped to phases: 30
- Unmapped: 0 ✓

---
*Requirements defined: 2026-06-21*
*Last updated: 2026-06-21 after initial definition*
