# ==============================================================================
# FCDS Execution Service Dockerfile
# ==============================================================================
# Build:
#   docker build -f services/fcds/execution/Dockerfile -t grid-autopilot/fcds-execution:latest .
#
# Run:
#   docker run -p 8114:8114 -e JWT_SECRET_KEY=your-secret grid-autopilot/fcds-execution:latest
# ==============================================================================

FROM python:3.11-slim AS builder

WORKDIR /build

RUN apt-get update && apt-get install -y --no-install-recommends \
    gcc \
    g++ \
    libpq-dev \
    && rm -rf /var/lib/apt/lists/*

COPY services/fcds/execution/requirements.txt ./requirements.txt
RUN pip install --no-cache-dir --prefix=/install -r requirements.txt

FROM python:3.11-slim

ENV PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1 \
    PYTHONPATH=/app/shared:/app/service \
    SERVICE_NAME=fcds-execution \
    SERVICE_PORT=8114

RUN apt-get update && apt-get install -y --no-install-recommends \
    curl \
    libpq5 \
    && rm -rf /var/lib/apt/lists/*

RUN useradd -m -u 1000 -s /bin/bash appuser

WORKDIR /app

COPY --from=builder /install /usr/local
COPY shared /app/shared
COPY services/fcds/execution /app/service

RUN chown -R appuser:appuser /app

USER appuser

HEALTHCHECK --interval=30s --timeout=10s --start-period=30s --retries=3 \
    CMD curl -f http://localhost:8114/health/live || curl -f http://localhost:8114/health || exit 1

EXPOSE 8114

WORKDIR /app/service

CMD ["python", "main.py"]
