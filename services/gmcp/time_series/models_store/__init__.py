"""Custom model management for the time-series service.

Public API
----------
Schemas:
    HyperparametersSchema, TrainingInfoSchema, PreprocessingSchema,
    DomainSchema, ModelSection, ModelConfigSchema, ModelMetadata,
    CustomModelInfo, PredictRequest, PredictResponse

Storage:
    ModelStorage

Loader:
    TSLibModelLoader

Index:
    ModelIndex
"""

from __future__ import annotations

from .index import ModelIndex
from .loader import TSLibModelLoader
from .schemas import (CustomModelInfo, DomainSchema, HyperparametersSchema,
                      ModelConfigSchema, ModelMetadata, ModelSection,
                      PredictRequest, PredictResponse, PreprocessingSchema,
                      TrainingInfoSchema)
from .storage import ModelStorage

__all__ = [
    # Schemas
    "HyperparametersSchema",
    "TrainingInfoSchema",
    "PreprocessingSchema",
    "DomainSchema",
    "ModelSection",
    "ModelConfigSchema",
    "ModelMetadata",
    "CustomModelInfo",
    "PredictRequest",
    "PredictResponse",
    # Storage
    "ModelStorage",
    # Loader
    "TSLibModelLoader",
    # Index
    "ModelIndex",
]
