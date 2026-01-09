"""Intent Parser for natural language task recognition.

This module implements the IntentParser service that uses LLM to parse
natural language input into structured TaskDefinition objects.
"""

import json
import logging
from datetime import datetime
from typing import Any, Optional
from uuid import uuid4

from pydantic import ValidationError

from shared.llm import (
    GenerationConfig,
    LLMProvider,
    Message,
    MessageRole,
)

from .models import (
    TaskDefinition,
    TaskType,
    TaskScope,
    TaskPriority,
    RiskLevel,
    FocusArea,
    ExpectedOutput,
)

logger = logging.getLogger(__name__)


INTENT_PARSER_SYSTEM_PROMPT = """You are a grid autonomous cruise task parser. Your role is to extract structured task definitions from user natural language input.

You must analyze the user's request and output a JSON object with the following structure:

{
  "task_type": "full_cruise|targeted_check|alarm_analysis|fault_diagnosis|risk_assessment|ticket_generation|report_generation|equipment_inspection",
  "title": "Short task title",
  "description": "Detailed task description",
  "scope": {
    "regions": ["Region names or codes"],
    "device_types": ["Main Transformer", "Circuit Breaker", "Busbar", etc.],
    "time_range": {"start": "ISO datetime or relative", "end": "ISO datetime or relative"},
    "equipment_ids": ["Specific equipment IDs if mentioned"]
  },
  "priority": "high|medium|low",
  "risk_level": "critical|high|medium|low|unknown",
  "focus_areas": ["alarms", "tickets", "equipment_health", "energy_management", "topology", "time_series", "logs"],
  "expected_outputs": ["report", "ticket", "recommendations", "alert", "diagnosis", "timeline"],
  "constraints": {
    "any_additional_constraints": "value"
  }
}

Guidelines:
1. task_type selection:
   - full_cruise: Comprehensive inspection of all systems
   - targeted_check: Focused check on specific systems or areas
   - alarm_analysis: Analysis of alarms and events
   - fault_diagnosis: Diagnosis of specific faults or issues
   - risk_assessment: Risk evaluation for operations
   - ticket_generation: Generate work tickets
   - report_generation: Generate reports
   - equipment_inspection: Inspection of specific equipment

2. For time_range:
   - If user says "today", use {"start": "today 00:00", "end": "today 23:59"}
   - If user says "last 24 hours", use {"start": "-24h", "end": "now"}
   - If user says "this week", use {"start": "this_week_start", "end": "now"}

3. Priority inference:
   - high: Urgent issues, critical alarms, safety concerns
   - medium: Routine checks, standard operations
   - low: Information gathering, non-urgent reports

4. Focus areas should be selected based on what the user wants to examine.

5. Expected outputs should match what the user wants to receive.

Output ONLY the JSON object, no additional text."""


INTENT_PARSER_FEW_SHOT_EXAMPLES = """
Example 1:
User: Perform a full-chain autonomous cruise on Region XX today, focusing on alarms, tickets, equipment health, and energy management anomalies.
Output:
{
  "task_type": "full_cruise",
  "title": "Region XX Full Cruise",
  "description": "Comprehensive autonomous cruise on Region XX covering alarms, tickets, equipment health, and energy management",
  "scope": {
    "regions": ["Region XX"],
    "device_types": [],
    "time_range": {"start": "today 00:00", "end": "today 23:59"},
    "equipment_ids": []
  },
  "priority": "medium",
  "risk_level": "unknown",
  "focus_areas": ["alarms", "tickets", "equipment_health", "energy_management"],
  "expected_outputs": ["report", "recommendations"],
  "constraints": {}
}

Example 2:
User: Urgent! Check all transformer alarms in the northern grid from the last 4 hours.
Output:
{
  "task_type": "alarm_analysis",
  "title": "Northern Grid Transformer Alarm Check",
  "description": "Urgent analysis of transformer alarms in northern grid for the last 4 hours",
  "scope": {
    "regions": ["northern grid"],
    "device_types": ["Main Transformer"],
    "time_range": {"start": "-4h", "end": "now"},
    "equipment_ids": []
  },
  "priority": "high",
  "risk_level": "unknown",
  "focus_areas": ["alarms"],
  "expected_outputs": ["alert", "diagnosis"],
  "constraints": {}
}

Example 3:
User: Generate a maintenance ticket for breaker CB-1001 repair work.
Output:
{
  "task_type": "ticket_generation",
  "title": "CB-1001 Maintenance Ticket",
  "description": "Generate maintenance ticket for circuit breaker CB-1001 repair work",
  "scope": {
    "regions": [],
    "device_types": ["Circuit Breaker"],
    "time_range": null,
    "equipment_ids": ["CB-1001"]
  },
  "priority": "medium",
  "risk_level": "unknown",
  "focus_areas": [],
  "expected_outputs": ["ticket"],
  "constraints": {"operation": "repair"}
}
"""


