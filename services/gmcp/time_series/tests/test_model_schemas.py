"""Tests for models_store/schemas.py — Pydantic model validation."""

import sys
from datetime import datetime
from pathlib import Path

import pytest
from pydantic import ValidationError

sys.path.insert(0, str(Path(__file__).parent.parent))

from models_store.schemas import (CustomModelInfo, DomainSchema,
                                  HyperparametersSchema, ModelConfigSchema,
                                  ModelMetadata, ModelSection, PredictRequest,
                                  PredictResponse, PreprocessingSchema,
                                  TrainingInfoSchema)

# ============================================================================
# HyperparametersSchema
# ============================================================================


class TestHyperparametersSchema:
    """Test HyperparametersSchema defaults and extra fields."""

    def test_defaults(self):
        hp = HyperparametersSchema()
        assert hp.seq_len == 96
        assert hp.label_len == 48
        assert hp.pred_len == 96
        assert hp.enc_in == 7
        assert hp.d_model == 64
        assert hp.n_heads == 8
        assert hp.e_layers == 2
        assert hp.d_layers == 1
        assert hp.dropout == 0.1
        assert hp.embed == "timeF"
        assert hp.freq == "h"
        assert hp.activation == "gelu"
        assert hp.top_k == 5
        assert hp.output_attention is False
        assert hp.use_norm == 1

    def test_custom_values(self):
        hp = HyperparametersSchema(seq_len=128, d_model=512, dropout=0.3)
        assert hp.seq_len == 128
        assert hp.d_model == 512
        assert hp.dropout == 0.3
        # Other fields keep defaults
        assert hp.pred_len == 96

    def test_extra_fields_allowed(self):
        """extra='allow' should accept arbitrary extra fields."""
        hp = HyperparametersSchema(custom_field="hello", another_param=42)
        assert hp.custom_field == "hello"
        assert hp.another_param == 42

    def test_extra_fields_in_model_dump(self):
        hp = HyperparametersSchema(my_extra=99)
        dumped = hp.model_dump()
        assert dumped["my_extra"] == 99


# ============================================================================
# TrainingInfoSchema
# ============================================================================


class TestTrainingInfoSchema:
    def test_defaults(self):
        ti = TrainingInfoSchema()
        assert ti.dataset == ""
        assert ti.features == "M"
        assert ti.target == "OT"
        assert ti.metrics == {}

    def test_custom_metrics(self):
        ti = TrainingInfoSchema(dataset="ETTh1", metrics={"mse": 0.35, "mae": 0.42})
        assert ti.dataset == "ETTh1"
        assert ti.metrics["mse"] == 0.35


# ============================================================================
# PreprocessingSchema
# ============================================================================


class TestPreprocessingSchema:
    def test_defaults(self):
        pp = PreprocessingSchema()
        assert pp.scaler_type == "none"
        assert pp.scaler_params == {}

    def test_standard_scaler(self):
        pp = PreprocessingSchema(
            scaler_type="StandardScaler",
            scaler_params={"mean": [0.0], "std": [1.0]},
        )
        assert pp.scaler_type == "StandardScaler"

    def test_invalid_scaler_type(self):
        with pytest.raises(ValidationError):
            PreprocessingSchema(scaler_type="InvalidScaler")


# ============================================================================
# DomainSchema
# ============================================================================


class TestDomainSchema:
    def test_defaults(self):
        ds = DomainSchema()
        assert ds.type == "general"
        assert ds.applicable_scenarios == []

    def test_with_scenarios(self):
        ds = DomainSchema(
            type="power_grid",
            applicable_scenarios=["load_forecasting", "fault_detection"],
        )
        assert ds.type == "power_grid"
        assert len(ds.applicable_scenarios) == 2


# ============================================================================
# ModelSection
# ============================================================================


class TestModelSection:
    def test_required_fields(self):
        """name and class_name are required."""
        with pytest.raises(ValidationError):
            ModelSection()

    def test_name_required(self):
        with pytest.raises(ValidationError):
            ModelSection(class_name="DLinear")

    def test_class_name_required(self):
        with pytest.raises(ValidationError):
            ModelSection(name="my-model")

    def test_valid_construction(self):
        ms = ModelSection(name="my-model", class_name="DLinear")
        assert ms.name == "my-model"
        assert ms.class_name == "DLinear"
        assert ms.task_name == "long_term_forecast"
        assert ms.description_zh == ""

    def test_task_name_enum_valid_values(self):
        valid_tasks = [
            "long_term_forecast",
            "short_term_forecast",
            "imputation",
            "classification",
            "anomaly_detection",
        ]
        for task in valid_tasks:
            ms = ModelSection(name="m", class_name="C", task_name=task)
            assert ms.task_name == task

    def test_task_name_enum_invalid(self):
        with pytest.raises(ValidationError):
            ModelSection(name="m", class_name="C", task_name="invalid_task")

    def test_description_zh(self):
        ms = ModelSection(name="m", class_name="C", description_zh="DLinear 长期预测模型")
        assert ms.description_zh == "DLinear 长期预测模型"


# ============================================================================
# ModelConfigSchema
# ============================================================================


