"""
OCR Engine for Text Recognition in Electrical Diagrams.

This module provides OCR capabilities using PaddleOCR for Chinese/English text.
Falls back to mock implementation when PaddleOCR is not available.

Usage:
    ocr = OCREngine(config)
    text_blocks = ocr.recognize(image_bytes)
"""

import logging
from dataclasses import dataclass, field

from config import OCRConfig

logger = logging.getLogger(__name__)

# Try to import PaddleOCR
_PADDLEOCR_AVAILABLE = False
try:
    from paddleocr import PaddleOCR

    _PADDLEOCR_AVAILABLE = True
    logger.info("PaddleOCR loaded successfully")
except ImportError:
    logger.warning("PaddleOCR not available, using mock OCR engine")
    PaddleOCR = None

# Try to import PIL for image processing
_PIL_AVAILABLE = False
try:
    from PIL import Image

    _PIL_AVAILABLE = True
except ImportError:
    logger.warning("PIL not available, limited image processing")
    Image = None

# Try to import numpy
try:
    import numpy as np

    _NUMPY_AVAILABLE = True
except ImportError:
    np = None
    _NUMPY_AVAILABLE = False


@dataclass
class BoundingBox:
    """Bounding box coordinates."""

    x1: float
    y1: float
    x2: float
    y2: float


@dataclass
class TextBlock:
    """Recognized text block."""

    text: str
    confidence: float
    bbox: BoundingBox
    language: str = "unknown"
    polygon: list[tuple[float, float]] = field(default_factory=list)


class RealOCREngine:
    """Real OCR engine using PaddleOCR."""

    def __init__(self, config: OCRConfig):
        self.config = config
        self.ocr: PaddleOCR | None = None
        self._loaded = False

    def load_model(self) -> bool:
        """Load PaddleOCR models."""
        if not _PADDLEOCR_AVAILABLE:
            logger.error("PaddleOCR not available")
            return False

        try:
            # Initialize PaddleOCR with configuration
            self.ocr = PaddleOCR(
                use_angle_cls=self.config.use_angle_cls,
                lang=self.config.language,
                use_gpu=self.config.use_gpu,
                det_model_dir=self.config.det_model_dir,
                rec_model_dir=self.config.rec_model_dir,
                show_log=False,
            )

            self._loaded = True
            logger.info("PaddleOCR loaded successfully")
            return True

        except Exception as e:
            logger.error(f"Failed to load PaddleOCR: {e}")
            self._loaded = False
            return False

    def is_loaded(self) -> bool:
        """Check if OCR is loaded."""
        return self._loaded and self.ocr is not None

    def recognize(self, image_bytes: bytes) -> list[TextBlock]:
        """
        Recognize text in image.

        Args:
            image_bytes: Raw image bytes

        Returns:
            List of TextBlock objects
        """
        if not self.is_loaded():
            raise RuntimeError("PaddleOCR not loaded")

        if not _PIL_AVAILABLE or not _NUMPY_AVAILABLE:
            raise RuntimeError("PIL and numpy required for image processing")

        # Convert bytes to numpy array
        from io import BytesIO

        image = Image.open(BytesIO(image_bytes))

        # Convert to RGB if needed
        if image.mode != "RGB":
            image = image.convert("RGB")

        img_array = np.array(image)

        # Run OCR
        results = self.ocr.ocr(img_array, cls=self.config.use_angle_cls)

        text_blocks = []

        if results is None or len(results) == 0:
            return text_blocks

        # Process results - PaddleOCR returns list of lists
        for line_results in results:
            if line_results is None:
                continue

            for line in line_results:
                if line is None or len(line) < 2:
                    continue

                # Extract polygon coordinates and text
                polygon = line[0]  # [[x1,y1], [x2,y2], [x3,y3], [x4,y4]]
                text_info = line[1]  # (text, confidence)

                if not polygon or not text_info:
                    continue

                text = text_info[0]
                confidence = float(text_info[1])

                # Convert polygon to bounding box
                xs = [p[0] for p in polygon]
                ys = [p[1] for p in polygon]

                bbox = BoundingBox(
                    x1=min(xs),
                    y1=min(ys),
                    x2=max(xs),
                    y2=max(ys),
                )

                # Detect language (simple heuristic)
                language = self._detect_language(text)

                text_blocks.append(
                    TextBlock(
                        text=text,
                        confidence=confidence,
                        bbox=bbox,
                        language=language,
                        polygon=[(float(p[0]), float(p[1])) for p in polygon],
                    )
                )

        return text_blocks

    def _detect_language(self, text: str) -> str:
        """Simple language detection."""
        # Count Chinese characters
        chinese_count = sum(1 for c in text if "\u4e00" <= c <= "\u9fff")
        total_alpha = sum(1 for c in text if c.isalpha())

        if total_alpha == 0:
            return "num"  # Numbers/symbols only

        chinese_ratio = chinese_count / total_alpha

        if chinese_ratio > 0.5:
            return "zh"
        elif chinese_ratio > 0:
            return "mixed"
        else:
            return "en"