class IntentParser:
    """Parses natural language input into structured TaskDefinition.

    Uses LLM with few-shot prompting to extract task intent, scope,
    and parameters from user input.

    Attributes:
        llm_provider: The LLM provider for generation.
        config: Generation configuration.
    """

    def __init__(
        self,
        llm_provider: LLMProvider,
        config: Optional[GenerationConfig] = None,
    ) -> None:
        """Initialize the IntentParser.

        Args:
            llm_provider: LLM provider instance.
            config: Optional generation configuration.
        """
        self._llm_provider = llm_provider
        self._config = config or GenerationConfig(
            temperature=0.2,  # Low temperature for consistent parsing
            max_tokens=2000,
        )

    async def parse(
        self,
        user_input: str,
        context: Optional[dict[str, Any]] = None,
    ) -> TaskDefinition:
        """Parse user input into a TaskDefinition.

        Args:
            user_input: Natural language task description.
            context: Optional context information (user preferences, history, etc.)

        Returns:
            Structured TaskDefinition.

        Raises:
            ValueError: If parsing fails after retries.
        """
        logger.info(f"Parsing intent from user input: {user_input[:100]}...")

        # Build the prompt with few-shot examples
        system_content = INTENT_PARSER_SYSTEM_PROMPT
        if context:
            system_content += f"\n\nContext information:\n{json.dumps(context, ensure_ascii=False)}"

        messages = [
            Message(
                role=MessageRole.SYSTEM,
                content=system_content,
            ),
            Message(
                role=MessageRole.USER,
                content=f"Examples:\n{INTENT_PARSER_FEW_SHOT_EXAMPLES}\n\nNow parse this input:\n{user_input}",
            ),
        ]

        # Try parsing with retries
        max_retries = 2
        last_error = None

        for attempt in range(max_retries + 1):
            try:
                response = await self._llm_provider.achat(messages, self._config)
                task_def = self._parse_response(response.content, user_input)
                logger.info(f"Successfully parsed intent: {task_def.task_type}")
                return task_def

            except (json.JSONDecodeError, ValidationError, KeyError) as e:
                last_error = e
                logger.warning(f"Parse attempt {attempt + 1} failed: {e}")
                if attempt < max_retries:
                    # Add error feedback for retry
                    messages.append(
                        Message(
                            role=MessageRole.ASSISTANT,
                            content=response.content if "response" in dir() else "",
                        )
                    )
                    messages.append(
                        Message(
                            role=MessageRole.USER,
                            content=f"The output was not valid JSON. Error: {e}. Please output ONLY the JSON object.",
                        )
                    )

        # If all retries failed, create a basic task definition
        logger.error(f"Intent parsing failed after {max_retries + 1} attempts: {last_error}")
        return self._create_fallback_task(user_input)

    def _parse_response(self, content: str, original_input: str) -> TaskDefinition:
        """Parse LLM response into TaskDefinition.

        Args:
            content: LLM response content.
            original_input: Original user input.

        Returns:
            Parsed TaskDefinition.

        Raises:
            json.JSONDecodeError: If response is not valid JSON.
            ValidationError: If parsed data fails validation.
        """
        # Extract JSON from potential markdown code blocks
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

        # Map string values to enums
        task_type = TaskType(data.get("task_type", "targeted_check"))
        priority = TaskPriority(data.get("priority", "medium"))
        risk_level = RiskLevel(data.get("risk_level", "unknown"))

        focus_areas = []
        for area in data.get("focus_areas", []):
            try:
                focus_areas.append(FocusArea(area))
            except ValueError:
                logger.warning(f"Unknown focus area: {area}")

        expected_outputs = []
        for output in data.get("expected_outputs", []):
            try:
                expected_outputs.append(ExpectedOutput(output))
            except ValueError:
                logger.warning(f"Unknown expected output: {output}")

        # Build scope
        scope_data = data.get("scope", {})
        scope = TaskScope(
            regions=scope_data.get("regions", []),
            device_types=scope_data.get("device_types", []),
            time_range=scope_data.get("time_range"),
            equipment_ids=scope_data.get("equipment_ids", []),
        )

        return TaskDefinition(
            id=f"TASK-{uuid4().hex[:8].upper()}",
            task_type=task_type,
            title=data.get("title", "Untitled Task"),
            description=data.get("description", original_input),
            scope=scope,
            priority=priority,
            risk_level=risk_level,
            focus_areas=focus_areas,
            expected_outputs=expected_outputs,
            constraints=data.get("constraints", {}),
            metadata={"original_input": original_input},
            created_at=datetime.utcnow(),
        )

    def _create_fallback_task(self, user_input: str) -> TaskDefinition:
        """Create a basic task definition when parsing fails.

        Args:
            user_input: Original user input.

        Returns:
            Basic TaskDefinition.
        """
        # Simple keyword-based task type detection
        input_lower = user_input.lower()

        if "alarm" in input_lower:
            task_type = TaskType.ALARM_ANALYSIS
        elif "fault" in input_lower or "diagnos" in input_lower:
            task_type = TaskType.FAULT_DIAGNOSIS
        elif "ticket" in input_lower:
            task_type = TaskType.TICKET_GENERATION
        elif "report" in input_lower:
            task_type = TaskType.REPORT_GENERATION
        elif "risk" in input_lower:
            task_type = TaskType.RISK_ASSESSMENT
        elif "inspection" in input_lower or "inspect" in input_lower:
            task_type = TaskType.EQUIPMENT_INSPECTION
        elif "full" in input_lower and "cruise" in input_lower:
            task_type = TaskType.FULL_CRUISE
        else:
            task_type = TaskType.TARGETED_CHECK

        return TaskDefinition(
            id=f"TASK-{uuid4().hex[:8].upper()}",
            task_type=task_type,
            title="User Request",
            description=user_input,
            scope=TaskScope(),
            priority=TaskPriority.MEDIUM,
            risk_level=RiskLevel.UNKNOWN,
            focus_areas=[],
            expected_outputs=[ExpectedOutput.RECOMMENDATIONS],
            metadata={"original_input": user_input, "fallback": True},
        )


