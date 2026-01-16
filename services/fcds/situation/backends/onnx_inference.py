"""
ONNX Inference Backend for Production Deployment.

Implements SituationAwarenessModel using ONNX Runtime for optimized inference.
"""

from pathlib import Path
from typing import Any, Dict, List, Optional

import numpy as np

try:
    import onnxruntime as ort
    ONNX_RUNTIME_AVAILABLE = True
except ImportError:
    ONNX_RUNTIME_AVAILABLE = False
    print("[ONNXInferenceModel] Warning: onnxruntime not installed, using fallback")

from ..framework.base import (
    AttentionWeights,
    BaseSituationAwarenessModel,
    NodeEmbeddings,
    RiskScores,
    Trajectories,
)


# =============================================================================
# ONNX Inference Model
# =============================================================================

class ONNXInferenceModel(BaseSituationAwarenessModel):
    """
    ONNX Runtime implementation for production inference.

    Features:
    - Optimized inference with ONNX Runtime
    - CPU/CUDA execution providers
    - Quantization support (INT8, FP16)
    - Model caching and warm-up
    - Batch inference support

    Model Export Requirements:
    The ONNX model should have the following structure:
    - Inputs:
      - node_features: [num_nodes, input_dim]
      - edge_index: [2, num_edges]
      - (optional) edge_features: [num_edges, edge_dim]
    - Outputs:
      - embeddings: [num_nodes, hidden_dim]
      - risk_scores: [num_nodes]
      - (optional) attention_weights: [num_layers, num_nodes, num_nodes]
    """

    def __init__(
        self,
        model_path: str,
        hidden_dim: int = 64,
        forecast_horizons: Optional[List[int]] = None,
        execution_provider: str = "CPUExecutionProvider",
        enable_profiling: bool = False,
    ):
        if not ONNX_RUNTIME_AVAILABLE:
            raise ImportError(
                "onnxruntime not installed. "
                "Install with: pip install onnxruntime"
            )

        super().__init__(
            name="onnx_inference",
            hidden_dim=hidden_dim,
            supports_attention=False,  # Depends on model export
            supports_training=False,  # ONNX is inference-only
            is_mock=False,
        )

        self.model_path = Path(model_path)
        if not self.model_path.exists():
            raise FileNotFoundError(f"ONNX model not found: {model_path}")

        self.forecast_horizons = forecast_horizons or [5, 15, 60]
        self.execution_provider = execution_provider
        self.enable_profiling = enable_profiling

        # Initialize ONNX Runtime session
        self._init_session()

        # Inspect model metadata
        self._inspect_model()

        self._mark_loaded()

    def _init_session(self):
        """Initialize ONNX Runtime session."""
        sess_options = ort.SessionOptions()

        # Enable profiling if requested
        if self.enable_profiling:
            sess_options.enable_profiling = True

        # Optimization level
        sess_options.graph_optimization_level = ort.GraphOptimizationLevel.ORT_ENABLE_ALL

        # Enable parallel execution
        sess_options.intra_op_num_threads = 4
        sess_options.inter_op_num_threads = 2

        # Create session
        providers = [self.execution_provider]
        if self.execution_provider == "CUDAExecutionProvider":
            providers.append("CPUExecutionProvider")  # Fallback

        self.session = ort.InferenceSession(
            str(self.model_path),
            sess_options,
            providers=providers,
        )

        print(f"[ONNXInferenceModel] Loaded model from {self.model_path}")
        print(f"[ONNXInferenceModel] Using provider: {self.session.get_providers()}")

    def _inspect_model(self):
        """Inspect model inputs/outputs."""
        self.input_names = [inp.name for inp in self.session.get_inputs()]
        self.output_names = [out.name for out in self.session.get_outputs()]

        print(f"[ONNXInferenceModel] Inputs: {self.input_names}")
        print(f"[ONNXInferenceModel] Outputs: {self.output_names}")

        # Check for optional outputs
        self._has_attention = "attention_weights" in self.output_names
        self._has_forecast = any("forecast" in name or "horizon" in name for name in self.output_names)

        if self._has_attention:
            self._supports_attention = True

    def encode(
        self,
        node_features: np.ndarray,
        edge_index: np.ndarray,
        temporal_features: Optional[np.ndarray] = None,
        edge_features: Optional[np.ndarray] = None,
        return_attention: bool = False,
    ) -> tuple[NodeEmbeddings, Optional[AttentionWeights]]:
        """Encode graph using ONNX model."""
        # Prepare inputs
        inputs = {
            "node_features": node_features.astype(np.float32),
            "edge_index": edge_index.astype(np.int64),
        }

        if edge_features is not None and "edge_features" in self.input_names:
            inputs["edge_features"] = edge_features.astype(np.float32)

        if temporal_features is not None and "temporal_features" in self.input_names:
            inputs["temporal_features"] = temporal_features.astype(np.float32)

        # Run inference
        outputs = self.session.run(None, inputs)

        # Parse outputs
        output_dict = dict(zip(self.output_names, outputs))

        embeddings_np = output_dict["embeddings"]
        embeddings = NodeEmbeddings(
            embeddings=embeddings_np,
            metadata={
                "model": self.name,
                "model_path": str(self.model_path),
                "execution_provider": self.session.get_providers()[0],
            }
        )

        # Extract attention weights if available
        attention = None
        if return_attention and self._has_attention:
            attn_weights = output_dict["attention_weights"]
            # Shape: [num_layers, num_nodes, num_nodes]
            spatial_attention = [attn_weights[i] for i in range(attn_weights.shape[0])]
            attention = AttentionWeights(
                spatial=spatial_attention,
                metadata={"source": "onnx"}
            )

        return embeddings, attention

    def predict_risk(self, embeddings: NodeEmbeddings) -> RiskScores:
        """Predict risk scores from embeddings."""
        # If model outputs risk directly, use it
        if "risk_scores" in self.output_names:
            # Need to run full forward pass again
            # This is a limitation of the current design
            # In production, you'd combine encode + predict_risk into one call
            raise NotImplementedError(
                "predict_risk() requires re-running inference. "
                "Use a combined encode+predict output in ONNX model."
            )

        # Fallback: use simple linear layer (would need to be exported separately)
        raise NotImplementedError(
            "ONNX model must include risk prediction output. "
            "Export with output name 'risk_scores'."
        )

    def forecast(
        self,
        node_features: np.ndarray,
        edge_index: np.ndarray,
        horizons: List[int],
        temporal_features: Optional[np.ndarray] = None,
    ) -> Trajectories:
        """Forecast risk scores at multiple horizons."""
        if not self._has_forecast:
            raise NotImplementedError(
                "ONNX model does not include forecast outputs. "
                "Export with horizon-specific outputs."
            )

        # Prepare inputs
        inputs = {
            "node_features": node_features.astype(np.float32),
            "edge_index": edge_index.astype(np.int64),
        }

        if temporal_features is not None and "temporal_features" in self.input_names:
            inputs["temporal_features"] = temporal_features.astype(np.float32)

        # Run inference
        outputs = self.session.run(None, inputs)
        output_dict = dict(zip(self.output_names, outputs))

        # Extract forecast outputs
        forecast_outputs = [
            output_dict[name] for name in self.output_names
            if "forecast" in name or "horizon" in name
        ]

        predictions_np = np.stack(forecast_outputs, axis=0)

        return Trajectories(
            predictions=predictions_np,
            horizons=self.forecast_horizons,
            metadata={"model": self.name}
        )

    def get_config(self) -> Dict[str, Any]:
        """Get model configuration."""
        config = super().get_config()
        config.update({
            "model_path": str(self.model_path),
            "execution_provider": self.session.get_providers()[0],
            "input_names": self.input_names,
            "output_names": self.output_names,
            "has_attention": self._has_attention,
            "has_forecast": self._has_forecast,
            "forecast_horizons": self.forecast_horizons,
        })
        return config

    def __del__(self):
        """Clean up session."""
        if hasattr(self, 'session') and self.enable_profiling:
            prof_file = self.session.end_profiling()
            print(f"[ONNXInferenceModel] Profiling data saved to {prof_file}")


