"""
RAGFlow API Routes Unit Tests

Tests for the RAGFlow proxy API routes.
"""

import pytest
from unittest.mock import AsyncMock, MagicMock, patch
from fastapi import FastAPI
from fastapi.testclient import TestClient
from httpx import AsyncClient

# Import the routes module
import sys
sys.path.insert(0, "services/isdp/chat")

from api.v1.ragflow_routes import router


# ============ Fixtures ============


@pytest.fixture
def app():
    """Create test FastAPI app with RAGFlow routes."""
    app = FastAPI()
    app.include_router(router, prefix="/api/v1/ragflow")
    return app


@pytest.fixture
def client(app):
    """Create test client."""
    return TestClient(app)


@pytest.fixture
def mock_ragflow_service():
    """Mock RAGFlow service."""
    with patch("api.v1.ragflow_routes.ragflow_service") as mock:
        yield mock


# ============ Health Check Tests ============


class TestHealthEndpoint:
    """Tests for /health endpoint."""

    async def test_health_check_healthy(self, client, mock_ragflow_service):
        """Test health check returns healthy status."""
        mock_ragflow_service.check_health = AsyncMock(
            return_value={
                "status": "healthy",
                "latency_ms": 50,
                "circuit_state": "closed",
            }
        )

        response = client.get("/api/v1/ragflow/health")

        assert response.status_code == 200
        data = response.json()
        assert data["success"] is True
        assert data["data"]["status"] == "healthy"

    async def test_health_check_unhealthy(self, client, mock_ragflow_service):
        """Test health check returns unhealthy status."""
        mock_ragflow_service.check_health = AsyncMock(
            return_value={
                "status": "unhealthy",
                "latency_ms": 0,
                "circuit_state": "open",
                "error": "Connection refused",
            }
        )

        response = client.get("/api/v1/ragflow/health")

        assert response.status_code == 200
        data = response.json()
        assert data["data"]["status"] == "unhealthy"


# ============ Dataset Tests ============


class TestDatasetEndpoints:
    """Tests for /datasets endpoints."""

    async def test_create_dataset(self, client, mock_ragflow_service):
        """Test creating a new dataset."""
        mock_ragflow_service.create_dataset = AsyncMock(
            return_value={
                "id": "ds_123",
                "name": "Test Dataset",
                "chunk_method": "naive",
                "chunk_count": 0,
                "document_count": 0,
            }
        )

        response = client.post(
            "/api/v1/ragflow/datasets",
            json={"name": "Test Dataset", "chunk_method": "naive"},
        )

        assert response.status_code == 200
        data = response.json()
        assert data["success"] is True
        assert data["data"]["id"] == "ds_123"

    async def test_list_datasets(self, client, mock_ragflow_service):
        """Test listing datasets."""
        mock_ragflow_service.list_datasets = AsyncMock(
            return_value=[
                {"id": "ds_1", "name": "Dataset 1"},
                {"id": "ds_2", "name": "Dataset 2"},
            ]
        )

        response = client.get("/api/v1/ragflow/datasets")

        assert response.status_code == 200
        data = response.json()
        assert len(data["data"]) == 2

    async def test_get_dataset(self, client, mock_ragflow_service):
        """Test getting a specific dataset."""
        mock_ragflow_service.get_dataset = AsyncMock(
            return_value={"id": "ds_123", "name": "Test Dataset"}
        )

        response = client.get("/api/v1/ragflow/datasets/ds_123")

        assert response.status_code == 200
        data = response.json()
        assert data["data"]["id"] == "ds_123"

    async def test_delete_dataset(self, client, mock_ragflow_service):
        """Test deleting a dataset."""
        mock_ragflow_service.delete_dataset = AsyncMock(return_value=True)

        response = client.delete("/api/v1/ragflow/datasets/ds_123")

        assert response.status_code == 200
        mock_ragflow_service.delete_dataset.assert_called_once_with("ds_123")


# ============ Document Tests ============


class TestDocumentEndpoints:
    """Tests for document endpoints."""

    async def test_list_documents(self, client, mock_ragflow_service):
        """Test listing documents in a dataset."""
        mock_ragflow_service.list_documents = AsyncMock(
            return_value=[
                {"id": "doc_1", "name": "doc1.pdf", "status": "DONE"},
                {"id": "doc_2", "name": "doc2.pdf", "status": "RUNNING"},
            ]
        )

        response = client.get("/api/v1/ragflow/datasets/ds_123/documents")

        assert response.status_code == 200
        data = response.json()
        assert len(data["data"]) == 2

    async def test_delete_document(self, client, mock_ragflow_service):
        """Test deleting a document."""
        mock_ragflow_service.delete_document = AsyncMock(return_value=True)

        response = client.delete(
            "/api/v1/ragflow/datasets/ds_123/documents/doc_456"
        )

        assert response.status_code == 200


# ============ Chunk Tests ============


class TestChunkEndpoints:
    """Tests for chunk endpoints."""

    async def test_list_chunks(self, client, mock_ragflow_service):
        """Test listing chunks of a document."""
        mock_ragflow_service.list_chunks = AsyncMock(
            return_value={
                "chunks": [
                    {"id": "chunk_1", "content": "Content 1"},
                    {"id": "chunk_2", "content": "Content 2"},
                ],
                "total": 2,
            }
        )

        response = client.get(
            "/api/v1/ragflow/datasets/ds_123/documents/doc_456/chunks"
        )

        assert response.status_code == 200
        data = response.json()
        assert len(data["data"]["chunks"]) == 2

    async def test_parse_documents(self, client, mock_ragflow_service):
        """Test triggering document parsing."""
        mock_ragflow_service.parse_documents = AsyncMock(return_value=True)

        response = client.post(
            "/api/v1/ragflow/datasets/ds_123/parse",
            json={"document_ids": ["doc_1", "doc_2"]},
        )

        assert response.status_code == 200


