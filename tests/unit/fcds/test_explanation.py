"""
Unit tests for FCDS Explanation Service

Tests for decision explanation, reasoning chain, and risk analysis functionality.
"""

import sys
from datetime import datetime
from pathlib import Path
from unittest.mock import MagicMock, patch

import pytest
from fastapi import status
from fastapi.testclient import TestClient

# Add service path to system path
service_root = Path(__file__).parents[3] / "services"
sys.path.insert(0, str(service_root))

from fcds.explanation.config import ExplanationConfig
from fcds.explanation.explainer import DecisionExplainer
from fcds.explanation.models import (
    ExplanationType,
    SeverityLevel,
)
from fcds.explanation.reasoning_chain import ReasoningChainBuilder


# ============================================================================
# Fixtures
# ============================================================================


@pytest.fixture
def explanation_config():
    """Create ExplanationConfig instance."""
    config = MagicMock(spec=ExplanationConfig)
    config.max_alternatives = 5
    config.default_detail_level = "normal"
    config.enable_visualization = True
    config.use_llm_generation = False  # Add missing attribute
    config.template_based_fallback = True  # Add missing attribute
    return config


@pytest.fixture
def explainer(explanation_config):
    """Create DecisionExplainer instance."""
    return DecisionExplainer(config=explanation_config)


@pytest.fixture
def reasoning_builder():
    """Create ReasoningChainBuilder instance."""
    return ReasoningChainBuilder()


@pytest.fixture
def sample_decision_data():
    """Sample decision data for testing."""
    return {
        "decision_id": "DEC_001",
        "decision_type": "fault_isolation",
        "fault_type": "transformer_failure",
        "affected_equipment": ["T1", "T2"],
        "risk_score": 0.65,
        "confidence_score": 0.85,  # Changed from "confidence" to match implementation
    }


@pytest.fixture
def sample_context():
    """Sample context data."""
    return {
        "operator_id": "OP_001",
        "timestamp": datetime.now().isoformat(),
    }


@pytest.fixture
def client_with_mock_auth():
    """Create FastAPI test client with mocked authentication."""
    from fcds.explanation.main import app

    # Mock the authentication dependency
    async def mock_get_current_user():
        from collections import namedtuple
        TokenData = namedtuple('TokenData', ['user_id', 'organization_id'])
        return TokenData(user_id="test_user", organization_id=1)

    # Override dependency - need to import from shared module
    shared_path = Path(__file__).parents[3] / "shared"
    sys.path.insert(0, str(shared_path))
    from auth import get_current_user_with_org

    app.dependency_overrides[get_current_user_with_org] = mock_get_current_user

    with TestClient(app) as client:
        yield client

    # Clean up
    app.dependency_overrides.clear()


# ============================================================================
# ReasoningChainBuilder Tests
# ============================================================================