class MockOCREngine:
    """Mock OCR engine for testing and development."""

    def __init__(self, config: OCRConfig):
        self.config = config
        self._loaded = True

        # Common electrical diagram texts
        self.sample_texts = {
            "zh": [
                ("主变压器 #1", 0.95),
                ("220kV母线", 0.98),
                ("断路器 QF1", 0.92),
                ("接地开关 ES1", 0.89),
                ("电容器组", 0.91),
                ("电抗器", 0.94),
                ("35kV侧", 0.96),
                ("110kV出线", 0.93),
                ("1号主变", 0.97),
                ("2号主变", 0.97),
                ("I母", 0.99),
                ("II母", 0.99),
            ],
            "en": [
                ("220kV", 0.98),
                ("110kV", 0.97),
                ("35kV", 0.96),
                ("10kV", 0.95),
                ("QF1", 0.94),
                ("QS1", 0.93),
                ("ES1", 0.92),
                ("T1", 0.99),
                ("T2", 0.99),
                ("L1", 0.98),
                ("L2", 0.98),
            ],
            "num": [
                ("500", 0.99),
                ("220", 0.99),
                ("110", 0.99),
                ("35", 0.99),
                ("10", 0.99),
                ("#1", 0.97),
                ("#2", 0.97),
            ],
        }

    def load_model(self) -> bool:
        """Mock model loading."""
        self._loaded = True
        logger.info("Mock OCR engine initialized")
        return True

    def is_loaded(self) -> bool:
        """Check if loaded."""
        return self._loaded

    def recognize(self, image_bytes: bytes) -> list[TextBlock]:
        """
        Generate mock OCR results.

        Returns realistic text detections for electrical diagrams.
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

        # Generate 5-12 mock text blocks
        num_blocks = rng.randint(5, 12)
        text_blocks = []

        used_texts = set()

        for i in range(num_blocks):
            # Select language category
            lang_cat = rng.choices(["zh", "en", "num"], weights=[0.5, 0.35, 0.15])[0]

            # Select text (avoid duplicates)
            available = [t for t in self.sample_texts[lang_cat] if t[0] not in used_texts]
            if not available:
                continue

            text, base_conf = rng.choice(available)
            used_texts.add(text)

            # Add some variance to confidence
            confidence = min(0.99, base_conf + rng.uniform(-0.05, 0.05))

            # Generate position
            x = rng.uniform(50, width - 100)
            y = rng.uniform(30, height - 50)

            # Size based on text length
            char_width = 12 if lang_cat == "zh" else 10
            w = len(text) * char_width + rng.uniform(0, 20)
            h = rng.uniform(20, 35)

            bbox = BoundingBox(
                x1=x,
                y1=y,
                x2=x + w,
                y2=y + h,
            )

            # Map language category to code
            language = "zh" if lang_cat == "zh" else ("en" if lang_cat == "en" else "num")

            text_blocks.append(
                TextBlock(
                    text=text,
                    confidence=confidence,
                    bbox=bbox,
                    language=language,
                )
            )

        # Sort by y position (top to bottom)
        text_blocks.sort(key=lambda tb: tb.bbox.y1)

        return text_blocks


class OCREngine:
    """
    OCR Engine Factory.

    Automatically selects real or mock implementation based on availability.
    """

    def __init__(self, config: OCRConfig, force_mock: bool = False):
        """
        Initialize OCR engine.

        Args:
            config: OCR configuration
            force_mock: Force use of mock engine even if PaddleOCR available
        """
        self.config = config

        if force_mock or not _PADDLEOCR_AVAILABLE:
            self._impl = MockOCREngine(config)
            self._is_mock = True
        else:
            self._impl = RealOCREngine(config)
            self._is_mock = False

    @property
    def is_mock(self) -> bool:
        """Check if using mock implementation."""
        return self._is_mock

    def load_model(self) -> bool:
        """Load the OCR models."""
        return self._impl.load_model()

    def is_loaded(self) -> bool:
        """Check if models are loaded."""
        return self._impl.is_loaded()

    def recognize(self, image_bytes: bytes) -> list[TextBlock]:
        """Recognize text in image."""
        return self._impl.recognize(image_bytes)

    def get_full_text(self, text_blocks: list[TextBlock]) -> str:
        """Combine all text blocks into a single string."""
        # Sort by position (top-left to bottom-right)
        sorted_blocks = sorted(
            text_blocks, key=lambda tb: (tb.bbox.y1 // 50, tb.bbox.x1)  # Group by rows
        )
        return " ".join(tb.text for tb in sorted_blocks)
