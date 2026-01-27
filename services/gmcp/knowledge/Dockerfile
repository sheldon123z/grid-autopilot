# ==============================================================================
# GMCP Knowledge Graph Service Dockerfile
# ==============================================================================
# Build:
#   docker build -f services/gmcp/knowledge/Dockerfile -t grid-autopilot/gmcp-knowledge:latest .
#
# Run:
#   docker run -p 8007:8007 -e JWT_SECRET_KEY=your-secret grid-autopilot/gmcp-knowledge:latest
# ==============================================================================

# Stage 1: Builder
FROM python:3.11-slim AS builder

WORKDIR /build

RUN apt-get update && apt-get install -y --no-install-recommends \
    gcc \
    g++ \
    libpq-dev \
    && rm -rf /var/lib/apt/lists/*

COPY services/gmcp/knowledge/requirements.txt ./requirements.txt
RUN pip install --no-cache-dir --prefix=/install -r requirements.txt

# Stage 2: Runtime
FROM python:3.11-slim

ENV PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1 \
    PYTHONPATH=/app/shared:/app/service \
    SERVICE_NAME=gmcp-knowledge \
    SERVICE_PORT=8007

RUN apt-get update && apt-get install -y --no-install-recommends \
    curl \
    libpq5 \
    && rm -rf /var/lib/apt/lists/*

RUN useradd -m -u 1000 -s /bin/bash appuser

WORKDIR /app

COPY --from=builder /install /usr/local
COPY shared /app/shared
COPY services/gmcp/knowledge /app/service

RUN chown -R appuser:appuser /app

USER appuser

HEALTHCHECK --interval=30s --timeout=10s --start-period=30s --retries=3 \
    CMD curl -f http://localhost:8007/health/live || curl -f http://localhost:8007/health || exit 1

EXPOSE 8007

WORKDIR /app/service

CMD ["python", "main.py"]
