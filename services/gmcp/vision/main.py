"""
GMCP Vision Service - Main Entry Point.

This service provides:
- Symbol detection in electrical diagrams (YOLO-based)
- Text recognition (OCR)
- Diagram parsing and topology extraction
- Image preprocessing

Performance targets:
- Detection accuracy: >95% for critical equipment
- P99 latency: <200ms per image
- Throughput: >10 images/second
"""

import base64
from contextlib import asynccontextmanager
from datetime import datetime
from io import BytesIO
from typing import Any, AsyncGenerator

import uvicorn
from fastapi import FastAPI, File, HTTPException, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field

from config import ServiceConfig, get_config

# Global state
_start_time: datetime | None = None
_config: ServiceConfig | None = None
_models_loaded: bool = False


class HealthResponse(BaseModel):
    """Health check response."""
    status: str
    timestamp: str
    version: str
    uptime_seconds: float
    models_loaded: bool


class BoundingBox(BaseModel):
    """Bounding box for detected object."""
    x1: float
    y1: float
    x2: float
    y2: float


class Detection(BaseModel):
    """Object detection result."""
    class_name: str
    confidence: float
    bbox: BoundingBox
    attributes: dict[str, Any] = Field(default_factory=dict)


class TextBlock(BaseModel):
    """Recognized text block."""
    text: str
    confidence: float
    bbox: BoundingBox
    language: str = "unknown"


class DiagramSymbol(BaseModel):
    """Parsed diagram symbol."""
    symbol_id: str
    symbol_type: str
    label: str | None = None
    position: tuple[float, float]
    bbox: BoundingBox
    confidence: float
    properties: dict[str, Any] = Field(default_factory=dict)


class Connection(BaseModel):
    """Connection between symbols."""
    source_id: str
    target_id: str
    connection_type: str = "wire"
    endpoints: list[tuple[float, float]] = Field(default_factory=list)


class DetectionResponse(BaseModel):
    """Symbol detection response."""
    detections: list[Detection]
    total: int
    processing_time_ms: float


class OCRResponse(BaseModel):
    """OCR response."""
    text_blocks: list[TextBlock]
    full_text: str
    processing_time_ms: float


class DiagramParseResponse(BaseModel):
    """Diagram parsing response."""
    symbols: list[DiagramSymbol]
    connections: list[Connection]
    metadata: dict[str, Any]
    processing_time_ms: float


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncGenerator[None, None]:
    """Application lifespan manager."""
    global _start_time, _config, _models_loaded

    _start_time = datetime.now()
    _config = get_config()
    _models_loaded = True  # Would load YOLO and OCR models here

    print(f"GMCP Vision Service started on {_config.host}:{_config.port}")

    yield

    print("Shutting down GMCP Vision Service...")


app = FastAPI(
    title="GMCP Vision Service",
    description="Image recognition and diagram parsing for power grid",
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
        models_loaded=_models_loaded,
    )


@app.get("/ready")
async def readiness_check() -> dict:
    """Readiness check endpoint."""
    if not _models_loaded:
        raise HTTPException(status_code=503, detail="Models not loaded")
    return {"ready": True}


def generate_mock_detections(num: int = 5) -> list[Detection]:
    """Generate mock detections for demonstration."""
    import random

    classes = ["transformer", "breaker", "switch", "busbar", "load"]
    detections = []

    for i in range(num):
        x1, y1 = random.uniform(0, 400), random.uniform(0, 400)
        w, h = random.uniform(50, 100), random.uniform(50, 100)

        detections.append(
            Detection(
                class_name=random.choice(classes),
                confidence=random.uniform(0.7, 0.99),
                bbox=BoundingBox(x1=x1, y1=y1, x2=x1 + w, y2=y1 + h),
                attributes={},
            )
        )

    return detections


