# ==============================================================================
# FCDS Alarm Fusion Service Dockerfile
# ==============================================================================
# Build:
#   docker build -t grid-autopilot/fcds-alarm-fusion:latest .
#   (from project root)
#   docker build -f services/fcds/alarm-fusion/Dockerfile -t grid-autopilot/fcds-alarm-fusion:latest .
#
# Run:
#   docker run -p 8201:8201 -e JWT_SECRET_KEY=your-secret grid-autopilot/fcds-alarm-fusion:latest
# ==============================================================================

# Stage 1: Builder
FROM python:3.11-slim AS builder

WORKDIR /build

# Install build dependencies
RUN apt-get update && apt-get install -y --no-install-recommends \
    gcc \
    g++ \
    libpq-dev \
    && rm -rf /var/lib/apt/lists/*

# Copy and install service requirements
COPY services/fcds/alarm-fusion/requirements.txt ./requirements.txt
RUN pip install --no-cache-dir --prefix=/install -r requirements.txt

# Stage 2: Runtime
FROM python:3.11-slim

# Environment variables
ENV PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1 \
    PYTHONPATH=/app/shared:/app/service \
    SERVICE_NAME=fcds-alarm-fusion \
    SERVICE_PORT=8201

# Install runtime dependencies
RUN apt-get update && apt-get install -y --no-install-recommends \
    curl \
    libpq5 \
    && rm -rf /var/lib/apt/lists/*

# Create non-root user
RUN useradd -m -u 1000 -s /bin/bash appuser

WORKDIR /app

# Copy Python packages from builder
COPY --from=builder /install /usr/local

# Copy shared modules
COPY shared /app/shared

# Copy service code
COPY services/fcds/alarm-fusion /app/service

# Set ownership
RUN chown -R appuser:appuser /app

USER appuser

# Health check
HEALTHCHECK --interval=30s --timeout=10s --start-period=30s --retries=3 \
    CMD curl -f http://localhost:8201/health/live || curl -f http://localhost:8201/health || exit 1

EXPOSE 8201

WORKDIR /app/service

CMD ["python", "main.py"]
