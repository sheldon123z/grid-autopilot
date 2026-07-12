"""
LLM Factory Unit Tests

Tests cover:
- create_provider: direct config dispatch, LLMConfig dispatch, error cases
- ProviderManager: primary/fallback lifecycle, generate/chat failover
- get_default_provider / clear_default_provider caching
- Provider type enumeration completeness
"""

from unittest.mock import AsyncMock, MagicMock, patch

import pytest

from shared.llm.config import (
    LLMConfig,
    OllamaConfig,
    ProviderType,
    VLLMConfig,
)
from shared.llm.factory import (
    ProviderManager,
    clear_default_provider,
    create_provider,
)
from shared.llm.provider import LLMProvider, LLMProviderError

# ============================================================================
# Helpers
# ============================================================================


def _mock_provider(name="mock"):
    """Create a mock LLM provider."""
    provider = MagicMock(spec=LLMProvider)
    provider.name = name
    provider.generate = MagicMock(return_value="generated")
    provider.agenerate = AsyncMock(return_value="agenerated")
    provider.chat = MagicMock(return_value="chatted")
    provider.achat = AsyncMock(return_value="achatted")
    provider.close = MagicMock()
    provider.aclose = AsyncMock()
    return provider


# ============================================================================
# create_provider Tests
# ============================================================================


class TestCreateProvider:
    """Tests for the create_provider factory function."""

    def test_vllm_config_creates_vllm_provider(self):
        """VLLMConfig creates a VLLMProvider."""
        config = VLLMConfig(base_url="http://localhost:8000/v1", model="test-model")
        with patch("shared.llm.factory.VLLMProvider") as mock_cls:
            mock_cls.return_value = _mock_provider()
            provider = create_provider(config)
            mock_cls.assert_called_once_with(config)

    def test_ollama_config_creates_ollama_provider(self):
        """OllamaConfig creates an OllamaProvider."""
        config = OllamaConfig(base_url="http://localhost:11434", model="llama3")
        with patch("shared.llm.factory.OllamaProvider") as mock_cls:
            mock_cls.return_value = _mock_provider()
            provider = create_provider(config)
            mock_cls.assert_called_once_with(config)

    def test_llm_config_with_vllm_provider(self):
        """LLMConfig with VLLM provider creates VLLMProvider."""
        vllm_cfg = VLLMConfig(base_url="http://localhost:8000/v1", model="test")
        config = LLMConfig(provider=ProviderType.VLLM, vllm=vllm_cfg)

        with patch("shared.llm.factory.VLLMProvider") as mock_cls:
            mock_cls.return_value = _mock_provider()
            provider = create_provider(config)
            mock_cls.assert_called_once_with(vllm_cfg)

    def test_llm_config_vllm_auto_creates_default(self):
        """LLMConfig with VLLM provider and vllm=None auto-creates default VLLMConfig."""
        config = LLMConfig(provider=ProviderType.VLLM, vllm=None)
        # model_validator auto-fills VLLMConfig() when provider is VLLM
        assert config.vllm is not None

    def test_llm_config_missing_sub_config_raises(self):
        """LLMConfig with provider requiring explicit config raises ValueError."""
        with pytest.raises(ValueError, match="OpenAI configuration required"):
            LLMConfig(provider=ProviderType.OPENAI, openai=None)

    def test_unsupported_config_type_raises(self):
        """Non-config object raises LLMProviderError."""
        with pytest.raises(LLMProviderError, match="Unsupported config type"):
            create_provider("not-a-config")

    def test_explicit_provider_type_overrides_config(self):
        """Explicit provider_type overrides config.provider."""
        ollama_cfg = OllamaConfig(base_url="http://localhost:11434", model="test")
        vllm_cfg = VLLMConfig(base_url="http://localhost:8000/v1", model="test")
        config = LLMConfig(
            provider=ProviderType.VLLM,
            vllm=vllm_cfg,
            ollama=ollama_cfg,
        )

        with patch("shared.llm.factory.OllamaProvider") as mock_cls:
            mock_cls.return_value = _mock_provider()
            provider = create_provider(config, provider_type=ProviderType.OLLAMA)
            mock_cls.assert_called_once_with(ollama_cfg)

    def test_unknown_provider_type_raises(self):
        """Unknown provider type raises ValidationError at config creation."""
        from pydantic import ValidationError

        # Pydantic validates the enum at construction time
        with pytest.raises(ValidationError):
            LLMConfig(provider="nonexistent_provider")


# ============================================================================
# ProviderManager Tests
# ============================================================================


