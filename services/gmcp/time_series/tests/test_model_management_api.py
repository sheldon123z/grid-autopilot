"""Tests for routers/model_management.py — Custom Model Management API endpoints."""

import io
import json
import sys
from pathlib import Path
from unittest.mock import MagicMock, patch

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

sys.path.insert(0, str(Path(__file__).parent.parent))
sys.path.insert(0, str(Path(__file__).parents[4] / "shared"))

from models_store.schemas import (ModelConfigSchema, ModelMetadata,
                                  ModelSection, PredictResponse)

# ============================================================================
# App setup with mocked auth
# ============================================================================


def _make_test_app() -> FastAPI:
    """Create a FastAPI app with the model_management router and mocked auth."""
    from auth import TokenData

    app = FastAPI()

    # Create a mock current user
    mock_user = TokenData(
        user_id="test-user-001",
        username="tester",
        organization_id=1,
        roles=["admin"],
    )

    from routers.model_management import get_current_user_with_org, router

    # Override the auth dependency to bypass real JWT validation
    app.dependency_overrides[get_current_user_with_org] = lambda: mock_user
    app.include_router(router)
    return app


@pytest.fixture
def app():
    return _make_test_app()


@pytest.fixture
def client(app):
    return TestClient(app)


# ============================================================================
# Helpers
# ============================================================================


def _sample_config_dict() -> dict:
    return {
        "schema_version": "1.0",
        "model": {
            "name": "test-dlinear",
            "class_name": "DLinear",
            "task_name": "long_term_forecast",
            "description_zh": "测试模型",
        },
        "training": {"dataset": "ETTh1", "metrics": {"mse": 0.3}},
        "domain": {"type": "power_grid"},
    }


def _sample_metadata(model_id: str = "mock-id-1") -> ModelMetadata:
    return ModelMetadata(
        model_id=model_id,
        name="test-dlinear",
        class_name="DLinear",
        task_name="long_term_forecast",
        description_zh="测试模型",
        domain_type="power_grid",
        file_size_mb=1.5,
        status="ready",
        training_dataset="ETTh1",
        training_metrics={"mse": 0.3},
    )


# ============================================================================
# Upload
# ============================================================================


class TestUploadModel:
    """POST /api/v1/custom-models/upload"""

    @patch("routers.model_management.ModelIndex")
    def test_upload_success(self, MockModelIndex, client):
        mock_index = MagicMock()
        mock_index._storage.save_model.return_value = Path("/tmp/models/new-id")
        MockModelIndex.get_instance.return_value = mock_index

        config_bytes = json.dumps(_sample_config_dict()).encode()
        checkpoint_bytes = b"\x00" * 1024

        resp = client.post(
            "/api/v1/custom-models/upload",
            files={
                "checkpoint": (
                    "model.pth",
                    io.BytesIO(checkpoint_bytes),
                    "application/octet-stream",
                ),
                "config": ("model_config.json", io.BytesIO(config_bytes), "application/json"),
            },
        )

        assert resp.status_code == 200
        data = resp.json()
        assert "model_id" in data
        assert data["name"] == "test-dlinear"
        assert data["message"] == "Model uploaded successfully"
        mock_index.add.assert_called_once()

    @patch("routers.model_management.ModelIndex")
    def test_upload_invalid_config_json(self, MockModelIndex, client):
        mock_index = MagicMock()
        MockModelIndex.get_instance.return_value = mock_index

        resp = client.post(
            "/api/v1/custom-models/upload",
            files={
                "checkpoint": ("model.pth", io.BytesIO(b"\x00"), "application/octet-stream"),
                "config": ("model_config.json", io.BytesIO(b"not-json{{{"), "application/json"),
            },
        )

        assert resp.status_code == 400
        assert "Invalid config JSON" in resp.json()["detail"]

    @patch("routers.model_management.ModelIndex")
    def test_upload_empty_checkpoint(self, MockModelIndex, client):
        mock_index = MagicMock()
        MockModelIndex.get_instance.return_value = mock_index

        config_bytes = json.dumps(_sample_config_dict()).encode()
        resp = client.post(
            "/api/v1/custom-models/upload",
            files={
                "checkpoint": ("model.pth", io.BytesIO(b""), "application/octet-stream"),
                "config": ("model_config.json", io.BytesIO(config_bytes), "application/json"),
            },
        )

        assert resp.status_code == 400
        assert "empty" in resp.json()["detail"].lower()


