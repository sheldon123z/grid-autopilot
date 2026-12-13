"""Tests for models_store/loader.py — TSLibModelLoader with mocked dependencies."""

import argparse
import sys
from pathlib import Path
from unittest.mock import MagicMock, patch

import numpy as np
import pytest

sys.path.insert(0, str(Path(__file__).parent.parent))

from models_store.loader import TSLibModelLoader

# ============================================================================
# build_namespace
# ============================================================================


class TestBuildNamespace:
    """TSLibModelLoader.build_namespace tests."""

    def test_returns_namespace(self):
        loader = TSLibModelLoader(tslib_path="/tmp/fake-tslib")
        ns = loader.build_namespace({})
        assert isinstance(ns, argparse.Namespace)

    def test_default_values(self):
        loader = TSLibModelLoader(tslib_path="/tmp/fake-tslib")
        ns = loader.build_namespace({})
        assert ns.seq_len == 96
        assert ns.label_len == 48
        assert ns.pred_len == 96
        assert ns.d_model == 64
        assert ns.n_heads == 8
        assert ns.dropout == 0.1
        assert ns.activation == "gelu"
        assert ns.task_name == "long_term_forecast"

    def test_custom_overrides(self):
        loader = TSLibModelLoader(tslib_path="/tmp/fake-tslib")
        ns = loader.build_namespace({"seq_len": 192, "d_model": 512, "custom_key": "val"})
        assert ns.seq_len == 192
        assert ns.d_model == 512
        assert ns.custom_key == "val"
        # Defaults preserved for unspecified keys
        assert ns.n_heads == 8

    def test_all_default_keys_present(self):
        loader = TSLibModelLoader(tslib_path="/tmp/fake-tslib")
        ns = loader.build_namespace({})
        expected_keys = [
            "task_name",
            "seq_len",
            "label_len",
            "pred_len",
            "enc_in",
            "dec_in",
            "c_out",
            "d_model",
            "n_heads",
            "e_layers",
            "d_layers",
            "d_ff",
            "dropout",
            "embed",
            "freq",
            "activation",
            "top_k",
            "num_kernels",
            "moving_avg",
            "factor",
            "output_attention",
            "channel_independence",
            "decomp_method",
            "use_norm",
            "down_sampling_layers",
            "down_sampling_method",
            "down_sampling_window",
        ]
        for key in expected_keys:
            assert hasattr(ns, key), f"Missing default key: {key}"


# ============================================================================
# import_model_class
# ============================================================================


class TestImportModelClass:
    """TSLibModelLoader.import_model_class tests."""

    def test_import_failure_raises_import_error(self):
        loader = TSLibModelLoader(tslib_path="/tmp/nonexistent-tslib-path")
        with pytest.raises(ImportError, match="Cannot import Model"):
            loader.import_model_class("NonExistentModelXYZ")

    @patch("importlib.import_module")
    def test_import_success(self, mock_import):
        mock_module = MagicMock()
        mock_module.Model = type("FakeModel", (), {})
        mock_import.return_value = mock_module

        loader = TSLibModelLoader(tslib_path="/tmp/fake-tslib")
        model_cls = loader.import_model_class("DLinear")

        mock_import.assert_called_once_with("models.DLinear")
        assert model_cls is mock_module.Model

    @patch("importlib.import_module")
    def test_import_missing_model_attr(self, mock_import):
        """Module exists but has no 'Model' attribute."""
        mock_module = MagicMock(spec=[])  # No attributes
        del mock_module.Model
        mock_import.return_value = mock_module

        loader = TSLibModelLoader(tslib_path="/tmp/fake-tslib")
        with pytest.raises(ImportError, match="Cannot import Model"):
            loader.import_model_class("BrokenModule")


# ============================================================================
# load_model
# ============================================================================


