"""Pytest fixtures for NLP service tests."""

import os
import sys
from pathlib import Path
from unittest.mock import MagicMock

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
def sample_text():
    """Sample text for testing."""
    return "变电站主变压器220kV侧断路器跳闸，需要立即检查故障原因。"


@pytest.fixture
def mock_ner_model():
    """Mock NER model."""
    from ner_model import Entity

    model = MagicMock()
    model.is_mock = True
    model.load_model = MagicMock(return_value=True)

    # Mock entities
    entities = [
        Entity(text="变电站", entity_type="LOCATION", start=0, end=3, confidence=0.95),
        Entity(text="主变压器", entity_type="EQUIPMENT", start=3, end=7, confidence=0.92),
        Entity(text="220kV", entity_type="VOLTAGE_LEVEL", start=7, end=12, confidence=0.98),
        Entity(text="断路器", entity_type="EQUIPMENT", start=13, end=16, confidence=0.90),
        Entity(text="跳闸", entity_type="EVENT", start=16, end=18, confidence=0.88),
    ]
    model.extract = MagicMock(return_value=entities)

    return model


@pytest.fixture
def mock_intent_classifier():
    """Mock intent classifier."""
    from intent_classifier import IntentResult

    classifier = MagicMock()
    classifier.is_mock = True
    classifier.load_model = MagicMock(return_value=True)

    result = IntentResult(
        intent="fault_report",
        confidence=0.93,
        slots={"equipment": "断路器", "event": "跳闸"},
        all_intents=[("fault_report", 0.93), ("query_status", 0.05)],
    )
    classifier.classify = MagicMock(return_value=result)

    return classifier
