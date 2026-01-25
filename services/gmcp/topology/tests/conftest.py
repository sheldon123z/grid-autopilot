"""Pytest fixtures for topology service tests."""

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
def sample_graph():
    """Sample graph data for testing."""
    nodes = [
        {"id": "n1", "type": "substation", "name": "变电站1", "features": None, "properties": {}},
        {"id": "n2", "type": "transformer", "name": "主变1", "features": None, "properties": {}},
        {"id": "n3", "type": "busbar", "name": "母线1", "features": None, "properties": {}},
    ]

    edges = [
        {"source": "n1", "target": "n2", "type": "contains", "properties": {}},
        {"source": "n2", "target": "n3", "type": "connected", "properties": {}},
    ]

    return {"nodes": nodes, "edges": edges}
