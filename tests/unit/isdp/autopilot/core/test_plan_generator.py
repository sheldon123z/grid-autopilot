"""
Tests for plan generator module.
"""

import pytest
from unittest.mock import AsyncMock, MagicMock
import json

import sys

sys.path.insert(0, "/Users/zhengxiaodong/exps/grid-autopilot/services/isdp/autopilot")

from core.plan_generator import PlanGenerator, ReplanHandler
from core.models import (
    TaskType,
    TaskDefinition,
    TaskScope,
    PlanStepPhase,
    PlanStepStatus,
    PlanStep,
    ExecutionPlan,
)


class MockLLMResponse:
    """Mock LLM response."""

    def __init__(self, content: str):
        self.content = content


class TestPlanGenerator:
    """Tests for PlanGenerator class."""

    @pytest.fixture
    def mock_llm_provider(self):
        """Create a mock LLM provider."""
        provider = MagicMock()
        provider.achat = AsyncMock()
        return provider

    @pytest.fixture
    def generator(self, mock_llm_provider):
        """Create a PlanGenerator instance."""
        return PlanGenerator(llm_provider=mock_llm_provider)

    @pytest.fixture
    def cruise_task(self):
        """Create a sample cruise task."""
        return TaskDefinition(
            id="task-001",
            task_type=TaskType.FULL_CRUISE,
            title="Morning equipment inspection",
            scope=TaskScope(
                regions=["region-A"],
                device_types=["transformer"],
            ),
        )

    @pytest.fixture
    def diagnosis_task(self):
        """Create a sample diagnosis task."""
        return TaskDefinition(
            id="task-002",
            task_type=TaskType.FAULT_DIAGNOSIS,
            title="Fault diagnosis",
        )

    @pytest.mark.asyncio
    async def test_generate_cruise_plan(self, generator, cruise_task, mock_llm_provider):
        """Test generating a cruise execution plan."""
        mock_response = json.dumps(
            {
                "reasoning": "Creating a full cruise plan",
                "steps": [
                    {
                        "step_id": 1,
                        "phase": "data_fetch",
                        "title": "Fetch equipment data",
                        "description": "Gather data from all systems",
                        "tools": ["query_asset_registry", "query_timeseries_db"],
                        "dependencies": [],
                        "estimated_duration_seconds": 45,
                        "can_skip": False,
                        "requires_confirmation": False,
                    },
                    {
                        "step_id": 2,
                        "phase": "diagnosis",
                        "title": "Analyze equipment status",
                        "description": "Analyze the collected data",
                        "tools": ["analyze_alarms"],
                        "dependencies": [1],
                        "estimated_duration_seconds": 90,
                        "can_skip": False,
                        "requires_confirmation": False,
                    },
                    {
                        "step_id": 3,
                        "phase": "review",
                        "title": "Generate cruise report",
                        "description": "Compile findings into report",
                        "tools": ["generate_report"],
                        "dependencies": [2],
                        "estimated_duration_seconds": 60,
                        "can_skip": False,
                        "requires_confirmation": False,
                    },
                ],
            }
        )
        mock_llm_provider.achat.return_value = MockLLMResponse(mock_response)

        plan = await generator.generate(cruise_task)

        assert plan is not None
        assert plan.task_id == cruise_task.id
        assert len(plan.steps) >= 1
        assert plan.status == "pending"

    @pytest.mark.asyncio
    async def test_generate_diagnosis_plan(self, generator, diagnosis_task, mock_llm_provider):
        """Test generating a diagnosis execution plan."""
        mock_response = json.dumps(
            {
                "reasoning": "Creating a fault diagnosis plan",
                "steps": [
                    {
                        "step_id": 1,
                        "phase": "data_fetch",
                        "title": "Fetch alarm data",
                        "tools": ["query_alarm_platform"],
                    },
                    {
                        "step_id": 2,
                        "phase": "diagnosis",
                        "title": "Diagnose fault",
                        "tools": ["diagnose_fault", "query_topology"],
                        "dependencies": [1],
                    },
                    {
                        "step_id": 3,
                        "phase": "hypothesis",
                        "title": "Form hypothesis",
                        "tools": ["search_knowledge_base"],
                        "dependencies": [2],
                    },
                ],
            }
        )
        mock_llm_provider.achat.return_value = MockLLMResponse(mock_response)

        plan = await generator.generate(diagnosis_task)

        assert plan is not None
        assert len(plan.steps) >= 1

    @pytest.mark.asyncio
    async def test_fallback_plan_generation(self, generator, cruise_task, mock_llm_provider):
        """Test fallback plan generation when LLM fails."""
        mock_llm_provider.achat.side_effect = Exception("LLM unavailable")

        plan = await generator.generate(cruise_task)

        # Should still return a valid rule-based plan
        assert plan is not None
        assert len(plan.steps) > 0
        assert plan.metadata.get("reasoning") == "Rule-based plan generation (LLM fallback)"

    def test_rule_based_plan_full_cruise(self, generator, cruise_task):
        """Test rule-based plan for full cruise task."""
        steps = generator._generate_rule_based_plan(cruise_task)

        assert steps is not None
        assert len(steps) > 0
        # Full cruise should have multiple phases
        phases = [step.phase for step in steps]
        assert PlanStepPhase.DATA_FETCH in phases
        assert PlanStepPhase.DIAGNOSIS in phases

    def test_rule_based_plan_alarm_analysis(self, generator):
        """Test rule-based plan for alarm analysis task."""
        task = TaskDefinition(
            id="task-003",
            task_type=TaskType.ALARM_ANALYSIS,
            title="Alarm analysis",
        )

        steps = generator._generate_rule_based_plan(task)

        assert steps is not None
        phases = [step.phase for step in steps]
        assert PlanStepPhase.DATA_FETCH in phases

    def test_rule_based_plan_ticket_generation(self, generator):
        """Test rule-based plan for ticket generation task."""
        task = TaskDefinition(
            id="task-004",
            task_type=TaskType.TICKET_GENERATION,
            title="Generate ticket",
        )

        steps = generator._generate_rule_based_plan(task)

        assert steps is not None
        # Should have disposal phase for ticket generation
        phases = [step.phase for step in steps]
        assert PlanStepPhase.DISPOSAL in phases

    def test_plan_step_dependencies(self, generator, cruise_task):
        """Test that plan steps have correct dependencies."""
        steps = generator._generate_rule_based_plan(cruise_task)

        # Later steps should depend on earlier steps
        for i, step in enumerate(steps):
            if i > 0:
                # Dependencies should reference earlier step IDs
                for dep in step.dependencies:
                    dep_step = next((s for s in steps if s.step_id == dep), None)
                    if dep_step:
                        dep_index = steps.index(dep_step)
                        assert dep_index < i


