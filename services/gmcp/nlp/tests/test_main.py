"""Tests for NLP service main endpoints."""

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


class TestNLPAnalysis:
    """Test NLP analysis endpoints."""

    @pytest.mark.skip(reason="Authentication needs to be mocked")
    def test_analyze_text(self, client, sample_text):
        """Test full NLP analysis."""
        payload = {
            "text": sample_text,
            "extract_entities": True,
            "extract_relations": True,
            "classify_intent": True,
        }

        response = client.post("/api/v1/analyze", json=payload)

        if response.status_code == 401:
            pytest.skip("Authentication required")

        assert response.status_code == 200
        data = response.json()

        assert "processing_time_ms" in data

    @pytest.mark.skip(reason="Authentication needs to be mocked")
    def test_extract_entities(self, client, sample_text):
        """Test entity extraction."""
        payload = {"text": sample_text}
        response = client.post("/api/v1/entities", json=payload)

        if response.status_code == 401:
            pytest.skip("Authentication required")

        assert response.status_code == 200
        data = response.json()

        assert "entities" in data
        assert "count" in data

    @pytest.mark.skip(reason="Authentication needs to be mocked")
    def test_classify_intent(self, client, sample_text):
        """Test intent classification."""
        payload = {"text": sample_text}
        response = client.post("/api/v1/intent", json=payload)

        if response.status_code == 401:
            pytest.skip("Authentication required")

        assert response.status_code == 200
        data = response.json()

        assert "intent" in data
        assert "confidence" in data


class TestConfiguration:
    """Test configuration endpoints."""

    @pytest.mark.skip(reason="Authentication needs to be mocked")
    def test_get_entity_types(self, client):
        """Test entity types endpoint."""
        response = client.get("/api/v1/entity-types")

        if response.status_code == 401:
            pytest.skip("Authentication required")

        assert response.status_code == 200
        data = response.json()
        assert "entity_types" in data

    @pytest.mark.skip(reason="Authentication needs to be mocked")
    def test_get_intents(self, client):
        """Test intents endpoint."""
        response = client.get("/api/v1/intents")

        if response.status_code == 401:
            pytest.skip("Authentication required")

        assert response.status_code == 200
        data = response.json()
        assert "intents" in data
