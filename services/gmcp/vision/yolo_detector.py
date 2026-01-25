"""
YOLO-based Symbol Detector for Electrical Diagrams.

This module provides symbol detection capabilities using YOLOv8.
Falls back to mock implementation when ultralytics is not available.

Usage:
    detector = YOLODetector(config)
    detections = detector.detect(image_bytes)
"""

import logging
from dataclasses import dataclass
from typing import Any, Protocol

from config import YOLOConfig

logger = logging.getLogger(__name__)

# Try to import ultralytics YOLO
_YOLO_AVAILABLE = False
try:
    from ultralytics import YOLO

    _YOLO_AVAILABLE = True
    logger.info("ultralytics YOLO loaded successfully")
except ImportError:
    logger.warning("ultralytics not available, using mock YOLO detector")
    YOLO = None

# Try to import PIL for image processing
_PIL_AVAILABLE = False
try:
    from PIL import Image

    _PIL_AVAILABLE = True
except ImportError:
    logger.warning("PIL not available, limited image processing")
    Image = None


@dataclass
class BoundingBox:
    """Bounding box coordinates."""

    x1: float
    y1: float
    x2: float
    y2: float

    @property
    def width(self) -> float:
        return self.x2 - self.x1

    @property
    def height(self) -> float:
        return self.y2 - self.y1

    @property
    def center(self) -> tuple[float, float]:
        return ((self.x1 + self.x2) / 2, (self.y1 + self.y2) / 2)


@dataclass
class Detection:
    """Single detection result."""

    class_name: str
    confidence: float
    bbox: BoundingBox
    class_id: int = -1
    attributes: dict[str, Any] | None = None


class DetectorProtocol(Protocol):
    """Protocol for symbol detectors."""

    def detect(self, image_bytes: bytes) -> list[Detection]:
        """Detect symbols in image."""
        ...

    def is_loaded(self) -> bool:
        """Check if model is loaded."""
        ...


class RealYOLODetector:
    """Real YOLO detector using ultralytics."""

    def __init__(self, config: YOLOConfig):
        self.config = config
        self.model: YOLO | None = None
        self._loaded = False

        # Class name mapping for electrical symbols
        self.class_names = [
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
        ]

    def load_model(self) -> bool:
        """Load YOLO model from path."""
        if not _YOLO_AVAILABLE:
            logger.error("ultralytics not available")
            return False

        try:
            import os

            model_path = self.config.model_path

            # Check if custom model exists
            if os.path.exists(model_path):
                logger.info(f"Loading custom YOLO model from {model_path}")
                self.model = YOLO(model_path)
            else:
                # Fall back to pretrained model for demonstration
                logger.warning(f"Custom model not found at {model_path}, using pretrained yolov8n")
                self.model = YOLO("yolov8n.pt")

            self._loaded = True
            logger.info("YOLO model loaded successfully")
            return True

        except Exception as e:
            logger.error(f"Failed to load YOLO model: {e}")
            self._loaded = False
            return False

    def is_loaded(self) -> bool:
        """Check if model is loaded."""
        return self._loaded and self.model is not None

    def detect(self, image_bytes: bytes) -> list[Detection]:
        """
        Detect symbols in image using YOLO.

        Args:
            image_bytes: Raw image bytes (JPEG, PNG, etc.)

        Returns:
            List of Detection objects
        """
        if not self.is_loaded():
            raise RuntimeError("YOLO model not loaded")

        if not _PIL_AVAILABLE:
            raise RuntimeError("PIL required for image processing")

        # Convert bytes to PIL Image
        from io import BytesIO

        image = Image.open(BytesIO(image_bytes))

        # Convert to RGB if needed
        if image.mode != "RGB":
            image = image.convert("RGB")

        # Run inference
        results = self.model(
            image,
            conf=self.config.confidence_threshold,
            iou=self.config.iou_threshold,
            imgsz=self.config.image_size,
            device=self.config.device if self.config.device != "cuda" else 0,
            verbose=False,
        )

        detections = []

        # Process results
        for result in results:
            if result.boxes is None:
                continue

            boxes = result.boxes

            for i in range(len(boxes)):
                # Get bounding box coordinates
                xyxy = boxes.xyxy[i].cpu().numpy()
                conf = float(boxes.conf[i].cpu().numpy())
                cls_id = int(boxes.cls[i].cpu().numpy())

                # Map class ID to name
                if cls_id < len(self.class_names):
                    class_name = self.class_names[cls_id]
                elif hasattr(self.model, "names") and cls_id in self.model.names:
                    class_name = self.model.names[cls_id]
                else:
                    class_name = f"class_{cls_id}"

                detection = Detection(
                    class_name=class_name,
                    confidence=conf,
                    bbox=BoundingBox(
                        x1=float(xyxy[0]),
                        y1=float(xyxy[1]),
                        x2=float(xyxy[2]),
                        y2=float(xyxy[3]),
                    ),
                    class_id=cls_id,
                )
                detections.append(detection)

        return detections

    def detect_batch(self, images: list[bytes]) -> list[list[Detection]]:
        """
        Detect symbols in multiple images.

        Args:
            images: List of raw image bytes

        Returns:
            List of detection lists, one per image
        """
        return [self.detect(img) for img in images]


