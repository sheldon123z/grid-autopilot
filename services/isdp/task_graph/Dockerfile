# ==============================================================================
# ISDP Task-Graph Service Dockerfile
# ==============================================================================
# Build:
#   docker build -f services/isdp/task-graph/Dockerfile -t grid-autopilot/isdp-task-graph:latest .
#
# Run:
#   docker run -p 8106:8106 -e JWT_SECRET_KEY=your-secret grid-autopilot/isdp-task-graph:latest
# ==============================================================================

FROM python:3.11-slim AS builder

WORKDIR /build

RUN apt-get update && apt-get install -y --no-install-recommends \
    gcc \
    g++ \
    libpq-dev \
    && rm -rf /var/lib/apt/lists/*

COPY services/isdp/task-graph/requirements.txt ./requirements.txt
RUN pip install --no-cache-dir --prefix=/install -r requirements.txt

FROM python:3.11-slim

ENV PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1 \
    PYTHONPATH=/app/shared:/app/service \
    SERVICE_NAME=isdp-task-graph \
    SERVICE_PORT=8106

RUN apt-get update && apt-get install -y --no-install-recommends \
    curl \
    libpq5 \
    && rm -rf /var/lib/apt/lists/*

RUN useradd -m -u 1000 -s /bin/bash appuser

WORKDIR /app

COPY --from=builder /install /usr/local
COPY shared /app/shared
COPY services/isdp/task-graph /app/service

RUN chown -R appuser:appuser /app

USER appuser

HEALTHCHECK --interval=30s --timeout=10s --start-period=30s --retries=3 \
    CMD curl -f http://localhost:8106/health/live || curl -f http://localhost:8106/health || exit 1

EXPOSE 8106

WORKDIR /app/service

CMD ["python", "main.py"]
