"""
GMCP Data Ingestion Service - Main Entry Point.

This service handles multi-source data ingestion from SCADA, PMU, and CDC sources,
providing unified data normalization, quality checking, and Kafka publishing.

Performance targets:
- Throughput: >10,000 points/second per source
- Latency: P99 <20ms from reception to Kafka publish
- Availability: 99.9%
"""

import asyncio
import os
import signal
import sys
from collections.abc import AsyncGenerator
from contextlib import asynccontextmanager
from datetime import datetime
from pathlib import Path

import uvicorn
from fastapi import Depends, FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field

# ==============================================================================
# Path Configuration (Backward Compatibility Shim)
# ==============================================================================
# In production (Docker), PYTHONPATH is set via environment variable.
# This shim provides backward compatibility for local development without Docker.
# Once all services are migrated, consider removing this shim.
if not os.environ.get("PYTHONPATH"):
    _service_dir = Path(__file__).parent.resolve()
    _shared_dir = _service_dir.parents[2] / "shared"
    if str(_shared_dir) not in sys.path:
        sys.path.append(str(_shared_dir))
    if str(_service_dir) not in sys.path:
        sys.path.insert(0, str(_service_dir))
# ==============================================================================

from adapters.base import AdapterState
from auth import (
    TokenData,
    get_current_user_with_org,
    require_permission,
)
from auth.integration_template import setup_service_auth
from config import ServiceSettings, get_settings
from errors import (
    ServiceUnavailableError,
    setup_fastapi_error_handlers,
)
from health import (
    HealthChecker,
)
from processors.normalizer import DataNormalizer
from publishers.kafka_publisher import KafkaPublisher
from quality.checker import QualityChecker
from telemetry import (
    add_span_attribute,
    add_span_event,
    setup_fastapi_tracing,
    setup_tracing,
)


class HealthResponse(BaseModel):
    """Health check response."""

    status: str = Field(..., description="Service health status")
    timestamp: str = Field(..., description="Current timestamp")
    version: str = Field(default="1.0.0", description="Service version")
    uptime_seconds: float = Field(default=0.0, description="Service uptime")


class MetricsResponse(BaseModel):
    """Metrics response."""

    total_points_received: int = 0
    total_points_published: int = 0
    total_points_rejected: int = 0
    active_sources: int = 0
    sources: dict = Field(default_factory=dict)


class SourceStatus(BaseModel):
    """Data source status."""

    source_id: str
    name: str
    state: str
    points_received: int = 0
    last_data_time: str | None = None


# Global service state
_start_time: datetime | None = None
_settings: ServiceSettings | None = None
_normalizer: DataNormalizer | None = None
_quality_checker: QualityChecker | None = None
_publisher: KafkaPublisher | None = None
_health_checker: HealthChecker | None = None
_shutdown_event: asyncio.Event | None = None


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncGenerator[None, None]:
    """Application lifespan manager."""
    global _start_time, _settings, _normalizer, _quality_checker, _publisher, _health_checker, _shutdown_event

    _start_time = datetime.now()
    _settings = get_settings()
    _shutdown_event = asyncio.Event()

    # Initialize authentication
    setup_service_auth(
        app,
        jwt_secret_key=(
            _settings.jwt_secret_key
            if hasattr(_settings, "jwt_secret_key")
            else "dev-secret-key-change-in-production"
        ),
        service_name="gmcp-data-ingestion",
    )

    # Initialize distributed tracing
    setup_tracing(
        service_name="gmcp-data-ingestion",
        console_export=True,
        sampling_rate=1.0,  # 100% sampling in development
    )

    # Initialize components
    _normalizer = DataNormalizer()
    _quality_checker = QualityChecker(_settings.quality)
    _publisher = KafkaPublisher(_settings.kafka)

    # Start publisher
    await _publisher.start()

    # Initialize health checker
    _health_checker = HealthChecker(
        service_name="gmcp-data-ingestion",
        version="1.0.0",
    )

    # Register health checks
    async def check_normalizer() -> tuple[bool, str]:
        """Check if normalizer is initialized."""
        if _normalizer is None:
            return False, "Normalizer not initialized"
        return True, "Normalizer ready"

    async def check_quality_checker() -> tuple[bool, str]:
        """Check if quality checker is initialized."""
        if _quality_checker is None:
            return False, "Quality checker not initialized"
        return True, "Quality checker ready"

    async def check_publisher() -> tuple[bool, str]:
        """Check if Kafka publisher is connected."""
        if _publisher is None:
            return False, "Publisher not initialized"
        if _publisher.state != AdapterState.CONNECTED:
            return False, f"Publisher state: {_publisher.state.value}"
        return True, "Publisher connected"

    _health_checker.add_check(
        "normalizer",
        check_normalizer,
        timeout=2.0,
        required_for_readiness=True,
    )

    _health_checker.add_check(
        "quality_checker",
        check_quality_checker,
        timeout=2.0,
        required_for_readiness=True,
    )

    _health_checker.add_check(
        "kafka_publisher",
        check_publisher,
        timeout=2.0,
        required_for_readiness=True,
    )

    print(f"GMCP Data Ingestion Service started on {_settings.host}:{_settings.port}")

    yield

    # Cleanup
    print("Shutting down GMCP Data Ingestion Service...")
    if _publisher:
        await _publisher.stop()
    _shutdown_event.set()


