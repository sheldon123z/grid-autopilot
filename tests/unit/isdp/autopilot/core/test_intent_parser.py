"""
Tests for intent parser module.
"""

import json
import sys
from unittest.mock import AsyncMock, MagicMock

import pytest

sys.path.insert(0, "/Users/zhengxiaodong/exps/grid-autopilot/services/isdp/autopilot")

from core.intent_parser import IntentParser, TaskExtractor
from core.models import (
    ExpectedOutput,
    FocusArea,
    RiskLevel,
    TaskDefinition,
    TaskPriority,
    TaskType,
)


class MockLLMResponse:
    """Mock LLM response."""

    def __init__(self, content: str):
        self.content = content


class TestIntentParser:
    """Tests for IntentParser class."""

    @pytest.fixture
    def mock_llm_provider(self):
        """Create a mock LLM provider."""
        provider = MagicMock()
        provider.achat = AsyncMock()
        return provider

    @pytest.fixture
    def parser(self, mock_llm_provider):
        """Create an IntentParser instance with mock LLM."""
        return IntentParser(llm_provider=mock_llm_provider)

    @pytest.mark.asyncio
    async def test_parse_full_cruise_intent(self, parser, mock_llm_provider):
        """Test parsing a full cruise inspection intent."""
        mock_response = json.dumps(
            {
                "task_type": "full_cruise",
                "title": "Morning equipment inspection",
                "description": "Inspect all transformers in region A",
                "scope": {
                    "regions": ["region-A"],
                    "device_types": ["transformer"],
                },
                "priority": "medium",
                "risk_level": "unknown",
                "focus_areas": ["alarms", "equipment_health"],
                "expected_outputs": ["report", "recommendations"],
                "constraints": {},
            }
        )
        mock_llm_provider.achat.return_value = MockLLMResponse(mock_response)

        result = await parser.parse(
            "Please perform morning inspection on all transformers in region A"
        )

        assert result is not None
        assert result.task_type == TaskType.FULL_CRUISE
        assert "region-A" in result.scope.regions

    @pytest.mark.asyncio
    async def test_parse_fault_diagnosis_intent(self, parser, mock_llm_provider):
        """Test parsing a fault diagnosis intent."""
        mock_response = json.dumps(
            {
                "task_type": "fault_diagnosis",
                "title": "Fault diagnosis for transformer TX-001",
                "description": "Diagnose the fault on transformer TX-001",
                "scope": {
                    "equipment_ids": ["TX-001"],
                },
                "priority": "high",
                "risk_level": "high",
                "focus_areas": ["alarms", "topology", "logs"],
                "expected_outputs": ["diagnosis", "recommendations"],
                "constraints": {
                    "alarm_id": "A-001",
                },
            }
        )
        mock_llm_provider.achat.return_value = MockLLMResponse(mock_response)

        result = await parser.parse(
            "What's wrong with transformer TX-001? It triggered alarm A-001"
        )

        assert result is not None
        assert result.task_type == TaskType.FAULT_DIAGNOSIS
        assert result.priority == TaskPriority.HIGH

    @pytest.mark.asyncio
    async def test_parse_ticket_generation_intent(self, parser, mock_llm_provider):
        """Test parsing a ticket generation intent."""
        mock_response = json.dumps(
            {
                "task_type": "ticket_generation",
                "title": "Generate disposal ticket",
                "description": "Create disposal ticket for fault on TX-001",
                "scope": {
                    "equipment_ids": ["TX-001"],
                },
                "priority": "medium",
                "risk_level": "unknown",
                "focus_areas": [],
                "expected_outputs": ["ticket"],
                "constraints": {
                    "diagnosis_id": "D-001",
                },
            }
        )
        mock_llm_provider.achat.return_value = MockLLMResponse(mock_response)

        result = await parser.parse("Generate a disposal ticket for the fault on TX-001")

        assert result is not None
        assert result.task_type == TaskType.TICKET_GENERATION
        assert ExpectedOutput.TICKET in result.expected_outputs

    @pytest.mark.asyncio
    async def test_parse_alarm_analysis_intent(self, parser, mock_llm_provider):
        """Test parsing an alarm analysis intent."""
        mock_response = json.dumps(
            {
                "task_type": "alarm_analysis",
                "title": "Analyze recent alarms",
                "description": "Analyze alarms from last 4 hours",
                "scope": {
                    "regions": ["northern grid"],
                    "time_range": {"start": "-4h", "end": "now"},
                },
                "priority": "high",
                "risk_level": "unknown",
                "focus_areas": ["alarms"],
                "expected_outputs": ["alert", "diagnosis"],
                "constraints": {},
            }
        )
        mock_llm_provider.achat.return_value = MockLLMResponse(mock_response)

        result = await parser.parse(
            "Check all transformer alarms in the northern grid from the last 4 hours"
        )

        assert result is not None
        assert result.task_type == TaskType.ALARM_ANALYSIS
        assert FocusArea.ALARMS in result.focus_areas

    @pytest.mark.asyncio
    async def test_fallback_on_invalid_json(self, parser, mock_llm_provider):
        """Test fallback when LLM returns invalid JSON."""
        mock_llm_provider.achat.return_value = MockLLMResponse("This is not valid JSON")

        result = await parser.parse("Check all alarms")

        # Should return a fallback task
        assert result is not None
        assert result.task_type == TaskType.ALARM_ANALYSIS  # Should detect 'alarm' keyword
        assert result.metadata.get("fallback") is True

    @pytest.mark.asyncio
    async def test_fallback_on_repeated_invalid_json(self, parser, mock_llm_provider):
        """Test fallback when LLM repeatedly returns invalid JSON."""
        # All attempts return invalid JSON, triggering fallback after max retries
        mock_llm_provider.achat.return_value = MockLLMResponse("Invalid JSON: {not_valid}")

        result = await parser.parse("Run a full cruise check on all equipment")

        # Should return a fallback task based on keyword detection
        assert result is not None
        assert result.task_type == TaskType.FULL_CRUISE  # Should detect 'full' and 'cruise'
        assert result.metadata.get("fallback") is True

    def test_fallback_task_keyword_detection(self, parser):
        """Test keyword detection in fallback task creation."""
        # Test various keywords
        test_cases = [
            ("Check all alarms", TaskType.ALARM_ANALYSIS),
            ("Diagnose the fault", TaskType.FAULT_DIAGNOSIS),
            ("Generate a ticket", TaskType.TICKET_GENERATION),
            ("Create a report", TaskType.REPORT_GENERATION),
            ("Assess the risk", TaskType.RISK_ASSESSMENT),
            ("Inspect equipment", TaskType.EQUIPMENT_INSPECTION),
            ("Full cruise check", TaskType.FULL_CRUISE),
            ("Unknown request", TaskType.TARGETED_CHECK),  # Default
        ]

        for user_input, expected_type in test_cases:
            result = parser._create_fallback_task(user_input)
            assert result.task_type == expected_type, f"Failed for: {user_input}"


