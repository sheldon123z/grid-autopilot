"""Tests for Grid Diagnosis Agent V2 (LangGraph Implementation).

This module contains unit tests for the LangGraph-based diagnosis agent,
including:
- State management and transitions
- Tool execution
- LLM integration (mocked)
- Graph construction and execution
"""

import pytest
from datetime import datetime
from unittest.mock import AsyncMock, MagicMock, patch
from typing import Any

# Import the module under test
from services.isdp.autopilot.agents.diagnosis_agent_v2 import (
    # Data models
    AlarmInfo,
    DiagnosisResult,
    DiagnosisPhase,
    DiagnosisState,
    # Tools
    analyze_alarms,
    correlate_events,
    query_fault_topology,
    query_fault_knowledge,
    DIAGNOSIS_TOOLS,
    # Node functions
    initialization_node,
    alarm_analysis_node,
    event_correlation_node,
    topology_analysis_node,
    impact_assessment_node,
    report_generation_node,
    _create_root_cause_node,
    _perform_rule_based_analysis,
    # Graph creation
    create_diagnosis_graph,
    create_initial_diagnosis_state,
    # Convenience
    run_diagnosis,
)
from shared.agent.core import AgentStatus


# =============================================================================
# Test Fixtures
# =============================================================================


@pytest.fixture
def sample_alarms() -> list[dict[str, Any]]:
    """Create sample alarm data for testing."""
    return [
        {
            "id": "ALM-001",
            "equipment_id": "XFMR-T1",
            "alarm_type": "overcurrent",
            "severity": "critical",
            "timestamp": "2024-01-15T10:30:00",
            "message": "Overcurrent detected on primary winding",
            "is_active": True,
        },
        {
            "id": "ALM-002",
            "equipment_id": "CB-001",
            "alarm_type": "trip",
            "severity": "major",
            "timestamp": "2024-01-15T10:30:05",
            "message": "Circuit breaker tripped",
            "is_active": True,
        },
        {
            "id": "ALM-003",
            "equipment_id": "XFMR-T1",
            "alarm_type": "overtemperature",
            "severity": "warning",
            "timestamp": "2024-01-15T10:29:55",
            "message": "Temperature above threshold",
            "is_active": False,
        },
    ]


@pytest.fixture
def sample_alarm_info_list() -> list[AlarmInfo]:
    """Create sample AlarmInfo objects for testing."""
    return [
        AlarmInfo(
            id="ALM-001",
            equipment_id="XFMR-T1",
            alarm_type="overcurrent",
            severity="critical",
            timestamp=datetime(2024, 1, 15, 10, 30, 0),
            message="Overcurrent detected on primary winding",
            is_active=True,
        ),
        AlarmInfo(
            id="ALM-002",
            equipment_id="CB-001",
            alarm_type="trip",
            severity="major",
            timestamp=datetime(2024, 1, 15, 10, 30, 5),
            message="Circuit breaker tripped",
            is_active=True,
        ),
    ]


@pytest.fixture
def initial_state(sample_alarms: list[dict[str, Any]]) -> dict[str, Any]:
    """Create an initial diagnosis state for testing."""
    return create_initial_diagnosis_state(
        incident_id="INC-TEST-001",
        alarms=sample_alarms,
        max_iterations=20,
    )


@pytest.fixture
def mock_llm_provider():
    """Create a mock LLM provider for testing."""
    mock = MagicMock()
    mock.achat = AsyncMock(return_value=MagicMock(
        content="""{
            "reasoning": "Based on the alarm sequence analysis, the first alarm was overcurrent on XFMR-T1, followed by a breaker trip. This suggests an overload or short circuit condition on the transformer primary winding.",
            "root_causes": [
                {
                    "equipment_id": "XFMR-T1",
                    "fault_type": "Primary winding overcurrent",
                    "confidence": 0.88,
                    "evidence": ["First alarm in sequence", "Temperature warning preceded fault", "Breaker protection operated correctly"],
                    "mechanism": "Excessive current flow caused by potential insulation breakdown or external short circuit"
                }
            ]
        }"""
    ))
    return mock


