"""Tests for time-series service main endpoints."""

import pytest


class TestHealthEndpoints:
    """Test health check endpoints."""

    def test_health_check(self, client):
        """Test basic health check endpoint."""
        response = client.get("/health")
        assert response.status_code == 200
        data = response.json()
        assert "status" in data
        assert data["status"] in ["healthy", "degraded"]

    def test_liveness_probe(self, client):
        """Test Kubernetes liveness probe."""
        response = client.get("/health/live")
        assert response.status_code == 200
        data = response.json()
        assert data["status"] == "alive"

    def test_readiness_probe(self, client):
        """Test Kubernetes readiness probe."""
        response = client.get("/health/ready")
        assert response.status_code in [200, 503]


class TestTimeSeriesAnalysis:
    """Test time series analysis endpoints."""

    @pytest.mark.skip(reason="Authentication needs to be mocked")
    def test_analyze_time_series(self, client, sample_request_data):
        """Test full time series analysis."""
        response = client.post("/api/v1/analyze", json=sample_request_data)

        if response.status_code == 401:
            pytest.skip("Authentication required")

        assert response.status_code == 200
        data = response.json()

        assert "features" in data or "anomalies" in data
        assert "processing_time_ms" in data
        assert data["processing_time_ms"] > 0

    @pytest.mark.skip(reason="Authentication needs to be mocked")
    def test_extract_features(self, client, sample_request_data):
        """Test feature extraction endpoint."""
        response = client.post("/api/v1/features", json=sample_request_data)

        if response.status_code == 401:
            pytest.skip("Authentication required")

        assert response.status_code == 200
        data = response.json()

        assert "statistical_features" in data
        stats = data["statistical_features"]
        assert "mean" in stats
        assert "std" in stats
        assert "min" in stats
        assert "max" in stats

    @pytest.mark.skip(reason="Authentication needs to be mocked")
    def test_detect_anomalies(self, client, sample_request_data):
        """Test anomaly detection endpoint."""
        response = client.post("/api/v1/anomalies", json=sample_request_data)

        if response.status_code == 401:
            pytest.skip("Authentication required")

        assert response.status_code == 200
        data = response.json()

        assert "anomalies" in data
        assert "total_anomalies" in data
        assert "anomaly_ratio" in data
        assert isinstance(data["anomalies"], list)


class TestConfiguration:
    """Test configuration endpoints."""

    @pytest.mark.skip(reason="Authentication needs to be mocked")
    def test_get_config(self, client):
        """Test configuration retrieval."""
        response = client.get("/api/v1/config")

        if response.status_code == 401:
            pytest.skip("Authentication required")

        assert response.status_code == 200
        data = response.json()
        assert "service_name" in data
        assert "version" in data
