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

import logging
import os
import sys
from collections.abc import AsyncGenerator
from contextlib import asynccontextmanager
from datetime import datetime
from pathlib import Path
from typing import Any

import uvicorn
from fastapi import Depends, FastAPI, File, HTTPException, UploadFile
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
from health import HealthChecker
from ocr_engine import OCREngine
from ocr_engine import TextBlock as OCRTextBlock
from telemetry import (
    add_span_attribute,
    setup_fastapi_tracing,
    setup_tracing,
)
from yolo_detector import Detection as YOLODetection
from yolo_detector import YOLODetector

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Global state
_start_time: datetime | None = None
_config: ServiceConfig | None = None
_yolo_detector: YOLODetector | None = None
_ocr_engine: OCREngine | None = None
_health_checker: HealthChecker | None = None


class HealthResponse(BaseModel):
    """Health check response."""

    status: str
    timestamp: str
    version: str
    uptime_seconds: float
    models_loaded: bool
    yolo_mode: str = "unknown"
    ocr_mode: str = "unknown"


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
    is_mock: bool = False


class OCRResponse(BaseModel):
    """OCR response."""

    text_blocks: list[TextBlock]
    full_text: str
    processing_time_ms: float
    is_mock: bool = False


class DiagramParseResponse(BaseModel):
    """Diagram parsing response."""

    symbols: list[DiagramSymbol]
    connections: list[Connection]
    metadata: dict[str, Any]
    processing_time_ms: float
    is_mock: bool = False


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncGenerator[None, None]:
    """Application lifespan manager."""
    global _start_time, _config, _yolo_detector, _ocr_engine, _health_checker

    _start_time = datetime.now()
    _config = get_config()

    # Initialize authentication
    setup_service_auth(app, jwt_secret_key=_config.jwt_secret_key, service_name="gmcp-vision")

    # Initialize distributed tracing
    setup_tracing(
        service_name="gmcp-vision",
        console_export=True,
        sampling_rate=1.0,
    )

    # Initialize YOLO detector
    logger.info("Initializing YOLO detector...")
    _yolo_detector = YOLODetector(_config.yolo)
    if not _yolo_detector.load_model():
        logger.warning("YOLO model load failed, using mock mode")

    # Initialize OCR engine
    logger.info("Initializing OCR engine...")
    _ocr_engine = OCREngine(_config.ocr)
    if not _ocr_engine.load_model():
        logger.warning("OCR model load failed, using mock mode")

    # Initialize health checker
    _health_checker = HealthChecker(
        service_name="gmcp-vision",
        version="1.0.0",
    )

    async def check_yolo() -> tuple[bool, str]:
        if _yolo_detector is None:
            return False, "YOLO detector not initialized"
        return True, f"YOLO ready ({'mock' if _yolo_detector.is_mock else 'real'} mode)"

    async def check_ocr() -> tuple[bool, str]:
        if _ocr_engine is None:
            return False, "OCR engine not initialized"
        return True, f"OCR ready ({'mock' if _ocr_engine.is_mock else 'real'} mode)"

    _health_checker.add_check("yolo_detector", check_yolo, timeout=2.0, required_for_readiness=True)
    _health_checker.add_check("ocr_engine", check_ocr, timeout=2.0, required_for_readiness=True)

    yolo_mode = "mock" if _yolo_detector.is_mock else "real"
    ocr_mode = "mock" if _ocr_engine.is_mock else "real"

    logger.info(
        f"GMCP Vision Service started on {_config.host}:{_config.port} "
        f"(YOLO: {yolo_mode}, OCR: {ocr_mode})"
    )

    yield

    logger.info("Shutting down GMCP Vision Service...")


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

# Setup global error handlers
setup_fastapi_error_handlers(app)

# Setup FastAPI tracing
setup_fastapi_tracing(app, service_name="gmcp-vision")


@app.get("/health")
async def health_check() -> dict:
    """Detailed health check with all component statuses."""
    if _health_checker is None:
        raise ServiceUnavailableError("gmcp-vision", "Health checker not initialized")
    return _health_checker.health()


@app.get("/health/live")
async def liveness_check() -> dict:
    """Kubernetes liveness probe - is service running?"""
    if _health_checker is None:
        raise ServiceUnavailableError("gmcp-vision", "Health checker not initialized")
    return _health_checker.liveness()


@app.get("/health/ready")
async def readiness_check() -> dict:
    """Kubernetes readiness probe - is service ready for traffic?"""
    if _health_checker is None:
        raise ServiceUnavailableError("gmcp-vision", "Health checker not initialized")
    return _health_checker.readiness()