# =============================================================================
# Data Model Tests
# =============================================================================


class TestAlarmInfo:
    """Tests for AlarmInfo data model."""

    def test_alarm_info_creation(self):
        """Test creating an AlarmInfo instance."""
        alarm = AlarmInfo(
            id="ALM-001",
            equipment_id="XFMR-T1",
            alarm_type="overcurrent",
            severity="critical",
            message="Test alarm",
        )

        assert alarm.id == "ALM-001"
        assert alarm.equipment_id == "XFMR-T1"
        assert alarm.alarm_type == "overcurrent"
        assert alarm.severity == "critical"
        assert alarm.is_active is True

    def test_alarm_info_defaults(self):
        """Test AlarmInfo default values."""
        alarm = AlarmInfo(
            id="ALM-001",
            equipment_id="XFMR-T1",
            alarm_type="overcurrent",
        )

        assert alarm.severity == "warning"
        assert alarm.message == ""
        assert alarm.is_active is True
        assert alarm.timestamp is not None

    def test_alarm_info_serialization(self):
        """Test AlarmInfo JSON serialization."""
        alarm = AlarmInfo(
            id="ALM-001",
            equipment_id="XFMR-T1",
            alarm_type="overcurrent",
            timestamp=datetime(2024, 1, 15, 10, 30, 0),
        )

        data = alarm.model_dump(mode="json")
        assert data["id"] == "ALM-001"
        assert "timestamp" in data


class TestDiagnosisResult:
    """Tests for DiagnosisResult data model."""

    def test_diagnosis_result_creation(self):
        """Test creating a DiagnosisResult instance."""
        result = DiagnosisResult(
            fault_id="FAULT-001",
            root_cause="Transformer overcurrent due to insulation failure",
            confidence=0.85,
            affected_equipment=["XFMR-T1", "CB-001"],
            impact_level="high",
            recommended_actions=["Inspect transformer", "Check oil levels"],
            evidence=["First alarm in sequence"],
        )

        assert result.fault_id == "FAULT-001"
        assert result.confidence == 0.85
        assert len(result.affected_equipment) == 2
        assert result.impact_level == "high"

    def test_diagnosis_result_defaults(self):
        """Test DiagnosisResult default values."""
        result = DiagnosisResult(
            fault_id="FAULT-001",
            root_cause="Unknown fault",
        )

        assert result.confidence == 0.0
        assert result.affected_equipment == []
        assert result.impact_level == "unknown"
        assert result.recommended_actions == []


# =============================================================================
# Tool Tests
# =============================================================================


class TestDiagnosisTools:
    """Tests for diagnosis tools."""

    @pytest.mark.asyncio
    async def test_analyze_alarms(self):
        """Test alarm analysis tool."""
        result = await analyze_alarms.ainvoke({
            "alarm_ids": ["ALM-001", "ALM-002", "ALM-003"],
            "time_window_minutes": 10,
        })

        assert "patterns" in result
        assert "sequence" in result
        assert "first_alarm" in result
        assert result["first_alarm"] == "ALM-001"
        assert "time_correlation" in result

    @pytest.mark.asyncio
    async def test_correlate_events(self):
        """Test event correlation tool."""
        result = await correlate_events.ainvoke({
            "equipment_ids": ["XFMR-T1", "CB-001"],
            "start_time": "2024-01-15T10:00:00",
            "end_time": "2024-01-15T11:00:00",
        })

        assert "correlated_groups" in result
        assert "correlation_score" in result
        assert "primary_equipment" in result

    @pytest.mark.asyncio
    async def test_query_fault_topology(self):
        """Test topology query tool."""
        result = await query_fault_topology.ainvoke({
            "equipment_id": "XFMR-T1",
            "depth": 2,
        })

        assert result["equipment_id"] == "XFMR-T1"
        assert "upstream" in result
        assert "downstream" in result
        assert "protection_zones" in result

    @pytest.mark.asyncio
    async def test_query_fault_knowledge(self):
        """Test knowledge base query tool."""
        result = await query_fault_knowledge.ainvoke({
            "fault_type": "overcurrent",
            "equipment_type": "transformer",
        })

        assert "similar_cases" in result
        assert "common_causes" in result
        assert "recommended_diagnostics" in result

    def test_diagnosis_tools_list(self):
        """Test that DIAGNOSIS_TOOLS contains all tools."""
        assert len(DIAGNOSIS_TOOLS) == 4
        tool_names = [t.name for t in DIAGNOSIS_TOOLS]
        assert "analyze_alarms" in tool_names
        assert "correlate_events" in tool_names
        assert "query_fault_topology" in tool_names
        assert "query_fault_knowledge" in tool_names


