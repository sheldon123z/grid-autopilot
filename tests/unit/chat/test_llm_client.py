"""Tests for LLM engine client."""

import json
import pytest
from unittest.mock import AsyncMock, MagicMock, patch

from services.isdp.chat.config import LLMEngineConfig
from services.isdp.chat.services.llm_client import LLMEngineClient


class TestLLMEngineClient:
    """Test cases for LLMEngineClient."""

    @pytest.fixture
    def config(self):
        return LLMEngineConfig(
            base_url="http://localhost:8101",
            timeout=30.0,
            model="test-model",
        )

    @pytest.fixture
    def client(self, config):
        return LLMEngineClient(config)

    def test_extract_content_from_delta(self, client):
        """Test extracting content from streaming delta."""
        chunk = {
            "choices": [
                {
                    "delta": {"content": "Hello"},
                }
            ]
        }

        content = client.extract_content(chunk)
        assert content == "Hello"

    def test_extract_content_from_message(self, client):
        """Test extracting content from non-streaming message."""
        chunk = {
            "choices": [
                {
                    "message": {"content": "World"},
                }
            ]
        }

        content = client.extract_content(chunk)
        assert content == "World"

    def test_extract_content_empty_choices(self, client):
        """Test extracting content when choices is empty."""
        chunk = {"choices": []}

        content = client.extract_content(chunk)
        assert content is None

    def test_extract_content_no_choices(self, client):
        """Test extracting content when choices is missing."""
        chunk = {}

        content = client.extract_content(chunk)
        assert content is None

    def test_extract_content_no_content_field(self, client):
        """Test extracting content when content field is missing."""
        chunk = {
            "choices": [
                {"delta": {"role": "assistant"}}
            ]
        }

        content = client.extract_content(chunk)
        assert content is None

    @pytest.mark.asyncio
    async def test_chat_completion(self, client):
        """Test non-streaming chat completion."""
        mock_response = {
            "choices": [
                {
                    "message": {
                        "role": "assistant",
                        "content": "Test response",
                    }
                }
            ]
        }

        mock_resp = MagicMock()
        mock_resp.json.return_value = mock_response
        mock_resp.raise_for_status = MagicMock()

        with patch.object(client._client, "post", new_callable=AsyncMock) as mock_post:
            mock_post.return_value = mock_resp

            messages = [{"role": "user", "content": "Hello"}]
            result = await client.chat_completion(messages)

            assert result == mock_response
            mock_post.assert_called_once()
            call_args = mock_post.call_args
            assert "messages" in call_args.kwargs["json"]
            assert call_args.kwargs["json"]["stream"] is False
            assert call_args.kwargs["json"]["model"] == "test-model"

    @pytest.mark.asyncio
    async def test_close(self, client):
        """Test client close."""
        with patch.object(client._client, "aclose", new_callable=AsyncMock) as mock_close:
            await client.close()
            mock_close.assert_called_once()
