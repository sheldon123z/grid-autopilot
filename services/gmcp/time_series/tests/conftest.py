"""Pytest fixtures for time-series service tests."""

import os
import sys
from pathlib import Path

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
    os.environ["JWT_SECRET_KEY"] = "test-secret-key"


@pytest.fixture
def client():
    """Create test client."""
    from main import app

    return TestClient(app)


@pytest.fixture
def sample_time_series():
    """Sample time series data for testing."""
    return [10.0, 12.0, 11.5, 13.0, 150.0, 12.5, 11.0, 10.5, 12.0, 11.5]


@pytest.fixture
def sample_request_data(sample_time_series):
    """Sample request payload."""
    return {
        "data": sample_time_series,
        "timestamps": None,
        "measurement_type": "voltage",
        "extract_features": True,
        "detect_anomalies": True,
    }