# Create FastAPI application
app = FastAPI(
    title="GMCP Data Ingestion Service",
    description="Multi-source data ingestion for Grid Multi-modal Cognition Platform",
    version="1.0.0",
    lifespan=lifespan,
)

# Add CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Setup global error handlers
setup_fastapi_error_handlers(app)

# Setup FastAPI tracing
setup_fastapi_tracing(app, service_name="gmcp-data-ingestion")


@app.get("/health")
async def health_check() -> dict:
    """Detailed health check with all component statuses."""
    if _health_checker is None:
        raise ServiceUnavailableError("gmcp-data-ingestion", "Health checker not initialized")
    return _health_checker.health()


@app.get("/health/live")
async def liveness_check() -> dict:
    """Kubernetes liveness probe - is service running?"""
    if _health_checker is None:
        raise ServiceUnavailableError("gmcp-data-ingestion", "Health checker not initialized")
    return _health_checker.liveness()


@app.get("/health/ready")
async def readiness_check() -> dict:
    """Kubernetes readiness probe - is service ready for traffic?"""
    if _health_checker is None:
        raise ServiceUnavailableError("gmcp-data-ingestion", "Health checker not initialized")
    return _health_checker.readiness()


@app.get("/metrics", response_model=MetricsResponse)
async def get_metrics() -> MetricsResponse:
    """Get service metrics."""
    if _publisher is None:
        raise HTTPException(status_code=503, detail="Service not initialized")

    return MetricsResponse(
        total_points_received=_publisher.metrics.get("points_received", 0),
        total_points_published=_publisher.metrics.get("points_published", 0),
        total_points_rejected=_publisher.metrics.get("points_rejected", 0),
        active_sources=_publisher.metrics.get("active_sources", 0),
        sources=_publisher.metrics.get("sources", {}),
    )


@app.get("/api/v1/sources")
async def list_sources(
    current_user: TokenData = Depends(get_current_user_with_org),
) -> list[SourceStatus]:
    """
    List all configured data sources.

    Requires authentication. Returns sources filtered by user's organization.
    """
    if _settings is None:
        raise HTTPException(status_code=503, detail="Service not initialized")

    # TODO: Filter sources by organization_id when organization support is added
    # For now, return all sources with audit logging
    add_span_attribute("user_id", current_user.user_id)
    add_span_attribute("organization_id", str(current_user.organization_id))

    sources = []
    for source_config in _settings.sources:
        sources.append(
            SourceStatus(
                source_id=source_config.id,
                name=source_config.name,
                state=AdapterState.UNKNOWN.value,
                points_received=0,
                last_data_time=None,
            )
        )
    return sources


@app.get("/api/v1/sources/{source_id}")
async def get_source(
    source_id: str, current_user: TokenData = Depends(get_current_user_with_org)
) -> SourceStatus:
    """
    Get status of a specific data source.

    Requires authentication. Returns source if accessible by user's organization.
    """
    if _settings is None:
        raise HTTPException(status_code=503, detail="Service not initialized")

    # TODO: Check if source belongs to user's organization
    add_span_attribute("user_id", current_user.user_id)
    add_span_attribute("organization_id", str(current_user.organization_id))
    add_span_attribute("source_id", source_id)

    for source_config in _settings.sources:
        if source_config.id == source_id:
            return SourceStatus(
                source_id=source_config.id,
                name=source_config.name,
                state=AdapterState.UNKNOWN.value,
                points_received=0,
                last_data_time=None,
            )
    raise HTTPException(status_code=404, detail=f"Source {source_id} not found")


@app.post("/api/v1/sources/{source_id}/start")
async def start_source(
    source_id: str, current_user: TokenData = Depends(require_permission("write:sources", "admin"))
) -> dict:
    """
    Start a data source.

    Requires "write:sources" or "admin" permission.
    """
    # Placeholder - would connect to actual adapter
    add_span_attribute("user_id", current_user.user_id)
    add_span_attribute("organization_id", str(current_user.organization_id))
    add_span_attribute("source_id", source_id)
    add_span_event("source_start_requested")

    return {"message": f"Source {source_id} start requested", "status": "pending"}


@app.post("/api/v1/sources/{source_id}/stop")
async def stop_source(
    source_id: str, current_user: TokenData = Depends(require_permission("write:sources", "admin"))
) -> dict:
    """
    Stop a data source.

    Requires "write:sources" or "admin" permission.
    """
    # Placeholder - would stop actual adapter
    add_span_attribute("user_id", current_user.user_id)
    add_span_attribute("organization_id", str(current_user.organization_id))
    add_span_attribute("source_id", source_id)
    add_span_event("source_stop_requested")

    return {"message": f"Source {source_id} stop requested", "status": "pending"}


def handle_shutdown(signum: int, frame) -> None:
    """Handle shutdown signals."""
    print(f"Received signal {signum}, initiating shutdown...")
    if _shutdown_event:
        _shutdown_event.set()


def main() -> None:
    """Main entry point."""
    # Register signal handlers
    signal.signal(signal.SIGTERM, handle_shutdown)
    signal.signal(signal.SIGINT, handle_shutdown)

    settings = get_settings()

    uvicorn.run(
        "main:app",
        host=settings.host,
        port=settings.port,
        reload=settings.debug,
        log_level=settings.log_level.lower(),
        workers=1 if settings.debug else settings.worker_count,
    )


if __name__ == "__main__":
    main()
