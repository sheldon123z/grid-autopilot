"""
Modality Encoders for Multi-Modal Fusion.

Provides encoders that convert modality-specific inputs to embeddings:
- VisionEmbeddingEncoder: Electrical diagram → embeddings
- NLPEmbeddingEncoder: Text descriptions → embeddings
- TimeSeriesEmbeddingEncoder: Sensor data → embeddings
- TopologyEmbeddingEncoder: Graph structures → embeddings
"""

from .nlp_embedding import NLPEmbeddingEncoder, create_nlp_encoder
from .timeseries_embedding import (TimeSeriesEmbeddingEncoder,
                                   create_timeseries_encoder)
from .topology_embedding import (TopologyEmbeddingEncoder,
                                 create_topology_encoder)
from .vision_embedding import (SymbolFeatures, VisionEmbeddingEncoder,
                               VisionInput)

__all__ = [
    # Vision
    "VisionEmbeddingEncoder",
    "VisionInput",
    "SymbolFeatures",
    # NLP
    "NLPEmbeddingEncoder",
    "create_nlp_encoder",
    # Time Series
    "TimeSeriesEmbeddingEncoder",
    "create_timeseries_encoder",
    # Topology
    "TopologyEmbeddingEncoder",
    "create_topology_encoder",
]
