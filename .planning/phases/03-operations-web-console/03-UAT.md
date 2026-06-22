---
status: testing
phase: 03-operations-web-console
source: [03-01-SUMMARY.md, 03-02-SUMMARY.md, 03-03-SUMMARY.md]
started: 2026-06-21T00:00:00Z
updated: 2026-06-21T00:00:00Z
---

## Current Test

number: 1
name: Cold Start Smoke Test
expected: |
  From a clean checkout: `docker compose up` (or `alembic upgrade head` +
  `uvicorn anpr.api.app:create_app --factory`) boots the server with no errors,
  migrations create the schema, `GET /health` returns {"status":"ok"}, and
  `GET /ui/cameras` returns the console page.
awaiting: user response

## Tests

### 1. Cold Start Smoke Test
expected: App boots from scratch (compose/uvicorn), migrations run, /health is green, /ui/cameras renders
result: [pending]

### 2. Manage cameras in the console
expected: On /ui/cameras, submitting the add-camera form (id + rtsp_url) persists it and the camera appears in the list; delete removes it
result: [pending]

### 3. Manage controllers + URL validation
expected: On /ui/controllers, a valid controller (http(s) URL) saves and lists; a bad URL (e.g. ftp://...) is rejected with an error (400)
result: [pending]

### 4. Rotate the API token
expected: On /ui/settings, "Rotate token" generates a new token; afterwards the API rejects the old bearer token (401) and accepts the new one
result: [pending]

### 5. Browse event log + view snapshot
expected: /ui/events lists recognition events (time, camera, plate, decision, confidence) and filters by camera/decision; a snapshot link serves the JPEG; an unknown event id 404s (no path traversal)
result: [pending]

### 6. Draw recognition zone (ROI)
expected: /ui/roi?camera=<id> shows a frame on a canvas; clicking places polygon points; "Save ROI" persists the polygon to that camera's roi (>=3 in-bounds points; <3 rejected)
result: [pending]

### 7. Retention + external log upload
expected: On schedule, events/frames older than retention (default 30d) that are uploaded get purged; un-uploaded events are never deleted; logs upload to the external server idempotently and resume after an outage without duplicates
result: [pending]

## Summary

total: 7
passed: 0
issues: 0
pending: 7
skipped: 0
blocked: 0

## Gaps

[none yet]
