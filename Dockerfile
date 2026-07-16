# syntax=docker/dockerfile:1

# ── Stage 1: build the frontend static bundle ───────────────────────────────
FROM node:24-slim AS web
WORKDIR /web
COPY frontend/package.json frontend/package-lock.json ./
RUN npm ci
COPY frontend/ ./
RUN npm run build            # → /web/dist

# ── Stage 2: CPU-only runtime (deterministic classical core; NO torch) ──────
FROM python:3.12-slim AS runtime

# Shared libs for opencv-headless + scipy/scikit-image (OpenMP).
RUN apt-get update && apt-get install -y --no-install-recommends \
      libglib2.0-0 libgomp1 \
    && rm -rf /var/lib/apt/lists/*

ENV PIP_NO_CACHE_DIR=1 \
    PYTHONUNBUFFERED=1 \
    FLOSSLICER_STATIC=/app/static \
    OMP_NUM_THREADS=1 \
    OPENBLAS_NUM_THREADS=1

WORKDIR /app

# Install the classical core only (base deps — no torch → CPU-only, no model).
COPY backend/pyproject.toml backend/README.md ./backend/
COPY backend/src ./backend/src
RUN pip install ./backend

# Serve the prebuilt UI from the same origin at /
COPY --from=web /web/dist ./static

RUN useradd -m app && chown -R app /app
USER app

EXPOSE 8000
HEALTHCHECK --interval=30s --timeout=5s --start-period=25s --retries=3 \
  CMD python -c "import urllib.request; urllib.request.urlopen('http://127.0.0.1:8000/api/capabilities')" || exit 1

# API at /api, UI at /, CLI available as `flosslicer`.
CMD ["python", "-m", "uvicorn", "flosslicer.api.app:app", "--host", "0.0.0.0", "--port", "8000"]