class TestReasoningChainBuilder:
    """Test ReasoningChainBuilder class."""

    def test_add_step(self, reasoning_builder):
        """Test adding a reasoning step."""
        step_id = reasoning_builder.add_step(
            description="Analyze fault data",
            reasoning="Check sensor readings for anomalies",
            confidence=0.9,
            inputs={"sensor_data": [1, 2, 3]},
            outputs={"anomaly_detected": True},
        )

        assert step_id == "step_001"
        assert len(reasoning_builder.steps) == 1
        assert step_id in reasoning_builder.step_map

    def test_add_step_with_custom_id(self, reasoning_builder):
        """Test adding step with custom ID."""
        custom_id = "custom_step_001"
        step_id = reasoning_builder.add_step(
            description="Custom step",
            reasoning="Custom reasoning",
            confidence=0.8,
            step_id=custom_id,
        )

        assert step_id == custom_id
        assert custom_id in reasoning_builder.step_map

    def test_add_step_with_dependencies(self, reasoning_builder):
        """Test adding step with dependencies."""
        # Add first step
        step1_id = reasoning_builder.add_step(
            description="Step 1",
            reasoning="Reasoning 1",
            confidence=0.9,
        )

        # Add second step depending on first
        step2_id = reasoning_builder.add_step(
            description="Step 2",
            reasoning="Reasoning 2",
            confidence=0.85,
            dependencies=[step1_id],
        )

        step2 = reasoning_builder.get_step(step2_id)
        assert step1_id in step2.dependencies

    def test_build_chain(self, reasoning_builder):
        """Test building reasoning chain."""
        reasoning_builder.add_step("Step 1", "Reasoning 1", 0.9)
        reasoning_builder.add_step("Step 2", "Reasoning 2", 0.8)
        reasoning_builder.add_step("Step 3", "Reasoning 3", 0.85)

        chain = reasoning_builder.build()

        assert len(chain) == 3
        assert chain[0].step_number == 1
        assert chain[1].step_number == 2
        assert chain[2].step_number == 3

    def test_to_graph(self, reasoning_builder):
        """Test converting to graph structure."""
        step1 = reasoning_builder.add_step("Step 1", "Reasoning 1", 0.9)
        step2 = reasoning_builder.add_step(
            "Step 2", "Reasoning 2", 0.8, dependencies=[step1]
        )

        graph = reasoning_builder.to_graph()

        assert "nodes" in graph
        assert "edges" in graph
        assert "metadata" in graph
        assert len(graph["nodes"]) == 2
        assert len(graph["edges"]) == 1
        assert graph["edges"][0]["source"] == step1
        assert graph["edges"][0]["target"] == step2

    def test_to_graph_metadata(self, reasoning_builder):
        """Test graph metadata calculation."""
        reasoning_builder.add_step("Step 1", "Reasoning 1", 0.9)
        reasoning_builder.add_step("Step 2", "Reasoning 2", 0.7)

        graph = reasoning_builder.to_graph()

        assert graph["metadata"]["total_steps"] == 2
        assert graph["metadata"]["avg_confidence"] == pytest.approx(0.8)

    def test_to_graph_empty(self, reasoning_builder):
        """Test graph conversion with no steps."""
        graph = reasoning_builder.to_graph()

        assert graph["nodes"] == []
        assert graph["edges"] == []
        assert graph["metadata"]["total_steps"] == 0
        assert graph["metadata"]["avg_confidence"] == 0.0

    def test_get_step(self, reasoning_builder):
        """Test getting step by ID."""
        step_id = reasoning_builder.add_step("Test Step", "Test Reasoning", 0.8)

        step = reasoning_builder.get_step(step_id)

        assert step is not None
        assert step.step_id == step_id
        assert step.description == "Test Step"

    def test_get_step_not_found(self, reasoning_builder):
        """Test getting non-existent step."""
        step = reasoning_builder.get_step("nonexistent_step")
        assert step is None

    def test_circular_dependency_detection(self, reasoning_builder):
        """Test that circular dependencies can be detected in graph."""
        step1 = reasoning_builder.add_step("Step 1", "Reasoning 1", 0.9)
        step2 = reasoning_builder.add_step(
            "Step 2", "Reasoning 2", 0.8, dependencies=[step1]
        )

        # Manually create circular dependency for testing
        step1_obj = reasoning_builder.get_step(step1)
        step1_obj.dependencies.append(step2)

        graph = reasoning_builder.to_graph()

        # Check that both edges exist
        edges = graph["edges"]
        assert len(edges) == 2


# ============================================================================
# DecisionExplainer Tests
# ============================================================================