class TestProviderManager:
    """Tests for ProviderManager with failover."""

    def _make_manager(self, primary_ok=True, fallbacks=None):
        """Create a ProviderManager with mocked providers."""
        primary = _mock_provider("primary")
        if not primary_ok:
            primary.generate = MagicMock(side_effect=Exception("primary failed"))
            primary.chat = MagicMock(side_effect=Exception("primary failed"))
            primary.agenerate = AsyncMock(side_effect=Exception("primary failed"))
            primary.achat = AsyncMock(side_effect=Exception("primary failed"))

        fallback_providers = fallbacks or []

        config = MagicMock(spec=LLMConfig)
        config.fallback_providers = []
        manager = ProviderManager(config)
        # Manually inject providers for testing
        manager._primary_provider = primary
        manager._fallback_providers = fallback_providers
        manager._initialized = True
        return manager, primary, fallback_providers

    def test_generate_uses_primary(self):
        """generate() uses primary provider."""
        manager, primary, _ = self._make_manager()

        result = manager.generate("hello")
        assert result == "generated"
        primary.generate.assert_called_once_with("hello")

    def test_generate_failover_to_fallback(self):
        """generate() falls back when primary fails."""
        fallback = _mock_provider("fallback")
        manager, primary, _ = self._make_manager(primary_ok=False, fallbacks=[fallback])

        result = manager.generate("hello")
        assert result == "generated"
        fallback.generate.assert_called_once()

    def test_generate_all_fail_raises(self):
        """generate() raises when all providers fail."""
        fallback = _mock_provider("fallback")
        fallback.generate = MagicMock(side_effect=Exception("fallback failed"))

        manager, _, _ = self._make_manager(primary_ok=False, fallbacks=[fallback])

        with pytest.raises(LLMProviderError, match="All providers failed"):
            manager.generate("hello")

    def test_chat_uses_primary(self):
        """chat() uses primary provider."""
        manager, primary, _ = self._make_manager()

        result = manager.chat([{"role": "user", "content": "hi"}])
        assert result == "chatted"

    def test_chat_failover(self):
        """chat() falls back when primary fails."""
        fallback = _mock_provider("fallback")
        manager, _, _ = self._make_manager(primary_ok=False, fallbacks=[fallback])

        result = manager.chat([{"role": "user", "content": "hi"}])
        assert result == "chatted"

    @pytest.mark.asyncio
    async def test_agenerate_uses_primary(self):
        """agenerate() uses primary provider."""
        manager, primary, _ = self._make_manager()

        result = await manager.agenerate("hello")
        assert result == "agenerated"

    @pytest.mark.asyncio
    async def test_agenerate_failover(self):
        """agenerate() falls back when primary fails."""
        fallback = _mock_provider("fallback")
        manager, _, _ = self._make_manager(primary_ok=False, fallbacks=[fallback])

        result = await manager.agenerate("hello")
        assert result == "agenerated"

    @pytest.mark.asyncio
    async def test_achat_failover(self):
        """achat() falls back when primary fails."""
        fallback = _mock_provider("fallback")
        manager, _, _ = self._make_manager(primary_ok=False, fallbacks=[fallback])

        result = await manager.achat([{"role": "user", "content": "hi"}])
        assert result == "achatted"

    @pytest.mark.asyncio
    async def test_achat_all_fail_raises(self):
        """achat() raises when all providers fail."""
        fallback = _mock_provider("fallback")
        fallback.achat = AsyncMock(side_effect=Exception("fallback failed"))

        manager, _, _ = self._make_manager(primary_ok=False, fallbacks=[fallback])

        with pytest.raises(LLMProviderError, match="All providers failed"):
            await manager.achat([{"role": "user", "content": "hi"}])

    def test_get_primary_provider(self):
        """get_primary_provider returns the primary."""
        manager, primary, _ = self._make_manager()
        assert manager.get_primary_provider() is primary

    def test_get_all_providers(self):
        """get_all_providers returns primary + fallbacks."""
        fallback = _mock_provider("fallback")
        manager, primary, _ = self._make_manager(fallbacks=[fallback])

        all_providers = manager.get_all_providers()
        assert len(all_providers) == 2
        assert all_providers[0] is primary
        assert all_providers[1] is fallback

    def test_close_closes_all_providers(self):
        """close() closes primary and all fallbacks."""
        fallback = _mock_provider("fallback")
        manager, primary, _ = self._make_manager(fallbacks=[fallback])

        manager.close()
        primary.close.assert_called_once()
        fallback.close.assert_called_once()

    @pytest.mark.asyncio
    async def test_aclose_closes_all_providers(self):
        """aclose() closes primary and all fallbacks."""
        fallback = _mock_provider("fallback")
        manager, primary, _ = self._make_manager(fallbacks=[fallback])

        await manager.aclose()
        primary.aclose.assert_called_once()
        fallback.aclose.assert_called_once()

    def test_context_manager(self):
        """ProviderManager works as sync context manager."""
        manager, primary, _ = self._make_manager()

        with manager as m:
            assert m is manager

        primary.close.assert_called_once()

    @pytest.mark.asyncio
    async def test_async_context_manager(self):
        """ProviderManager works as async context manager."""
        manager, primary, _ = self._make_manager()

        async with manager as m:
            assert m is manager

        primary.aclose.assert_called_once()


# ============================================================================
# Default Provider Caching
# ============================================================================


class TestDefaultProviderCaching:
    """Tests for get_default_provider / clear_default_provider."""

    def teardown_method(self):
        """Clear the cache."""
        clear_default_provider()

    def test_clear_default_provider(self):
        """clear_default_provider clears the lru_cache."""
        # Just verify it doesn't crash
        clear_default_provider()


# ============================================================================
# ProviderType Completeness
# ============================================================================


class TestProviderTypeCompleteness:
    """Tests for provider type enumeration."""

    def test_all_provider_types_have_string_values(self):
        """Every ProviderType has a string value."""
        for pt in ProviderType:
            assert isinstance(pt.value, str)
            assert len(pt.value) > 0

    def test_known_providers(self):
        """Known provider types exist."""
        expected = {
            "vllm",
            "openai",
            "anthropic",
            "azure_openai",
            "openai_compatible",
            "openrouter",
            "ollama",
            "deepseek",
            "kimi",
            "minimax",
        }
        actual = {pt.value for pt in ProviderType}
        assert expected == actual