# =============================================================================
# Node Function Tests
# =============================================================================


class TestNodeFunctions:
    """Tests for LangGraph node functions."""

    @pytest.mark.asyncio
    async def test_initialization_node_success(self, initial_state):
        """Test initialization node with valid state."""
        result = await initialization_node(initial_state)

        assert result["phase"] == DiagnosisPhase.ALARM_ANALYSIS
        assert result["status"] == AgentStatus.RUNNING
        assert result["iteration"] == 1

    @pytest.mark.asyncio
    async def test_initialization_node_no_alarms(self):
        """Test initialization node with no alarms."""
        state = create_initial_diagnosis_state(
            incident_id="INC-001",
            alarms=[],
        )

        result = await initialization_node(state)

        assert result["phase"] == DiagnosisPhase.FAILED
        assert result["status"] == AgentStatus.FAILED
        assert len(result["errors"]) > 0

    @pytest.mark.asyncio
    async def test_alarm_analysis_node(self, initial_state):
        """Test alarm analysis node."""
        result = await alarm_analysis_node(initial_state)

        assert result["phase"] == DiagnosisPhase.EVENT_CORRELATION
        assert "alarm_analysis" in result
        assert result["alarm_analysis"] is not None

    @pytest.mark.asyncio
    async def test_event_correlation_node(self, initial_state):
        """Test event correlation node."""
        result = await event_correlation_node(initial_state)

        assert result["phase"] == DiagnosisPhase.TOPOLOGY_ANALYSIS
        assert "correlated_events" in result

    @pytest.mark.asyncio
    async def test_topology_analysis_node(self, initial_state):
        """Test topology analysis node."""
        result = await topology_analysis_node(initial_state)

        assert result["phase"] == DiagnosisPhase.ROOT_CAUSE_IDENTIFICATION
        assert "topology_analysis" in result

    @pytest.mark.asyncio
    async def test_impact_assessment_node(self, initial_state):
        """Test impact assessment node."""
        # Add some prerequisites
        initial_state["topology_analysis"] = {
            "equipment_id": "XFMR-T1",
            "voltage_level": "110kV",
            "downstream": [{"id": "LOAD-1", "type": "load"}],
            "connected_substations": ["SS-001"],
        }
        initial_state["root_cause_candidates"] = [
            {"equipment_id": "XFMR-T1", "fault_type": "overcurrent", "confidence": 0.85}
        ]

        result = await impact_assessment_node(initial_state)

        assert result["phase"] == DiagnosisPhase.REPORT_GENERATION
        assert "impact_analysis" in result
        assert result["impact_analysis"]["impact_level"] in ["high", "medium", "low"]

    @pytest.mark.asyncio
    async def test_report_generation_node(self, initial_state):
        """Test report generation node."""
        # Add prerequisites
        initial_state["root_cause_candidates"] = [
            {
                "equipment_id": "XFMR-T1",
                "fault_type": "overcurrent",
                "confidence": 0.85,
                "evidence": ["First alarm"],
                "source": "rule_based",
            }
        ]
        initial_state["impact_analysis"] = {
            "affected_equipment": ["XFMR-T1", "CB-001"],
            "impact_level": "high",
        }
        initial_state["knowledge_base_results"] = {
            "similar_cases": [],
            "recommended_diagnostics": ["Check insulation"],
        }

        result = await report_generation_node(initial_state)

        assert result["phase"] == DiagnosisPhase.COMPLETED
        assert result["status"] == AgentStatus.COMPLETED
        assert "diagnosis_result" in result
        assert result["diagnosis_result"]["root_cause"] is not None


