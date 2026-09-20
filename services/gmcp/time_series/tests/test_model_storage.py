"""Tests for models_store/storage.py — ModelStorage file-system manager."""

import json
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).parent.parent))

from models_store.storage import (CHECKPOINT_FILENAME, CONFIG_FILENAME,
                                  MAX_CHECKPOINT_SIZE_MB, ModelStorage)

# ============================================================================
# Helpers
# ============================================================================


def _make_config_dict() -> dict:
    """Minimal valid ModelConfigSchema as a dict."""
    return {
        "schema_version": "1.0",
        "model": {
            "name": "test-model",
            "class_name": "DLinear",
            "task_name": "long_term_forecast",
        },
    }


def _make_checkpoint(size_bytes: int = 1024) -> bytes:
    """Generate fake checkpoint bytes of the given size."""
    return b"\x00" * size_bytes


# ============================================================================
# Tests
# ============================================================================


class TestSaveAndLoadConfig:
    """save_model + load_config round-trip."""

    def test_save_and_load(self, tmp_path: Path):
        storage = ModelStorage(base_path=str(tmp_path))
        config_dict = _make_config_dict()
        checkpoint = _make_checkpoint()

        model_dir = storage.save_model("model-1", checkpoint, config_dict)

        assert model_dir.exists()
        assert (model_dir / CONFIG_FILENAME).exists()
        assert (model_dir / CHECKPOINT_FILENAME).exists()

        loaded = storage.load_config("model-1")
        assert loaded.model.name == "test-model"
        assert loaded.model.class_name == "DLinear"
        assert loaded.schema_version == "1.0"

    def test_save_overwrites_existing(self, tmp_path: Path):
        storage = ModelStorage(base_path=str(tmp_path))
        config_v1 = _make_config_dict()
        storage.save_model("model-1", _make_checkpoint(), config_v1)

        config_v2 = _make_config_dict()
        config_v2["model"]["name"] = "updated-model"
        storage.save_model("model-1", _make_checkpoint(2048), config_v2)

        loaded = storage.load_config("model-1")
        assert loaded.model.name == "updated-model"


class TestSaveModelSizeLimit:
    """Checkpoint size validation."""

    def test_within_limit(self, tmp_path: Path):
        storage = ModelStorage(base_path=str(tmp_path))
        # 1 MB — well within the limit
        checkpoint = _make_checkpoint(1 * 1024 * 1024)
        storage.save_model("ok-model", checkpoint, _make_config_dict())
        assert storage.model_exists("ok-model")

    def test_exceeds_limit(self, tmp_path: Path):
        storage = ModelStorage(base_path=str(tmp_path))
        oversized = _make_checkpoint((MAX_CHECKPOINT_SIZE_MB + 1) * 1024 * 1024)
        with pytest.raises(ValueError, match="exceeds limit"):
            storage.save_model("big-model", oversized, _make_config_dict())


class TestDeleteModel:
    """delete_model behaviour."""

    def test_delete_existing(self, tmp_path: Path):
        storage = ModelStorage(base_path=str(tmp_path))
        storage.save_model("to-delete", _make_checkpoint(), _make_config_dict())
        assert storage.model_exists("to-delete")

        result = storage.delete_model("to-delete")
        assert result is True
        assert not storage.model_exists("to-delete")

    def test_delete_nonexistent(self, tmp_path: Path):
        storage = ModelStorage(base_path=str(tmp_path))
        result = storage.delete_model("no-such-model")
        assert result is False


class TestListModels:
    """list_models enumeration."""

    def test_list_multiple(self, tmp_path: Path):
        storage = ModelStorage(base_path=str(tmp_path))
        for mid in ["alpha", "beta", "gamma"]:
            storage.save_model(mid, _make_checkpoint(), _make_config_dict())

        models = storage.list_models()
        assert sorted(models) == ["alpha", "beta", "gamma"]

    def test_list_empty(self, tmp_path: Path):
        storage = ModelStorage(base_path=str(tmp_path))
        assert storage.list_models() == []

    def test_list_ignores_dirs_without_config(self, tmp_path: Path):
        storage = ModelStorage(base_path=str(tmp_path))
        # Create a directory but only put a checkpoint, no config
        model_dir = tmp_path / "incomplete"
        model_dir.mkdir()
        (model_dir / CHECKPOINT_FILENAME).write_bytes(b"\x00")

        assert storage.list_models() == []


class TestLoadConfigNotFound:
    """load_config for missing model."""

    def test_raises_file_not_found(self, tmp_path: Path):
        storage = ModelStorage(base_path=str(tmp_path))
        with pytest.raises(FileNotFoundError):
            storage.load_config("nonexistent")


class TestGetCheckpointPath:
    """get_checkpoint_path for existing and missing checkpoints."""

    def test_existing_checkpoint(self, tmp_path: Path):
        storage = ModelStorage(base_path=str(tmp_path))
        storage.save_model("ckpt-model", _make_checkpoint(), _make_config_dict())

        path = storage.get_checkpoint_path("ckpt-model")
        assert path.exists()
        assert path.name == CHECKPOINT_FILENAME

    def test_nonexistent_checkpoint(self, tmp_path: Path):
        storage = ModelStorage(base_path=str(tmp_path))
        with pytest.raises(FileNotFoundError):
            storage.get_checkpoint_path("no-checkpoint")


class TestGetModelSizeMb:
    """get_model_size_mb accuracy."""

    def test_known_size(self, tmp_path: Path):
        storage = ModelStorage(base_path=str(tmp_path))
        size_bytes = 2 * 1024 * 1024  # 2 MB
        storage.save_model("sized-model", _make_checkpoint(size_bytes), _make_config_dict())

        size_mb = storage.get_model_size_mb("sized-model")
        assert abs(size_mb - 2.0) < 0.01

    def test_missing_checkpoint(self, tmp_path: Path):
        storage = ModelStorage(base_path=str(tmp_path))
        assert storage.get_model_size_mb("missing") == 0.0


class TestModelExists:
    """model_exists predicate."""

    def test_exists(self, tmp_path: Path):
        storage = ModelStorage(base_path=str(tmp_path))
        storage.save_model("exist-model", _make_checkpoint(), _make_config_dict())
        assert storage.model_exists("exist-model") is True

    def test_not_exists(self, tmp_path: Path):
        storage = ModelStorage(base_path=str(tmp_path))
        assert storage.model_exists("nope") is False