class MockYOLODetector:
    """Mock YOLO detector for testing and development."""

    def __init__(self, config: YOLOConfig):
        self.config = config
        self._loaded = True

        self.class_names = [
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
        ]

    def load_model(self) -> bool:
        """Mock model loading - always succeeds."""
        self._loaded = True
        logger.info("Mock YOLO detector initialized")
        return True

    def is_loaded(self) -> bool:
        """Check if model is loaded."""
        return self._loaded

    def detect(self, image_bytes: bytes) -> list[Detection]:
        """
        Generate mock detections for testing.

        Generates realistic-looking detections with proper spatial distribution.
        """
        import random

        # Seed based on image content for reproducibility
        seed = hash(image_bytes[:100]) % 2**32
        rng = random.Random(seed)

        # Get image dimensions if PIL available
        width, height = 640, 480
        if _PIL_AVAILABLE:
            try:
                from io import BytesIO

                img = Image.open(BytesIO(image_bytes))
                width, height = img.size
            except Exception:
                pass

        # Generate 3-8 mock detections
        num_detections = rng.randint(3, 8)
        detections = []

        # Distribute symbols across the image
        grid_cols = 3
        grid_rows = (num_detections + grid_cols - 1) // grid_cols
        cell_width = width / grid_cols
        cell_height = height / grid_rows

        for i in range(num_detections):
            col = i % grid_cols
            row = i // grid_cols

            # Random position within cell
            cx = (col + rng.uniform(0.2, 0.8)) * cell_width
            cy = (row + rng.uniform(0.2, 0.8)) * cell_height

            # Random size based on symbol type
            class_idx = rng.randint(0, len(self.class_names) - 1)
            class_name = self.class_names[class_idx]

            # Symbol-specific sizing
            if class_name in ["transformer", "generator"]:
                w = rng.uniform(60, 100)
                h = rng.uniform(80, 120)
            elif class_name == "busbar":
                w = rng.uniform(150, 250)
                h = rng.uniform(10, 25)
            elif class_name == "line":
                w = rng.uniform(100, 200)
                h = rng.uniform(5, 15)
            else:
                w = rng.uniform(30, 60)
                h = rng.uniform(30, 60)

            bbox = BoundingBox(
                x1=max(0, cx - w / 2),
                y1=max(0, cy - h / 2),
                x2=min(width, cx + w / 2),
                y2=min(height, cy + h / 2),
            )

            # Higher confidence for common symbols
            base_conf = 0.85 if class_name in ["transformer", "breaker", "busbar"] else 0.75
            confidence = min(0.99, base_conf + rng.uniform(0, 0.14))

            # Filter by confidence threshold
            if confidence >= self.config.confidence_threshold:
                detections.append(
                    Detection(
                        class_name=class_name,
                        confidence=confidence,
                        bbox=bbox,
                        class_id=class_idx,
                    )
                )

        return detections

    def detect_batch(self, images: list[bytes]) -> list[list[Detection]]:
        """Detect in batch."""
        return [self.detect(img) for img in images]


class YOLODetector:
    """
    YOLO Detector Factory.

    Automatically selects real or mock implementation based on availability.
    """

    def __init__(self, config: YOLOConfig, force_mock: bool = False):
        """
        Initialize YOLO detector.

        Args:
            config: YOLO configuration
            force_mock: Force use of mock detector even if ultralytics available
        """
        self.config = config

        if force_mock or not _YOLO_AVAILABLE:
            self._impl = MockYOLODetector(config)
            self._is_mock = True
        else:
            self._impl = RealYOLODetector(config)
            self._is_mock = False

    @property
    def is_mock(self) -> bool:
        """Check if using mock implementation."""
        return self._is_mock

    def load_model(self) -> bool:
        """Load the detection model."""
        return self._impl.load_model()

    def is_loaded(self) -> bool:
        """Check if model is loaded."""
        return self._impl.is_loaded()

    def detect(self, image_bytes: bytes) -> list[Detection]:
        """Detect symbols in image."""
        return self._impl.detect(image_bytes)

    def detect_batch(self, images: list[bytes]) -> list[list[Detection]]:
        """Detect symbols in multiple images."""
        return self._impl.detect_batch(images)

    @property
    def class_names(self) -> list[str]:
        """Get supported class names."""
        return self._impl.class_names
