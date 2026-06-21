# Stack Research

**Domain:** CPU-only ANPR / license-plate-recognition access-control server (Russian plates)
**Researched:** 2026-06-21
**Confidence:** MEDIUM

> ⚠️ **Tooling caveat:** Research subagents were sandbox-blocked (no WebSearch/WebFetch). All **version numbers below are UNVERIFIED** and must be pinned against live PyPI/GitHub during Phase 1. Library *choices* derive from established ANPR/CPU-inference practice (confidence MEDIUM); *versions* are LOW confidence.

## Recognition Models — SELECTED (web research, 2026-06-21)

Chosen after researching the current ONNX ANPR landscape for Russian plates on CPU.

| Role | Model | Package | Notes |
|------|-------|---------|-------|
| Detector | `yolo-v9-t-384-license-plate-end2end` | `open-image-models` | YOLOv9-tiny ONNX; `-256` faster, `-512/-608` more accurate |
| OCR | `cct-xs-v2-global-model` | `fast-plate-ocr` (v1.1.0) | CCT ONNX; `cct-s-v2` for accuracy. Returns confidence (`return_confidence=True`) |
| Umbrella dep | `fast-alpr[onnx]` | pulls both + onnxruntime | `[onnx-openvino]` extra on Intel CPUs |

**Why this for Russian plates:** the v2 "global" OCR model is trained on the Global License Plate Dataset, which includes ~500k Russian plates. Russian plates use only the 12 Latin-lookalike letters (А В Е К М Н О Р С Т У Х), so the model emits Latin output — exactly the canonical form `normalize()` produces. No separate Cyrillic model is required for the single-model path.

**Ensemble members (Phase 2, RECOG-02) — add a Russia-specific model to vote against the global one:**
- `nomeroff-net` (RIA, v4.0.0 Dec 2024) — RU/CIS-specific (YOLOv8 + RNN, "ru" ~99.9%); heavier/GPU-leaning, ONNX export unclear → benchmark/ensemble member, not the CPU primary.
- `EtokonE/License_Plate_Recognition` — YOLOv5 + LPRNet, Russia-specific, lighter → candidate ONNX ensemble member.

**Sources:** [fast-alpr](https://github.com/ankandrew/fast-alpr) · [fast-plate-ocr](https://github.com/ankandrew/fast-plate-ocr) · [open-image-models](https://github.com/ankandrew/open-image-models) · [Global License Plate Dataset (arXiv 2405.10949)](https://arxiv.org/html/2405.10949v1) · [nomeroff-net](https://github.com/ria-com/nomeroff-net) · [EtokonE RU LPR](https://github.com/EtokonE/License_Plate_Recognition)

**Status:** wired in (recognizer wraps these behind `Recognizer.recognize()`); models auto-download on first use. Verify accuracy on a labeled RU set + un-skip `test_recognize_on_fixtures` in a real env.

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

```bash
# Core (versions to be pinned in Phase 1)
pip install onnxruntime fast-plate-ocr open-image-models fastapi uvicorn

# Supporting
pip install av opencv-python-headless sqlalchemy alembic jinja2 pydantic pydantic-settings apscheduler httpx

# Dev
pip install -D pytest ruff black
```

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

**If Intel CPU target:**
- Add OpenVINO as a recognition runtime / ensemble member
- Because it often outperforms generic onnxruntime on Intel

**If single model is "good enough":**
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

---
*Stack research for: CPU-only ANPR access-control server (Russian plates)*
*Researched: 2026-06-21*
