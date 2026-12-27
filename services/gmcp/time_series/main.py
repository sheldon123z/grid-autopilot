"""
GMCP Time-Series Analysis Service - Main Entry Point.

This service provides:
- Time-series preprocessing (imputation, outlier removal, alignment)
- Feature extraction (statistical, spectral, deep learning)
- Anomaly detection
- Forecasting

Performance targets:
- Feature extraction: P99 <100ms per batch
- Anomaly detection: P99 <50ms per sample
- Throughput: >1000 samples/second
"""

import logging
import os
import sys
from collections.abc import AsyncGenerator
from contextlib import asynccontextmanager
from datetime import datetime
from pathlib import Path
from typing import Any

import uvicorn
from fastapi import Depends, FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field

# ==============================================================================
# Path Configuration (Backward Compatibility Shim)
# ==============================================================================
# In production (Docker), PYTHONPATH is set via environment variable.
# This shim provides backward compatibility for local development without Docker.
if not os.environ.get("PYTHONPATH"):
    _service_dir = Path(__file__).parent.resolve()
    _shared_dir = _service_dir.parents[2] / "shared"
    if str(_shared_dir) not in sys.path:
        sys.path.append(str(_shared_dir))
    if str(_service_dir) not in sys.path:
        sys.path.insert(0, str(_service_dir))
# ==============================================================================

from auth import (
    TokenData,
    get_current_user_with_org,
)
from auth.integration_template import setup_service_auth
from config import ServiceConfig, get_config
from errors import (
    ServiceUnavailableError,
    setup_fastapi_error_handlers,
)
from health import (
    HealthChecker,
)
from routers.forecast import router as forecast_router
from routers.model_management import router as model_management_router
from telemetry import (
    add_span_attribute,
    setup_fastapi_tracing,
    setup_tracing,
)

logger = logging.getLogger(__name__)

# Global state
_start_time: datetime | None = None
_config: ServiceConfig | None = None
_model_loaded: bool = False
_health_checker: HealthChecker | None = None


class HealthResponse(BaseModel):
    """Health check response."""

    status: str
    timestamp: str
    version: str
    uptime_seconds: float
    model_loaded: bool


class TimeSeriesRequest(BaseModel):
    """Request for time-series analysis."""

    data: list[float] = Field(..., description="Time series data points")
    timestamps: list[str] | None = Field(None, description="Optional timestamps")
    measurement_type: str = Field(default="unknown", description="Type of measurement")
    extract_features: bool = Field(default=True, description="Extract features")
    detect_anomalies: bool = Field(default=True, description="Detect anomalies")


class FeatureResponse(BaseModel):
    """Feature extraction response."""

    statistical_features: dict[str, float]
    spectral_features: dict[str, float] | None = None
    deep_features: list[float] | None = None


class AnomalyResponse(BaseModel):
    """Anomaly detection response."""

    anomalies: list[dict[str, Any]]
    total_anomalies: int
    anomaly_ratio: float


class TimeSeriesResponse(BaseModel):
    """Combined time-series analysis response."""

    features: FeatureResponse | None = None
    anomalies: AnomalyResponse | None = None
    processing_time_ms: float


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncGenerator[None, None]:
    """Application lifespan manager."""
    global _start_time, _config, _model_loaded, _health_checker

    _start_time = datetime.now()
    _config = get_config()

    # Initialize authentication
    setup_service_auth(app, jwt_secret_key=_config.jwt_secret_key, service_name="gmcp-time-series")

    # Initialize distributed tracing
    setup_tracing(
        service_name="gmcp-time-series",
        console_export=True,
        sampling_rate=1.0,  # 100% sampling in development
    )

    # Load model
    _model_loaded = True  # Would load actual model here

    # Initialize health checker
    _health_checker = HealthChecker(
        service_name="gmcp-time-series",
        version="1.0.0",
    )

    # Register health checks
    async def check_model() -> tuple[bool, str]:
        """Check if model is loaded."""
        if not _model_loaded:
            return False, "Model not loaded"
        return True, "Model loaded"

    _health_checker.add_check(
        "model",
        check_model,
        timeout=2.0,
        required_for_readiness=True,
    )

    # Initialize custom model index
    from models_store import ModelIndex

    model_index = ModelIndex.get_instance()
    logger.info("Custom model index initialized: %d models found", model_index.count())

    logger.info("GMCP Time-Series Service started on %s:%s", _config.host, _config.port)

    yield

    logger.info("Shutting down GMCP Time-Series Service...")


app = FastAPI(
    title="GMCP Time-Series Analysis Service",
    description="Time-series feature extraction and anomaly detection",
    version="1.0.0",
    lifespan=lifespan,
)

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
setup_fastapi_tracing(app, service_name="gmcp-time-series")

# Include routers
app.include_router(forecast_router, prefix="/gmcp/time-series")
app.include_router(model_management_router, prefix="/gmcp/time-series")


@app.get("/health")
async def health_check() -> dict:
    """Detailed health check with all component statuses."""
    if _health_checker is None:
        raise ServiceUnavailableError("gmcp-time-series", "Health checker not initialized")
    return _health_checker.health()


@app.get("/health/live")
async def liveness_check() -> dict:
    """Kubernetes liveness probe - is service running?"""
    if _health_checker is None:
        raise ServiceUnavailableError("gmcp-time-series", "Health checker not initialized")
    return _health_checker.liveness()