class TestLoadModel:
    """TSLibModelLoader.load_model with mocked torch and TSLib."""

    @patch("importlib.import_module")
    def test_load_model_call_chain(self, mock_import_module):
        """Verify: model_cls(config) -> to(device) -> load_state_dict -> eval."""
        # Mock the TSLib model class
        mock_model_instance = MagicMock()
        mock_model_instance.to.return_value = mock_model_instance
        mock_model_cls = MagicMock(return_value=mock_model_instance)

        mock_tslib_module = MagicMock()
        mock_tslib_module.Model = mock_model_cls
        mock_import_module.return_value = mock_tslib_module

        # Mock torch
        mock_torch = MagicMock()
        mock_torch.cuda.is_available.return_value = False
        mock_torch.load.return_value = {"weight": "fake"}

        with patch.dict("sys.modules", {"torch": mock_torch}):
            loader = TSLibModelLoader(tslib_path="/tmp/fake-tslib")
            model = loader.load_model(
                class_name="DLinear",
                checkpoint_path="/tmp/fake.pth",
                hyperparams={"seq_len": 96},
                device="cpu",
            )

        # Verify call chain
        mock_model_cls.assert_called_once()
        mock_model_instance.to.assert_called_once_with("cpu")
        mock_torch.load.assert_called_once_with(
            "/tmp/fake.pth", map_location="cpu", weights_only=True
        )
        mock_model_instance.load_state_dict.assert_called_once_with({"weight": "fake"})
        mock_model_instance.eval.assert_called_once()
        assert model is mock_model_instance

    @patch("importlib.import_module")
    def test_load_model_auto_device_cpu(self, mock_import_module):
        """device='auto' with no CUDA should use cpu."""
        mock_model_instance = MagicMock()
        mock_model_instance.to.return_value = mock_model_instance
        mock_model_cls = MagicMock(return_value=mock_model_instance)

        mock_tslib_module = MagicMock()
        mock_tslib_module.Model = mock_model_cls
        mock_import_module.return_value = mock_tslib_module

        mock_torch = MagicMock()
        mock_torch.cuda.is_available.return_value = False
        mock_torch.load.return_value = {}

        with patch.dict("sys.modules", {"torch": mock_torch}):
            loader = TSLibModelLoader(tslib_path="/tmp/fake-tslib")
            loader.load_model("DLinear", "/tmp/f.pth", {}, device="auto")

        mock_model_instance.to.assert_called_once_with("cpu")


# ============================================================================
# restore_scaler
# ============================================================================


class TestRestoreScaler:
    """TSLibModelLoader.restore_scaler tests."""

    def test_standard_scaler(self):
        loader = TSLibModelLoader(tslib_path="/tmp/fake-tslib")
        params = {"mean": [1.0, 2.0], "std": [0.5, 1.5]}

        scaler = loader.restore_scaler("StandardScaler", params)

        assert scaler is not None
        np.testing.assert_array_equal(scaler.mean_, np.array([1.0, 2.0]))
        np.testing.assert_array_equal(scaler.scale_, np.array([0.5, 1.5]))
        np.testing.assert_array_almost_equal(scaler.var_, np.array([0.25, 2.25]))
        assert scaler.n_features_in_ == 2

    def test_minmax_scaler(self):
        loader = TSLibModelLoader(tslib_path="/tmp/fake-tslib")
        params = {
            "min": [0.0, -1.0],
            "scale": [1.0, 0.5],
            "data_min": [0.0, -1.0],
            "data_max": [10.0, 5.0],
        }

        scaler = loader.restore_scaler("MinMaxScaler", params)

        assert scaler is not None
        np.testing.assert_array_equal(scaler.min_, np.array([0.0, -1.0]))
        np.testing.assert_array_equal(scaler.scale_, np.array([1.0, 0.5]))
        np.testing.assert_array_equal(scaler.data_min_, np.array([0.0, -1.0]))
        np.testing.assert_array_equal(scaler.data_max_, np.array([10.0, 5.0]))
        np.testing.assert_array_equal(scaler.data_range_, np.array([10.0, 6.0]))
        assert scaler.n_features_in_ == 2

    def test_none_type(self):
        loader = TSLibModelLoader(tslib_path="/tmp/fake-tslib")
        assert loader.restore_scaler("none", {}) is None

    def test_none_with_empty_params(self):
        loader = TSLibModelLoader(tslib_path="/tmp/fake-tslib")
        assert loader.restore_scaler("StandardScaler", {}) is None

    def test_unknown_type(self):
        loader = TSLibModelLoader(tslib_path="/tmp/fake-tslib")
        result = loader.restore_scaler("RobustScaler", {"center": [0.0]})
        assert result is None
