"""
Configuration for GMCP Vision Service.

Provides settings for image recognition, OCR, and diagram parsing.
"""

from functools import lru_cache
from typing import Optional

from pydantic import Field
from pydantic_settings import BaseSettings


class YOLOConfig(BaseSettings):
    """YOLO model configuration for symbol detection."""

    model_path: str = Field(
        default="/models/yolov8_symbols.pt",
        description="Path to YOLO model weights"
    )
    confidence_threshold: float = Field(
        default=0.5,
        ge=0.0,
        le=1.0,
        description="Detection confidence threshold"
    )
    iou_threshold: float = Field(
        default=0.45,
        ge=0.0,
        le=1.0,
        description="NMS IOU threshold"
    )
    image_size: int = Field(
        default=640,
        description="Input image size"
    )
    device: str = Field(
        default="cuda",
        description="Inference device"
    )

    class Config:
        env_prefix = "VISION_YOLO_"


class OCRConfig(BaseSettings):
    """OCR configuration for text recognition."""

    engine: str = Field(
        default="paddleocr",
        description="OCR engine (paddleocr, tesseract)"
    )
    language: str = Field(
        default="ch",
        description="OCR language"
    )
    det_model_dir: Optional[str] = Field(
        default=None,
        description="Detection model directory"
    )
    rec_model_dir: Optional[str] = Field(
        default=None,
        description="Recognition model directory"
    )
    use_angle_cls: bool = Field(
        default=True,
        description="Use angle classification"
    )
    use_gpu: bool = Field(
        default=True,
        description="Use GPU for inference"
    )

    class Config:
        env_prefix = "VISION_OCR_"


class DiagramConfig(BaseSettings):
    """Diagram parsing configuration."""

    max_symbols: int = Field(
        default=1000,
        description="Maximum symbols per diagram"
    )
    max_connections: int = Field(
        default=5000,
        description="Maximum connections per diagram"
    )
    connection_search_radius: int = Field(
        default=50,
        description="Pixel radius for connection search"
    )
    symbol_classes: list[str] = Field(
        default=[
            "transformer",
            "breaker",
            "switch",
            "busbar",
            "load",
            "generator",
            "capacitor",
            "reactor",
            "line",
            "ground",
        ],
        description="Recognized symbol classes"
    )

    class Config:
        env_prefix = "VISION_DIAGRAM_"


class ServiceConfig(BaseSettings):
    """Main vision service configuration."""

    service_name: str = Field(default="gmcp-vision")
    service_version: str = Field(default="1.0.0")
    host: str = Field(default="0.0.0.0")
    port: int = Field(default=8003)
    workers: int = Field(default=2)
    log_level: str = Field(default="INFO")
    debug: bool = Field(default=False)

    # JWT Authentication
    jwt_secret_key: str = Field(
        default="dev-secret-key-change-in-production",
        env="JWT_SECRET_KEY",
        description="JWT secret key for token verification"
    )

    # Performance targets
    target_accuracy: float = Field(
        default=0.95,
        description="Target detection accuracy"
    )
    target_p99_latency_ms: float = Field(
        default=200.0,
        description="Target P99 latency in ms"
    )

    # Sub-configurations
    yolo: YOLOConfig = Field(default_factory=YOLOConfig)
    ocr: OCRConfig = Field(default_factory=OCRConfig)
    diagram: DiagramConfig = Field(default_factory=DiagramConfig)

    class Config:
        env_prefix = "VISION_"


@lru_cache()
def get_config() -> ServiceConfig:
    """Get cached service configuration."""
    return ServiceConfig()
