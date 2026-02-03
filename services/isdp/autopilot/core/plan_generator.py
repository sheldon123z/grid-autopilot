"""Plan Generator for cruise task execution.

This module implements the PlanGenerator service that creates execution
plans from TaskDefinitions, supporting dynamic replanning and user feedback.
"""

import asyncio
import json
import logging
from datetime import datetime
from typing import Any, Optional
from uuid import uuid4

from shared.llm import (
    GenerationConfig,
    LLMProvider,
    Message,
    MessageRole,
)

from .models import (
    CardAction,
    CardData,
    CardType,
    ExecutionPlan,
    PlanStep,
    PlanStepPhase,
    PlanStepStatus,
    TaskDefinition,
    TaskType,
)

logger = logging.getLogger(__name__)


PLAN_GENERATOR_SYSTEM_PROMPT = """You are a grid autonomous cruise plan generator. Generate phased execution plans based on task definitions.

Your output must be a JSON object with this structure:

{
  "reasoning": "Your analysis and planning rationale",
  "steps": [
    {
      "step_id": 1,
      "phase": "data_fetch|diagnosis|hypothesis|validation|disposal|review",
      "title": "Step title",
      "description": "Step description",
      "tools": ["tool_name1", "tool_name2"],
      "dependencies": [],
      "estimated_duration_seconds": 60,
      "can_skip": false,
      "requires_confirmation": false
    }
  ]
}

Generation principles:
1. Follow the standard cruise phases:
   - data_fetch: Gather data from various sources
   - diagnosis: Analyze data and identify issues
   - hypothesis: Form hypotheses about root causes
   - validation: Validate hypotheses
   - disposal: Generate recommendations or actions
   - review: Document and review findings

2. Available tools:
   - query_alarm_platform: Query alarm platform for alarms
   - query_ticket_system: Query ticket system
   - query_timeseries_db: Query time series database
   - query_asset_registry: Query asset registry
   - query_topology: Query topology service
   - query_logs: Query log service
   - search_knowledge_base: Search knowledge base
   - analyze_alarms: Analyze alarm patterns
   - diagnose_fault: Diagnose faults
   - assess_risk: Assess operational risk
   - generate_ticket: Generate work ticket
   - generate_report: Generate report

3. Step dependencies:
   - Use step IDs (1, 2, 3, etc.) to indicate dependencies
   - A step can only start after all its dependencies are complete

4. Confirmation requirements:
   - Set requires_confirmation=true for high-risk steps
   - Set requires_confirmation=true for disposal actions

5. Duration estimation:
   - Data fetch steps: 30-60 seconds
   - Analysis steps: 60-120 seconds
   - Validation steps: 60-120 seconds
   - Disposal/action steps: 30-60 seconds

Output ONLY the JSON object."""


