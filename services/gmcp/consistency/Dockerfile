# ==============================================================================
# GMCP Consistency Service Dockerfile
# ==============================================================================
# Build:
#   docker build -f services/gmcp/consistency/Dockerfile -t grid-autopilot/gmcp-consistency:latest .
#
# Run:
#   docker run -p 8006:8006 -e JWT_SECRET_KEY=your-secret grid-autopilot/gmcp-consistency:latest
# ==============================================================================

# Stage 1: Builder
FROM python:3.11-slim AS builder

WORKDIR /build

RUN apt-get update && apt-get install -y --no-install-recommends \
    gcc \
    g++ \
    libpq-dev \
    && rm -rf /var/lib/apt/lists/*

COPY services/gmcp/consistency/requirements.txt ./requirements.txt
RUN pip install --no-cache-dir --prefix=/install -r requirements.txt

# Stage 2: Runtime
FROM python:3.11-slim

ENV PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1 \
    PYTHONPATH=/app/shared:/app/service \
    SERVICE_NAME=gmcp-consistency \
    SERVICE_PORT=8006

RUN apt-get update && apt-get install -y --no-install-recommends \
    curl \
    libpq5 \
    && rm -rf /var/lib/apt/lists/*

RUN useradd -m -u 1000 -s /bin/bash appuser

WORKDIR /app

COPY --from=builder /install /usr/local
COPY shared /app/shared
COPY services/gmcp/consistency /app/service

RUN chown -R appuser:appuser /app

USER appuser

HEALTHCHECK --interval=30s --timeout=10s --start-period=30s --retries=3 \
    CMD curl -f http://localhost:8006/health/live || curl -f http://localhost:8006/health || exit 1

EXPOSE 8006

WORKDIR /app/service

CMD ["python", "main.py"]