@app.post("/api/v1/detect", response_model=DetectionResponse)
async def detect_symbols(
    file: UploadFile = File(...), current_user: TokenData = Depends(get_current_user_with_org)
) -> DetectionResponse:
    """
    Detect symbols in an electrical diagram image.

    Supports JPEG, PNG, BMP formats.
    Uses YOLO model for symbol detection.
    Requires authentication.
    """
    add_span_attribute("user_id", current_user.user_id)
    add_span_attribute("organization_id", str(current_user.organization_id))
    start = datetime.now()

    if _yolo_detector is None:
        raise HTTPException(status_code=503, detail="YOLO detector not initialized")

    # Validate file type
    if file.content_type not in ["image/jpeg", "image/png", "image/bmp"]:
        raise HTTPException(status_code=400, detail=f"Unsupported file type: {file.content_type}")

    # Read image
    content = await file.read()

    try:
        # Run detection
        yolo_detections = _yolo_detector.detect(content)

        # Convert to response format
        detections = [
            Detection(
                class_name=d.class_name,
                confidence=d.confidence,
                bbox=BoundingBox(
                    x1=d.bbox.x1,
                    y1=d.bbox.y1,
                    x2=d.bbox.x2,
                    y2=d.bbox.y2,
                ),
                attributes=d.attributes or {},
            )
            for d in yolo_detections
        ]

        processing_time = (datetime.now() - start).total_seconds() * 1000

        return DetectionResponse(
            detections=detections,
            total=len(detections),
            processing_time_ms=processing_time,
            is_mock=_yolo_detector.is_mock,
        )

    except Exception as e:
        logger.error(f"Detection failed: {e}", exc_info=True)
        # Return generic error message to avoid leaking internal details
        raise HTTPException(status_code=500, detail="Detection failed. Please check server logs.")


@app.post("/api/v1/ocr", response_model=OCRResponse)
async def recognize_text(
    file: UploadFile = File(...), current_user: TokenData = Depends(get_current_user_with_org)
) -> OCRResponse:
    """
    Perform OCR on an image.

    Extracts text from diagrams, labels, and documents.
    Uses PaddleOCR for Chinese/English text recognition.
    Requires authentication.
    """
    add_span_attribute("user_id", current_user.user_id)
    add_span_attribute("organization_id", str(current_user.organization_id))
    start = datetime.now()

    if _ocr_engine is None:
        raise HTTPException(status_code=503, detail="OCR engine not initialized")

    # Read image
    content = await file.read()

    try:
        # Run OCR
        ocr_blocks = _ocr_engine.recognize(content)

        # Convert to response format
        text_blocks = [
            TextBlock(
                text=tb.text,
                confidence=tb.confidence,
                bbox=BoundingBox(
                    x1=tb.bbox.x1,
                    y1=tb.bbox.y1,
                    x2=tb.bbox.x2,
                    y2=tb.bbox.y2,
                ),
                language=tb.language,
            )
            for tb in ocr_blocks
        ]

        full_text = _ocr_engine.get_full_text(ocr_blocks)
        processing_time = (datetime.now() - start).total_seconds() * 1000

        return OCRResponse(
            text_blocks=text_blocks,
            full_text=full_text,
            processing_time_ms=processing_time,
            is_mock=_ocr_engine.is_mock,
        )

    except Exception as e:
        logger.error(f"OCR failed: {e}", exc_info=True)
        # Return generic error message to avoid leaking internal details
        raise HTTPException(
            status_code=500, detail="OCR processing failed. Please check server logs."
        )


@app.post("/api/v1/parse-diagram", response_model=DiagramParseResponse)
async def parse_diagram(
    file: UploadFile = File(...), current_user: TokenData = Depends(get_current_user_with_org)
) -> DiagramParseResponse:
    """
    Parse an electrical diagram to extract topology.

    Combines symbol detection and OCR to build a graph representation.
    Requires authentication.
    """
    add_span_attribute("user_id", current_user.user_id)
    add_span_attribute("organization_id", str(current_user.organization_id))
    start = datetime.now()

    if _yolo_detector is None or _ocr_engine is None:
        raise HTTPException(status_code=503, detail="Models not initialized")

    # Read image
    content = await file.read()

    try:
        # Run detection
        yolo_detections = _yolo_detector.detect(content)

        # Run OCR
        ocr_blocks = _ocr_engine.recognize(content)

        # Build symbol list with labels
        symbols = []
        for i, det in enumerate(yolo_detections):
            symbol_id = f"sym_{i+1:03d}"

            # Find nearby text as label
            label = _find_label_for_symbol(det, ocr_blocks)

            symbols.append(
                DiagramSymbol(
                    symbol_id=symbol_id,
                    symbol_type=det.class_name,
                    label=label,
                    position=det.bbox.center,
                    bbox=BoundingBox(
                        x1=det.bbox.x1,
                        y1=det.bbox.y1,
                        x2=det.bbox.x2,
                        y2=det.bbox.y2,
                    ),
                    confidence=det.confidence,
                )
            )

        # Infer connections between symbols
        connections = _infer_connections(symbols)

        # Extract voltage levels from OCR
        voltage_levels = _extract_voltage_levels(ocr_blocks)

        processing_time = (datetime.now() - start).total_seconds() * 1000

        is_mock = _yolo_detector.is_mock or _ocr_engine.is_mock

        return DiagramParseResponse(
            symbols=symbols,
            connections=connections,
            metadata={
                "image_size": (640, 480),  # TODO: Get actual size
                "detected_voltage_levels": voltage_levels,
                "symbol_count": len(symbols),
                "connection_count": len(connections),
                "text_blocks_count": len(ocr_blocks),
            },
            processing_time_ms=processing_time,
            is_mock=is_mock,
        )

    except Exception as e:
        logger.error(f"Diagram parsing failed: {e}", exc_info=True)
        # Return generic error message to avoid leaking internal details
        raise HTTPException(
            status_code=500, detail="Diagram parsing failed. Please check server logs."
        )


