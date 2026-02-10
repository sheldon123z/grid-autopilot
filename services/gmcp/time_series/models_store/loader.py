"""TSLib dynamic model loader — imports model classes from Time-Series-Library."""
from __future__ import annotations

import argparse
import importlib
import logging
import os
import sys
from pathlib import Path
from typing import Any

import numpy as np

logger = logging.getLogger(__name__)

DEFAULT_TSLIB_PATH = os.path.expanduser("~/exps/Time-Series-Library")


class TSLibModelLoader:
    """Load TSLib model classes, build configs, run inference."""

    def __init__(self, tslib_path: str | None = None):
        self.tslib_path = Path(
            tslib_path or os.environ.get("TSLIB_PATH", DEFAULT_TSLIB_PATH)
        )
        self._ensure_tslib_in_path()

    # ------------------------------------------------------------------
    # Path management
    # ------------------------------------------------------------------

    def _ensure_tslib_in_path(self) -> None:
        tslib_str = str(self.tslib_path)
        if tslib_str not in sys.path:
            sys.path.insert(0, tslib_str)

    # ------------------------------------------------------------------
    # Model import
    # ------------------------------------------------------------------

    def import_model_class(self, class_name: str) -> type:
        """Dynamically import ``models.<class_name>.Model`` from TSLib."""
        try:
            module = importlib.import_module(f"models.{class_name}")
            return module.Model
        except (ModuleNotFoundError, AttributeError) as exc:
            raise ImportError(
                f"Cannot import Model from models.{class_name} — "
                f"ensure TSLib is at {self.tslib_path}"
            ) from exc

    # ------------------------------------------------------------------
    # Config helpers
    # ------------------------------------------------------------------

    def build_namespace(self, hyperparams: dict[str, Any]) -> argparse.Namespace:
        """Build an ``argparse.Namespace`` that TSLib model constructors expect.

        Mirrors the defaults in ``base_deep_forecaster.py:240-262``.
        """
        default_config: dict[str, Any] = {
            "task_name": "long_term_forecast",
            "seq_len": 96,
            "label_len": 48,
            "pred_len": 96,
            "enc_in": 7,
            "dec_in": 7,
            "c_out": 7,
            "d_model": 64,
            "n_heads": 8,
            "e_layers": 2,
            "d_layers": 1,
            "d_ff": 64,
            "dropout": 0.1,
            "embed": "timeF",
            "freq": "h",
            "activation": "gelu",
            "top_k": 5,
            "num_kernels": 6,
            "moving_avg": 25,
            "factor": 1,
            "output_attention": False,
            "channel_independence": 1,
            "decomp_method": "moving_avg",
            "use_norm": 1,
            "down_sampling_layers": 0,
            "down_sampling_method": "avg",
            "down_sampling_window": 1,
        }
        default_config.update(hyperparams)
        return argparse.Namespace(**default_config)

    # ------------------------------------------------------------------
    # Model loading
    # ------------------------------------------------------------------

    def load_model(
        self,
        class_name: str,
        checkpoint_path: str | Path,
        hyperparams: dict[str, Any],
        device: str = "auto",
    ) -> Any:
        """Instantiate a TSLib model, load checkpoint weights, set to eval mode."""
        import torch

        if device == "auto":
            device = "cuda" if torch.cuda.is_available() else "cpu"

        model_cls = self.import_model_class(class_name)
        config = self.build_namespace(hyperparams)
        model = model_cls(config)
        model = model.to(device)

        state_dict = torch.load(
            str(checkpoint_path), map_location=device, weights_only=True
        )
        model.load_state_dict(state_dict)
        model.eval()
        logger.info(
            "Loaded model %s on %s from %s", class_name, device, checkpoint_path
        )
        return model

    # ------------------------------------------------------------------
    # Scaler restoration
    # ------------------------------------------------------------------

    def restore_scaler(
        self, scaler_type: str, scaler_params: dict[str, Any]
    ) -> Any | None:
        """Recreate a scikit-learn scaler from persisted parameters."""
        if scaler_type == "none" or not scaler_params:
            return None

        if scaler_type == "StandardScaler":
            from sklearn.preprocessing import StandardScaler

            scaler = StandardScaler()
            scaler.mean_ = np.array(scaler_params["mean"])
            scaler.scale_ = np.array(scaler_params["std"])
            scaler.var_ = scaler.scale_ ** 2
            scaler.n_features_in_ = len(scaler.mean_)
            scaler.n_samples_seen_ = 1
            return scaler

        if scaler_type == "MinMaxScaler":
            from sklearn.preprocessing import MinMaxScaler

            scaler = MinMaxScaler()
            scaler.min_ = np.array(scaler_params.get("min", [0.0]))
            scaler.scale_ = np.array(scaler_params.get("scale", [1.0]))
            scaler.data_min_ = np.array(scaler_params.get("data_min", [0.0]))
            scaler.data_max_ = np.array(scaler_params.get("data_max", [1.0]))
            scaler.data_range_ = scaler.data_max_ - scaler.data_min_
            scaler.n_features_in_ = len(scaler.min_)
            scaler.n_samples_seen_ = 1
            return scaler

        logger.warning("Unknown scaler type: %s", scaler_type)
        return None

    # ------------------------------------------------------------------
    # Inference
    # ------------------------------------------------------------------

    def predict(
        self,
        model: Any,
        data: np.ndarray,
        scaler: Any | None,
        config: dict[str, Any],
    ) -> np.ndarray:
        """Run a single forward pass through the TSLib model.

        Args:
            model: A loaded TSLib ``nn.Module`` in eval mode.
            data: Raw input array, shape ``(T,)`` or ``(T, features)``.
            scaler: Optional fitted scaler for normalization / inverse transform.
            config: Hyperparameter dict (needs ``seq_len``, ``pred_len``, ``label_len``).

        Returns:
            Predictions array with shape ``(pred_len, features)``.
        """
        import torch

        seq_len: int = config.get("seq_len", 96)
        pred_len: int = config.get("pred_len", 96)
        label_len: int = config.get("label_len", 48)

        # --- Normalize ------------------------------------------------
        if data.ndim == 1:
            data = data.reshape(-1, 1)

        if scaler is not None:
            data_normalized = scaler.transform(data)
        else:
            data_normalized = data.copy()

        # Take trailing seq_len window
        input_data = data_normalized[-seq_len:]

        # --- Build tensors -------------------------------------------
        device = next(model.parameters()).device
        x = torch.FloatTensor(input_data).unsqueeze(0).to(device)  # [1, seq_len, F]
        batch_x_mark = torch.zeros(1, seq_len, 4, device=device)
        dec_inp = torch.zeros(1, label_len + pred_len, x.shape[-1], device=device)
        batch_y_mark = torch.zeros(1, label_len + pred_len, 4, device=device)

        # --- Forward --------------------------------------------------
        with torch.no_grad():
            output = model(x, batch_x_mark, dec_inp, batch_y_mark)

        predictions = output.cpu().numpy()
        if predictions.ndim == 3:
            predictions = predictions[0, :pred_len, :]

        # --- Inverse transform ----------------------------------------
        if scaler is not None:
            predictions = scaler.inverse_transform(predictions)

        return predictions