class TestDecisionExplainer:
    """Test DecisionExplainer class."""

    def test_initialization(self, explainer, explanation_config):
        """Test explainer initialization."""
        assert explainer.config == explanation_config

    def test_generate_summary(self, explainer, sample_decision_data, sample_context):
        """Test generating decision summary."""
        summary = explainer.generate_summary(sample_decision_data, sample_context)

        assert summary is not None
        assert summary.decision_id == sample_decision_data["decision_id"]
        assert summary.decision_type == sample_decision_data["decision_type"]
        assert summary.confidence > 0.0
        assert isinstance(summary.risk_level, SeverityLevel)

    def test_build_reasoning_chain(self, explainer, sample_decision_data, sample_context):
        """Test building reasoning chain."""
        chain = explainer.build_reasoning_chain(sample_decision_data, sample_context)

        assert isinstance(chain, list)
        assert len(chain) > 0
        assert all(hasattr(step, "step_id") for step in chain)
        assert all(hasattr(step, "reasoning") for step in chain)

    def test_analyze_risks(self, explainer, sample_decision_data, sample_context):
        """Test analyzing risks."""
        risks = explainer.analyze_risks(sample_decision_data, sample_context)

        assert isinstance(risks, list)
        assert all(hasattr(risk, "name") for risk in risks)
        assert all(hasattr(risk, "severity") for risk in risks)
        assert all(0.0 <= risk.probability <= 1.0 for risk in risks)

    def test_compare_alternatives(self, explainer, sample_decision_data, sample_context):
        """Test comparing alternatives."""
        alternatives = explainer.compare_alternatives(
            sample_decision_data, sample_context, max_alternatives=3
        )

        assert isinstance(alternatives, list)
        assert len(alternatives) <= 3
        assert all(hasattr(alt, "name") for alt in alternatives)
        assert all(hasattr(alt, "pros") for alt in alternatives)
        assert all(hasattr(alt, "cons") for alt in alternatives)

    def test_explain_summary_type(self, explainer, sample_decision_data):
        """Test explain with SUMMARY type."""
        from fcds.explanation.models import ExplanationRequest

        request = ExplanationRequest(
            decision_id="DEC_001",
            explanation_type=ExplanationType.SUMMARY,
            decision_data=sample_decision_data,
        )

        response = explainer.explain(request)

        assert response.decision_id == "DEC_001"
        assert response.explanation_type == ExplanationType.SUMMARY
        assert response.summary is not None
        assert response.natural_language_explanation != ""

    def test_explain_reasoning_chain_type(self, explainer, sample_decision_data):
        """Test explain with REASONING_CHAIN type."""
        from fcds.explanation.models import ExplanationRequest

        request = ExplanationRequest(
            decision_id="DEC_002",
            explanation_type=ExplanationType.REASONING_CHAIN,
            decision_data=sample_decision_data,
        )

        response = explainer.explain(request)

        assert response.decision_id == "DEC_002"
        assert response.explanation_type == ExplanationType.REASONING_CHAIN
        assert len(response.reasoning_chain) > 0
        assert response.visualization_data != {}

    def test_explain_risk_analysis_type(self, explainer, sample_decision_data):
        """Test explain with RISK_ANALYSIS type."""
        from fcds.explanation.models import ExplanationRequest

        request = ExplanationRequest(
            decision_id="DEC_003",
            explanation_type=ExplanationType.RISK_ANALYSIS,
            decision_data=sample_decision_data,
        )

        response = explainer.explain(request)

        assert response.decision_id == "DEC_003"
        assert response.explanation_type == ExplanationType.RISK_ANALYSIS
        assert len(response.risk_factors) >= 0

    def test_explain_comparison_type(self, explainer, sample_decision_data):
        """Test explain with COMPARISON type."""
        from fcds.explanation.models import ExplanationRequest

        request = ExplanationRequest(
            decision_id="DEC_004",
            explanation_type=ExplanationType.COMPARISON,
            decision_data=sample_decision_data,
            include_alternatives=True,
            max_alternatives=3,
        )

        response = explainer.explain(request)

        assert response.decision_id == "DEC_004"
        assert response.explanation_type == ExplanationType.COMPARISON
        assert len(response.alternatives) > 0


# ============================================================================
# API Endpoint Tests
# ============================================================================


