# ==============================================================================
# ISDP Scheduling Service Dockerfile
# ==============================================================================
# Build:
#   docker build -f services/isdp/scheduling/Dockerfile -t grid-autopilot/isdp-scheduling:latest .
#
# Run:
#   docker run -p 8103:8103 -e JWT_SECRET_KEY=your-secret grid-autopilot/isdp-scheduling:latest
# ==============================================================================

FROM python:3.11-slim AS builder

WORKDIR /build

RUN apt-get update && apt-get install -y --no-install-recommends \
    gcc \
    g++ \
    libpq-dev \
    && rm -rf /var/lib/apt/lists/*

COPY services/isdp/scheduling/requirements.txt ./requirements.txt
RUN pip install --no-cache-dir --prefix=/install -r requirements.txt

FROM python:3.11-slim

ENV PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1 \
    PYTHONPATH=/app/shared:/app/service \
    SERVICE_NAME=isdp-scheduling \
    SERVICE_PORT=8103

RUN apt-get update && apt-get install -y --no-install-recommends \
    curl \
    libpq5 \
    && rm -rf /var/lib/apt/lists/*

RUN useradd -m -u 1000 -s /bin/bash appuser

WORKDIR /app

COPY --from=builder /install /usr/local
COPY shared /app/shared
COPY services/isdp/scheduling /app/service

RUN chown -R appuser:appuser /app

USER appuser

HEALTHCHECK --interval=30s --timeout=10s --start-period=30s --retries=3 \
    CMD curl -f http://localhost:8103/health/live || curl -f http://localhost:8103/health || exit 1

EXPOSE 8103

WORKDIR /app/service

CMD ["python", "main.py"]
