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

import asyncio
import signal
from contextlib import asynccontextmanager
from datetime import datetime
from typing import Any, AsyncGenerator

import uvicorn
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field

from config import ServiceConfig, get_config

# Global state
_start_time: datetime | None = None
_config: ServiceConfig | None = None
_model_loaded: bool = False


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
    global _start_time, _config, _model_loaded

    _start_time = datetime.now()
    _config = get_config()
    _model_loaded = True  # Would load actual model here

    print(f"GMCP Time-Series Service started on {_config.host}:{_config.port}")

    yield

    print("Shutting down GMCP Time-Series Service...")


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
        model_loaded=_model_loaded,
    )


@app.get("/ready")
async def readiness_check() -> dict:
    """Readiness check endpoint."""
    if not _model_loaded:
        raise HTTPException(status_code=503, detail="Model not loaded")
    return {"ready": True}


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
            anomalies.append({
                "index": i,
                "value": value,
                "z_score": z_score,
                "is_anomaly": True,
                "type": "point",
            })

    return anomalies


@app.post("/api/v1/analyze", response_model=TimeSeriesResponse)
async def analyze_time_series(request: TimeSeriesRequest) -> TimeSeriesResponse:
    """
    Analyze time series data.

    Performs feature extraction and anomaly detection based on request parameters.
    """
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
async def extract_features(request: TimeSeriesRequest) -> FeatureResponse:
    """Extract features from time series data."""
    stat_features = compute_statistical_features(request.data)
    return FeatureResponse(
        statistical_features=stat_features,
        spectral_features=None,
        deep_features=None,
    )


@app.post("/api/v1/anomalies", response_model=AnomalyResponse)
async def detect_anomalies(request: TimeSeriesRequest) -> AnomalyResponse:
    """Detect anomalies in time series data."""
    detected = detect_anomalies_simple(request.data)
    return AnomalyResponse(
        anomalies=detected,
        total_anomalies=len(detected),
        anomaly_ratio=len(detected) / len(request.data) if request.data else 0.0,
    )


@app.get("/api/v1/config")
async def get_service_config() -> dict:
    """Get current service configuration."""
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