class TestRootCauseNode:
    """Tests for root cause identification node."""

    @pytest.mark.asyncio
    async def test_root_cause_without_llm(self, initial_state):
        """Test root cause identification without LLM."""
        # Add prerequisites
        initial_state["alarm_analysis"] = {"time_correlation": 0.9}

        node_fn = _create_root_cause_node(llm_provider=None)
        result = await node_fn(initial_state)

        assert result["phase"] == DiagnosisPhase.IMPACT_ASSESSMENT
        assert "root_cause_candidates" in result
        assert len(result["root_cause_candidates"]) > 0

    @pytest.mark.asyncio
    async def test_root_cause_with_llm(self, initial_state, mock_llm_provider):
        """Test root cause identification with LLM."""
        initial_state["alarm_analysis"] = {"time_correlation": 0.9}
        initial_state["topology_analysis"] = {"equipment_type": "transformer"}

        node_fn = _create_root_cause_node(llm_provider=mock_llm_provider)
        result = await node_fn(initial_state)

        assert result["phase"] == DiagnosisPhase.IMPACT_ASSESSMENT
        assert "root_cause_candidates" in result
        # Check LLM was called
        mock_llm_provider.achat.assert_called_once()

    def test_rule_based_analysis(self, sample_alarms):
        """Test rule-based root cause analysis."""
        alarm_analysis = {"time_correlation": 0.85}
        knowledge_results = {
            "similar_cases": [
                {"similarity": 0.8, "root_cause": "Insulation failure"}
            ],
            "common_causes": [
                {"cause": "Overload", "probability": 0.3}
            ],
        }

        candidates = _perform_rule_based_analysis(
            sample_alarms, alarm_analysis, knowledge_results
        )

        assert len(candidates) > 0
        assert candidates[0]["equipment_id"] == "XFMR-T1"
        assert candidates[0]["source"] == "rule_based_analysis"


# =============================================================================
# Graph Tests
# =============================================================================


class TestDiagnosisGraph:
    """Tests for LangGraph construction and execution."""

    def test_create_diagnosis_graph_without_llm(self):
        """Test creating diagnosis graph without LLM provider."""
        graph = create_diagnosis_graph(llm_provider=None)

        assert graph is not None
        # Check graph has expected structure
        # Note: Compiled graphs don't expose internal structure easily

    def test_create_diagnosis_graph_with_checkpointer(self):
        """Test creating diagnosis graph with checkpointer."""
        from langgraph.checkpoint.memory import MemorySaver

        checkpointer = MemorySaver()
        graph = create_diagnosis_graph(
            llm_provider=None,
            checkpointer=checkpointer,
        )

        assert graph is not None

    def test_create_initial_diagnosis_state_from_dicts(self, sample_alarms):
        """Test creating initial state from alarm dictionaries."""
        state = create_initial_diagnosis_state(
            incident_id="INC-001",
            alarms=sample_alarms,
        )

        assert state["incident_id"] == "INC-001"
        assert len(state["alarms"]) == 3
        assert state["phase"] == DiagnosisPhase.INITIALIZATION
        assert state["status"] == AgentStatus.IDLE

    def test_create_initial_diagnosis_state_from_models(
        self, sample_alarm_info_list
    ):
        """Test creating initial state from AlarmInfo objects."""
        state = create_initial_diagnosis_state(
            incident_id="INC-001",
            alarms=sample_alarm_info_list,
        )

        assert state["incident_id"] == "INC-001"
        assert len(state["alarms"]) == 2

    @pytest.mark.asyncio
    async def test_graph_execution_full_workflow(self, sample_alarms):
        """Test full graph execution workflow."""
        graph = create_diagnosis_graph(llm_provider=None)
        initial_state = create_initial_diagnosis_state(
            incident_id="INC-TEST-001",
            alarms=sample_alarms,
        )

        result = await graph.ainvoke(initial_state)

        assert result["status"] == AgentStatus.COMPLETED
        assert result["phase"] == DiagnosisPhase.COMPLETED
        assert result["diagnosis_result"] is not None
        assert result["diagnosis_result"]["fault_id"] == "INC-TEST-001"

    @pytest.mark.asyncio
    async def test_run_diagnosis_convenience_function(self, sample_alarms):
        """Test the run_diagnosis convenience function."""
        result = await run_diagnosis(
            incident_id="INC-TEST-002",
            alarms=sample_alarms,
            llm_provider=None,
        )

        assert isinstance(result, DiagnosisResult)
        assert result.fault_id == "INC-TEST-002"
        assert result.root_cause != ""
        assert result.confidence > 0