class PlanGenerator:
    """Generates execution plans from task definitions.

    Creates structured, phased execution plans that can be executed
    by the tool executor. Supports dynamic replanning based on
    user feedback.

    Attributes:
        llm_provider: The LLM provider for generation.
        config: Generation configuration.
    """

    def __init__(
        self,
        llm_provider: LLMProvider,
        config: Optional[GenerationConfig] = None,
    ) -> None:
        """Initialize the PlanGenerator.

        Args:
            llm_provider: LLM provider instance.
            config: Optional generation configuration.
        """
        self._llm_provider = llm_provider
        self._config = config or GenerationConfig(
            temperature=0.3,
            max_tokens=3000,
        )

    async def generate(
        self,
        task: TaskDefinition,
        context: Optional[dict[str, Any]] = None,
    ) -> ExecutionPlan:
        """Generate an execution plan for a task.

        Args:
            task: The task definition to plan for.
            context: Optional context information.

        Returns:
            ExecutionPlan with steps to execute.
        """
        logger.info(f"Generating plan for task {task.id}")

        # Build the prompt
        messages = self._build_generation_messages(task, context)

        # Try LLM-based generation with timeout protection
        try:
            async with asyncio.timeout(60):  # 60 second timeout for LLM calls
                response = await self._llm_provider.achat(messages, self._config)
            steps, reasoning = self._parse_response(response.content)
            logger.info(f"LLM generated {len(steps)} steps")
        except asyncio.TimeoutError:
            logger.warning("LLM plan generation timed out after 60s, using rule-based fallback")
            steps = self._generate_rule_based_plan(task)
            reasoning = "Rule-based plan generation (LLM timeout)"
        except Exception as e:
            logger.warning(f"LLM plan generation failed: {e}")
            steps = self._generate_rule_based_plan(task)
            reasoning = "Rule-based plan generation (LLM fallback)"

        # Calculate total duration
        total_duration = sum(s.estimated_duration_seconds for s in steps)

        # Create the plan
        plan = ExecutionPlan(
            plan_id=f"PLAN-{uuid4().hex[:8].upper()}",
            task_id=task.id,
            steps=steps,
            total_estimated_duration_seconds=total_duration,
            current_step=0,
            status="pending",
            metadata={
                "reasoning": reasoning,
                "task_type": task.task_type.value,
            },
        )

        return plan

    async def replan(
        self,
        plan: ExecutionPlan,
        feedback: str,
        context: Optional[dict[str, Any]] = None,
    ) -> ExecutionPlan:
        """Replan based on user feedback.

        Args:
            plan: The current execution plan.
            feedback: User feedback for replanning.
            context: Optional context information.

        Returns:
            Updated ExecutionPlan.
        """
        logger.info(f"Replanning {plan.plan_id} based on feedback")

        # Build replan prompt
        current_state = {
            "plan_id": plan.plan_id,
            "current_step": plan.current_step,
            "steps": [s.model_dump() for s in plan.steps],
            "completed_steps": [
                s.step_id for s in plan.steps if s.status == PlanStepStatus.COMPLETED
            ],
            "failed_steps": [s.step_id for s in plan.steps if s.status == PlanStepStatus.FAILED],
        }

        messages = [
            Message(
                role=MessageRole.SYSTEM,
                content=PLAN_GENERATOR_SYSTEM_PROMPT
                + "\n\nYou are replanning based on user feedback. Consider the current plan state and adjust as needed.",
            ),
            Message(
                role=MessageRole.USER,
                content=f"Current plan state:\n{json.dumps(current_state, indent=2)}\n\nUser feedback:\n{feedback}\n\nGenerate an updated plan.",
            ),
        ]

        try:
            response = await self._llm_provider.achat(messages, self._config)
            steps, reasoning = self._parse_response(response.content)

            # Preserve completed steps
            completed_steps = [s for s in plan.steps if s.status == PlanStepStatus.COMPLETED]
            new_step_id = len(completed_steps) + 1

            # Renumber new steps
            for step in steps:
                step.step_id = new_step_id
                step.dependencies = [d + len(completed_steps) for d in step.dependencies]
                new_step_id += 1

            # Combine completed and new steps
            all_steps = completed_steps + steps

            plan.steps = all_steps
            plan.total_estimated_duration_seconds = sum(
                s.estimated_duration_seconds for s in all_steps
            )
            plan.updated_at = datetime.utcnow()
            plan.metadata["replan_reasoning"] = reasoning
            plan.metadata["replan_feedback"] = feedback

            return plan

        except Exception as e:
            logger.error(f"Replanning failed: {e}")
            plan.metadata["replan_error"] = str(e)
            return plan

    def _build_generation_messages(
        self,
        task: TaskDefinition,
        context: Optional[dict[str, Any]],
    ) -> list[Message]:
        """Build messages for plan generation.

        Args:
            task: The task definition.
            context: Optional context.

        Returns:
            List of messages.
        """
        task_info = {
            "task_id": task.id,
            "task_type": task.task_type.value,
            "title": task.title,
            "description": task.description,
            "scope": task.scope.model_dump(),
            "priority": task.priority.value,
            "risk_level": task.risk_level.value,
            "focus_areas": [a.value for a in task.focus_areas],
            "expected_outputs": [o.value for o in task.expected_outputs],
            "constraints": task.constraints,
        }

        user_content = f"Generate an execution plan for this task:\n{json.dumps(task_info, indent=2, ensure_ascii=False)}"

        if context:
            user_content += (
                f"\n\nAdditional context:\n{json.dumps(context, indent=2, ensure_ascii=False)}"
            )

        return [
            Message(role=MessageRole.SYSTEM, content=PLAN_GENERATOR_SYSTEM_PROMPT),
            Message(role=MessageRole.USER, content=user_content),
        ]

    def _parse_response(self, content: str) -> tuple[list[PlanStep], str]:
        """Parse LLM response into plan steps.

        Args:
            content: LLM response content.

        Returns:
            Tuple of (steps list, reasoning string).
        """
        # Extract JSON
        json_str = content.strip()
        if "```json" in json_str:
            start = json_str.find("```json") + 7
            end = json_str.find("```", start)
            json_str = json_str[start:end].strip()
        elif "```" in json_str:
            start = json_str.find("```") + 3
            end = json_str.find("```", start)
            json_str = json_str[start:end].strip()

        data = json.loads(json_str)
        reasoning = data.get("reasoning", "")
        step_data = data.get("steps", [])

        steps = []
        for s in step_data:
            phase = PlanStepPhase(s.get("phase", "data_fetch"))
            step = PlanStep(
                step_id=s.get("step_id", len(steps) + 1),
                phase=phase,
                title=s.get("title", f"Step {len(steps) + 1}"),
                description=s.get("description", ""),
                tools=s.get("tools", []),
                dependencies=s.get("dependencies", []),
                estimated_duration_seconds=s.get("estimated_duration_seconds", 60),
                can_skip=s.get("can_skip", False),
                requires_confirmation=s.get("requires_confirmation", False),
                status=PlanStepStatus.PENDING,
            )
            steps.append(step)

        return steps, reasoning

    def _generate_rule_based_plan(self, task: TaskDefinition) -> list[PlanStep]:
        """Generate a plan using rule-based logic.

        Args:
            task: The task definition.

        Returns:
            List of PlanStep objects.
        """
        steps = []

        # Task type to plan mapping
        if task.task_type == TaskType.FULL_CRUISE:
            steps = self._full_cruise_plan()
        elif task.task_type == TaskType.ALARM_ANALYSIS:
            steps = self._alarm_analysis_plan()
        elif task.task_type == TaskType.FAULT_DIAGNOSIS:
            steps = self._fault_diagnosis_plan()
        elif task.task_type == TaskType.TICKET_GENERATION:
            steps = self._ticket_generation_plan()
        elif task.task_type == TaskType.REPORT_GENERATION:
            steps = self._report_generation_plan()
        elif task.task_type == TaskType.RISK_ASSESSMENT:
            steps = self._risk_assessment_plan()
        elif task.task_type == TaskType.EQUIPMENT_INSPECTION:
            steps = self._equipment_inspection_plan()
        else:
            steps = self._targeted_check_plan()

        return steps

    def _full_cruise_plan(self) -> list[PlanStep]:
        """Generate full cruise plan."""
        return [
            PlanStep(
                step_id=1,
                phase=PlanStepPhase.DATA_FETCH,
                title="Fetch Alarm Data",
                description="Query alarm platform for recent alarms",
                tools=["query_alarm_platform"],
                dependencies=[],
                estimated_duration_seconds=45,
                can_skip=False,
                requires_confirmation=False,
            ),
            PlanStep(
                step_id=2,
                phase=PlanStepPhase.DATA_FETCH,
                title="Fetch Ticket Data",
                description="Query ticket system for open tickets",
                tools=["query_ticket_system"],
                dependencies=[],
                estimated_duration_seconds=30,
                can_skip=False,
                requires_confirmation=False,
            ),
            PlanStep(
                step_id=3,
                phase=PlanStepPhase.DATA_FETCH,
                title="Fetch Equipment Status",
                description="Query asset registry for equipment status",
                tools=["query_asset_registry"],
                dependencies=[],
                estimated_duration_seconds=30,
                can_skip=False,
                requires_confirmation=False,
            ),
            PlanStep(
                step_id=4,
                phase=PlanStepPhase.DIAGNOSIS,
                title="Analyze Alarms",
                description="Analyze alarm patterns and correlations",
                tools=["analyze_alarms"],
                dependencies=[1],
                estimated_duration_seconds=90,
                can_skip=False,
                requires_confirmation=False,
            ),
            PlanStep(
                step_id=5,
                phase=PlanStepPhase.DIAGNOSIS,
                title="Assess Equipment Health",
                description="Evaluate equipment health status",
                tools=["query_timeseries_db", "assess_risk"],
                dependencies=[3],
                estimated_duration_seconds=90,
                can_skip=False,
                requires_confirmation=False,
            ),
            PlanStep(
                step_id=6,
                phase=PlanStepPhase.HYPOTHESIS,
                title="Generate Findings",
                description="Compile findings and identify issues",
                tools=["search_knowledge_base"],
                dependencies=[4, 5],
                estimated_duration_seconds=60,
                can_skip=False,
                requires_confirmation=True,
            ),
            PlanStep(
                step_id=7,
                phase=PlanStepPhase.DISPOSAL,
                title="Generate Recommendations",
                description="Generate recommendations based on findings",
                tools=[],
                dependencies=[6],
                estimated_duration_seconds=60,
                can_skip=False,
                requires_confirmation=True,
            ),
            PlanStep(
                step_id=8,
                phase=PlanStepPhase.REVIEW,
                title="Generate Report",
                description="Generate comprehensive cruise report",
                tools=["generate_report"],
                dependencies=[7],
                estimated_duration_seconds=60,
                can_skip=False,
                requires_confirmation=False,
            ),
        ]

    def _alarm_analysis_plan(self) -> list[PlanStep]:
        """Generate alarm analysis plan."""
        return [
            PlanStep(
                step_id=1,
                phase=PlanStepPhase.DATA_FETCH,
                title="Fetch Alarm Data",
                description="Query alarm platform",
                tools=["query_alarm_platform"],
                estimated_duration_seconds=45,
            ),
            PlanStep(
                step_id=2,
                phase=PlanStepPhase.DATA_FETCH,
                title="Fetch Topology",
                description="Query topology for alarm context",
                tools=["query_topology"],
                estimated_duration_seconds=30,
            ),
            PlanStep(
                step_id=3,
                phase=PlanStepPhase.DIAGNOSIS,
                title="Analyze Alarm Patterns",
                description="Analyze alarm patterns and correlations",
                tools=["analyze_alarms"],
                dependencies=[1, 2],
                estimated_duration_seconds=90,
            ),
            PlanStep(
                step_id=4,
                phase=PlanStepPhase.HYPOTHESIS,
                title="Identify Root Causes",
                description="Identify potential root causes",
                tools=["diagnose_fault", "search_knowledge_base"],
                dependencies=[3],
                estimated_duration_seconds=90,
                requires_confirmation=True,
            ),
            PlanStep(
                step_id=5,
                phase=PlanStepPhase.DISPOSAL,
                title="Generate Recommendations",
                description="Generate handling recommendations",
                dependencies=[4],
                estimated_duration_seconds=60,
                requires_confirmation=True,
            ),
        ]

    def _fault_diagnosis_plan(self) -> list[PlanStep]:
        """Generate fault diagnosis plan."""
        return [
            PlanStep(
                step_id=1,
                phase=PlanStepPhase.DATA_FETCH,
                title="Gather Evidence",
                description="Collect alarms, logs, and time series data",
                tools=["query_alarm_platform", "query_logs", "query_timeseries_db"],
                estimated_duration_seconds=60,
            ),
            PlanStep(
                step_id=2,
                phase=PlanStepPhase.DATA_FETCH,
                title="Fetch Topology",
                description="Query topology for fault context",
                tools=["query_topology"],
                estimated_duration_seconds=30,
            ),
            PlanStep(
                step_id=3,
                phase=PlanStepPhase.DIAGNOSIS,
                title="Diagnose Fault",
                description="Run fault diagnosis analysis",
                tools=["diagnose_fault"],
                dependencies=[1, 2],
                estimated_duration_seconds=120,
            ),
            PlanStep(
                step_id=4,
                phase=PlanStepPhase.HYPOTHESIS,
                title="Validate Diagnosis",
                description="Validate diagnosis against knowledge base",
                tools=["search_knowledge_base"],
                dependencies=[3],
                estimated_duration_seconds=60,
                requires_confirmation=True,
            ),
            PlanStep(
                step_id=5,
                phase=PlanStepPhase.DISPOSAL,
                title="Generate Treatment Plan",
                description="Generate fault treatment recommendations",
                dependencies=[4],
                estimated_duration_seconds=60,
                requires_confirmation=True,
            ),
        ]

    def _ticket_generation_plan(self) -> list[PlanStep]:
        """Generate ticket generation plan."""
        return [
            PlanStep(
                step_id=1,
                phase=PlanStepPhase.DATA_FETCH,
                title="Fetch Equipment Info",
                description="Query equipment details",
                tools=["query_asset_registry"],
                estimated_duration_seconds=30,
            ),
            PlanStep(
                step_id=2,
                phase=PlanStepPhase.DIAGNOSIS,
                title="Assess Risk",
                description="Assess operation risk",
                tools=["assess_risk"],
                dependencies=[1],
                estimated_duration_seconds=60,
            ),
            PlanStep(
                step_id=3,
                phase=PlanStepPhase.DISPOSAL,
                title="Generate Ticket",
                description="Generate work ticket",
                tools=["generate_ticket"],
                dependencies=[2],
                estimated_duration_seconds=45,
                requires_confirmation=True,
            ),
        ]

    def _report_generation_plan(self) -> list[PlanStep]:
        """Generate report generation plan."""
        return [
            PlanStep(
                step_id=1,
                phase=PlanStepPhase.DATA_FETCH,
                title="Gather Data",
                description="Collect relevant data for report",
                tools=["query_alarm_platform", "query_ticket_system", "query_asset_registry"],
                estimated_duration_seconds=60,
            ),
            PlanStep(
                step_id=2,
                phase=PlanStepPhase.DIAGNOSIS,
                title="Analyze Data",
                description="Analyze collected data",
                tools=["analyze_alarms"],
                dependencies=[1],
                estimated_duration_seconds=90,
            ),
            PlanStep(
                step_id=3,
                phase=PlanStepPhase.REVIEW,
                title="Generate Report",
                description="Generate comprehensive report",
                tools=["generate_report"],
                dependencies=[2],
                estimated_duration_seconds=60,
            ),
        ]

    def _risk_assessment_plan(self) -> list[PlanStep]:
        """Generate risk assessment plan."""
        return [
            PlanStep(
                step_id=1,
                phase=PlanStepPhase.DATA_FETCH,
                title="Fetch Equipment Data",
                description="Query equipment and topology",
                tools=["query_asset_registry", "query_topology"],
                estimated_duration_seconds=45,
            ),
            PlanStep(
                step_id=2,
                phase=PlanStepPhase.DIAGNOSIS,
                title="Assess Risk",
                description="Perform risk assessment",
                tools=["assess_risk"],
                dependencies=[1],
                estimated_duration_seconds=90,
            ),
            PlanStep(
                step_id=3,
                phase=PlanStepPhase.DISPOSAL,
                title="Generate Recommendations",
                description="Generate risk mitigation recommendations",
                dependencies=[2],
                estimated_duration_seconds=60,
                requires_confirmation=True,
            ),
        ]

    def _equipment_inspection_plan(self) -> list[PlanStep]:
        """Generate equipment inspection plan."""
        return [
            PlanStep(
                step_id=1,
                phase=PlanStepPhase.DATA_FETCH,
                title="Fetch Equipment Status",
                description="Query equipment details and history",
                tools=["query_asset_registry", "query_timeseries_db"],
                estimated_duration_seconds=45,
            ),
            PlanStep(
                step_id=2,
                phase=PlanStepPhase.DIAGNOSIS,
                title="Analyze Equipment Health",
                description="Analyze equipment health metrics",
                tools=["analyze_alarms"],
                dependencies=[1],
                estimated_duration_seconds=90,
            ),
            PlanStep(
                step_id=3,
                phase=PlanStepPhase.DISPOSAL,
                title="Generate Inspection Report",
                description="Generate equipment inspection report",
                tools=["generate_report"],
                dependencies=[2],
                estimated_duration_seconds=60,
            ),
        ]

    def _targeted_check_plan(self) -> list[PlanStep]:
        """Generate targeted check plan."""
        return [
            PlanStep(
                step_id=1,
                phase=PlanStepPhase.DATA_FETCH,
                title="Fetch Target Data",
                description="Query data for targeted check",
                tools=["query_asset_registry"],
                estimated_duration_seconds=30,
            ),
            PlanStep(
                step_id=2,
                phase=PlanStepPhase.DIAGNOSIS,
                title="Perform Check",
                description="Perform targeted check analysis",
                tools=["analyze_alarms"],
                dependencies=[1],
                estimated_duration_seconds=60,
            ),
            PlanStep(
                step_id=3,
                phase=PlanStepPhase.DISPOSAL,
                title="Generate Findings",
                description="Generate check findings",
                dependencies=[2],
                estimated_duration_seconds=30,
            ),
        ]

    def create_plan_card(self, plan: ExecutionPlan) -> CardData:
        """Create a card for displaying the plan in chat.

        Args:
            plan: The execution plan.

        Returns:
            CardData for rendering.
        """
        steps_content = []
        for step in plan.steps:
            steps_content.append(
                {
                    "step_id": step.step_id,
                    "phase": step.phase.value,
                    "title": step.title,
                    "description": step.description,
                    "status": step.status.value,
                    "can_skip": step.can_skip,
                    "requires_confirmation": step.requires_confirmation,
                    "estimated_duration": f"{step.estimated_duration_seconds}s",
                }
            )

        return CardData(
            card_id=f"card-{plan.plan_id}",
            card_type=CardType.PLAN,
            title=f"Execution Plan ({len(plan.steps)} steps)",
            content={
                "plan_id": plan.plan_id,
                "task_id": plan.task_id,
                "steps": steps_content,
                "total_duration": f"{plan.total_estimated_duration_seconds}s",
                "reasoning": plan.metadata.get("reasoning", ""),
            },
            actions=[
                CardAction(
                    action_id="confirm_plan",
                    label="Confirm Plan",
                    action_type="confirm",
                    primary=True,
                ),
                CardAction(
                    action_id="modify_plan",
                    label="Modify",
                    action_type="edit",
                ),
                CardAction(
                    action_id="replan",
                    label="Replan",
                    action_type="replan",
                ),
            ],
            expandable=True,
            expanded=True,
        )


