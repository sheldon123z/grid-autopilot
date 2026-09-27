"""Pydantic schemas for custom model management."""

from __future__ import annotations

from datetime import datetime
from typing import Any, Literal, Optional

from pydantic import BaseModel, Field


class HyperparametersSchema(BaseModel):
    """TSLib model hyperparameters. Different models use different subsets."""

    seq_len: int = 96
    label_len: int = 48
    pred_len: int = 96
    enc_in: int = 7
    dec_in: int = 7
    c_out: int = 7
    d_model: int = 64
    n_heads: int = 8
    e_layers: int = 2
    d_layers: int = 1
    d_ff: int = 64
    dropout: float = 0.1
    embed: str = "timeF"
    freq: str = "h"
    activation: str = "gelu"
    top_k: int = 5
    num_kernels: int = 6
    moving_avg: int = 25
    factor: int = 1
    output_attention: bool = False
    channel_independence: int = 1
    decomp_method: str = "moving_avg"
    use_norm: int = 1
    down_sampling_layers: int = 0
    down_sampling_method: str = "avg"
    down_sampling_window: int = 1

    model_config = {"extra": "allow"}


class TrainingInfoSchema(BaseModel):
    """Training metadata."""

    dataset: str = ""
    features: str = "M"
    target: str = "OT"
    metrics: dict[str, float] = Field(default_factory=dict)


class PreprocessingSchema(BaseModel):
    """Preprocessing / scaler configuration."""

    scaler_type: Literal["StandardScaler", "MinMaxScaler", "none"] = "none"
    scaler_params: dict[str, Any] = Field(default_factory=dict)


class DomainSchema(BaseModel):
    """Domain information for the model."""

    type: str = "general"
    applicable_scenarios: list[str] = Field(default_factory=list)


class ModelSection(BaseModel):
    """Core model identity."""

    name: str
    class_name: str
    task_name: Literal[
        "long_term_forecast",
        "short_term_forecast",
        "imputation",
        "classification",
        "anomaly_detection",
    ] = "long_term_forecast"
    description_zh: str = ""


class ModelConfigSchema(BaseModel):
    """Full model configuration persisted as model_config.json."""

    schema_version: str = "1.0"
    model: ModelSection
    hyperparameters: HyperparametersSchema = Field(default_factory=HyperparametersSchema)
    training: TrainingInfoSchema = Field(default_factory=TrainingInfoSchema)
    preprocessing: PreprocessingSchema = Field(default_factory=PreprocessingSchema)
    domain: DomainSchema = Field(default_factory=DomainSchema)


class ModelMetadata(BaseModel):
    """Lightweight metadata kept in the in-memory index."""

    model_id: str
    name: str
    class_name: str
    task_name: str
    description_zh: str = ""
    domain_type: str = "general"
    uploaded_at: datetime = Field(default_factory=datetime.now)
    file_size_mb: float = 0.0
    status: Literal["ready", "loading", "error"] = "ready"
    training_dataset: str = ""
    training_metrics: dict[str, float] = Field(default_factory=dict)


class CustomModelInfo(ModelMetadata):
    """Extended model info returned by the detail API."""

    hyperparameters: dict[str, Any] = Field(default_factory=dict)
    applicable_scenarios: list[str] = Field(default_factory=list)


class PredictRequest(BaseModel):
    """Prediction request body."""

    data: list[float]
    horizon: int = 96
    freq: str = "15min"


class PredictResponse(BaseModel):
    """Prediction response."""

    predictions: list[float]
    timestamps: list[str] = Field(default_factory=list)
    processing_time_ms: float = 0.0
