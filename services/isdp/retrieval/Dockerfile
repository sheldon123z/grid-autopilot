# ==============================================================================
# ISDP Retrieval Service Dockerfile
# ==============================================================================
# Build:
#   docker build -f services/isdp/retrieval/Dockerfile -t grid-autopilot/isdp-retrieval:latest .
#
# Run:
#   docker run -p 8102:8102 -e JWT_SECRET_KEY=your-secret grid-autopilot/isdp-retrieval:latest
# ==============================================================================

FROM python:3.11-slim AS builder

WORKDIR /build

RUN apt-get update && apt-get install -y --no-install-recommends \
    gcc \
    g++ \
    libpq-dev \
    && rm -rf /var/lib/apt/lists/*

COPY services/isdp/retrieval/requirements.txt ./requirements.txt
RUN pip install --no-cache-dir --prefix=/install -r requirements.txt

FROM python:3.11-slim

ENV PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1 \
    PYTHONPATH=/app/shared:/app/service \
    SERVICE_NAME=isdp-retrieval \
    SERVICE_PORT=8102

RUN apt-get update && apt-get install -y --no-install-recommends \
    curl \
    libpq5 \
    && rm -rf /var/lib/apt/lists/*

RUN useradd -m -u 1000 -s /bin/bash appuser

WORKDIR /app

COPY --from=builder /install /usr/local
COPY shared /app/shared
COPY services/isdp/retrieval /app/service

RUN chown -R appuser:appuser /app

USER appuser

HEALTHCHECK --interval=30s --timeout=10s --start-period=30s --retries=3 \
    CMD curl -f http://localhost:8102/health/live || curl -f http://localhost:8102/health || exit 1

EXPOSE 8102

WORKDIR /app/service

CMD ["python", "main.py"]
