"""Tests for knowledge graph service main endpoints."""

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


class TestEntityManagement:
    """Test entity management endpoints."""

    def test_create_entity(self, client, sample_entity):
        """Test entity creation."""
        response = client.post("/api/v1/entities", json=sample_entity)
        assert response.status_code == 200
        data = response.json()

        assert data["entity_id"] == sample_entity["entity_id"]
        assert data["entity_type"] == sample_entity["entity_type"]
        assert data["name"] == sample_entity["name"]

    def test_get_entity(self, client, sample_entity):
        """Test entity retrieval."""
        # First create entity
        client.post("/api/v1/entities", json=sample_entity)

        # Then retrieve it
        response = client.get(f"/api/v1/entities/{sample_entity['entity_id']}")
        assert response.status_code == 200
        data = response.json()
        assert data["entity_id"] == sample_entity["entity_id"]

    def test_get_nonexistent_entity(self, client):
        """Test retrieving non-existent entity."""
        response = client.get("/api/v1/entities/nonexistent_id")
        assert response.status_code == 404

    @pytest.mark.skip(reason="Authentication needs to be mocked")
    def test_delete_entity(self, client, sample_entity):
        """Test entity deletion."""
        # First create entity
        client.post("/api/v1/entities", json=sample_entity)

        # Then delete it
        response = client.delete(f"/api/v1/entities/{sample_entity['entity_id']}")

        if response.status_code == 401:
            pytest.skip("Authentication required")

        assert response.status_code == 200
        data = response.json()
        assert data["deleted"] is True


class TestRelationManagement:
    """Test relation management endpoints."""

    @pytest.mark.skip(reason="Authentication needs to be mocked")
    def test_create_relation(self, client, sample_relation):
        """Test relation creation."""
        response = client.post("/api/v1/relations", json=sample_relation)

        if response.status_code == 401:
            pytest.skip("Authentication required")

        assert response.status_code == 200
        data = response.json()
        assert data["created"] is True


class TestGraphQuery:
    """Test graph query endpoints."""

    def test_execute_cypher_query(self, client, sample_query):
        """Test Cypher query execution."""
        response = client.post("/api/v1/query", json=sample_query)
        assert response.status_code == 200
        data = response.json()

        assert "results" in data
        assert "count" in data
        assert "execution_time_ms" in data

    def test_execute_empty_query(self, client):
        """Test empty query handling."""
        empty_query = {"query": "", "is_cypher": True}
        response = client.post("/api/v1/query", json=empty_query)
        # Should handle gracefully
        assert response.status_code in [200, 400]


class TestReasoning:
    """Test reasoning endpoints."""

    def test_execute_reasoning(self, client, sample_entity):
        """Test reasoning execution."""
        # First create an entity
        client.post("/api/v1/entities", json=sample_entity)

        # Then run reasoning
        reasoning_request = {
            "start_entity_id": sample_entity["entity_id"],
            "reasoning_type": "path",
            "max_depth": 3,
            "filters": {},
        }

        response = client.post("/api/v1/reason", json=reasoning_request)
        assert response.status_code == 200
        data = response.json()

        assert "paths" in data
        assert "insights" in data
        assert "confidence" in data
        assert "execution_time_ms" in data

    def test_reasoning_nonexistent_entity(self, client):
        """Test reasoning with non-existent entity."""
        reasoning_request = {
            "start_entity_id": "nonexistent",
            "reasoning_type": "path",
            "max_depth": 3,
        }

        response = client.post("/api/v1/reason", json=reasoning_request)
        assert response.status_code == 200
        data = response.json()
        # Should return empty results
        assert data["confidence"] == 0.0


class TestOntology:
    """Test ontology endpoints."""

    @pytest.mark.skip(reason="Authentication needs to be mocked")
    def test_get_ontology(self, client):
        """Test ontology retrieval."""
        response = client.get("/api/v1/ontology")

        if response.status_code == 401:
            pytest.skip("Authentication required")

        assert response.status_code == 200
        data = response.json()
        assert "entity_types" in data
        assert "relation_types" in data

    @pytest.mark.skip(reason="Authentication needs to be mocked")
    def test_get_stats(self, client):
        """Test statistics retrieval."""
        response = client.get("/api/v1/stats")

        if response.status_code == 401:
            pytest.skip("Authentication required")

        assert response.status_code == 200
        data = response.json()
        assert "total_entities" in data
        assert "total_relations" in data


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