# ============================================================================
# List
# ============================================================================


class TestListModels:
    """GET /api/v1/custom-models"""

    @patch("routers.model_management.ModelIndex")
    def test_list_default_pagination(self, MockModelIndex, client):
        mock_index = MagicMock()
        mock_index.list_all.return_value = [
            _sample_metadata("m1"),
            _sample_metadata("m2"),
        ]
        MockModelIndex.get_instance.return_value = mock_index

        resp = client.get("/api/v1/custom-models")
        assert resp.status_code == 200
        data = resp.json()
        assert data["total"] == 2
        assert len(data["models"]) == 2
        assert data["skip"] == 0
        assert data["limit"] == 20

    @patch("routers.model_management.ModelIndex")
    def test_list_with_pagination(self, MockModelIndex, client):
        mock_index = MagicMock()
        mock_index.list_all.return_value = [_sample_metadata(f"m{i}") for i in range(5)]
        MockModelIndex.get_instance.return_value = mock_index

        resp = client.get("/api/v1/custom-models?skip=2&limit=2")
        assert resp.status_code == 200
        data = resp.json()
        assert data["total"] == 5
        assert len(data["models"]) == 2
        assert data["skip"] == 2
        assert data["limit"] == 2

    @patch("routers.model_management.ModelIndex")
    def test_list_with_task_filter(self, MockModelIndex, client):
        mock_index = MagicMock()
        mock_index.list_all.return_value = [_sample_metadata("m1")]
        MockModelIndex.get_instance.return_value = mock_index

        resp = client.get("/api/v1/custom-models?task_name=long_term_forecast")
        assert resp.status_code == 200
        mock_index.list_all.assert_called_once_with(
            task_name="long_term_forecast", domain_type=None
        )

    @patch("routers.model_management.ModelIndex")
    def test_list_empty(self, MockModelIndex, client):
        mock_index = MagicMock()
        mock_index.list_all.return_value = []
        MockModelIndex.get_instance.return_value = mock_index

        resp = client.get("/api/v1/custom-models")
        assert resp.status_code == 200
        data = resp.json()
        assert data["total"] == 0
        assert data["models"] == []


# ============================================================================
# Detail
# ============================================================================


class TestGetModelDetail:
    """GET /api/v1/custom-models/{model_id}"""

    @patch("routers.model_management.ModelIndex")
    def test_get_existing_model(self, MockModelIndex, client):
        mock_index = MagicMock()
        mock_index.get.return_value = _sample_metadata("m1")

        mock_config = ModelConfigSchema(
            model=ModelSection(name="test-dlinear", class_name="DLinear"),
        )
        mock_index._storage.load_config.return_value = mock_config
        MockModelIndex.get_instance.return_value = mock_index

        resp = client.get("/api/v1/custom-models/m1")
        assert resp.status_code == 200
        data = resp.json()
        assert data["model_id"] == "m1"
        assert data["name"] == "test-dlinear"
        assert "hyperparameters" in data

    @patch("routers.model_management.ModelIndex")
    def test_get_nonexistent_model(self, MockModelIndex, client):
        mock_index = MagicMock()
        mock_index.get.return_value = None
        MockModelIndex.get_instance.return_value = mock_index

        resp = client.get("/api/v1/custom-models/nonexistent")
        assert resp.status_code == 404
        assert "not found" in resp.json()["detail"].lower()


# ============================================================================
# Delete
# ============================================================================


class TestDeleteModel:
    """DELETE /api/v1/custom-models/{model_id}"""

    @patch("routers.model_management.ModelIndex")
    def test_delete_existing(self, MockModelIndex, client):
        mock_index = MagicMock()
        mock_index.get.return_value = _sample_metadata("m1")
        mock_index._storage.delete_model.return_value = True
        MockModelIndex.get_instance.return_value = mock_index

        resp = client.delete("/api/v1/custom-models/m1")
        assert resp.status_code == 200
        data = resp.json()
        assert data["deleted"] is True
        assert data["model_id"] == "m1"
        mock_index.remove.assert_called_once_with("m1")

    @patch("routers.model_management.ModelIndex")
    def test_delete_nonexistent(self, MockModelIndex, client):
        mock_index = MagicMock()
        mock_index.get.return_value = None
        MockModelIndex.get_instance.return_value = mock_index

        resp = client.delete("/api/v1/custom-models/nonexistent")
        assert resp.status_code == 404


