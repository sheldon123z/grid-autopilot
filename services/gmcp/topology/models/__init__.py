"""
GNN model implementations for topology service.

This module provides:
- GridTopologyGNN: Main graph neural network for topology embedding
- LinkPredictor: Link prediction between topology nodes
- TopologyClassifier: Node classification model
- TopologyChangeDetector: Temporal change detection
"""

from .change_detector import TopologyChangeDetector
from .classifier import TopologyClassifier
from .gnn import GridTopologyGNN
from .link_predictor import LinkPredictor

__all__ = [
    "GridTopologyGNN",
    "LinkPredictor",
    "TopologyClassifier",
    "TopologyChangeDetector",
]