class TestReplanHandler:
    """Tests for ReplanHandler class."""

    @pytest.fixture
    def mock_llm_provider(self):
        """Create a mock LLM provider."""
        provider = MagicMock()
        provider.achat = AsyncMock()
        return provider

    @pytest.fixture
    def handler(self, mock_llm_provider):
        """Create a ReplanHandler instance."""
        generator = PlanGenerator(llm_provider=mock_llm_provider)
        return ReplanHandler(plan_generator=generator)

    @pytest.fixture
    def sample_plan(self):
        """Create a sample execution plan."""
        return ExecutionPlan(
            plan_id="plan-001",
            task_id="task-001",
            steps=[
                PlanStep(
                    step_id=1,
                    phase=PlanStepPhase.DATA_FETCH,
                    title="Fetch data",
                    description="Fetch alarm data",
                    status=PlanStepStatus.COMPLETED,
                ),
                PlanStep(
                    step_id=2,
                    phase=PlanStepPhase.DIAGNOSIS,
                    title="Diagnose",
                    description="Analyze data",
                    status=PlanStepStatus.FAILED,
                ),
                PlanStep(
                    step_id=3,
                    phase=PlanStepPhase.REVIEW,
                    title="Review",
                    description="Generate report",
                    status=PlanStepStatus.PENDING,
                    can_skip=True,
                ),
            ],
            current_step=2,
        )

    @pytest.mark.asyncio
    async def test_handle_confirm_action(self, handler, sample_plan):
        """Test handling confirm action on a step."""
        # Set step to waiting confirmation
        sample_plan.steps[2].status = PlanStepStatus.WAITING_CONFIRMATION

        new_plan = await handler.handle_step_feedback(
            plan=sample_plan,
            step_id=3,
            action="confirm",
        )

        assert new_plan is not None
        step = next((s for s in new_plan.steps if s.step_id == 3), None)
        assert step.status == PlanStepStatus.IN_PROGRESS

    @pytest.mark.asyncio
    async def test_handle_skip_action(self, handler, sample_plan):
        """Test handling skip action on a skippable step."""
        new_plan = await handler.handle_step_feedback(
            plan=sample_plan,
            step_id=3,  # This step has can_skip=True
            action="skip",
        )

        assert new_plan is not None
        step = next((s for s in new_plan.steps if s.step_id == 3), None)
        assert step.status == PlanStepStatus.SKIPPED

    @pytest.mark.asyncio
    async def test_skip_non_skippable_step(self, handler, sample_plan):
        """Test that non-skippable steps cannot be skipped."""
        # Step 1 has can_skip=False
        original_status = sample_plan.steps[0].status

        new_plan = await handler.handle_step_feedback(
            plan=sample_plan,
            step_id=1,
            action="skip",
        )

        # Status should remain unchanged (not SKIPPED)
        step = next((s for s in new_plan.steps if s.step_id == 1), None)
        assert step.status == original_status  # Should not be skipped

    @pytest.mark.asyncio
    async def test_handle_nonexistent_step(self, handler, sample_plan):
        """Test handling action on nonexistent step."""
        new_plan = await handler.handle_step_feedback(
            plan=sample_plan,
            step_id=999,  # Doesn't exist
            action="confirm",
        )

        # Should return plan unchanged
        assert new_plan is not None