# ============ Retrieval Tests ============


class TestRetrievalEndpoint:
    """Tests for /retrieval endpoint."""

    async def test_retrieve(self, client, mock_ragflow_service):
        """Test retrieval endpoint."""
        mock_ragflow_service.retrieve = AsyncMock(
            return_value={
                "chunks": [
                    {
                        "id": "chunk_1",
                        "content": "Relevant content",
                        "score": 0.95,
                        "document_id": "doc_1",
                    }
                ],
                "total": 1,
            }
        )

        response = client.post(
            "/api/v1/ragflow/retrieval",
            json={
                "question": "Test question",
                "dataset_ids": ["ds_123"],
                "top_k": 5,
            },
        )

        assert response.status_code == 200
        data = response.json()
        assert len(data["data"]["chunks"]) == 1
        assert data["data"]["chunks"][0]["score"] == 0.95

    async def test_retrieve_with_filters(self, client, mock_ragflow_service):
        """Test retrieval with metadata filters."""
        mock_ragflow_service.retrieve = AsyncMock(
            return_value={"chunks": [], "total": 0}
        )

        response = client.post(
            "/api/v1/ragflow/retrieval",
            json={
                "question": "Test",
                "dataset_ids": ["ds_123"],
                "metadata_condition": {
                    "conditions": [
                        {"name": "type", "comparison_operator": "==", "value": "doc"}
                    ]
                },
            },
        )

        assert response.status_code == 200


# ============ GraphRAG Tests ============


class TestGraphRAGEndpoints:
    """Tests for GraphRAG endpoints."""

    async def test_run_graphrag(self, client, mock_ragflow_service):
        """Test triggering GraphRAG construction."""
        mock_ragflow_service.run_graphrag = AsyncMock(return_value=True)

        response = client.post("/api/v1/ragflow/datasets/ds_123/graphrag")

        assert response.status_code == 200

    async def test_get_graphrag_status(self, client, mock_ragflow_service):
        """Test getting GraphRAG status."""
        mock_ragflow_service.get_graphrag_status = AsyncMock(
            return_value={"status": "running", "progress": 0.65}
        )

        response = client.get("/api/v1/ragflow/datasets/ds_123/graphrag/status")

        assert response.status_code == 200
        data = response.json()
        assert data["data"]["progress"] == 0.65

    async def test_get_knowledge_graph(self, client, mock_ragflow_service):
        """Test getting knowledge graph data."""
        mock_ragflow_service.get_knowledge_graph = AsyncMock(
            return_value={
                "graph": {
                    "nodes": [{"id": "n1", "entity_name": "Entity 1"}],
                    "edges": [{"source": "n1", "target": "n2"}],
                    "directed": True,
                }
            }
        )

        response = client.get("/api/v1/ragflow/datasets/ds_123/knowledge-graph")

        assert response.status_code == 200
        data = response.json()
        assert len(data["data"]["graph"]["nodes"]) == 1


# ============ Chat Tests ============


class TestChatEndpoints:
    """Tests for chat assistant endpoints."""

    async def test_create_chat(self, client, mock_ragflow_service):
        """Test creating a chat assistant."""
        mock_ragflow_service.create_chat = AsyncMock(
            return_value={
                "id": "chat_123",
                "name": "Test Assistant",
                "dataset_ids": ["ds_123"],
            }
        )

        response = client.post(
            "/api/v1/ragflow/chats",
            json={"name": "Test Assistant", "dataset_ids": ["ds_123"]},
        )

        assert response.status_code == 200
        data = response.json()
        assert data["data"]["id"] == "chat_123"

    async def test_list_chats(self, client, mock_ragflow_service):
        """Test listing chat assistants."""
        mock_ragflow_service.list_chats = AsyncMock(
            return_value=[{"id": "chat_1"}, {"id": "chat_2"}]
        )

        response = client.get("/api/v1/ragflow/chats")

        assert response.status_code == 200

    async def test_delete_chat(self, client, mock_ragflow_service):
        """Test deleting a chat assistant."""
        mock_ragflow_service.delete_chat = AsyncMock(return_value=True)

        response = client.delete("/api/v1/ragflow/chats/chat_123")

        assert response.status_code == 200


# ============ Error Handling Tests ============


class TestErrorHandling:
    """Tests for error handling."""

    async def test_circuit_breaker_open(self, client, mock_ragflow_service):
        """Test response when circuit breaker is open."""
        mock_ragflow_service.retrieve = AsyncMock(
            side_effect=Exception("Circuit breaker is open")
        )

        response = client.post(
            "/api/v1/ragflow/retrieval",
            json={"question": "Test", "dataset_ids": ["ds_123"]},
        )

        assert response.status_code in [500, 503]

    async def test_ragflow_timeout(self, client, mock_ragflow_service):
        """Test handling of RAGFlow timeouts."""
        from asyncio import TimeoutError

        mock_ragflow_service.list_datasets = AsyncMock(side_effect=TimeoutError())

        response = client.get("/api/v1/ragflow/datasets")

        assert response.status_code in [500, 504]

    async def test_invalid_request(self, client):
        """Test validation of invalid requests."""
        response = client.post(
            "/api/v1/ragflow/datasets",
            json={},  # Missing required 'name' field
        )

        assert response.status_code == 422
