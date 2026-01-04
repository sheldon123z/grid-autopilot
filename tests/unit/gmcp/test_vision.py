"""Tests for GMCP Vision Service - Standalone Tests."""

import pytest
from typing import List, Dict, Any, Optional, Tuple
from pydantic import BaseModel


# Inline model definitions for testing
class BoundingBox(BaseModel):
    """Bounding box model."""
    x1: float
    y1: float
    x2: float
    y2: float


class Detection(BaseModel):
    """Detection result."""
    class_name: str
    confidence: float
    bbox: BoundingBox
    attributes: Dict[str, Any] = {}


class TextBlock(BaseModel):
    """OCR text block."""
    text: str
    confidence: float
    bbox: BoundingBox
    language: str = "zh"


class DiagramSymbol(BaseModel):
    """Diagram symbol."""
    symbol_id: str
    symbol_type: str
    label: Optional[str] = None
    position: Tuple[int, int]
    bbox: BoundingBox
    confidence: float
    properties: Dict[str, Any] = {}


class Connection(BaseModel):
    """Connection between symbols."""
    source_id: str
    target_id: str
    connection_type: str = "wire"
    endpoints: List[Tuple[int, int]] = []


class DiagramParseResponse(BaseModel):
    """Diagram parse response."""
    symbols: List[DiagramSymbol]
    connections: List[Connection]
    metadata: Dict[str, Any] = {}
    processing_time_ms: float


class TestBoundingBox:
    """Test bounding box operations."""

    def test_bbox_creation(self):
        """Test creating a bounding box."""
        bbox = BoundingBox(x1=10, y1=20, x2=100, y2=80)

        assert bbox.x1 == 10
        assert bbox.y1 == 20
        assert bbox.x2 == 100
        assert bbox.y2 == 80

    def test_bbox_validation(self):
        """Test bounding box is valid."""
        bbox = BoundingBox(x1=10, y1=20, x2=100, y2=80)

        # Width and height should be positive
        width = bbox.x2 - bbox.x1
        height = bbox.y2 - bbox.y1
        assert width > 0
        assert height > 0


class TestDetection:
    """Test detection results."""

    def test_detection_creation(self):
        """Test creating a detection."""
        detection = Detection(
            class_name="transformer",
            confidence=0.95,
            bbox=BoundingBox(x1=10, y1=20, x2=100, y2=80),
        )

        assert detection.class_name == "transformer"
        assert detection.confidence == 0.95

    def test_detection_with_attributes(self):
        """Test detection with additional attributes."""
        detection = Detection(
            class_name="switch",
            confidence=0.88,
            bbox=BoundingBox(x1=50, y1=50, x2=70, y2=70),
            attributes={"state": "open"},
        )

        assert detection.attributes["state"] == "open"


class TestTextBlock:
    """Test OCR text block results."""

    def test_text_block_creation(self):
        """Test creating a text block."""
        block = TextBlock(
            text="220kV",
            confidence=0.98,
            bbox=BoundingBox(x1=100, y1=50, x2=150, y2=70),
            language="en",
        )

        assert block.text == "220kV"
        assert block.confidence == 0.98
        assert block.language == "en"


class TestDiagramSymbol:
    """Test diagram symbol parsing."""

    def test_symbol_creation(self):
        """Test creating a diagram symbol."""
        symbol = DiagramSymbol(
            symbol_id="sym_001",
            symbol_type="transformer",
            label="主变#1",
            position=(200, 150),
            bbox=BoundingBox(x1=150, y1=100, x2=250, y2=200),
            confidence=0.95,
        )

        assert symbol.symbol_id == "sym_001"
        assert symbol.symbol_type == "transformer"
        assert symbol.position == (200, 150)

    def test_symbol_with_properties(self):
        """Test symbol with additional properties."""
        symbol = DiagramSymbol(
            symbol_id="sym_002",
            symbol_type="breaker",
            position=(100, 100),
            bbox=BoundingBox(x1=80, y1=80, x2=120, y2=120),
            confidence=0.90,
            properties={"voltage_level": "220kV", "state": "closed"},
        )

        assert symbol.properties["voltage_level"] == "220kV"


class TestConnection:
    """Test connection between symbols."""

    def test_connection_creation(self):
        """Test creating a connection."""
        conn = Connection(
            source_id="sym_001",
            target_id="sym_002",
            connection_type="wire",
            endpoints=[(200, 200), (200, 280)],
        )

        assert conn.source_id == "sym_001"
        assert conn.target_id == "sym_002"
        assert len(conn.endpoints) == 2


class TestDiagramParsing:
    """Test diagram parsing functionality."""

    def test_parse_response_structure(self):
        """Test diagram parse response structure."""
        symbols = [
            DiagramSymbol(
                symbol_id="s1",
                symbol_type="transformer",
                position=(100, 100),
                bbox=BoundingBox(x1=50, y1=50, x2=150, y2=150),
                confidence=0.9,
            ),
        ]
        connections = [
            Connection(source_id="s1", target_id="s2"),
        ]

        response = DiagramParseResponse(
            symbols=symbols,
            connections=connections,
            metadata={"image_size": (640, 480)},
            processing_time_ms=50.0,
        )

        assert len(response.symbols) == 1
        assert len(response.connections) == 1
        assert response.processing_time_ms == 50.0
