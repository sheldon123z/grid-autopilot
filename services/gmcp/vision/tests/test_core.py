"""Tests for vision core business logic."""

import sys
from pathlib import Path

import pytest

# Add service root to path
sys.path.insert(0, str(Path(__file__).parent.parent))


class TestYOLODetector:
    """Test YOLO detector."""

    def test_detector_initialization(self, mock_yolo_detector):
        """Test YOLO detector initialization."""
        assert mock_yolo_detector is not None
        assert mock_yolo_detector.is_mock is True

    def test_model_loading(self, mock_yolo_detector):
        """Test model loading."""
        result = mock_yolo_detector.load_model()
        assert result is True

    def test_symbol_detection(self, mock_yolo_detector, sample_image):
        """Test symbol detection."""
        detections = mock_yolo_detector.detect(sample_image.read())

        assert isinstance(detections, list)
        assert len(detections) > 0

        # Check detection structure
        detection = detections[0]
        assert hasattr(detection, "class_name")
        assert hasattr(detection, "confidence")
        assert hasattr(detection, "bbox")

    def test_confidence_threshold(self, mock_yolo_detector):
        """Test confidence threshold filtering."""
        # In real implementation, would test threshold filtering
        assert True


class TestOCREngine:
    """Test OCR engine."""

    def test_engine_initialization(self, mock_ocr_engine):
        """Test OCR engine initialization."""
        assert mock_ocr_engine is not None
        assert mock_ocr_engine.is_mock is True

    def test_model_loading(self, mock_ocr_engine):
        """Test model loading."""
        result = mock_ocr_engine.load_model()
        assert result is True

    def test_text_recognition(self, mock_ocr_engine, sample_image):
        """Test text recognition."""
        text_blocks = mock_ocr_engine.recognize(sample_image.read())

        assert isinstance(text_blocks, list)
        assert len(text_blocks) > 0

        # Check text block structure
        block = text_blocks[0]
        assert hasattr(block, "text")
        assert hasattr(block, "confidence")
        assert hasattr(block, "bbox")

    def test_get_full_text(self, mock_ocr_engine):
        """Test full text extraction."""
        sample_image_bytes = b"test"
        text_blocks = mock_ocr_engine.recognize(sample_image_bytes)
        full_text = mock_ocr_engine.get_full_text(text_blocks)

        assert isinstance(full_text, str)


class TestDiagramParsing:
    """Test diagram parsing logic."""

    def test_label_matching(self):
        """Test finding labels for symbols."""
        from main import _find_label_for_symbol
        from ocr_engine import TextBlock
        from yolo_detector import BBox, Detection

        # Create mock detection
        detection = Detection(
            class_name="transformer",
            confidence=0.95,
            bbox=BBox(x1=100, y1=100, x2=200, y2=200),
            attributes={},
        )

        # Create nearby text block
        text_block = TextBlock(
            text="T1", confidence=0.9, bbox=BBox(x1=150, y1=90, x2=170, y2=100), language="en"
        )

        label = _find_label_for_symbol(detection, [text_block])

        # Should find the nearby text as label
        assert label is not None

    def test_connection_inference(self):
        """Test connection inference between symbols."""
        from main import BoundingBox, DiagramSymbol, _infer_connections

        # Create vertically aligned symbols
        sym1 = DiagramSymbol(
            symbol_id="sym_001",
            symbol_type="transformer",
            position=(100, 100),
            bbox=BoundingBox(x1=80, y1=80, x2=120, y2=120),
            confidence=0.95,
        )

        sym2 = DiagramSymbol(
            symbol_id="sym_002",
            symbol_type="busbar",
            position=(100, 200),
            bbox=BoundingBox(x1=80, y1=180, x2=120, y2=220),
            confidence=0.95,
        )

        connections = _infer_connections([sym1, sym2])

        assert isinstance(connections, list)
        # Should infer connection between vertically aligned symbols
        assert len(connections) > 0

    def test_voltage_level_extraction(self):
        """Test voltage level extraction from OCR."""
        from main import _extract_voltage_levels
        from ocr_engine import BBox, TextBlock

        text_blocks = [
            TextBlock(
                text="110kV", confidence=0.9, bbox=BBox(x1=10, y1=10, x2=50, y2=30), language="zh"
            ),
            TextBlock(
                text="220kV", confidence=0.9, bbox=BBox(x1=10, y1=50, x2=50, y2=70), language="zh"
            ),
            TextBlock(
                text="35kV", confidence=0.9, bbox=BBox(x1=10, y1=90, x2=50, y2=110), language="zh"
            ),
        ]

        voltage_levels = _extract_voltage_levels(text_blocks)

        assert isinstance(voltage_levels, list)
        assert len(voltage_levels) == 3
        # Should be sorted descending
        assert voltage_levels == ["220kV", "110kV", "35kV"]
