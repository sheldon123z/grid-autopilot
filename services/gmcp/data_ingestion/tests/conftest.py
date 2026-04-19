"""Pytest fixtures for data-ingestion service tests."""

import os
import sys
from pathlib import Path
from unittest.mock import AsyncMock, MagicMock

import pytest
from fastapi.testclient import TestClient

# Add service root to path
sys.path.insert(0, str(Path(__file__).parent.parent))
sys.path.insert(0, str(Path(__file__).parents[4] / "shared"))


@pytest.fixture(scope="session", autouse=True)
def setup_test_env():
    """Set up test environment variables."""
    os.environ["DEBUG"] = "true"
    os.environ["LOG_LEVEL"] = "DEBUG"
    os.environ["KAFKA_BOOTSTRAP_SERVERS"] = "localhost:9092"
    os.environ["JWT_SECRET_KEY"] = "test-secret-key"


@pytest.fixture
def mock_kafka_publisher():
    """Mock Kafka publisher."""
    publisher = MagicMock()
    publisher.state = MagicMock()
    publisher.state.value = "CONNECTED"
    publisher.metrics = {
        "points_received": 1000,
        "points_published": 950,
        "points_rejected": 50,
        "active_sources": 3,
        "sources": {},
    }
    publisher.start = AsyncMock()
    publisher.stop = AsyncMock()
    return publisher


@pytest.fixture
def mock_normalizer():
    """Mock data normalizer."""
    normalizer = MagicMock()
    normalizer.normalize = MagicMock(
        return_value={"value": 100.0, "timestamp": "2024-01-01T00:00:00Z"}
    )
    return normalizer


@pytest.fixture
def mock_quality_checker():
    """Mock quality checker."""
    checker = MagicMock()
    checker.check = MagicMock(return_value={"is_valid": True, "quality_score": 0.95})
    return checker


@pytest.fixture
def client(monkeypatch, mock_kafka_publisher, mock_normalizer, mock_quality_checker):
    """Create test client with mocked dependencies."""
    # Mock the global components
    import main

    monkeypatch.setattr(main, "_publisher", mock_kafka_publisher)
    monkeypatch.setattr(main, "_normalizer", mock_normalizer)
    monkeypatch.setattr(main, "_quality_checker", mock_quality_checker)

    return TestClient(main.app)


@pytest.fixture
def mock_auth_token():
    """Mock JWT authentication token."""
    return "Bearer test-token-12345"


@pytest.fixture
def mock_user_data():
    """Mock user data for authentication."""
    return {
        "user_id": "user_123",
        "organization_id": "org_456",
        "permissions": ["read:sources", "write:sources"],
    }
