"""Pytest fixtures for vision service tests."""

import io
import os
import sys
from pathlib import Path
from unittest.mock import MagicMock

import pytest
from fastapi.testclient import TestClient
from PIL import Image

# Add service root to path
sys.path.insert(0, str(Path(__file__).parent.parent))
sys.path.insert(0, str(Path(__file__).parents[4] / "shared"))


@pytest.fixture(scope="session", autouse=True)
def setup_test_env():
    """Set up test environment variables."""
    os.environ["DEBUG"] = "true"
    os.environ["LOG_LEVEL"] = "DEBUG"
    os.environ["JWT_SECRET_KEY"] = "test-secret-key"


@pytest.fixture
def client():
    """Create test client."""
    from main import app

    return TestClient(app)


@pytest.fixture
def sample_image():
    """Create a sample image for testing."""
    # Create a simple test image
    img = Image.new("RGB", (640, 480), color="white")
    img_bytes = io.BytesIO()
    img.save(img_bytes, format="PNG")
    img_bytes.seek(0)
    return img_bytes


@pytest.fixture
def mock_yolo_detector():
    """Mock YOLO detector."""
    from yolo_detector import BBox, Detection

    detector = MagicMock()
    detector.is_mock = True
    detector.load_model = MagicMock(return_value=True)

    # Mock detection
    mock_detection = Detection(
        class_name="transformer",
        confidence=0.95,
        bbox=BBox(x1=100, y1=100, x2=200, y2=200),
        attributes={},
    )
    detector.detect = MagicMock(return_value=[mock_detection])

    return detector


@pytest.fixture
def mock_ocr_engine():
    """Mock OCR engine."""
    from ocr_engine import BBox, TextBlock

    engine = MagicMock()
    engine.is_mock = True
    engine.load_model = MagicMock(return_value=True)

    # Mock OCR result
    mock_text = TextBlock(
        text="110kV", confidence=0.92, bbox=BBox(x1=50, y1=50, x2=150, y2=80), language="zh"
    )
    engine.recognize = MagicMock(return_value=[mock_text])
    engine.get_full_text = MagicMock(return_value="110kV")

    return engine
