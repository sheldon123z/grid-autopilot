"""
Situation Awareness Model Backends.

This module contains concrete implementations of the SituationAwarenessModel protocol:
- PyG GAT: PyTorch Geometric Graph Attention Network
- Graph Transformer: Graph Transformer implementation
- ONNX: Production ONNX runtime inference
"""

__all__ = [
    "PyGGATModel",
    "GraphTransformerModel",
    "ONNXInferenceModel",
]


# Lazy imports to avoid hard dependencies
def __getattr__(name: str):
    if name == "PyGGATModel":
        from .pyg_gat import PyGGATModel

        return PyGGATModel
    elif name == "GraphTransformerModel":
        from .graph_transformer import GraphTransformerModel

        return GraphTransformerModel
    elif name == "ONNXInferenceModel":
        from .onnx_inference import ONNXInferenceModel

        return ONNXInferenceModel
    raise AttributeError(f"module {__name__!r} has no attribute {name!r}")