class TestTaskExtractor:
    """Tests for TaskExtractor class."""

    @pytest.fixture
    def extractor(self):
        """Create a TaskExtractor instance."""
        return TaskExtractor()

    @pytest.mark.asyncio
    async def test_enrich_task_definition(self, extractor):
        """Test enriching a task definition."""
        initial_task = TaskDefinition(
            id="task-001",
            task_type=TaskType.FULL_CRUISE,
            title="Morning inspection",
        )

        enriched = await extractor.enrich(initial_task, context={"user_preference": "detailed"})

        assert enriched is not None
        # Should have inferred focus areas
        assert len(enriched.focus_areas) > 0
        # Should have inferred expected outputs
        assert len(enriched.expected_outputs) > 0

    @pytest.mark.asyncio
    async def test_enrich_infers_risk_level(self, extractor):
        """Test that enrichment infers risk level."""
        # High priority task should have higher risk
        high_priority_task = TaskDefinition(
            id="task-001",
            task_type=TaskType.FAULT_DIAGNOSIS,
            title="Urgent diagnosis",
            priority=TaskPriority.HIGH,
            risk_level=RiskLevel.UNKNOWN,
        )

        enriched = await extractor.enrich(high_priority_task)
        assert enriched.risk_level == RiskLevel.HIGH

    @pytest.mark.asyncio
    async def test_enrich_infers_focus_areas(self, extractor):
        """Test that enrichment infers focus areas."""
        task = TaskDefinition(
            id="task-001",
            task_type=TaskType.ALARM_ANALYSIS,
            title="Alarm check",
            focus_areas=[],  # Empty
        )

        enriched = await extractor.enrich(task)
        assert FocusArea.ALARMS in enriched.focus_areas

    @pytest.mark.asyncio
    async def test_enrich_infers_expected_outputs(self, extractor):
        """Test that enrichment infers expected outputs."""
        task = TaskDefinition(
            id="task-001",
            task_type=TaskType.TICKET_GENERATION,
            title="Generate ticket",
            expected_outputs=[],  # Empty
        )

        enriched = await extractor.enrich(task)
        assert ExpectedOutput.TICKET in enriched.expected_outputs


class TestTaskTypeValues:
    """Tests for TaskType enum values."""

    def test_all_task_types_have_values(self):
        """Test all task types have string values."""
        assert TaskType.FULL_CRUISE.value == "full_cruise"
        assert TaskType.TARGETED_CHECK.value == "targeted_check"
        assert TaskType.ALARM_ANALYSIS.value == "alarm_analysis"
        assert TaskType.FAULT_DIAGNOSIS.value == "fault_diagnosis"
        assert TaskType.RISK_ASSESSMENT.value == "risk_assessment"
        assert TaskType.TICKET_GENERATION.value == "ticket_generation"
        assert TaskType.REPORT_GENERATION.value == "report_generation"
        assert TaskType.EQUIPMENT_INSPECTION.value == "equipment_inspection"

    def test_task_type_from_string(self):
        """Test creating task types from strings."""
        assert TaskType("full_cruise") == TaskType.FULL_CRUISE
        assert TaskType("fault_diagnosis") == TaskType.FAULT_DIAGNOSIS
        assert TaskType("alarm_analysis") == TaskType.ALARM_ANALYSIS


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