class ReplanHandler:
    """Handles replanning requests and user feedback.

    Manages the interaction between user feedback and plan modifications.
    """

    def __init__(self, plan_generator: PlanGenerator) -> None:
        """Initialize the ReplanHandler.

        Args:
            plan_generator: PlanGenerator instance for replanning.
        """
        self._plan_generator = plan_generator

    async def handle_step_feedback(
        self,
        plan: ExecutionPlan,
        step_id: int,
        action: str,
        feedback: Optional[str] = None,
    ) -> ExecutionPlan:
        """Handle feedback for a specific step.

        Args:
            plan: The current plan.
            step_id: The step ID being acted upon.
            action: The action (confirm, skip, modify).
            feedback: Optional feedback text.

        Returns:
            Updated ExecutionPlan.
        """
        step = next((s for s in plan.steps if s.step_id == step_id), None)
        if not step:
            logger.warning(f"Step {step_id} not found in plan {plan.plan_id}")
            return plan

        if action == "confirm":
            # User confirmed this step, transition to in_progress for execution
            step.status = PlanStepStatus.IN_PROGRESS
        elif action == "skip":
            if step.can_skip:
                step.status = PlanStepStatus.SKIPPED
            else:
                logger.warning(f"Step {step_id} cannot be skipped")
        elif action == "modify":
            if feedback:
                return await self._plan_generator.replan(
                    plan,
                    f"Modify step {step_id}: {feedback}",
                )

        plan.updated_at = datetime.utcnow()
        return plan

    async def handle_plan_feedback(
        self,
        plan: ExecutionPlan,
        feedback: str,
    ) -> ExecutionPlan:
        """Handle overall plan feedback.

        Args:
            plan: The current plan.
            feedback: Feedback for replanning.

        Returns:
            Updated ExecutionPlan.
        """
        return await self._plan_generator.replan(plan, feedback)
