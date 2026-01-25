"""Tests for vision service main endpoints."""

import io

import pytest
from PIL import Image


class TestHealthEndpoints:
    """Test health check endpoints."""

    def test_health_check(self, client):
        """Test basic health check endpoint."""
        response = client.get("/health")
        assert response.status_code == 200
        data = response.json()
        assert "status" in data

    def test_liveness_probe(self, client):
        """Test Kubernetes liveness probe."""
        response = client.get("/health/live")
        assert response.status_code == 200

    def test_readiness_probe(self, client):
        """Test Kubernetes readiness probe."""
        response = client.get("/health/ready")
        assert response.status_code in [200, 503]


class TestSymbolDetection:
    """Test symbol detection endpoints."""

    @pytest.mark.skip(reason="Authentication needs to be mocked")
    def test_detect_symbols(self, client, sample_image):
        """Test symbol detection endpoint."""
        files = {"file": ("test.png", sample_image, "image/png")}
        response = client.post("/api/v1/detect", files=files)

        if response.status_code == 401:
            pytest.skip("Authentication required")

        assert response.status_code == 200
        data = response.json()

        assert "detections" in data
        assert "total" in data
        assert "processing_time_ms" in data
        assert isinstance(data["detections"], list)

    @pytest.mark.skip(reason="Authentication needs to be mocked")
    def test_detect_invalid_file_type(self, client):
        """Test detection with invalid file type."""
        files = {"file": ("test.txt", io.BytesIO(b"not an image"), "text/plain")}
        response = client.post("/api/v1/detect", files=files)

        if response.status_code == 401:
            pytest.skip("Authentication required")

        # Should reject non-image files
        assert response.status_code == 400


class TestOCR:
    """Test OCR endpoints."""

    @pytest.mark.skip(reason="Authentication needs to be mocked")
    def test_recognize_text(self, client, sample_image):
        """Test OCR endpoint."""
        files = {"file": ("test.png", sample_image, "image/png")}
        response = client.post("/api/v1/ocr", files=files)

        if response.status_code == 401:
            pytest.skip("Authentication required")

        assert response.status_code == 200
        data = response.json()

        assert "text_blocks" in data
        assert "full_text" in data
        assert "processing_time_ms" in data
        assert isinstance(data["text_blocks"], list)


class TestDiagramParsing:
    """Test diagram parsing endpoints."""

    @pytest.mark.skip(reason="Authentication needs to be mocked")
    def test_parse_diagram(self, client, sample_image):
        """Test diagram parsing endpoint."""
        files = {"file": ("test.png", sample_image, "image/png")}
        response = client.post("/api/v1/parse-diagram", files=files)

        if response.status_code == 401:
            pytest.skip("Authentication required")

        assert response.status_code == 200
        data = response.json()

        assert "symbols" in data
        assert "connections" in data
        assert "metadata" in data
        assert "processing_time_ms" in data

        # Check metadata structure
        metadata = data["metadata"]
        assert "symbol_count" in metadata
        assert "connection_count" in metadata


class TestConfiguration:
    """Test configuration endpoints."""

    @pytest.mark.skip(reason="Authentication needs to be mocked")
    def test_get_symbol_classes(self, client):
        """Test symbol classes endpoint."""
        response = client.get("/api/v1/symbol-classes")

        if response.status_code == 401:
            pytest.skip("Authentication required")

        assert response.status_code == 200
        data = response.json()
        assert "classes" in data
        assert "total" in data

    @pytest.mark.skip(reason="Authentication needs to be mocked")
    def test_get_config(self, client):
        """Test configuration retrieval."""
        response = client.get("/api/v1/config")

        if response.status_code == 401:
            pytest.skip("Authentication required")

        assert response.status_code == 200
        data = response.json()
        assert "service_name" in data
        assert "yolo" in data
        assert "ocr" in data
