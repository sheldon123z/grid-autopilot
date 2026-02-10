"""In-memory metadata index with lazy model loading and prediction."""
from __future__ import annotations

import logging
import time
from datetime import datetime
from typing import Any

import numpy as np
from pandas import date_range

from .loader import TSLibModelLoader
from .schemas import (
    ModelConfigSchema,
    ModelMetadata,
    PredictResponse,
)
from .storage import ModelStorage

logger = logging.getLogger(__name__)


class ModelIndex:
    """Singleton in-memory index for custom model metadata.

    Provides fast lookups, lazy checkpoint loading, and a predict() convenience
    method that chains load -> preprocess -> forward -> postprocess.
    """

    _instance: ModelIndex | None = None

    def __init__(self) -> None:
        self._models: dict[str, ModelMetadata] = {}
        self._loaded_models: dict[str, Any] = {}  # model_id -> (torch model, scaler, config_dict)
        self._storage = ModelStorage()
        self._loader = TSLibModelLoader()

    # ------------------------------------------------------------------
    # Singleton
    # ------------------------------------------------------------------

    @classmethod
    def get_instance(cls) -> ModelIndex:
        if cls._instance is None:
            cls._instance = cls()
            cls._instance.scan_disk()
        return cls._instance

    @classmethod
    def reset_instance(cls) -> None:
        """Reset singleton (useful for tests)."""
        cls._instance = None

    # ------------------------------------------------------------------
    # Disk scan
    # ------------------------------------------------------------------

    def scan_disk(self) -> None:
        """Rebuild the in-memory index from models stored on disk."""
        model_ids = self._storage.list_models()
        logger.info("Scanning disk, found %d models", len(model_ids))
        for mid in model_ids:
            try:
                config = self._storage.load_config(mid)
                metadata = self._config_to_metadata(mid, config)
                self._models[mid] = metadata
            except Exception:
                logger.exception("Failed to load config for model %s", mid)

    # ------------------------------------------------------------------
    # CRUD
    # ------------------------------------------------------------------

    def add(self, model_id: str, metadata: ModelMetadata) -> None:
        self._models[model_id] = metadata
        logger.info("Added model %s to index", model_id)

    def remove(self, model_id: str) -> None:
        self._models.pop(model_id, None)
        self._loaded_models.pop(model_id, None)
        logger.info("Removed model %s from index", model_id)

    def get(self, model_id: str) -> ModelMetadata | None:
        return self._models.get(model_id)

    def list_all(
        self,
        task_name: str | None = None,
        domain_type: str | None = None,
    ) -> list[ModelMetadata]:
        results = list(self._models.values())
        if task_name:
            results = [m for m in results if m.task_name == task_name]
        if domain_type:
            results = [m for m in results if m.domain_type == domain_type]
        return results

    def count(self) -> int:
        return len(self._models)

    # ------------------------------------------------------------------
    # Model loading (lazy)
    # ------------------------------------------------------------------

    def get_loaded_model(self, model_id: str) -> tuple[Any, Any, dict]:
        """Return ``(torch_model, scaler, hyperparams_dict)``, loading if needed."""
        if model_id in self._loaded_models:
            return self._loaded_models[model_id]

        metadata = self._models.get(model_id)
        if metadata is None:
            raise KeyError(f"Model {model_id} not found in index")

        config = self._storage.load_config(model_id)
        checkpoint_path = self._storage.get_checkpoint_path(model_id)
        hp_dict = config.hyperparameters.model_dump()
        hp_dict["task_name"] = config.model.task_name

        # Update status
        metadata.status = "loading"
        try:
            torch_model = self._loader.load_model(
                class_name=config.model.class_name,
                checkpoint_path=checkpoint_path,
                hyperparams=hp_dict,
            )
            scaler = self._loader.restore_scaler(
                scaler_type=config.preprocessing.scaler_type,
                scaler_params=config.preprocessing.scaler_params,
            )
            entry = (torch_model, scaler, hp_dict)
            self._loaded_models[model_id] = entry
            metadata.status = "ready"
            logger.info("Model %s loaded into memory", model_id)
            return entry
        except Exception:
            metadata.status = "error"
            logger.exception("Failed to load model %s", model_id)
            raise

    # ------------------------------------------------------------------
    # Predict
    # ------------------------------------------------------------------

    def predict(
        self,
        model_id: str,
        data: list[float] | np.ndarray,
        horizon: int = 96,
        freq: str = "15min",
    ) -> PredictResponse:
        """End-to-end prediction: load model if needed, run inference, return response."""
        t0 = time.perf_counter()

        torch_model, scaler, hp_dict = self.get_loaded_model(model_id)

        # Override pred_len with the requested horizon
        config_for_predict = {**hp_dict, "pred_len": horizon}

        input_array = np.array(data, dtype=np.float64)
        raw_preds = self._loader.predict(
            model=torch_model,
            data=input_array,
            scaler=scaler,
            config=config_for_predict,
        )

        # Flatten to 1-D (take first feature column if multi-variate)
        if raw_preds.ndim == 2:
            preds_1d = raw_preds[:, 0].tolist()
        else:
            preds_1d = raw_preds.tolist()

        # Generate timestamps
        timestamps = self._generate_timestamps(horizon, freq)

        elapsed_ms = (time.perf_counter() - t0) * 1000
        return PredictResponse(
            predictions=preds_1d,
            timestamps=timestamps,
            processing_time_ms=round(elapsed_ms, 2),
        )

    # ------------------------------------------------------------------
    # Helpers
    # ------------------------------------------------------------------

    def _config_to_metadata(
        self, model_id: str, config: ModelConfigSchema
    ) -> ModelMetadata:
        return ModelMetadata(
            model_id=model_id,
            name=config.model.name,
            class_name=config.model.class_name,
            task_name=config.model.task_name,
            description_zh=config.model.description_zh,
            domain_type=config.domain.type,
            uploaded_at=datetime.now(),
            file_size_mb=self._storage.get_model_size_mb(model_id),
            status="ready",
            training_dataset=config.training.dataset,
            training_metrics=config.training.metrics,
        )

    @staticmethod
    def _generate_timestamps(horizon: int, freq: str) -> list[str]:
        try:
            ts = date_range(start="now", periods=horizon, freq=freq)
            return [t.isoformat() for t in ts]
        except Exception:
            return [str(i) for i in range(horizon)]
