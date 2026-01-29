"""Unit tests for RAGFlow service."""

import pytest
from unittest.mock import AsyncMock, MagicMock, patch
import httpx

from services.isdp.chat.services.ragflow_service import (
    RAGFlowService,
    RAGFlowResponse,
    RAGFlowError,
    RAGFlowAuthError,
    RAGFlowServiceUnavailable,
    CircuitBreaker,
    CircuitState,
)
from services.isdp.chat.config import RAGFlowConfig


@pytest.fixture
def ragflow_config():
    """Create test RAGFlow configuration."""
    return RAGFlowConfig(
        api_url="http://localhost:9380/api/v1",
        api_key="test-api-key",
        timeout=30.0,
        max_retries=2,
        circuit_breaker_threshold=3,
        circuit_breaker_timeout=60.0,
    )


@pytest.fixture
def ragflow_service(ragflow_config):
    """Create RAGFlow service instance."""
    return RAGFlowService(config=ragflow_config)


class TestCircuitBreaker:
    """Tests for circuit breaker logic."""

    def test_initial_state_is_closed(self):
        cb = CircuitBreaker()
        assert cb.state == CircuitState.CLOSED
        assert cb.can_proceed() is True

    def test_opens_after_threshold_failures(self):
        cb = CircuitBreaker(threshold=3)
        cb.record_failure()
        cb.record_failure()
        assert cb.state == CircuitState.CLOSED
        cb.record_failure()
        assert cb.state == CircuitState.OPEN
        assert cb.is_open() is True

    def test_resets_on_success(self):
        cb = CircuitBreaker(threshold=3)
        cb.record_failure()
        cb.record_failure()
        cb.record_success()
        assert cb.failure_count == 0
        assert cb.state == CircuitState.CLOSED


class TestRAGFlowResponse:
    """Tests for RAGFlowResponse parsing."""

    def test_from_dict_success(self):
        data = {"code": 0, "data": {"id": "123", "name": "test"}}
        response = RAGFlowResponse.from_dict(data)
        assert response.success is True
        assert response.code == 0
        assert response.data["id"] == "123"

    def test_from_dict_error(self):
        data = {"code": 102, "message": "Dataset not found"}
        response = RAGFlowResponse.from_dict(data)
        assert response.success is False
        assert response.code == 102
        assert response.message == "Dataset not found"