@app.get("/health/ready")
async def readiness_check() -> dict:
    """Kubernetes readiness probe - is service ready for traffic?"""
    if _health_checker is None:
        raise ServiceUnavailableError("gmcp-time-series", "Health checker not initialized")
    return _health_checker.readiness()


def compute_statistical_features(data: list[float]) -> dict[str, float]:
    """Compute statistical features from time series."""
    import statistics

    if not data:
        return {}

    n = len(data)
    mean = statistics.mean(data)
    std = statistics.stdev(data) if n > 1 else 0.0
    sorted_data = sorted(data)

    return {
        "mean": mean,
        "std": std,
        "min": min(data),
        "max": max(data),
        "median": statistics.median(data),
        "q25": sorted_data[n // 4] if n >= 4 else sorted_data[0],
        "q75": sorted_data[3 * n // 4] if n >= 4 else sorted_data[-1],
        "iqr": (sorted_data[3 * n // 4] - sorted_data[n // 4]) if n >= 4 else 0.0,
        "skewness": sum((x - mean) ** 3 for x in data) / (n * std**3) if std > 0 else 0.0,
        "kurtosis": sum((x - mean) ** 4 for x in data) / (n * std**4) - 3 if std > 0 else 0.0,
        "range": max(data) - min(data),
        "cv": std / abs(mean) if mean != 0 else 0.0,
    }


def detect_anomalies_simple(data: list[float], threshold: float = 3.0) -> list[dict[str, Any]]:
    """Simple z-score based anomaly detection."""
    import statistics

    if len(data) < 2:
        return []

    mean = statistics.mean(data)
    std = statistics.stdev(data)

    anomalies = []
    for i, value in enumerate(data):
        z_score = abs(value - mean) / std if std > 0 else 0.0
        if z_score > threshold:
            anomalies.append(
                {
                    "index": i,
                    "value": value,
                    "z_score": z_score,
                    "is_anomaly": True,
                    "type": "point",
                }
            )

    return anomalies


@app.post("/api/v1/analyze", response_model=TimeSeriesResponse)
async def analyze_time_series(
    request: TimeSeriesRequest, current_user: TokenData = Depends(get_current_user_with_org)
) -> TimeSeriesResponse:
    """
    Analyze time series data.

    Performs feature extraction and anomaly detection based on request parameters.
    Requires authentication.
    """
    add_span_attribute("user_id", current_user.user_id)
    add_span_attribute("organization_id", str(current_user.organization_id))
    start = datetime.now()

    features = None
    anomalies = None

    if request.extract_features:
        stat_features = compute_statistical_features(request.data)
        features = FeatureResponse(
            statistical_features=stat_features,
            spectral_features=None,
            deep_features=None,
        )

    if request.detect_anomalies:
        detected = detect_anomalies_simple(request.data)
        anomalies = AnomalyResponse(
            anomalies=detected,
            total_anomalies=len(detected),
            anomaly_ratio=len(detected) / len(request.data) if request.data else 0.0,
        )

    processing_time = (datetime.now() - start).total_seconds() * 1000

    return TimeSeriesResponse(
        features=features,
        anomalies=anomalies,
        processing_time_ms=processing_time,
    )


@app.post("/api/v1/features", response_model=FeatureResponse)
async def extract_features(
    request: TimeSeriesRequest, current_user: TokenData = Depends(get_current_user_with_org)
) -> FeatureResponse:
    """Extract features from time series data. Requires authentication."""
    add_span_attribute("user_id", current_user.user_id)
    add_span_attribute("organization_id", str(current_user.organization_id))
    stat_features = compute_statistical_features(request.data)
    return FeatureResponse(
        statistical_features=stat_features,
        spectral_features=None,
        deep_features=None,
    )


@app.post("/api/v1/anomalies", response_model=AnomalyResponse)
async def detect_anomalies(
    request: TimeSeriesRequest, current_user: TokenData = Depends(get_current_user_with_org)
) -> AnomalyResponse:
    """Detect anomalies in time series data. Requires authentication."""
    add_span_attribute("user_id", current_user.user_id)
    add_span_attribute("organization_id", str(current_user.organization_id))
    detected = detect_anomalies_simple(request.data)
    return AnomalyResponse(
        anomalies=detected,
        total_anomalies=len(detected),
        anomaly_ratio=len(detected) / len(request.data) if request.data else 0.0,
    )


@app.get("/api/v1/config")
async def get_service_config(current_user: TokenData = Depends(get_current_user_with_org)) -> dict:
    """Get current service configuration. Requires authentication."""
    add_span_attribute("user_id", current_user.user_id)
    add_span_attribute("organization_id", str(current_user.organization_id))
    if _config is None:
        raise HTTPException(status_code=503, detail="Service not initialized")
    return {
        "service_name": _config.service_name,
        "version": _config.service_version,
        "transformer": {
            "input_dim": _config.transformer.input_dim,
            "hidden_dim": _config.transformer.hidden_dim,
            "output_dim": _config.transformer.output_dim,
            "num_heads": _config.transformer.num_heads,
            "num_layers": _config.transformer.num_layers,
        },
    }


def main() -> None:
    """Main entry point."""
    config = get_config()

    uvicorn.run(
        "main:app",
        host=config.host,
        port=config.port,
        reload=config.debug,
        log_level=config.log_level.value.lower(),
        workers=1 if config.debug else config.workers,
    )


if __name__ == "__main__":
    main()
