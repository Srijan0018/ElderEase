# ElderEase AI — single-container deployment (API + built website)
#
#   docker build -t elderease .
#   docker run --rm -p 8000:8000 --env-file .env -v elderease-data:/data elderease
#
# The API is at /v1 (OpenAPI at /docs) and the website at /.

# ---------- stage 1: build the web app ----------
FROM node:22-alpine AS web
WORKDIR /build
COPY package.json package-lock.json ./
COPY Web_App/package.json Web_App/package.json
COPY Extension/package.json Extension/package.json
COPY Practice_Form/package.json Practice_Form/package.json
RUN npm ci --no-audit --no-fund
COPY shared ./shared
COPY Web_App ./Web_App
RUN npm run build -w @elderease/web

# ---------- stage 2: runtime ----------
FROM python:3.11-slim AS runtime
ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 \
    WEB_DIST_DIR=/app/web-dist \
    DATA_DIR=/data \
    DATABASE_PATH=/data/elderease.db \
    ENVIRONMENT=production

WORKDIR /app/Backend
ENV PYTHONPATH=/app/Backend:/app/OCR_Mapping:/app/Voice

# tesseract is optional (OCR_PROVIDER=tesseract); remove this block to slim the image.
RUN apt-get update \
    && apt-get install -y --no-install-recommends tesseract-ocr tesseract-ocr-eng tesseract-ocr-hin tesseract-ocr-kan \
    && rm -rf /var/lib/apt/lists/*

COPY Backend/requirements.txt ./requirements.txt
RUN pip install --no-cache-dir -r requirements.txt

COPY Backend/app ./app
COPY OCR_Mapping/app /app/OCR_Mapping/app
COPY Voice/app /app/Voice/app
COPY Backend/run.py ./run.py
COPY --from=web /build/Web_App/dist /app/web-dist

RUN useradd --create-home --uid 10001 elderease \
    && mkdir -p /data/uploads \
    && chown -R elderease:elderease /data /app
USER elderease

EXPOSE 8000
HEALTHCHECK --interval=30s --timeout=5s --start-period=20s --retries=3 \
    CMD python -c "import urllib.request; urllib.request.urlopen('http://127.0.0.1:8000/v1/health', timeout=4)"

CMD ["python", "run.py", "--host", "0.0.0.0", "--port", "8000"]
