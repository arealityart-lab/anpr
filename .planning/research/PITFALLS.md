# Pitfalls Research

**Domain:** CPU-only multi-camera ANPR access-control server (Russian plates)
**Researched:** 2026-06-21
**Confidence:** MEDIUM

> ⚠️ **Tooling caveat:** Subagents were sandbox-blocked (no live verification). Pitfalls derive from ANPR/access-control + streaming-inference domain experience. Items needing source verification (GOST plate grammar, FFmpeg/RTSP flags, homoglyph list) are flagged LOW.

## Critical Pitfalls

### Pitfall 1: RTSP stream death without reconnect

**What goes wrong:** A camera disconnects/stalls and the pipeline silently stops recognizing.
**Why it happens:** Naive `VideoCapture` loops assume the stream never drops.
**How to avoid:** Per-camera reconnect with backoff; stalled-stream watchdog (no new frame in N s → restart); per-camera health surfaced in UI.
**Warning signs:** Events stop for one camera; CPU drops for its process.
**Phase to address:** Phase with camera ingest (early).

---

### Pitfall 2: CPU saturation from too many inference workers

**What goes wrong:** Per-camera recognizers oversubscribe cores; everything slows, latency spikes, gate opens late.
**Why it happens:** "One model per camera" feels natural; BLAS/ONNX default to many threads each.
**How to avoid:** Shared worker pool sized to (cores−1); pin intra-op threads to 1; motion/ROI gating + frame-skip; drop-oldest queues.
**Warning signs:** Load average ≫ core count; recognition latency climbs with each added camera.
**Phase to address:** Multi-camera/concurrency phase.

---

### Pitfall 3: False-accept in access control (security) vs false-reject (UX)

**What goes wrong:** Wrong plate opens the gate (security incident) — or valid plate rejected (angry user).
**Why it happens:** Single accept threshold not tuned; no confidence surfaced; misread similar chars.
**How to avoid:** Tunable accept threshold; grammar gate; require min confidence for `allow`; log `unknown` separately; consider `unanimous` policy for high-security sites.
**Warning signs:** Allow events with low confidence; complaints of denied valid plates.
**Phase to address:** Decision/matching phase; revisited in ensemble phase.

---

### Pitfall 4: Duplicate / bounce reads opening the gate twice

**What goes wrong:** Same car read repeatedly → multiple webhook fires / log spam / double open.
**Why it happens:** No dedup; multiple frames of one plate each trigger.
**How to avoid:** Per-plate, per-camera debounce window (config); dedup before webhook + logging.
**Warning signs:** Bursts of identical events seconds apart.
**Phase to address:** Decision/matching phase.

---

### Pitfall 5: Validity-window & timezone bugs

**What goes wrong:** Plate valid "until today" denied/allowed incorrectly across midnight or DST/timezone.
**Why it happens:** Naive local-time comparison; storing naive datetimes.
**How to avoid:** Store UTC; evaluate validity with explicit timezone; test boundaries (midnight, DST).
**Warning signs:** Off-by-one-day access errors.
**Phase to address:** Plate-list/validity phase.

---

### Pitfall 6: Russian plate OCR confusion (homoglyphs)

**What goes wrong:** Cyrillic/Latin lookalikes (А/A, В/B, Е/E, К/K, М/M, Н/H, О/O, Р/P, С/C, Т/T, У/Y, Х/X) mismatch the list.
**Why it happens:** Models emit mixed scripts; list stored in one script.
**How to avoid:** Canonical normalization (fold to one representation) applied to BOTH stored list and reads before matching; RU grammar validation. [LOW — verify exact GOST format]
**Warning signs:** Valid plates never match despite correct-looking OCR.
**Phase to address:** Recognition/normalization phase.

---

### Pitfall 7: Exposure-control oscillation

**What goes wrong:** Dynamic exposure hunts (over/under) frame-to-frame, blurring plates.
**Why it happens:** Aggressive feedback loop without damping/hysteresis.
**How to avoid:** Hysteresis + rate-limit exposure changes; trigger only on detected blow-out in ROI; fall back to software tonemap if no ONVIF.
**Warning signs:** Brightness flicker; recognition worse with control on.
**Phase to address:** Exposure-control phase (after baseline recognition).

---

### Pitfall 8: Disk growth / retention failure

**What goes wrong:** Snapshot frames fill disk; server crashes.
**Why it happens:** Retention loop missing/buggy; frames as DB BLOBs.
**How to avoid:** Frames on disk (not DB); time-based purge loop with monitoring; cap per-camera; alert on low disk.
**Warning signs:** Disk usage climbs steadily; DB file huge.
**Phase to address:** Persistence/retention phase.

