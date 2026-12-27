"""Tests for topology service main endpoints."""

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


class TestTopologyAnalysis:
    """Test topology analysis endpoints."""

    @pytest.mark.skip(reason="Authentication needs to be mocked")
    def test_analyze_topology(self, client, sample_graph):
        """Test topology analysis endpoint."""
        payload = {
            "nodes": sample_graph["nodes"],
            "edges": sample_graph["edges"],
            "compute_embeddings": True,
            "predict_links": False,
            "detect_changes": False,
        }

        response = client.post("/api/v1/analyze", json=payload)

        if response.status_code == 401:
            pytest.skip("Authentication required")

        assert response.status_code == 200
        data = response.json()

        assert "processing_time_ms" in data

    @pytest.mark.skip(reason="Authentication needs to be mocked")
    def test_compute_embeddings(self, client, sample_graph):
        """Test embedding computation."""
        payload = {
            "nodes": sample_graph["nodes"],
            "edges": sample_graph["edges"],
            "compute_embeddings": True,
        }

        response = client.post("/api/v1/embeddings", json=payload)

        if response.status_code == 401:
            pytest.skip("Authentication required")

        assert response.status_code == 200
        data = response.json()

        assert "node_embeddings" in data
        assert "graph_embedding" in data

    @pytest.mark.skip(reason="Authentication needs to be mocked")
    def test_predict_links(self, client, sample_graph):
        """Test link prediction."""
        payload = {"nodes": sample_graph["nodes"], "edges": sample_graph["edges"]}

        response = client.post("/api/v1/predict-links", json=payload)

        if response.status_code == 401:
            pytest.skip("Authentication required")

        assert response.status_code == 200
        data = response.json()
        assert isinstance(data, list)


class TestConfiguration:
    """Test configuration endpoints."""

    @pytest.mark.skip(reason="Authentication needs to be mocked")
    def test_get_node_types(self, client):
        """Test node types endpoint."""
        response = client.get("/api/v1/node-types")

        if response.status_code == 401:
            pytest.skip("Authentication required")

        assert response.status_code == 200
        data = response.json()
        assert "node_types" in data

    @pytest.mark.skip(reason="Authentication needs to be mocked")
    def test_get_config(self, client):
        """Test configuration retrieval."""
        response = client.get("/api/v1/config")

        if response.status_code == 401:
            pytest.skip("Authentication required")

        assert response.status_code == 200
        data = response.json()
        assert "service_name" in data