class TestAPIEndpoints:
    """Test HTTP API endpoints."""

    def test_health_check(self, client_with_mock_auth):
        """Test health check endpoint."""
        response = client_with_mock_auth.get("/health")
        assert response.status_code == status.HTTP_200_OK
        data = response.json()
        assert "status" in data

    def test_liveness_check(self, client_with_mock_auth):
        """Test liveness probe."""
        response = client_with_mock_auth.get("/health/live")
        assert response.status_code == status.HTTP_200_OK

    def test_readiness_check(self, client_with_mock_auth):
        """Test readiness probe."""
        response = client_with_mock_auth.get("/health/ready")
        assert response.status_code == status.HTTP_200_OK

    def test_generate_explanation_summary(self, client_with_mock_auth, sample_decision_data):
        """Test generating summary explanation via API."""
        payload = {
            "decision_id": "DEC_001",
            "explanation_type": "summary",
            "decision_data": sample_decision_data,
        }

        response = client_with_mock_auth.post("/v1/explain", json=payload)
        assert response.status_code == status.HTTP_200_OK

        data = response.json()
        assert data["decision_id"] == "DEC_001"
        assert data["explanation_type"] == "summary"
        assert data["summary"] is not None

    def test_generate_explanation_reasoning_chain(
        self, client_with_mock_auth, sample_decision_data
    ):
        """Test generating reasoning chain explanation via API."""
        payload = {
            "decision_id": "DEC_002",
            "explanation_type": "reasoning_chain",
            "decision_data": sample_decision_data,
        }

        response = client_with_mock_auth.post("/v1/explain", json=payload)
        assert response.status_code == status.HTTP_200_OK

        data = response.json()
        assert data["decision_id"] == "DEC_002"
        assert "reasoning_chain" in data

    def test_get_reasoning_chain(self, client_with_mock_auth, sample_decision_data):
        """Test getting reasoning chain via API."""
        payload = {
            "decision_id": "DEC_003",
            "decision_data": sample_decision_data,
            "include_visualization": True,
        }

        response = client_with_mock_auth.post("/v1/explain/reasoning-chain", json=payload)
        assert response.status_code == status.HTTP_200_OK

        data = response.json()
        assert data["decision_id"] == "DEC_003"
        assert "reasoning_chain" in data
        assert "chain_graph" in data
        assert "summary" in data

    def test_get_reasoning_chain_without_visualization(
        self, client_with_mock_auth, sample_decision_data
    ):
        """Test getting reasoning chain without visualization."""
        payload = {
            "decision_id": "DEC_004",
            "decision_data": sample_decision_data,
            "include_visualization": False,
        }

        response = client_with_mock_auth.post("/v1/explain/reasoning-chain", json=payload)
        assert response.status_code == status.HTTP_200_OK

        data = response.json()
        assert data["chain_graph"] == {}

    def test_analyze_risks(self, client_with_mock_auth, sample_decision_data):
        """Test risk analysis via API."""
        payload = {
            "decision_id": "DEC_005",
            "decision_data": sample_decision_data,
            "risk_threshold": 0.6,
        }

        response = client_with_mock_auth.post("/v1/explain/risks", json=payload)
        assert response.status_code == status.HTTP_200_OK

        data = response.json()
        assert data["decision_id"] == "DEC_005"
        assert "overall_risk_score" in data
        assert "risk_level" in data
        assert "risk_factors" in data
        assert "recommendations" in data

    def test_analyze_risks_high_threshold(self, client_with_mock_auth, sample_decision_data):
        """Test risk analysis with high threshold triggering warnings."""
        # Set low threshold so risk exceeds it
        payload = {
            "decision_id": "DEC_006",
            "decision_data": {**sample_decision_data, "risk_score": 0.8},
            "risk_threshold": 0.5,
        }

        response = client_with_mock_auth.post("/v1/explain/risks", json=payload)
        assert response.status_code == status.HTTP_200_OK

        data = response.json()
        assert data["overall_risk_score"] >= payload["risk_threshold"]
        # Should have recommendations when risk is high
        assert len(data["recommendations"]) > 0

    def test_compare_alternatives(self, client_with_mock_auth, sample_decision_data):
        """Test alternative comparison via API."""
        payload = {
            "decision_id": "DEC_007",
            "primary_decision": sample_decision_data,
            "alternative_decisions": [],
            "comparison_criteria": ["confidence", "risk", "duration", "cost"],
        }

        response = client_with_mock_auth.post("/v1/explain/compare", json=payload)
        assert response.status_code == status.HTTP_200_OK

        data = response.json()
        assert data["decision_id"] == "DEC_007"
        assert "primary_option" in data
        assert "alternatives" in data
        assert "comparison_matrix" in data
        assert "recommendation" in data
        assert "ranking" in data

    def test_compare_alternatives_multiple_criteria(
        self, client_with_mock_auth, sample_decision_data
    ):
        """Test comparison with multiple criteria."""
        payload = {
            "decision_id": "DEC_008",
            "primary_decision": sample_decision_data,
            "alternative_decisions": [sample_decision_data],
            "comparison_criteria": ["confidence", "risk"],
        }

        response = client_with_mock_auth.post("/v1/explain/compare", json=payload)
        assert response.status_code == status.HTTP_200_OK

        data = response.json()
        assert "comparison_matrix" in data
        assert "confidence" in data["comparison_matrix"]
        assert "risk" in data["comparison_matrix"]

    def test_invalid_explanation_type(self, client_with_mock_auth, sample_decision_data):
        """Test with invalid explanation type."""
        payload = {
            "decision_id": "DEC_009",
            "explanation_type": "invalid_type",
            "decision_data": sample_decision_data,
        }

        response = client_with_mock_auth.post("/v1/explain", json=payload)
        assert response.status_code == status.HTTP_422_UNPROCESSABLE_ENTITY

    def test_missing_required_fields(self, client_with_mock_auth):
        """Test with missing required fields."""
        payload = {
            "decision_id": "DEC_010",
            # Missing explanation_type and decision_data
        }

        response = client_with_mock_auth.post("/v1/explain", json=payload)
        assert response.status_code == status.HTTP_422_UNPROCESSABLE_ENTITY
