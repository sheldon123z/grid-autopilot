"""
GMCP Vision Service - Image recognition and diagram parsing for power grid.

This module provides:
- Symbol detection using YOLO (ultralytics)
- Text recognition using PaddleOCR
- Diagram parsing and topology extraction

Components:
- YOLODetector: YOLO-based symbol detection with mock fallback
- OCREngine: PaddleOCR-based text recognition with mock fallback
- main: FastAPI application entry point
"""

__version__ = "1.0.0"