class TestRAGFlowService:
    """Tests for RAGFlow service methods."""

    @pytest.mark.asyncio
    async def test_is_configured(self, ragflow_service):
        """Test configuration check."""
        assert ragflow_service.is_configured is True

    @pytest.mark.asyncio
    async def test_is_not_configured_without_api_key(self, ragflow_config):
        """Test configuration check without API key."""
        ragflow_config.api_key = None
        service = RAGFlowService(config=ragflow_config)
        assert service.is_configured is False

    @pytest.mark.asyncio
    async def test_health_check_success(self, ragflow_service):
        """Test successful health check."""
        mock_response = httpx.Response(
            200,
            json={"code": 0, "data": []},
        )

        with patch.object(httpx.AsyncClient, "request", new_callable=AsyncMock) as mock_request:
            mock_request.return_value = mock_response
            result = await ragflow_service.health_check()

        assert result["status"] == "healthy"
        assert result["configured"] is True
        assert "latency_ms" in result

    @pytest.mark.asyncio
    async def test_health_check_failure(self, ragflow_service):
        """Test health check when service is down."""
        with patch.object(httpx.AsyncClient, "request", new_callable=AsyncMock) as mock_request:
            mock_request.side_effect = httpx.RequestError("Connection failed")
            result = await ragflow_service.health_check()

        assert result["status"] == "unhealthy"

    @pytest.mark.asyncio
    async def test_create_dataset(self, ragflow_service):
        """Test dataset creation."""
        mock_response = httpx.Response(
            200,
            json={
                "code": 0,
                "data": {
                    "id": "dataset-123",
                    "name": "Test Dataset",
                    "chunk_method": "naive",
                },
            },
        )

        with patch.object(httpx.AsyncClient, "request", new_callable=AsyncMock) as mock_request:
            mock_request.return_value = mock_response
            result = await ragflow_service.create_dataset(
                name="Test Dataset",
                description="A test dataset",
                chunk_method="naive",
            )

        assert result.success is True
        assert result.data["id"] == "dataset-123"

    @pytest.mark.asyncio
    async def test_list_datasets(self, ragflow_service):
        """Test listing datasets."""
        mock_response = httpx.Response(
            200,
            json={
                "code": 0,
                "data": [
                    {"id": "ds-1", "name": "Dataset 1"},
                    {"id": "ds-2", "name": "Dataset 2"},
                ],
            },
        )

        with patch.object(httpx.AsyncClient, "request", new_callable=AsyncMock) as mock_request:
            mock_request.return_value = mock_response
            result = await ragflow_service.list_datasets(page=1, page_size=20)

        assert result.success is True
        assert len(result.data) == 2

    @pytest.mark.asyncio
    async def test_retrieve_chunks(self, ragflow_service):
        """Test retrieval search."""
        mock_response = httpx.Response(
            200,
            json={
                "code": 0,
                "data": {
                    "chunks": [
                        {"id": "chunk-1", "content": "Relevant text", "similarity": 0.85},
                    ],
                    "total": 1,
                },
            },
        )

        with patch.object(httpx.AsyncClient, "request", new_callable=AsyncMock) as mock_request:
            mock_request.return_value = mock_response
            result = await ragflow_service.retrieve(
                question="What is the topic?",
                dataset_ids=["ds-1"],
            )

        assert result.success is True
        assert len(result.data["chunks"]) == 1

    @pytest.mark.asyncio
    async def test_auth_error(self, ragflow_service):
        """Test authentication error handling."""
        mock_response = httpx.Response(401, json={"detail": "Unauthorized"})

        with patch.object(httpx.AsyncClient, "request", new_callable=AsyncMock) as mock_request:
            mock_request.return_value = mock_response
            with pytest.raises(RAGFlowAuthError) as exc_info:
                await ragflow_service.list_datasets()

        assert exc_info.value.code == 401

    @pytest.mark.asyncio
    async def test_circuit_breaker_opens_on_failures(self, ragflow_service):
        """Test circuit breaker opens after consecutive failures."""
        with patch.object(httpx.AsyncClient, "request", new_callable=AsyncMock) as mock_request:
            mock_request.side_effect = httpx.RequestError("Connection failed")

            # First 3 failures should open the circuit
            for _ in range(3):
                try:
                    await ragflow_service.list_datasets()
                except RAGFlowError:
                    pass

            # Circuit should now be open
            assert ragflow_service._circuit_breaker.state == CircuitState.OPEN

            # Next request should be rejected immediately
            with pytest.raises(RAGFlowServiceUnavailable):
                await ragflow_service.list_datasets()

    @pytest.mark.asyncio
    async def test_retry_on_server_error(self, ragflow_service):
        """Test retry logic on server errors."""
        # First two calls fail, third succeeds
        mock_responses = [
            httpx.Response(500, json={"error": "Server error"}),
            httpx.Response(500, json={"error": "Server error"}),
            httpx.Response(200, json={"code": 0, "data": []}),
        ]

        with patch.object(httpx.AsyncClient, "request", new_callable=AsyncMock) as mock_request:
            mock_request.side_effect = mock_responses
            result = await ragflow_service.list_datasets()

        assert result.success is True
        assert mock_request.call_count == 3

    @pytest.mark.asyncio
    async def test_knowledge_graph_operations(self, ragflow_service):
        """Test GraphRAG operations."""
        # Test run_graphrag
        mock_response = httpx.Response(
            200,
            json={"code": 0, "data": {"status": "started"}},
        )

        with patch.object(httpx.AsyncClient, "request", new_callable=AsyncMock) as mock_request:
            mock_request.return_value = mock_response
            result = await ragflow_service.run_graphrag("ds-1")

        assert result.success is True

    @pytest.mark.asyncio
    async def test_close_client(self, ragflow_service):
        """Test client cleanup."""
        # Create client first
        await ragflow_service._get_client()
        assert ragflow_service._client is not None

        await ragflow_service.close()
        assert ragflow_service._client is None or ragflow_service._client.is_closed


class TestRAGFlowServiceIntegration:
    """Integration-style tests (still mocked but testing flow)."""

    @pytest.mark.asyncio
    async def test_full_workflow(self, ragflow_service):
        """Test a complete workflow: create dataset, upload, parse, retrieve."""
        with patch.object(httpx.AsyncClient, "request", new_callable=AsyncMock) as mock_request:
            with patch.object(httpx.AsyncClient, "post", new_callable=AsyncMock) as mock_post:
                # 1. Create dataset
                mock_request.return_value = httpx.Response(
                    200,
                    json={"code": 0, "data": {"id": "ds-new", "name": "New Dataset"}},
                )
                create_result = await ragflow_service.create_dataset(name="New Dataset")
                assert create_result.success is True
                dataset_id = create_result.data["id"]

                # 2. Upload document (uses different endpoint)
                mock_post.return_value = httpx.Response(
                    200,
                    json={"code": 0, "data": {"id": "doc-1", "name": "test.pdf"}},
                )
                upload_result = await ragflow_service.upload_document(
                    dataset_id=dataset_id,
                    file_content=b"test content",
                    filename="test.pdf",
                )
                assert upload_result.success is True

                # 3. Parse documents
                mock_request.return_value = httpx.Response(
                    200,
                    json={"code": 0, "data": {"status": "parsing"}},
                )
                parse_result = await ragflow_service.parse_documents(dataset_id)
                assert parse_result.success is True

                # 4. Retrieve
                mock_request.return_value = httpx.Response(
                    200,
                    json={
                        "code": 0,
                        "data": {"chunks": [{"content": "result"}], "total": 1},
                    },
                )
                retrieve_result = await ragflow_service.retrieve(
                    question="test query",
                    dataset_ids=[dataset_id],
                )
                assert retrieve_result.success is True
                assert len(retrieve_result.data["chunks"]) == 1
