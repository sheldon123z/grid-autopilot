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
import signal
import sys
from contextlib import asynccontextmanager
from datetime import datetime
from typing import AsyncGenerator

import uvicorn
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field

from config import ServiceSettings, get_settings
from processors.normalizer import DataNormalizer
from quality.checker import QualityChecker
from publishers.kafka_publisher import KafkaPublisher
from adapters.base import AdapterState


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
_shutdown_event: asyncio.Event | None = None


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncGenerator[None, None]:
    """Application lifespan manager."""
    global _start_time, _settings, _normalizer, _quality_checker, _publisher, _shutdown_event

    _start_time = datetime.now()
    _settings = get_settings()
    _shutdown_event = asyncio.Event()

    # Initialize components
    _normalizer = DataNormalizer()
    _quality_checker = QualityChecker(_settings.quality)
    _publisher = KafkaPublisher(_settings.kafka)

    # Start publisher
    await _publisher.start()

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


@app.get("/health", response_model=HealthResponse)
async def health_check() -> HealthResponse:
    """Health check endpoint."""
    uptime = 0.0
    if _start_time:
        uptime = (datetime.now() - _start_time).total_seconds()

    return HealthResponse(
        status="healthy",
        timestamp=datetime.now().isoformat(),
        version="1.0.0",
        uptime_seconds=uptime,
    )


@app.get("/ready")
async def readiness_check() -> dict:
    """Readiness check endpoint."""
    ready = _publisher is not None and _publisher.is_connected
    if not ready:
        raise HTTPException(status_code=503, detail="Service not ready")
    return {"ready": True}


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
async def list_sources() -> list[SourceStatus]:
    """List all configured data sources."""
    if _settings is None:
        raise HTTPException(status_code=503, detail="Service not initialized")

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
async def get_source(source_id: str) -> SourceStatus:
    """Get status of a specific data source."""
    if _settings is None:
        raise HTTPException(status_code=503, detail="Service not initialized")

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
async def start_source(source_id: str) -> dict:
    """Start a data source."""
    # Placeholder - would connect to actual adapter
    return {"message": f"Source {source_id} start requested", "status": "pending"}


@app.post("/api/v1/sources/{source_id}/stop")
async def stop_source(source_id: str) -> dict:
    """Stop a data source."""
    # Placeholder - would stop actual adapter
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
