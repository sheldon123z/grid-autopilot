"""Tests for consistency service main endpoints."""

import pytest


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


class TestConsistencyValidation:
    """Test consistency validation endpoints."""

    def test_validate_consistent_data(self, client, consistent_data):
        """Test validation with consistent data."""
        response = client.post("/api/v1/validate", json=consistent_data)
        assert response.status_code == 200
        data = response.json()

        assert "is_consistent" in data
        assert "consistency_score" in data
        assert "discrepancies" in data
        assert "processing_time_ms" in data

        assert data["is_consistent"] is True
        assert data["consistency_score"] >= 0.9

    def test_validate_inconsistent_data(self, client, inconsistent_data):
        """Test validation with inconsistent data."""
        response = client.post("/api/v1/validate", json=inconsistent_data)
        assert response.status_code == 200
        data = response.json()

        assert data["is_consistent"] is False
        assert len(data["discrepancies"]) > 0

        # Check discrepancy structure
        discrepancy = data["discrepancies"][0]
        assert "discrepancy_id" in discrepancy
        assert "discrepancy_type" in discrepancy
        assert "severity" in discrepancy

    def test_validate_empty_graphs(self, client):
        """Test validation with empty graphs."""
        empty_data = {
            "graph_nodes": [],
            "graph_edges": [],
            "diagram_nodes": [],
            "diagram_edges": [],
            "strict_mode": False,
        }

        response = client.post("/api/v1/validate", json=empty_data)
        assert response.status_code == 200
        data = response.json()
        assert data["is_consistent"] is True


class TestCorrection:
    """Test correction endpoints."""

    def test_apply_corrections(self, client):
        """Test correction application."""
        correction_request = {"discrepancy_ids": ["disc_0001", "disc_0002"], "auto_fix": False}

        response = client.post("/api/v1/correct", json=correction_request)
        assert response.status_code == 200
        data = response.json()

        assert "applied" in data
        assert "skipped" in data
        assert "errors" in data


class TestConfiguration:
    """Test configuration endpoints."""

    @pytest.mark.skip(reason="Authentication needs to be mocked")
    def test_get_discrepancy_types(self, client):
        """Test discrepancy types endpoint."""
        response = client.get("/api/v1/discrepancy-types")

        if response.status_code == 401:
            pytest.skip("Authentication required")

        assert response.status_code == 200
        data = response.json()
        assert "types" in data
        assert "severities" in data

    @pytest.mark.skip(reason="Authentication needs to be mocked")
    def test_get_config(self, client):
        """Test configuration retrieval."""
        response = client.get("/api/v1/config")

        if response.status_code == 401:
            pytest.skip("Authentication required")

        assert response.status_code == 200
        data = response.json()
        assert "service_name" in data
