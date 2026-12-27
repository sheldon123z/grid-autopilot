"""Pytest fixtures for knowledge graph service tests."""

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
    os.environ["NEO4J_URI"] = "bolt://localhost:7687"
    os.environ["NEO4J_USER"] = "neo4j"
    os.environ["NEO4J_PASSWORD"] = "test-password"


@pytest.fixture
def client():
    """Create test client."""
    from main import app

    return TestClient(app)


@pytest.fixture
def sample_entity():
    """Sample entity for testing."""
    return {
        "entity_type": "Transformer",
        "entity_id": "T001",
        "name": "主变压器1",
        "properties": {"voltage_level": "220kV", "capacity": "240MVA"},
    }


@pytest.fixture
def sample_relation():
    """Sample relation for testing."""
    return {
        "source_id": "S001",
        "target_id": "T001",
        "relation_type": "CONTAINS",
        "properties": {"established_date": "2020-01-01"},
    }


@pytest.fixture
def sample_query():
    """Sample Cypher query."""
    return {
        "query": "MATCH (n:Equipment) RETURN n LIMIT 10",
        "is_cypher": True,
        "parameters": {},
        "limit": 10,
    }