class TaskExtractor:
    """Extracts and enriches task definitions with additional context.

    This class takes a TaskDefinition and enriches it with additional
    context from various sources (knowledge base, history, etc.)
    """

    def __init__(self, llm_provider: Optional[LLMProvider] = None) -> None:
        """Initialize the TaskExtractor.

        Args:
            llm_provider: Optional LLM provider for enrichment.
        """
        self._llm_provider = llm_provider

    async def enrich(
        self,
        task: TaskDefinition,
        context: Optional[dict[str, Any]] = None,
    ) -> TaskDefinition:
        """Enrich a task definition with additional context.

        Args:
            task: The task definition to enrich.
            context: Additional context information.

        Returns:
            Enriched TaskDefinition.
        """
        logger.info(f"Enriching task {task.id}")

        # Add context to metadata
        if context:
            task.metadata["enrichment_context"] = context

        # Infer risk level if unknown
        if task.risk_level == RiskLevel.UNKNOWN:
            task.risk_level = self._infer_risk_level(task)

        # Add default focus areas if empty
        if not task.focus_areas:
            task.focus_areas = self._infer_focus_areas(task)

        # Add default expected outputs if empty
        if not task.expected_outputs:
            task.expected_outputs = self._infer_expected_outputs(task)

        return task

    def _infer_risk_level(self, task: TaskDefinition) -> RiskLevel:
        """Infer risk level based on task properties.

        Args:
            task: The task definition.

        Returns:
            Inferred risk level.
        """
        # High priority tasks default to higher risk
        if task.priority == TaskPriority.HIGH:
            return RiskLevel.HIGH

        # Fault diagnosis may have higher risk
        if task.task_type == TaskType.FAULT_DIAGNOSIS:
            return RiskLevel.MEDIUM

        # Full cruise is typically medium risk
        if task.task_type == TaskType.FULL_CRUISE:
            return RiskLevel.MEDIUM

        # Default to low risk
        return RiskLevel.LOW

    def _infer_focus_areas(self, task: TaskDefinition) -> list[FocusArea]:
        """Infer focus areas based on task type.

        Args:
            task: The task definition.

        Returns:
            List of focus areas.
        """
        type_to_areas: dict[TaskType, list[FocusArea]] = {
            TaskType.FULL_CRUISE: [
                FocusArea.ALARMS,
                FocusArea.TICKETS,
                FocusArea.EQUIPMENT_HEALTH,
            ],
            TaskType.ALARM_ANALYSIS: [FocusArea.ALARMS],
            TaskType.FAULT_DIAGNOSIS: [
                FocusArea.ALARMS,
                FocusArea.TOPOLOGY,
                FocusArea.LOGS,
            ],
            TaskType.EQUIPMENT_INSPECTION: [FocusArea.EQUIPMENT_HEALTH],
            TaskType.TICKET_GENERATION: [FocusArea.TICKETS],
            TaskType.RISK_ASSESSMENT: [
                FocusArea.TOPOLOGY,
                FocusArea.EQUIPMENT_HEALTH,
            ],
            TaskType.REPORT_GENERATION: [
                FocusArea.ALARMS,
                FocusArea.TICKETS,
                FocusArea.EQUIPMENT_HEALTH,
            ],
            TaskType.TARGETED_CHECK: [FocusArea.EQUIPMENT_HEALTH],
        }

        return type_to_areas.get(task.task_type, [FocusArea.EQUIPMENT_HEALTH])

    def _infer_expected_outputs(self, task: TaskDefinition) -> list[ExpectedOutput]:
        """Infer expected outputs based on task type.

        Args:
            task: The task definition.

        Returns:
            List of expected outputs.
        """
        type_to_outputs: dict[TaskType, list[ExpectedOutput]] = {
            TaskType.FULL_CRUISE: [
                ExpectedOutput.REPORT,
                ExpectedOutput.RECOMMENDATIONS,
            ],
            TaskType.ALARM_ANALYSIS: [
                ExpectedOutput.DIAGNOSIS,
                ExpectedOutput.RECOMMENDATIONS,
            ],
            TaskType.FAULT_DIAGNOSIS: [
                ExpectedOutput.DIAGNOSIS,
                ExpectedOutput.RECOMMENDATIONS,
            ],
            TaskType.TICKET_GENERATION: [ExpectedOutput.TICKET],
            TaskType.REPORT_GENERATION: [ExpectedOutput.REPORT],
            TaskType.RISK_ASSESSMENT: [
                ExpectedOutput.REPORT,
                ExpectedOutput.ALERT,
            ],
            TaskType.EQUIPMENT_INSPECTION: [
                ExpectedOutput.REPORT,
                ExpectedOutput.RECOMMENDATIONS,
            ],
            TaskType.TARGETED_CHECK: [ExpectedOutput.RECOMMENDATIONS],
        }

        return type_to_outputs.get(task.task_type, [ExpectedOutput.RECOMMENDATIONS])
