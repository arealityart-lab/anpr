<!-- GSD:project-start source:PROJECT.md -->

## Project

**ANPR Server (License Plate Recognition)**

A CPU-efficient, portable server that recognizes Russian license plates from live camera video and drives gate/barrier access control. It ingests RTSP camera streams, runs an orchestrated ensemble of recognition models for higher accuracy, logs every access event with snapshot frames, and opens access-point controllers in real time for authorized vehicles. It is operated through a lite web console and a token-authenticated API.

**Core Value:** Accurately recognize Russian license plates from live camera streams on commodity CPU hardware and reliably grant/deny access in real time.

### Constraints

- **Tech stack**: CPU-only — no GPU dependency — Must run on commodity hardware
- **Deployment**: Portable / containerized — Same artifact runs on-prem or edge
- **Performance**: Efficient with up to 4 concurrent RTSP streams on CPU — Real-time controller response required
- **Domain**: Russian license plate formats — Recognition tuned for these
- **Storage**: Lightweight local DB + local frame storage — Suited to small, portable installs
- **Security**: Token-authenticated API — Protects plate list and log access

<!-- GSD:project-end -->

<!-- GSD:stack-start source:research/STACK.md -->

## Technology Stack

## Recommended Stack

### Core Technologies

| Technology | Version | Purpose | Why Recommended |
|------------|---------|---------|-----------------|
| Python | 3.11.x (UNVERIFIED) | Application language | Dominant ANPR/CV ecosystem; best library coverage for ONNX, OpenCV, FastAPI |
| onnxruntime (CPU) | UNVERIFIED | Model inference runtime | Fast CPU inference, broad model support, per-op thread control to avoid CPU starvation |
| fast-plate-ocr | UNVERIFIED | Plate OCR (recognizer) | Lightweight ONNX plate recognizer designed for CPU; multilingual/Cyrillic-capable |
| open-image-models (plate detector) | UNVERIFIED | Plate detection (localization) | ONNX detector pairing well with fast-plate-ocr; small + CPU-friendly |
| FastAPI | UNVERIFIED | HTTP API + serves lite UI | Async, token-auth friendly, OpenAPI docs, mature |
| SQLite | bundled | Lightweight local DB | Zero-ops embedded DB ideal for portable single-site installs |

### Supporting Libraries

| Library | Version | Purpose | When to Use |
|---------|---------|---------|-------------|
| PyAV | UNVERIFIED | RTSP decode (FFmpeg bindings) | Reliable RTSP ingest with reconnection control; preferred over raw OpenCV VideoCapture for stream robustness |
| opencv-python-headless | UNVERIFIED | Image preprocessing, ROI, drawing | Headless (no GUI deps) keeps container small; used for crop/resize/tonemap |
| SQLAlchemy | UNVERIFIED | DB access layer | Clean models for plate list, events, config |
| Alembic | UNVERIFIED | DB migrations | Schema evolution across releases |
| Uvicorn | UNVERIFIED | ASGI server | Runs FastAPI |
| Jinja2 + HTMX | UNVERIFIED | Lite web UI | Server-rendered console without a heavy SPA build chain |
| Pydantic / pydantic-settings | UNVERIFIED | Config + validation | Typed config for cameras/controllers/token |
| APScheduler | UNVERIFIED | Scheduled jobs | Retention purge + periodic batch log upload |
| httpx | UNVERIFIED | Outbound HTTP | Controller webhook + log upload with timeouts/retries |
| OpenVINO (optional) | UNVERIFIED | Alt CPU inference runtime | Optional ensemble member / faster on Intel CPUs |
| YOLO-ONNX (optional) | UNVERIFIED | Alt detector ensemble member | Optional second detector for the ensemble |

### Development Tools

| Tool | Purpose | Notes |
|------|---------|-------|
| Docker (python-slim, multi-arch) | Packaging/deployment | Multi-arch (amd64/arm64) for portability; avoid Alpine (musl breaks many CV wheels) |
| pytest | Testing | Unit + integration; record fixture frames for recognition regression tests |
| ruff + black | Lint/format | Fast, standard |

