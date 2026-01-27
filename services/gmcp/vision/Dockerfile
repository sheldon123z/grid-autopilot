# ==============================================================================
# GMCP Vision Service Dockerfile
# ==============================================================================
# Build:
#   docker build -f services/gmcp/vision/Dockerfile -t grid-autopilot/gmcp-vision:latest .
#
# Run:
#   docker run -p 8003:8003 -e JWT_SECRET_KEY=your-secret grid-autopilot/gmcp-vision:latest
# ==============================================================================

# Stage 1: Builder
FROM python:3.11-slim AS builder

WORKDIR /build

RUN apt-get update && apt-get install -y --no-install-recommends \
    gcc \
    g++ \
    libpq-dev \
    && rm -rf /var/lib/apt/lists/*

COPY services/gmcp/vision/requirements.txt ./requirements.txt
RUN pip install --no-cache-dir --prefix=/install -r requirements.txt

# Stage 2: Runtime
FROM python:3.11-slim

ENV PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1 \
    PYTHONPATH=/app/shared:/app/service \
    SERVICE_NAME=gmcp-vision \
    SERVICE_PORT=8003

RUN apt-get update && apt-get install -y --no-install-recommends \
    curl \
    libpq5 \
    libgl1-mesa-glx \
    libglib2.0-0 \
    && rm -rf /var/lib/apt/lists/*

RUN useradd -m -u 1000 -s /bin/bash appuser

WORKDIR /app

COPY --from=builder /install /usr/local
COPY shared /app/shared
COPY services/gmcp/vision /app/service

RUN chown -R appuser:appuser /app

USER appuser

HEALTHCHECK --interval=30s --timeout=10s --start-period=30s --retries=3 \
    CMD curl -f http://localhost:8003/health/live || curl -f http://localhost:8003/health || exit 1

EXPOSE 8003

WORKDIR /app/service

CMD ["python", "main.py"]