---

### Pitfall 9: Retention purges un-uploaded events

**What goes wrong:** Auto-purge deletes events before they're uploaded to the external server → permanent data loss.
**Why it happens:** Retention and upload designed independently.
**How to avoid:** Mark events uploaded; purge only uploaded (or past a hard max age with explicit policy). Design ordering from day one.
**Warning signs:** External server missing recent events after an outage.
**Phase to address:** Retention + log-upload phases (shared constraint).

---

### Pitfall 10: Log-upload backpressure / failure handling

**What goes wrong:** External server down → uploads pile up or crash the loop.
**Why it happens:** No retry/resume; non-idempotent posts duplicate on retry.
**How to avoid:** Idempotent, resumable batch upload (cursor/ids); bounded retries with backoff; never block recognition.
**Warning signs:** Growing upload backlog; duplicate events centrally.
**Phase to address:** Log-upload phase.

---

### Pitfall 11: API token security

**What goes wrong:** Token leaked/guessed → plate list and logs exposed or tampered.
**Why it happens:** Hardcoded/weak token; no TLS; token in URL/logs.
**How to avoid:** Strong random token; bearer header (not query); TLS in deployment guidance; never log the token; allow rotation via config.
**Warning signs:** Token visible in logs; same token across installs.
**Phase to address:** API phase.

---

## Technical Debt Patterns

| Shortcut | Immediate Benefit | Long-term Cost | When Acceptable |
|----------|-------------------|----------------|-----------------|
| OpenCV VideoCapture for RTSP | Fast prototype | Poor reconnection in prod | Spike only |
| Frames as DB BLOBs | One store | DB bloat, slow, hard retention | Never |
| Single global accept threshold | Simple | Can't tune per-site security | MVP, then per-camera |
| Skip normalization (assume Latin) | Less code | Silent RU match failures | Never |

## Integration Gotchas

| Integration | Common Mistake | Correct Approach |
|-------------|----------------|------------------|
| Controller webhook | Block live path awaiting response | Async fire with strict timeout + retry |
| External log server | Non-idempotent upload | Idempotent batch w/ ids, resumable |
| ONVIF exposure | Assume all cameras support it | Capability-detect; software fallback |

## Performance Traps

| Trap | Symptoms | Prevention | When It Breaks |
|------|----------|------------|----------------|
| Recognize every frame | High CPU, lag | Motion/ROI gating, frame-skip | 2+ cameras |
| Default BLAS threads per worker | Thrash | Pin threads to 1 | Multi-worker |
| Unbounded queues | Memory growth, stale reads | Bounded, drop-oldest | Under load spikes |

## Security Mistakes

| Mistake | Risk | Prevention |
|---------|------|------------|
| Token in URL/query | Leaks via logs/proxies | Bearer header only |
| No TLS | Plate list/logs sniffable | TLS in deployment guidance |
| Webhook to unvalidated URL | SSRF / open redirect | Validate/allowlist controller URLs |

## "Looks Done But Isn't" Checklist

- [ ] **RTSP ingest:** often missing reconnect/stall-watchdog — verify by killing the stream
- [ ] **Recognition:** often missing RU normalization on the stored list too — verify a mixed-script plate matches
- [ ] **Decision:** often missing dedup — verify one car = one open
- [ ] **Retention:** often missing upload-before-purge ordering — verify after a simulated outage
- [ ] **Webhook:** often missing timeout — verify a slow controller doesn't stall other cameras

## Pitfall-to-Phase Mapping

| Pitfall | Prevention Phase | Verification |
|---------|------------------|--------------|
| RTSP death | Ingest | Kill stream → auto-recovers |
| CPU saturation | Multi-camera/concurrency | 4 cams within latency budget |
| False-accept/reject | Decision + Ensemble | Threshold tuning test set |
| Duplicate opens | Decision | One open per car |
| Validity/timezone | Plate list | Boundary tests pass |
| RU homoglyphs | Recognition | Mixed-script match test |
| Exposure oscillation | Exposure | No flicker; better reads |
| Disk/retention | Persistence | Purge runs; disk bounded |
| Purge before upload | Retention + Upload | No loss after outage |
| Upload backpressure | Upload | Backlog drains, no dupes |
| Token security | API | Token not logged; rotates |

## Sources

- ANPR/access-control + streaming-inference domain experience — MEDIUM
- ⚠️ Verify: exact RU/GOST plate grammar + homoglyph set, RTSP/FFmpeg timeout flags (LOW until checked)

---
*Pitfalls research for: CPU-only ANPR access-control server (Russian plates)*
*Researched: 2026-06-21*
