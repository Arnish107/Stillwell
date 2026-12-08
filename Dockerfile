# Hugging Face Docker Space / any container host. Serves the API and the built frontend on port 7860.
# NOTE: written against python:3.12-slim and the pins in requirements.txt (dependency resolution for
# linux/py3.12 was verified with pip's resolver, and the image was built and run locally; see TEST-REPORT.md).

# ---- stage 1: build the React frontend -----------------------------------------------------------
FROM node:24-slim AS web
WORKDIR /web
COPY frontend/package.json frontend/package-lock.json ./
RUN npm ci --no-audit --no-fund
COPY frontend/ ./
RUN npm run build

# ---- stage 2: runtime ----------------------------------------------------------------------------
FROM python:3.12-slim

# ffmpeg: decoding/encoding audio. libgomp1: threading runtime used by TensorFlow/numpy wheels.
RUN apt-get update \
 && apt-get upgrade -y \
 && apt-get install -y --no-install-recommends ffmpeg libgomp1 \
 && rm -rf /var/lib/apt/lists/* \
 && ffmpeg -hide_banner -encoders 2>/dev/null | grep -q libmp3lame

# Hugging Face runs containers as uid 1000.
RUN useradd -m -u 1000 user
ENV PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1 \
    TF_CPP_MIN_LOG_LEVEL=2 \
    TF_ENABLE_ONEDNN_OPTS=0 \
    STILLWELL_TMP_DIR=/tmp/stillwell \
    STILLWELL_MODEL_DIR=/app/models \
    STILLWELL_FRONTEND_DIR=/app/frontend/dist

WORKDIR /app
COPY requirements.txt ./
RUN pip install --no-cache-dir -r requirements.txt

COPY backend ./backend
# Trained artifacts only (no datasets, no training code, no credentials). See models/README.md.
COPY models ./models
COPY --from=web /web/dist ./frontend/dist

RUN mkdir -p /tmp/stillwell && chown -R user:user /app /tmp/stillwell
USER user
EXPOSE 7860

HEALTHCHECK --interval=30s --timeout=5s --start-period=60s \
  CMD python -c "import urllib.request,sys; sys.exit(0 if urllib.request.urlopen('http://127.0.0.1:7860/api/health').status==200 else 1)"

# One worker: models are loaded once into memory and shared by request threads.
# Hugging Face uses 7860; hosts that inject PORT (Vercel containers) override it.
CMD ["sh", "-c", "exec uvicorn backend.main:app --host 0.0.0.0 --port ${PORT:-7860} --workers 1 --no-server-header"]
