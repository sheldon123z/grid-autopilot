"""
Modality Encoders for Multi-Modal Fusion.

Provides encoders that convert modality-specific inputs to embeddings:
- VisionEmbeddingEncoder: Electrical diagram → embeddings
- NLPEmbeddingEncoder: Text descriptions → embeddings
- TimeSeriesEncoder: Sensor data → embeddings
- TopologyEncoder: Graph structures → embeddings
"""

from .vision_embedding import (
    VisionEmbeddingEncoder,
    VisionInput,
    SymbolFeatures,
)

__all__ = [
    "VisionEmbeddingEncoder",
    "VisionInput",
    "SymbolFeatures",
]
