"""File-system storage manager for custom model checkpoints and configs."""
from __future__ import annotations

import json
import logging
import os
import shutil
from pathlib import Path

from .schemas import ModelConfigSchema

logger = logging.getLogger(__name__)

DEFAULT_MODEL_PATH = "data/models/custom"
MAX_CHECKPOINT_SIZE_MB = 500

CONFIG_FILENAME = "model_config.json"
CHECKPOINT_FILENAME = "checkpoint.pth"


class ModelStorage:
    """Manages on-disk layout for custom models.

    Directory structure per model::

        <base_path>/<model_id>/
            model_config.json
            checkpoint.pth
    """

    def __init__(self, base_path: str | None = None):
        self.base_path = Path(
            base_path or os.environ.get("CUSTOM_MODEL_PATH", DEFAULT_MODEL_PATH)
        )
        self.base_path.mkdir(parents=True, exist_ok=True)

    # ------------------------------------------------------------------
    # Internal helpers
    # ------------------------------------------------------------------

    def _model_dir(self, model_id: str) -> Path:
        return self.base_path / model_id

    # ------------------------------------------------------------------
    # Public API
    # ------------------------------------------------------------------

    def save_model(
        self,
        model_id: str,
        checkpoint_bytes: bytes,
        config_dict: dict,
    ) -> Path:
        """Persist a model checkpoint and its config to disk.

        Returns the directory path where the model was saved.

        Raises:
            ValueError: If the checkpoint exceeds *MAX_CHECKPOINT_SIZE_MB*.
        """
        size_mb = len(checkpoint_bytes) / (1024 * 1024)
        if size_mb > MAX_CHECKPOINT_SIZE_MB:
            raise ValueError(
                f"Checkpoint size {size_mb:.1f} MB exceeds limit of "
                f"{MAX_CHECKPOINT_SIZE_MB} MB"
            )

        model_dir = self._model_dir(model_id)
        model_dir.mkdir(parents=True, exist_ok=True)

        # Write checkpoint
        checkpoint_path = model_dir / CHECKPOINT_FILENAME
        checkpoint_path.write_bytes(checkpoint_bytes)
        logger.info(
            "Saved checkpoint for model %s (%.1f MB)", model_id, size_mb
        )

        # Write config
        config_path = model_dir / CONFIG_FILENAME
        config_path.write_text(json.dumps(config_dict, ensure_ascii=False, indent=2))
        logger.info("Saved config for model %s", model_id)

        return model_dir

    def load_config(self, model_id: str) -> ModelConfigSchema:
        """Load and validate the persisted config for *model_id*.

        Raises:
            FileNotFoundError: If the config file does not exist.
        """
        config_path = self._model_dir(model_id) / CONFIG_FILENAME
        if not config_path.exists():
            raise FileNotFoundError(
                f"Config not found for model {model_id}: {config_path}"
            )
        raw = json.loads(config_path.read_text())
        return ModelConfigSchema(**raw)

    def get_checkpoint_path(self, model_id: str) -> Path:
        """Return the checkpoint file path (may not exist yet).

        Raises:
            FileNotFoundError: If the checkpoint file does not exist.
        """
        ckpt = self._model_dir(model_id) / CHECKPOINT_FILENAME
        if not ckpt.exists():
            raise FileNotFoundError(
                f"Checkpoint not found for model {model_id}: {ckpt}"
            )
        return ckpt

    def delete_model(self, model_id: str) -> bool:
        """Remove a model directory entirely. Returns *True* on success."""
        model_dir = self._model_dir(model_id)
        if not model_dir.exists():
            logger.warning("Attempted to delete non-existent model %s", model_id)
            return False
        shutil.rmtree(model_dir)
        logger.info("Deleted model %s", model_id)
        return True

    def list_models(self) -> list[str]:
        """Return model IDs for all models on disk (dirs containing a config)."""
        if not self.base_path.exists():
            return []
        return sorted(
            d.name
            for d in self.base_path.iterdir()
            if d.is_dir() and (d / CONFIG_FILENAME).exists()
        )

    def model_exists(self, model_id: str) -> bool:
        return (self._model_dir(model_id) / CONFIG_FILENAME).exists()

    def get_model_size_mb(self, model_id: str) -> float:
        """Return checkpoint file size in MB, or 0.0 if missing."""
        ckpt = self._model_dir(model_id) / CHECKPOINT_FILENAME
        if not ckpt.exists():
            return 0.0
        return ckpt.stat().st_size / (1024 * 1024)