@app.post("/api/v1/detect", response_model=DetectionResponse)
async def detect_symbols(file: UploadFile = File(...)) -> DetectionResponse:
    """
    Detect symbols in an electrical diagram image.

    Supports JPEG, PNG, BMP formats.
    """
    start = datetime.now()

    # Validate file type
    if file.content_type not in ["image/jpeg", "image/png", "image/bmp"]:
        raise HTTPException(
            status_code=400,
            detail=f"Unsupported file type: {file.content_type}"
        )

    # Read image (would process with YOLO in production)
    content = await file.read()

    # Mock detection
    detections = generate_mock_detections(5)

    processing_time = (datetime.now() - start).total_seconds() * 1000

    return DetectionResponse(
        detections=detections,
        total=len(detections),
        processing_time_ms=processing_time,
    )


@app.post("/api/v1/ocr", response_model=OCRResponse)
async def recognize_text(file: UploadFile = File(...)) -> OCRResponse:
    """
    Perform OCR on an image.

    Extracts text from diagrams, labels, and documents.
    """
    start = datetime.now()

    # Read image
    content = await file.read()

    # Mock OCR results
    text_blocks = [
        TextBlock(
            text="主变压器 #1",
            confidence=0.95,
            bbox=BoundingBox(x1=100, y1=50, x2=200, y2=80),
            language="zh",
        ),
        TextBlock(
            text="220kV",
            confidence=0.98,
            bbox=BoundingBox(x1=150, y1=100, x2=210, y2=120),
            language="en",
        ),
    ]

    full_text = " ".join(tb.text for tb in text_blocks)
    processing_time = (datetime.now() - start).total_seconds() * 1000

    return OCRResponse(
        text_blocks=text_blocks,
        full_text=full_text,
        processing_time_ms=processing_time,
    )


@app.post("/api/v1/parse-diagram", response_model=DiagramParseResponse)
async def parse_diagram(file: UploadFile = File(...)) -> DiagramParseResponse:
    """
    Parse an electrical diagram to extract topology.

    Combines symbol detection and OCR to build a graph representation.
    """
    start = datetime.now()

    # Read image
    content = await file.read()

    # Mock parsing results
    symbols = [
        DiagramSymbol(
            symbol_id="sym_001",
            symbol_type="transformer",
            label="主变#1",
            position=(200, 150),
            bbox=BoundingBox(x1=150, y1=100, x2=250, y2=200),
            confidence=0.95,
        ),
        DiagramSymbol(
            symbol_id="sym_002",
            symbol_type="breaker",
            label="QF1",
            position=(200, 300),
            bbox=BoundingBox(x1=180, y1=280, x2=220, y2=320),
            confidence=0.92,
        ),
        DiagramSymbol(
            symbol_id="sym_003",
            symbol_type="busbar",
            label="220kV母线",
            position=(200, 400),
            bbox=BoundingBox(x1=50, y1=390, x2=350, y2=410),
            confidence=0.98,
        ),
    ]

    connections = [
        Connection(
            source_id="sym_001",
            target_id="sym_002",
            connection_type="wire",
            endpoints=[(200, 200), (200, 280)],
        ),
        Connection(
            source_id="sym_002",
            target_id="sym_003",
            connection_type="wire",
            endpoints=[(200, 320), (200, 390)],
        ),
    ]

    processing_time = (datetime.now() - start).total_seconds() * 1000

    return DiagramParseResponse(
        symbols=symbols,
        connections=connections,
        metadata={
            "image_size": (640, 480),
            "detected_voltage_levels": ["220kV"],
        },
        processing_time_ms=processing_time,
    )


@app.get("/api/v1/symbol-classes")
async def get_symbol_classes() -> dict:
    """Get supported symbol classes."""
    if _config is None:
        raise HTTPException(status_code=503, detail="Service not initialized")
    return {
        "classes": _config.diagram.symbol_classes,
        "total": len(_config.diagram.symbol_classes),
    }


@app.get("/api/v1/config")
async def get_service_config() -> dict:
    """Get current service configuration."""
    if _config is None:
        raise HTTPException(status_code=503, detail="Service not initialized")
    return {
        "service_name": _config.service_name,
        "version": _config.service_version,
        "yolo": {
            "confidence_threshold": _config.yolo.confidence_threshold,
            "image_size": _config.yolo.image_size,
        },
        "ocr": {
            "engine": _config.ocr.engine,
            "language": _config.ocr.language,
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
        log_level=config.log_level.lower(),
        workers=1 if config.debug else config.workers,
    )


if __name__ == "__main__":
    main()
