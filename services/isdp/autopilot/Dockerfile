# ==============================================================================
# ISDP AutoPilot Service Dockerfile
# ==============================================================================
# Note: This service is a library module used by other services.
# It can be included as a standalone service if a main.py entry point is added.
#
# Build:
#   docker build -f services/isdp/autopilot/Dockerfile -t grid-autopilot/isdp-autopilot:latest .
#
# Run:
#   docker run -p 8111:8111 -e JWT_SECRET_KEY=your-secret grid-autopilot/isdp-autopilot:latest
# ==============================================================================

FROM python:3.11-slim AS builder

WORKDIR /build

RUN apt-get update && apt-get install -y --no-install-recommends \
    gcc \
    g++ \
    libpq-dev \
    && rm -rf /var/lib/apt/lists/*

COPY services/isdp/autopilot/requirements.txt ./requirements.txt
RUN pip install --no-cache-dir --prefix=/install -r requirements.txt || true

FROM python:3.11-slim

ENV PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1 \
    PYTHONPATH=/app/shared:/app/service \
    SERVICE_NAME=isdp-autopilot \
    SERVICE_PORT=8111

RUN apt-get update && apt-get install -y --no-install-recommends \
    curl \
    libpq5 \
    && rm -rf /var/lib/apt/lists/*

RUN useradd -m -u 1000 -s /bin/bash appuser

WORKDIR /app

COPY --from=builder /install /usr/local
COPY shared /app/shared
COPY services/isdp/autopilot /app/service

RUN chown -R appuser:appuser /app

USER appuser

# Note: Autopilot is a library module. This healthcheck assumes a main.py exists.
HEALTHCHECK --interval=30s --timeout=10s --start-period=30s --retries=3 \
    CMD curl -f http://localhost:8111/health/live || curl -f http://localhost:8111/health || exit 1

EXPOSE 8111

WORKDIR /app/service

# Note: Add main.py to this service if standalone operation is needed
CMD ["python", "-c", "print('AutoPilot service is a library module. Add main.py for standalone operation.')"]
