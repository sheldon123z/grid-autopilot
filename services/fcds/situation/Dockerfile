# ==============================================================================
# FCDS Situation Awareness Service Dockerfile
# ==============================================================================
# Build:
#   docker build -f services/fcds/situation/Dockerfile -t grid-autopilot/fcds-situation:latest .
#
# Run:
#   docker run -p 8202:8202 -e JWT_SECRET_KEY=your-secret grid-autopilot/fcds-situation:latest
# ==============================================================================

FROM python:3.11-slim AS builder

WORKDIR /build

RUN apt-get update && apt-get install -y --no-install-recommends \
    gcc \
    g++ \
    libpq-dev \
    && rm -rf /var/lib/apt/lists/*

COPY services/fcds/situation/requirements.txt ./requirements.txt
RUN pip install --no-cache-dir --prefix=/install -r requirements.txt

FROM python:3.11-slim

ENV PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1 \
    PYTHONPATH=/app/shared:/app/service \
    SERVICE_NAME=fcds-situation \
    SERVICE_PORT=8202

RUN apt-get update && apt-get install -y --no-install-recommends \
    curl \
    libpq5 \
    && rm -rf /var/lib/apt/lists/*

RUN useradd -m -u 1000 -s /bin/bash appuser

WORKDIR /app

COPY --from=builder /install /usr/local
COPY shared /app/shared
COPY services/fcds/situation /app/service

RUN chown -R appuser:appuser /app

USER appuser

HEALTHCHECK --interval=30s --timeout=10s --start-period=30s --retries=3 \
    CMD curl -f http://localhost:8202/health/live || curl -f http://localhost:8202/health || exit 1

EXPOSE 8202

WORKDIR /app/service

CMD ["python", "main.py"]