class TestModelConfigSchema:
    def test_full_config_construction(self):
        cfg = ModelConfigSchema(
            model=ModelSection(name="test-model", class_name="DLinear"),
            hyperparameters=HyperparametersSchema(seq_len=192),
            training=TrainingInfoSchema(dataset="ETTh1"),
            preprocessing=PreprocessingSchema(scaler_type="StandardScaler"),
            domain=DomainSchema(type="power_grid"),
        )
        assert cfg.model.name == "test-model"
        assert cfg.hyperparameters.seq_len == 192
        assert cfg.training.dataset == "ETTh1"
        assert cfg.preprocessing.scaler_type == "StandardScaler"
        assert cfg.domain.type == "power_grid"

    def test_schema_version_default(self):
        cfg = ModelConfigSchema(
            model=ModelSection(name="m", class_name="C"),
        )
        assert cfg.schema_version == "1.0"

    def test_nested_defaults(self):
        """Nested schemas should get default values when omitted."""
        cfg = ModelConfigSchema(
            model=ModelSection(name="m", class_name="C"),
        )
        assert cfg.hyperparameters.seq_len == 96
        assert cfg.training.features == "M"
        assert cfg.preprocessing.scaler_type == "none"
        assert cfg.domain.type == "general"

    def test_model_section_required(self):
        """model field is required — cannot construct without it."""
        with pytest.raises(ValidationError):
            ModelConfigSchema()

    def test_roundtrip_dict(self):
        """Serialize → deserialize should preserve data."""
        cfg = ModelConfigSchema(
            model=ModelSection(name="m", class_name="C"),
            hyperparameters=HyperparametersSchema(d_model=256),
        )
        data = cfg.model_dump()
        restored = ModelConfigSchema(**data)
        assert restored.model.name == "m"
        assert restored.hyperparameters.d_model == 256


# ============================================================================
# ModelMetadata
# ============================================================================


class TestModelMetadata:
    def test_model_id_required(self):
        with pytest.raises(ValidationError):
            ModelMetadata(name="m", class_name="C", task_name="long_term_forecast")

    def test_valid_construction(self):
        meta = ModelMetadata(
            model_id="abc-123",
            name="test",
            class_name="DLinear",
            task_name="long_term_forecast",
        )
        assert meta.model_id == "abc-123"
        assert meta.status == "ready"
        assert meta.file_size_mb == 0.0
        assert meta.training_metrics == {}

    def test_status_enum(self):
        for status in ["ready", "loading", "error"]:
            meta = ModelMetadata(
                model_id="x",
                name="m",
                class_name="C",
                task_name="long_term_forecast",
                status=status,
            )
            assert meta.status == status

    def test_status_invalid(self):
        with pytest.raises(ValidationError):
            ModelMetadata(
                model_id="x",
                name="m",
                class_name="C",
                task_name="long_term_forecast",
                status="unknown",
            )

    def test_uploaded_at_default(self):
        before = datetime.now()
        meta = ModelMetadata(
            model_id="x",
            name="m",
            class_name="C",
            task_name="long_term_forecast",
        )
        after = datetime.now()
        assert before <= meta.uploaded_at <= after

    def test_training_metrics(self):
        meta = ModelMetadata(
            model_id="x",
            name="m",
            class_name="C",
            task_name="long_term_forecast",
            training_metrics={"mse": 0.1, "mae": 0.2},
        )
        assert meta.training_metrics["mse"] == 0.1


# ============================================================================
# CustomModelInfo (extends ModelMetadata)
# ============================================================================


class TestCustomModelInfo:
    def test_inherits_metadata_fields(self):
        info = CustomModelInfo(
            model_id="x",
            name="m",
            class_name="C",
            task_name="long_term_forecast",
        )
        assert info.model_id == "x"
        assert info.hyperparameters == {}
        assert info.applicable_scenarios == []

    def test_extended_fields(self):
        info = CustomModelInfo(
            model_id="x",
            name="m",
            class_name="C",
            task_name="long_term_forecast",
            hyperparameters={"d_model": 256},
            applicable_scenarios=["load_forecasting"],
        )
        assert info.hyperparameters["d_model"] == 256
        assert "load_forecasting" in info.applicable_scenarios


# ============================================================================
# PredictRequest
# ============================================================================


class TestPredictRequest:
    def test_data_required(self):
        with pytest.raises(ValidationError):
            PredictRequest()

    def test_defaults(self):
        req = PredictRequest(data=[1.0, 2.0, 3.0])
        assert req.data == [1.0, 2.0, 3.0]
        assert req.horizon == 96
        assert req.freq == "15min"

    def test_custom_horizon_and_freq(self):
        req = PredictRequest(data=[1.0], horizon=24, freq="1h")
        assert req.horizon == 24
        assert req.freq == "1h"


# ============================================================================
# PredictResponse
# ============================================================================


class TestPredictResponse:
    def test_predictions_required(self):
        with pytest.raises(ValidationError):
            PredictResponse()

    def test_defaults(self):
        resp = PredictResponse(predictions=[1.0, 2.0])
        assert resp.predictions == [1.0, 2.0]
        assert resp.timestamps == []
        assert resp.processing_time_ms == 0.0

    def test_with_timestamps(self):
        resp = PredictResponse(
            predictions=[1.0, 2.0],
            timestamps=["2026-01-01T00:00:00", "2026-01-01T01:00:00"],
            processing_time_ms=12.5,
        )
        assert len(resp.timestamps) == 2
        assert resp.processing_time_ms == 12.5
