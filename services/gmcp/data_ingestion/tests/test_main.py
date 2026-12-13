"""Tests for data-ingestion service main endpoints."""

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
        data = response.json()
        assert "status" in data


class TestMetricsEndpoint:
    """Test metrics endpoints."""

    def test_get_metrics(self, client):
        """Test metrics retrieval."""
        response = client.get("/metrics")
        assert response.status_code == 200
        data = response.json()

        assert "total_points_received" in data
        assert "total_points_published" in data
        assert "total_points_rejected" in data
        assert "active_sources" in data

        assert isinstance(data["total_points_received"], int)
        assert isinstance(data["total_points_published"], int)
        assert data["total_points_published"] <= data["total_points_received"]


class TestSourceEndpoints:
    """Test data source management endpoints."""

    @pytest.mark.skip(reason="Authentication needs to be mocked properly")
    def test_list_sources(self, client, mock_auth_token):
        """Test listing data sources."""
        response = client.get("/api/v1/sources", headers={"Authorization": mock_auth_token})
        assert response.status_code == 200
        data = response.json()
        assert isinstance(data, list)

    @pytest.mark.skip(reason="Authentication needs to be mocked properly")
    def test_get_source_by_id(self, client, mock_auth_token):
        """Test getting specific source status."""
        response = client.get(
            "/api/v1/sources/source_001", headers={"Authorization": mock_auth_token}
        )
        # Will be 404 if source doesn't exist, 200 if it does
        assert response.status_code in [200, 404]

    @pytest.mark.skip(reason="Authentication needs to be mocked properly")
    def test_start_source(self, client, mock_auth_token):
        """Test starting a data source."""
        response = client.post(
            "/api/v1/sources/source_001/start", headers={"Authorization": mock_auth_token}
        )
        # Will be 401/403 without proper auth, or 200 with auth
        assert response.status_code in [200, 401, 403]

    @pytest.mark.skip(reason="Authentication needs to be mocked properly")
    def test_stop_source(self, client, mock_auth_token):
        """Test stopping a data source."""
        response = client.post(
            "/api/v1/sources/source_001/stop", headers={"Authorization": mock_auth_token}
        )
        # Will be 401/403 without proper auth, or 200 with auth
        assert response.status_code in [200, 401, 403]