class TestPlanStepPhaseOrdering:
    """Tests for plan step phase ordering logic."""

    def test_phase_ordering(self):
        """Test that phases follow logical ordering."""
        phases = [
            PlanStepPhase.DATA_FETCH,
            PlanStepPhase.DIAGNOSIS,
            PlanStepPhase.HYPOTHESIS,
            PlanStepPhase.VALIDATION,
            PlanStepPhase.DISPOSAL,
            PlanStepPhase.REVIEW,
        ]

        # Verify all phases are defined
        assert len(phases) == 6

        # Verify phases are in correct order
        assert phases.index(PlanStepPhase.DATA_FETCH) < phases.index(PlanStepPhase.DIAGNOSIS)
        assert phases.index(PlanStepPhase.DIAGNOSIS) < phases.index(PlanStepPhase.REVIEW)

    def test_phase_values(self):
        """Test phase enum values."""
        assert PlanStepPhase.DATA_FETCH.value == "data_fetch"
        assert PlanStepPhase.DIAGNOSIS.value == "diagnosis"
        assert PlanStepPhase.HYPOTHESIS.value == "hypothesis"
        assert PlanStepPhase.VALIDATION.value == "validation"
        assert PlanStepPhase.DISPOSAL.value == "disposal"
        assert PlanStepPhase.REVIEW.value == "review"

    def test_step_status_values(self):
        """Test step status enum values."""
        assert PlanStepStatus.PENDING.value == "pending"
        assert PlanStepStatus.IN_PROGRESS.value == "in_progress"
        assert PlanStepStatus.COMPLETED.value == "completed"
        assert PlanStepStatus.SKIPPED.value == "skipped"
        assert PlanStepStatus.FAILED.value == "failed"
        assert PlanStepStatus.WAITING_CONFIRMATION.value == "waiting_confirmation"


class TestPlanCardCreation:
    """Tests for plan card creation."""

    @pytest.fixture
    def mock_llm_provider(self):
        """Create a mock LLM provider."""
        provider = MagicMock()
        provider.achat = AsyncMock()
        return provider

    @pytest.fixture
    def generator(self, mock_llm_provider):
        """Create a PlanGenerator instance."""
        return PlanGenerator(llm_provider=mock_llm_provider)

    def test_create_plan_card(self, generator):
        """Test creating a card for plan display."""
        plan = ExecutionPlan(
            plan_id="plan-001",
            task_id="task-001",
            steps=[
                PlanStep(
                    step_id=1,
                    phase=PlanStepPhase.DATA_FETCH,
                    title="Fetch data",
                ),
                PlanStep(
                    step_id=2,
                    phase=PlanStepPhase.DIAGNOSIS,
                    title="Diagnose",
                    dependencies=[1],
                ),
            ],
        )

        card = generator.create_plan_card(plan)

        assert card is not None
        assert card.card_id.startswith("card-")
        assert "steps" in card.content
        assert len(card.content["steps"]) == 2
        assert len(card.actions) > 0


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