# =============================================================================
# ONNX Model Export Helper
# =============================================================================

def export_pytorch_to_onnx(
    pytorch_model,
    output_path: str,
    input_dim: int = 10,
    num_nodes: int = 100,
    num_edges: int = 300,
    opset_version: int = 14,
    dynamic_axes: bool = True,
):
    """
    Export PyTorch model to ONNX format.

    Args:
        pytorch_model: PyTorch model (e.g., PyGGATModel)
        output_path: Where to save ONNX model
        input_dim: Input feature dimension
        num_nodes: Number of nodes (for dummy input)
        num_edges: Number of edges (for dummy input)
        opset_version: ONNX opset version
        dynamic_axes: Whether to use dynamic axes for variable-size graphs
    """
    import torch

    pytorch_model.eval()

    # Create dummy inputs
    node_features = torch.randn(num_nodes, input_dim)
    edge_index = torch.randint(0, num_nodes, (2, num_edges))

    # Export to ONNX
    input_names = ["node_features", "edge_index"]
    output_names = ["embeddings", "risk_scores"]

    dynamic_axes_config = None
    if dynamic_axes:
        dynamic_axes_config = {
            "node_features": {0: "num_nodes"},
            "edge_index": {1: "num_edges"},
            "embeddings": {0: "num_nodes"},
            "risk_scores": {0: "num_nodes"},
        }

    torch.onnx.export(
        pytorch_model,
        (node_features, edge_index),
        output_path,
        input_names=input_names,
        output_names=output_names,
        dynamic_axes=dynamic_axes_config,
        opset_version=opset_version,
        do_constant_folding=True,
        export_params=True,
    )

    print(f"[export_pytorch_to_onnx] Model exported to {output_path}")
    print(f"[export_pytorch_to_onnx] Opset version: {opset_version}")
    print(f"[export_pytorch_to_onnx] Dynamic axes: {dynamic_axes}")
