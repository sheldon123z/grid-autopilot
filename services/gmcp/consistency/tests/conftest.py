"""Pytest fixtures for consistency service tests."""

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
def consistent_data():
    """Consistent graph and diagram data."""
    nodes = [
        {"id": "n1", "type": "substation", "label": "变电站1", "properties": {}},
        {"id": "n2", "type": "transformer", "label": "主变1", "properties": {}},
    ]

    edges = [{"source": "n1", "target": "n2", "type": "contains", "properties": {}}]

    return {
        "graph_nodes": nodes,
        "graph_edges": edges,
        "diagram_nodes": nodes,
        "diagram_edges": edges,
        "strict_mode": False,
    }


@pytest.fixture
def inconsistent_data():
    """Inconsistent graph and diagram data."""
    graph_nodes = [
        {"id": "n1", "type": "substation", "label": "变电站1", "properties": {}},
        {"id": "n2", "type": "transformer", "label": "主变1", "properties": {}},
        {"id": "n3", "type": "busbar", "label": "母线1", "properties": {}},
    ]

    diagram_nodes = [
        {"id": "n1", "type": "substation", "label": "变电站1", "properties": {}},
        {"id": "n2", "type": "breaker", "label": "主变1", "properties": {}},  # Type mismatch
    ]

    return {
        "graph_nodes": graph_nodes,
        "graph_edges": [{"source": "n1", "target": "n2"}],
        "diagram_nodes": diagram_nodes,
        "diagram_edges": [{"source": "n1", "target": "n2"}],
        "strict_mode": False,
    }