# ============================================================================
# Predict
# ============================================================================


class TestPredict:
    """POST /api/v1/custom-models/{model_id}/predict"""

    @patch("routers.model_management.ModelIndex")
    def test_predict_success(self, MockModelIndex, client):
        mock_index = MagicMock()
        mock_index.get.return_value = _sample_metadata("m1")
        mock_index.predict.return_value = PredictResponse(
            predictions=[1.0, 2.0, 3.0],
            timestamps=["t1", "t2", "t3"],
            processing_time_ms=15.2,
        )
        MockModelIndex.get_instance.return_value = mock_index

        resp = client.post(
            "/api/v1/custom-models/m1/predict",
            json={"data": [10.0, 11.0, 12.0], "horizon": 3, "freq": "1h"},
        )

        assert resp.status_code == 200
        data = resp.json()
        assert data["predictions"] == [1.0, 2.0, 3.0]
        assert data["processing_time_ms"] == 15.2

    @patch("routers.model_management.ModelIndex")
    def test_predict_model_not_found(self, MockModelIndex, client):
        mock_index = MagicMock()
        mock_index.get.return_value = None
        MockModelIndex.get_instance.return_value = mock_index

        resp = client.post(
            "/api/v1/custom-models/nonexistent/predict",
            json={"data": [1.0]},
        )
        assert resp.status_code == 404

    @patch("routers.model_management.ModelIndex")
    def test_predict_runtime_error(self, MockModelIndex, client):
        mock_index = MagicMock()
        mock_index.get.return_value = _sample_metadata("m1")
        mock_index.predict.side_effect = RuntimeError("CUDA OOM")
        MockModelIndex.get_instance.return_value = mock_index

        resp = client.post(
            "/api/v1/custom-models/m1/predict",
            json={"data": [1.0, 2.0]},
        )
        assert resp.status_code == 500
        assert "failed" in resp.json()["detail"].lower()


# ============================================================================
# Validate
# ============================================================================


class TestValidateModel:
    """POST /api/v1/custom-models/{model_id}/validate"""

    @patch("routers.model_management.ModelIndex")
    def test_validate_success(self, MockModelIndex, client):
        mock_param = MagicMock()
        mock_param.numel.return_value = 1000
        mock_param.device = "cpu"

        mock_model = MagicMock()
        # parameters() is called twice: once for sum() and once for next()
        # Each call needs a fresh iterator, so use side_effect
        mock_model.parameters.side_effect = lambda: iter([mock_param])

        mock_index = MagicMock()
        mock_index.get.return_value = _sample_metadata("m1")
        mock_index.get_loaded_model.return_value = (mock_model, None, {})
        MockModelIndex.get_instance.return_value = mock_index

        resp = client.post("/api/v1/custom-models/m1/validate")
        assert resp.status_code == 200
        data = resp.json()
        assert data["valid"] is True
        assert data["num_parameters"] == 1000

    @patch("routers.model_management.ModelIndex")
    def test_validate_model_not_found(self, MockModelIndex, client):
        mock_index = MagicMock()
        mock_index.get.return_value = None
        MockModelIndex.get_instance.return_value = mock_index

        resp = client.post("/api/v1/custom-models/nonexistent/validate")
        assert resp.status_code == 404

    @patch("routers.model_management.ModelIndex")
    def test_validate_load_failure(self, MockModelIndex, client):
        mock_index = MagicMock()
        mock_index.get.return_value = _sample_metadata("m1")
        mock_index.get_loaded_model.side_effect = ImportError("TSLib not found")
        MockModelIndex.get_instance.return_value = mock_index

        resp = client.post("/api/v1/custom-models/m1/validate")
        assert resp.status_code == 200
        data = resp.json()
        assert data["valid"] is False
        assert "failed" in data["message"].lower()


# ============================================================================
# Authentication
# ============================================================================


class TestAuthentication:
    """Unauthenticated requests should be rejected."""

    def test_no_auth_returns_error(self):
        """Without the dependency override, requests need real auth."""
        from routers.model_management import router

        # Create an app WITHOUT the auth dependency override
        app_no_auth = FastAPI()
        app_no_auth.include_router(router)
        client = TestClient(app_no_auth, raise_server_exceptions=False)

        resp = client.get("/api/v1/custom-models")
        # Without a valid token, the auth dependency should fail
        # The exact status depends on the auth implementation (401 or 403)
        assert resp.status_code in (401, 403, 422, 500)