# =============================================================================
# Integration Tests
# =============================================================================


class TestIntegration:
    """Integration tests for the diagnosis agent."""

    @pytest.mark.asyncio
    async def test_diagnosis_with_mock_llm(
        self, sample_alarms, mock_llm_provider
    ):
        """Test complete diagnosis with mock LLM."""
        graph = create_diagnosis_graph(llm_provider=mock_llm_provider)
        initial_state = create_initial_diagnosis_state(
            incident_id="INC-LLM-001",
            alarms=sample_alarms,
        )

        result = await graph.ainvoke(initial_state)

        assert result["status"] == AgentStatus.COMPLETED
        # LLM should have been called for root cause analysis
        mock_llm_provider.achat.assert_called()

    @pytest.mark.asyncio
    async def test_diagnosis_empty_alarms_fails(self):
        """Test that diagnosis fails gracefully with empty alarms."""
        graph = create_diagnosis_graph(llm_provider=None)
        initial_state = create_initial_diagnosis_state(
            incident_id="INC-EMPTY-001",
            alarms=[],
        )

        result = await graph.ainvoke(initial_state)

        assert result["status"] == AgentStatus.FAILED
        assert result["phase"] == DiagnosisPhase.FAILED

    @pytest.mark.asyncio
    async def test_diagnosis_single_alarm(self):
        """Test diagnosis with a single alarm."""
        alarms = [
            {
                "id": "ALM-SINGLE",
                "equipment_id": "BUS-001",
                "alarm_type": "undervoltage",
                "severity": "warning",
                "timestamp": datetime.now().isoformat(),
                "message": "Low voltage detected",
            }
        ]

        result = await run_diagnosis(
            incident_id="INC-SINGLE",
            alarms=alarms,
        )

        assert result.fault_id == "INC-SINGLE"
        assert result.impact_level in ["high", "medium", "low"]


# =============================================================================
# Phase Transition Tests
# =============================================================================


class TestPhaseTransitions:
    """Tests for phase transitions in the diagnosis workflow."""

    def test_diagnosis_phase_enum_values(self):
        """Test DiagnosisPhase enum has expected values."""
        phases = [p.value for p in DiagnosisPhase]

        assert "initialization" in phases
        assert "alarm_analysis" in phases
        assert "event_correlation" in phases
        assert "topology_analysis" in phases
        assert "root_cause_identification" in phases
        assert "impact_assessment" in phases
        assert "report_generation" in phases
        assert "completed" in phases
        assert "failed" in phases

    @pytest.mark.asyncio
    async def test_phase_transition_sequence(self, sample_alarms):
        """Test that phases transition in the expected sequence."""
        graph = create_diagnosis_graph(llm_provider=None)
        initial_state = create_initial_diagnosis_state(
            incident_id="INC-SEQ-001",
            alarms=sample_alarms,
        )

        # Track phase transitions
        phases_seen = []

        # Run step by step would require more complex setup
        # For now, just verify final state
        result = await graph.ainvoke(initial_state)

        assert result["phase"] == DiagnosisPhase.COMPLETED


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