def _find_label_for_symbol(detection: YOLODetection, text_blocks: list[OCRTextBlock]) -> str | None:
    """Find the nearest text block to a detection as its label."""
    if not text_blocks:
        return None

    det_center = detection.bbox.center
    search_radius = max(detection.bbox.width, detection.bbox.height) * 1.5

    nearest_text = None
    nearest_dist = float("inf")

    for tb in text_blocks:
        tb_center = ((tb.bbox.x1 + tb.bbox.x2) / 2, (tb.bbox.y1 + tb.bbox.y2) / 2)
        dist = ((det_center[0] - tb_center[0]) ** 2 + (det_center[1] - tb_center[1]) ** 2) ** 0.5

        if dist < search_radius and dist < nearest_dist:
            nearest_dist = dist
            nearest_text = tb.text

    return nearest_text


def _infer_connections(symbols: list[DiagramSymbol]) -> list[Connection]:
    """Infer connections between symbols based on spatial proximity."""
    if len(symbols) < 2:
        return []

    connections = []
    connection_threshold = 150  # pixels

    # Sort symbols by y position
    sorted_symbols = sorted(symbols, key=lambda s: s.position[1])

    for i, sym1 in enumerate(sorted_symbols):
        for sym2 in sorted_symbols[i + 1 :]:
            # Calculate distance
            dist = (
                (sym1.position[0] - sym2.position[0]) ** 2
                + (sym1.position[1] - sym2.position[1]) ** 2
            ) ** 0.5

            # Check if symbols are nearby and vertically aligned
            horizontal_dist = abs(sym1.position[0] - sym2.position[0])

            if dist < connection_threshold and horizontal_dist < 50:
                connections.append(
                    Connection(
                        source_id=sym1.symbol_id,
                        target_id=sym2.symbol_id,
                        connection_type="wire",
                        endpoints=[sym1.position, sym2.position],
                    )
                )

    return connections


def _extract_voltage_levels(text_blocks: list[OCRTextBlock]) -> list[str]:
    """Extract voltage levels from OCR text."""
    import re

    voltage_pattern = re.compile(r"(\d+)\s*[kK][vV]")
    voltage_levels = set()

    for tb in text_blocks:
        matches = voltage_pattern.findall(tb.text)
        for match in matches:
            voltage_levels.add(f"{match}kV")

    # Sort by voltage level (descending)
    return sorted(voltage_levels, key=lambda v: -int(v.replace("kV", "")))


@app.get("/api/v1/symbol-classes")
async def get_symbol_classes(current_user: TokenData = Depends(get_current_user_with_org)) -> dict:
    """Get supported symbol classes. Requires authentication."""
    if _config is None:
        raise HTTPException(status_code=503, detail="Service not initialized")
    return {
        "classes": _config.diagram.symbol_classes,
        "total": len(_config.diagram.symbol_classes),
    }


@app.get("/api/v1/config")
async def get_service_config(current_user: TokenData = Depends(get_current_user_with_org)) -> dict:
    """Get current service configuration. Requires authentication."""
    if _config is None:
        raise HTTPException(status_code=503, detail="Service not initialized")
    return {
        "service_name": _config.service_name,
        "version": _config.service_version,
        "yolo": {
            "confidence_threshold": _config.yolo.confidence_threshold,
            "image_size": _config.yolo.image_size,
            "mode": "mock" if (_yolo_detector and _yolo_detector.is_mock) else "real",
        },
        "ocr": {
            "engine": _config.ocr.engine,
            "language": _config.ocr.language,
            "mode": "mock" if (_ocr_engine and _ocr_engine.is_mock) else "real",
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