## Installation

# Core (versions to be pinned in Phase 1)

# Supporting

# Dev

## Alternatives Considered

| Recommended | Alternative | When to Use Alternative |
|-------------|-------------|-------------------------|
| onnxruntime CPU | OpenVINO | Intel CPU target where OpenVINO is measurably faster; can be an ensemble member |
| fast-plate-ocr | EasyOCR / PaddleOCR | Only if plate-specific models underperform on RU plates; heavier on CPU |
| PyAV | OpenCV VideoCapture | Quick prototypes; lacks robust reconnection control for production RTSP |
| SQLite | PostgreSQL | Only if scale grows beyond a single small site (not v1) |
| Jinja2+HTMX | React/Vue SPA | Only if the UI becomes large (explicitly out of scope for v1) |

## What NOT to Use

| Avoid | Why | Use Instead |
|-------|-----|-------------|
| onnxruntime-gpu / CUDA paths | Target is CPU-only; pulls heavy deps | onnxruntime (CPU) / OpenVINO |
| Tesseract for plates | General OCR, weak on plates/angles/glare | Plate-specific ONNX recognizer |
| OpenALPR (legacy) | Largely unmaintained; dated accuracy | Modern ONNX detector + recognizer |
| Alpine base image | musl breaks many CV/Numpy wheels; painful builds | debian-slim (python:3.x-slim) |
| Storing frames as BLOBs in SQLite | Bloats DB, slows queries, complicates retention | Store frames on disk; keep path + metadata in DB |

## Stack Patterns by Variant

- Add OpenVINO as a recognition runtime / ensemble member
- Because it often outperforms generic onnxruntime on Intel
- Run one detector+recognizer with the normalization+grammar gate
- Because the normalization/grammar step contributes much of the accuracy on constrained RU plates

## Version Compatibility

| Package A | Compatible With | Notes |
|-----------|-----------------|-------|
| onnxruntime | numpy | Pin numpy to a version the chosen ORT wheel supports (UNVERIFIED) |
| opencv-python-headless | numpy | Avoid mixing with full opencv-python in same image |
| PyAV | system FFmpeg | PyAV bundles FFmpeg; confirm RTSP/transport support in chosen wheel |

## Sources

- Established ANPR/access-control + CPU-inference domain knowledge (Plate Recognizer, Frigate, fast-plate-ocr ecosystem) — MEDIUM confidence
- ⚠️ No live source verification this run — all versions LOW confidence, pin in Phase 1

<!-- GSD:stack-end -->

<!-- GSD:conventions-start source:CONVENTIONS.md -->

## Conventions

Conventions not yet established. Will populate as patterns emerge during development.
<!-- GSD:conventions-end -->

<!-- GSD:architecture-start source:ARCHITECTURE.md -->

## Architecture

Architecture not yet mapped. Follow existing patterns found in the codebase.
<!-- GSD:architecture-end -->

<!-- GSD:skills-start source:skills/ -->

## Project Skills

No project skills found. Add skills to any of: `.claude/skills/`, `.agents/skills/`, `.cursor/skills/`, `.github/skills/`, or `.codex/skills/` with a `SKILL.md` index file.
<!-- GSD:skills-end -->

<!-- GSD:workflow-start source:GSD defaults -->

## GSD Workflow Enforcement

Before using Edit, Write, or other file-changing tools, start work through a GSD command so planning artifacts and execution context stay in sync.

Use these entry points:

- `/gsd-quick` for small fixes, doc updates, and ad-hoc tasks
- `/gsd-debug` for investigation and bug fixing
- `/gsd-execute-phase` for planned phase work

Do not make direct repo edits outside a GSD workflow unless the user explicitly asks to bypass it.
<!-- GSD:workflow-end -->

<!-- GSD:profile-start -->

## Developer Profile

> Profile not yet configured. Run `/gsd-profile-user` to generate your developer profile.
> This section is managed by `generate-claude-profile` -- do not edit manually.
<!-- GSD:profile-end -->
