# CPU-only image. debian-slim (NOT Alpine — musl breaks many CV/numpy wheels).
FROM python:3.11-slim AS base

# System libs needed by OpenCV (headless) and PyAV/FFmpeg at runtime.
RUN apt-get update && apt-get install -y --no-install-recommends \
        libgl1 libglib2.0-0 ffmpeg \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /app

COPY pyproject.toml ./
# Install only CPU wheels — no onnxruntime-gpu / CUDA.
RUN pip install --no-cache-dir .

COPY src/ ./src/
COPY migrations/ ./migrations/
COPY alembic.ini ./

ENV ANPR_DB_PATH=/data/anpr.db \
    ANPR_FRAME_DIR=/data/frames \
    PYTHONPATH=/app/src

VOLUME ["/data"]
EXPOSE 8000

# Apply migrations, then serve.
CMD ["sh", "-c", "alembic upgrade head && uvicorn anpr.api.app:create_app --factory --host 0.0.0.0 --port 8000"]
