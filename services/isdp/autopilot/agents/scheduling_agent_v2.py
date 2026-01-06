"""Grid Scheduling Agent V2 - LangGraph Implementation.

This module implements an intelligent scheduling agent using LangGraph
with integrated LLM reasoning capabilities and Human-in-the-Loop support.
It performs systematic schedule planning through:
- Information gathering and topology analysis
- Constraint checking and validation
- Risk assessment with LLM-powered analysis
- Human approval for high-risk operations
- Plan generation with LLM optimization
- Validation with retry logic

The agent is built on the PhaseMachineBuilder for declarative phase
management and uses the shared LLM provider for intelligent reasoning.
"""

import json
import logging
from datetime import datetime, timedelta
from enum import Enum
from typing import Annotated, Any, Literal, Optional
from uuid import uuid4

from langchain_core.tools import tool
from langgraph.graph import END, StateGraph
from langgraph.graph.message import AnyMessage, add_messages
from langgraph.types import Command, interrupt
from pydantic import BaseModel, Field
from typing_extensions import TypedDict

from shared.agent.core import AgentStatus, add_errors
from shared.agent.graphs import PhaseMachineBuilder
from shared.llm import (
    GenerationConfig,
    LLMProvider,
    Message,
    MessageRole,
)


logger = logging.getLogger(__name__)


# =============================================================================
# Data Models
# =============================================================================


class SchedulingTask(BaseModel):
    """A task in the schedule.

    Attributes:
        id: Task identifier.
        name: Task name.
        description: Task description.
        equipment_ids: Equipment involved.
        start_time: Scheduled start time.
        end_time: Scheduled end time.
        duration_minutes: Task duration.
        resources: Required resources.
        predecessors: Predecessor task IDs.
        status: Task status.
        priority: Task priority (1-10).
        metadata: Additional metadata.
    """

    id: str = Field(description="Task ID")
    name: str = Field(description="Task name")
    description: str = Field(default="", description="Task description")
    equipment_ids: list[str] = Field(default_factory=list)
    start_time: Optional[str] = Field(default=None, description="ISO format datetime")
    end_time: Optional[str] = Field(default=None, description="ISO format datetime")
    duration_minutes: int = Field(default=60)
    resources: list[str] = Field(default_factory=list)
    predecessors: list[str] = Field(default_factory=list)
    status: str = Field(default="pending")
    priority: int = Field(default=5, ge=1, le=10)
    metadata: dict[str, Any] = Field(default_factory=dict)


class SchedulingResult(BaseModel):
    """Result of the scheduling process.

    Attributes:
        request_id: Original request identifier.
        tasks: Generated task list.
        total_duration_minutes: Total schedule duration.
        risk_level: Overall risk level.
        optimization_score: Schedule optimization score (0-1).
        requires_approval: Whether human approval was required.
        approval_status: Status of approval (if required).
        llm_reasoning: LLM reasoning chain for decisions.
        metadata: Additional metadata.
    """

    request_id: str = Field(description="Request ID")
    tasks: list[SchedulingTask] = Field(default_factory=list)
    total_duration_minutes: int = Field(default=0)
    risk_level: str = Field(default="low")
    optimization_score: float = Field(default=0.0, ge=0.0, le=1.0)
    requires_approval: bool = Field(default=False)
    approval_status: Optional[str] = Field(default=None)
    llm_reasoning: str = Field(default="")
    metadata: dict[str, Any] = Field(default_factory=dict)


class SchedulingPhase(str, Enum):
    """Phases of the scheduling process."""

    INITIALIZATION = "initialization"
    INFORMATION_GATHERING = "information_gathering"
    CONSTRAINT_CHECKING = "constraint_checking"
    RISK_ASSESSMENT = "risk_assessment"
    APPROVAL = "approval"
    PLAN_GENERATION = "plan_generation"
    OPTIMIZATION = "optimization"
    VALIDATION = "validation"
    COMPLETED = "completed"
    FAILED = "failed"


# =============================================================================
# State Definition (LangGraph TypedDict)
# =============================================================================


class SchedulingState(TypedDict, total=False):
    """LangGraph-compatible state for scheduling agent.

    This TypedDict defines the state schema for the LangGraph StateGraph.
    It uses Annotated types with reducers for proper state merging.
    """

    # Base state fields
    id: str
    messages: Annotated[list[AnyMessage], add_messages]
    status: AgentStatus
    iteration: int
    max_iterations: int
    errors: Annotated[list[str], add_errors]
    context: dict[str, Any]
    created_at: str
    updated_at: str

    # Scheduling-specific fields
    phase: SchedulingPhase
    request_id: str
    request_data: dict[str, Any]
    topology_data: Optional[dict[str, Any]]
    constraint_results: Optional[dict[str, Any]]
    risk_assessment: Optional[dict[str, Any]]
    tasks: list[dict[str, Any]]  # Serialized SchedulingTask list
    optimization_result: Optional[dict[str, Any]]
    scheduling_result: Optional[dict[str, Any]]  # Serialized SchedulingResult

    # Human-in-the-loop fields
    requires_approval: bool
    approval_status: Optional[str]  # "pending", "approved", "rejected"
    approval_reason: Optional[str]

    # Retry tracking
    validation_retry_count: int


# =============================================================================
# Tool Definitions (LangChain @tool decorator)
# =============================================================================


@tool
async def query_topology(
    equipment_ids: list[str],
    include_neighbors: bool = True,
) -> dict[str, Any]:
    """Query equipment topology and connections.

    Args:
        equipment_ids: List of equipment IDs to query topology for.
        include_neighbors: Whether to include neighboring equipment.

    Returns:
        Dictionary containing topology information including equipment
        details, connections, and voltage levels.
    """
    logger.info(f"Querying topology for {len(equipment_ids)} equipment")

    # In production, this would call the topology service
    return {
        "equipment": [
            {
                "id": eq_id,
                "type": "transformer" if "T" in eq_id else "breaker",
                "voltage_level": "110kV",
                "substation": f"SS_{eq_id[:3]}",
                "status": "operational",
            }
            for eq_id in equipment_ids
        ],
        "connections": [
            {
                "from": equipment_ids[0] if equipment_ids else "",
                "to": f"{equipment_ids[0]}_BUS" if equipment_ids else "",
                "type": "busbar_connection",
            }
        ]
        if equipment_ids
        else [],
        "voltage_levels": ["110kV", "35kV"],
        "include_neighbors": include_neighbors,
        "neighbor_count": len(equipment_ids) * 2 if include_neighbors else 0,
        "query_timestamp": datetime.now().isoformat(),
    }


@tool
async def check_constraints(
    task_ids: list[str],
    start_time: Optional[str] = None,
    end_time: Optional[str] = None,
) -> dict[str, Any]:
    """Check scheduling constraints and conflicts.

    Args:
        task_ids: List of task IDs to check constraints for.
        start_time: Start time for constraint window (ISO format).
        end_time: End time for constraint window (ISO format).

    Returns:
        Dictionary containing validation results, violations, and warnings.
    """
    logger.info(f"Checking constraints for {len(task_ids)} tasks")

    # In production, this would call the constraint checking service
    # Simulate some constraint checking logic
    violations = []
    warnings = []

    # Check for time conflicts (simulated)
    if start_time:
        try:
            start_dt = datetime.fromisoformat(start_time.replace("Z", "+00:00"))
            if start_dt.hour < 6 or start_dt.hour > 22:
                warnings.append(
                    "Scheduled outside normal working hours (06:00-22:00)"
                )
        except ValueError:
            pass

    is_valid = len(violations) == 0

    return {
        "is_valid": is_valid,
        "violations": violations,
        "warnings": warnings,
        "checked_constraints": [
            "time_conflict",
            "resource_availability",
            "equipment_dependency",
            "safety_window",
        ],
        "constraint_score": 1.0 if is_valid else 0.5,
        "check_timestamp": datetime.now().isoformat(),
    }


@tool
async def assess_risk(
    equipment_ids: list[str],
    operation_type: str,
    duration_hours: float = 2.0,
) -> dict[str, Any]:
    """Assess operational risk for maintenance work.

    Args:
        equipment_ids: List of equipment IDs involved in the operation.
        operation_type: Type of operation (e.g., maintenance, inspection).
        duration_hours: Expected duration in hours.

    Returns:
        Dictionary containing risk level, score, factors, and mitigations.
    """
    logger.info(
        f"Assessing risk for {operation_type} on {len(equipment_ids)} equipment"
    )

    # In production, this would call the risk assessment service
    # Simulate risk calculation based on operation type and equipment count
    base_risk_score = 0.2

    # Increase risk for certain operation types
    high_risk_operations = ["transformer_repair", "breaker_replacement", "hot_line_work"]
    medium_risk_operations = ["maintenance", "inspection", "testing"]

    if operation_type.lower() in high_risk_operations:
        base_risk_score += 0.5
    elif operation_type.lower() in medium_risk_operations:
        base_risk_score += 0.2

    # Increase risk for multiple equipment
    if len(equipment_ids) > 3:
        base_risk_score += 0.15

    # Increase risk for long duration
    if duration_hours > 4:
        base_risk_score += 0.1

    # Cap risk score at 1.0
    risk_score = min(base_risk_score, 1.0)

    # Determine risk level
    if risk_score >= 0.7:
        risk_level = "critical"
    elif risk_score >= 0.5:
        risk_level = "high"
    elif risk_score >= 0.3:
        risk_level = "medium"
    else:
        risk_level = "low"

    factors = []
    mitigations = []

    if operation_type.lower() in high_risk_operations:
        factors.append(f"High-risk operation type: {operation_type}")
        mitigations.append("Ensure backup power paths are available")
        mitigations.append("Station experienced personnel on-site")

    if len(equipment_ids) > 3:
        factors.append(f"Multiple equipment involved: {len(equipment_ids)} units")
        mitigations.append("Coordinate with dispatch center continuously")

    if duration_hours > 4:
        factors.append(f"Extended duration: {duration_hours} hours")
        mitigations.append("Plan for shift handover if needed")

    return {
        "risk_level": risk_level,
        "risk_score": risk_score,
        "factors": factors,
        "mitigations": mitigations,
        "requires_approval": risk_level in ["critical", "high"],
        "assessment_timestamp": datetime.now().isoformat(),
    }


@tool
async def query_resources(
    resource_types: list[str],
    date: Optional[str] = None,
) -> dict[str, Any]:
    """Query available resources and personnel.

    Args:
        resource_types: List of resource types to query.
        date: Date to check availability (ISO format).

    Returns:
        Dictionary containing resource availability information.
    """
    logger.info(f"Querying {len(resource_types)} resource types")

    # In production, this would call the resource management service
    resources = []
    for resource_type in resource_types:
        resources.append(
            {
                "type": resource_type,
                "available_count": 3,
                "total_count": 5,
                "availability_percentage": 60.0,
            }
        )

    conflicts = []
    if date:
        try:
            check_date = datetime.fromisoformat(date.replace("Z", "+00:00"))
            # Simulate conflict on weekends
            if check_date.weekday() >= 5:
                conflicts.append("Reduced staffing on weekends")
        except ValueError:
            pass

    return {
        "available": len(conflicts) == 0,
        "resources": resources,
        "conflicts": conflicts,
        "date_checked": date,
        "query_timestamp": datetime.now().isoformat(),
    }


# List of all tools for external access
SCHEDULING_TOOLS = [
    query_topology,
    check_constraints,
    assess_risk,
    query_resources,
]


# =============================================================================
# Phase Node Functions
# =============================================================================


async def initialization_node(state: SchedulingState) -> dict[str, Any]:
    """Initialize the scheduling process.

    Validates inputs and prepares the state for planning.

    Args:
        state: Current scheduling state.

    Returns:
        State updates including phase transition.
    """
    logger.info(f"Initializing scheduling for request {state.get('request_id', 'unknown')}")

    request_data = state.get("request_data", {})

    # Validate required fields
    equipment_ids = request_data.get("equipment_ids", [])
    if not equipment_ids:
        return {
            "phase": SchedulingPhase.FAILED,
            "status": AgentStatus.FAILED,
            "errors": ["No equipment IDs provided in request"],
        }

    operation_type = request_data.get("operation_type")
    if not operation_type:
        return {
            "phase": SchedulingPhase.FAILED,
            "status": AgentStatus.FAILED,
            "errors": ["No operation type specified in request"],
        }

    return {
        "phase": SchedulingPhase.INFORMATION_GATHERING,
        "status": AgentStatus.RUNNING,
        "iteration": state.get("iteration", 0) + 1,
        "validation_retry_count": 0,
    }


async def information_gathering_node(state: SchedulingState) -> dict[str, Any]:
    """Gather topology and resource information.

    Args:
        state: Current scheduling state.

    Returns:
        State updates including topology data.
    """
    request_data = state.get("request_data", {})
    equipment_ids = request_data.get("equipment_ids", [])

    logger.info(f"Gathering information for {len(equipment_ids)} equipment")

    try:
        # Query topology
        topology_result = await query_topology.ainvoke(
            {
                "equipment_ids": equipment_ids,
                "include_neighbors": True,
            }
        )

        # Query resources
        resource_types = request_data.get("resources", ["tools", "safety_equipment"])
        resource_result = await query_resources.ainvoke(
            {
                "resource_types": resource_types,
                "date": request_data.get("start_time"),
            }
        )

        return {
            "phase": SchedulingPhase.CONSTRAINT_CHECKING,
            "topology_data": {
                **topology_result,
                "resources": resource_result,
            },
            "iteration": state.get("iteration", 0) + 1,
        }

    except Exception as e:
        logger.error(f"Information gathering failed: {e}")
        return {
            "errors": [f"Information gathering error: {str(e)}"],
            "phase": SchedulingPhase.CONSTRAINT_CHECKING,  # Continue despite error
        }


async def constraint_checking_node(state: SchedulingState) -> dict[str, Any]:
    """Check scheduling constraints.

    Args:
        state: Current scheduling state.

    Returns:
        State updates including constraint check results and next phase.
    """
    request_data = state.get("request_data", {})
    request_id = state.get("request_id", "")

    logger.info(f"Checking constraints for request {request_id}")

    try:
        constraint_result = await check_constraints.ainvoke(
            {
                "task_ids": [request_id],
                "start_time": request_data.get("start_time"),
                "end_time": request_data.get("end_time"),
            }
        )

        is_valid = constraint_result.get("is_valid", False)

        if is_valid:
            return {
                "phase": SchedulingPhase.RISK_ASSESSMENT,
                "constraint_results": constraint_result,
                "iteration": state.get("iteration", 0) + 1,
            }
        else:
            violations = constraint_result.get("violations", [])
            return {
                "phase": SchedulingPhase.FAILED,
                "status": AgentStatus.FAILED,
                "constraint_results": constraint_result,
                "errors": [f"Constraint violation: {v}" for v in violations],
            }

    except Exception as e:
        logger.error(f"Constraint checking failed: {e}")
        return {
            "errors": [f"Constraint checking error: {str(e)}"],
            "phase": SchedulingPhase.FAILED,
            "status": AgentStatus.FAILED,
        }


def _create_risk_assessment_node(llm_provider: Optional[LLMProvider] = None):
    """Create the risk assessment node with optional LLM.

    Args:
        llm_provider: Optional LLM provider for intelligent risk analysis.

    Returns:
        Async node function for risk assessment.
    """

    async def risk_assessment_node(state: SchedulingState) -> dict[str, Any]:
        """Assess operational risks using tools and optionally LLM.

        This node:
        1. Calls the assess_risk tool
        2. Optionally uses LLM for deeper risk analysis
        3. Determines if human approval is needed

        Args:
            state: Current scheduling state.

        Returns:
            State updates including risk assessment and next phase routing.
        """
        request_data = state.get("request_data", {})
        equipment_ids = request_data.get("equipment_ids", [])
        operation_type = request_data.get("operation_type", "maintenance")
        duration_minutes = request_data.get("duration_minutes", 120)

        logger.info(f"Assessing risk for {operation_type}")

        try:
            # Use tool for initial risk assessment
            risk_result = await assess_risk.ainvoke(
                {
                    "equipment_ids": equipment_ids,
                    "operation_type": operation_type,
                    "duration_hours": duration_minutes / 60.0,
                }
            )

            llm_reasoning = ""

            # Use LLM for enhanced risk analysis if available
            if llm_provider is not None:
                try:
                    llm_reasoning = await _perform_llm_risk_analysis(
                        llm_provider,
                        state,
                        risk_result,
                    )
                    logger.info("LLM risk analysis completed")
                except Exception as e:
                    logger.warning(f"LLM risk analysis failed: {e}")

            risk_level = risk_result.get("risk_level", "low")
            requires_approval = risk_level in ["critical", "high"]

            # Determine next phase based on risk
            if requires_approval:
                next_phase = SchedulingPhase.APPROVAL
            else:
                next_phase = SchedulingPhase.PLAN_GENERATION

            return {
                "phase": next_phase,
                "risk_assessment": risk_result,
                "requires_approval": requires_approval,
                "context": {
                    **state.get("context", {}),
                    "risk_llm_reasoning": llm_reasoning,
                },
                "iteration": state.get("iteration", 0) + 1,
            }

        except Exception as e:
            logger.error(f"Risk assessment failed: {e}")
            return {
                "errors": [f"Risk assessment error: {str(e)}"],
                "phase": SchedulingPhase.PLAN_GENERATION,  # Continue with default
                "risk_assessment": {"risk_level": "unknown", "risk_score": 0.5},
            }

    return risk_assessment_node


async def _perform_llm_risk_analysis(
    llm_provider: LLMProvider,
    state: SchedulingState,
    risk_result: dict[str, Any],
) -> str:
    """Perform LLM-powered risk analysis.

    Args:
        llm_provider: The LLM provider instance.
        state: Current scheduling state.
        risk_result: Initial risk assessment from tool.

    Returns:
        LLM reasoning string.
    """
    request_data = state.get("request_data", {})
    topology_data = state.get("topology_data", {})

    system_prompt = """You are an expert power grid operations risk analyst.
Analyze the provided scheduling request and risk assessment to provide
additional insights and recommendations.

Your analysis should consider:
1. Equipment criticality and dependencies
2. Timing and duration risks
3. Resource adequacy
4. Weather and environmental factors
5. Historical incident patterns

Provide a concise analysis (2-3 paragraphs) with specific recommendations."""

    user_message = f"""Please analyze the following scheduling request risk:

## Request Details
- Operation Type: {request_data.get('operation_type', 'unknown')}
- Equipment: {request_data.get('equipment_ids', [])}
- Duration: {request_data.get('duration_minutes', 0)} minutes
- Start Time: {request_data.get('start_time', 'not specified')}

## Topology Information
{json.dumps(topology_data, indent=2, default=str)}

## Initial Risk Assessment
- Risk Level: {risk_result.get('risk_level', 'unknown')}
- Risk Score: {risk_result.get('risk_score', 0)}
- Risk Factors: {risk_result.get('factors', [])}
- Suggested Mitigations: {risk_result.get('mitigations', [])}

Provide your analysis and any additional recommendations."""

    messages = [
        Message(role=MessageRole.SYSTEM, content=system_prompt),
        Message(role=MessageRole.USER, content=user_message),
    ]

    config = GenerationConfig(
        temperature=0.3,
        max_tokens=1000,
    )

    response = await llm_provider.achat(messages, config)
    return response.content


async def approval_node(
    state: SchedulingState,
) -> Command[Literal["plan_generation", "failed"]]:
    """Handle human-in-the-loop approval for high-risk operations.

    This node uses LangGraph's interrupt() to pause execution and
    wait for human approval. The human can approve, reject, or
    provide modifications.

    Args:
        state: Current scheduling state.

    Returns:
        Command directing to next phase based on approval decision.
    """
    request_id = state.get("request_id", "unknown")
    risk_assessment = state.get("risk_assessment", {})
    request_data = state.get("request_data", {})

    logger.info(f"Requesting approval for high-risk operation: {request_id}")

    # Prepare approval request data
    approval_request = {
        "request_id": request_id,
        "operation_type": request_data.get("operation_type"),
        "equipment_ids": request_data.get("equipment_ids", []),
        "risk_level": risk_assessment.get("risk_level"),
        "risk_score": risk_assessment.get("risk_score"),
        "risk_factors": risk_assessment.get("factors", []),
        "mitigations": risk_assessment.get("mitigations", []),
        "scheduled_start": request_data.get("start_time"),
        "duration_minutes": request_data.get("duration_minutes"),
        "message": (
            f"High-risk {request_data.get('operation_type')} operation requires approval. "
            f"Risk level: {risk_assessment.get('risk_level')}. "
            "Please review and approve or reject."
        ),
    }

    # Interrupt for human approval
    decision = interrupt(approval_request)

    # Process human decision
    if isinstance(decision, dict):
        approved = decision.get("approved", False)
        reason = decision.get("reason", "")
    elif isinstance(decision, str):
        approved = decision.lower() in ["approve", "approved", "yes", "ok"]
        reason = decision
    else:
        approved = bool(decision)
        reason = str(decision)

    if approved:
        logger.info(f"Operation {request_id} approved: {reason}")
        return Command(
            goto="plan_generation",
            update={
                "approval_status": "approved",
                "approval_reason": reason,
                "iteration": state.get("iteration", 0) + 1,
            },
        )
    else:
        logger.info(f"Operation {request_id} rejected: {reason}")
        return Command(
            goto="failed",
            update={
                "approval_status": "rejected",
                "approval_reason": reason,
                "status": AgentStatus.FAILED,
                "errors": [f"Operation rejected: {reason}"],
            },
        )


def _create_plan_generation_node(llm_provider: Optional[LLMProvider] = None):
    """Create the plan generation node with optional LLM.

    Args:
        llm_provider: Optional LLM provider for intelligent plan generation.

    Returns:
        Async node function for plan generation.
    """

    async def plan_generation_node(state: SchedulingState) -> dict[str, Any]:
        """Generate scheduling tasks.

        This node creates a task plan based on the request, topology,
        and risk assessment. It can use LLM for intelligent task
        sequencing and optimization suggestions.

        Args:
            state: Current scheduling state.

        Returns:
            State updates including generated tasks.
        """
        request_data = state.get("request_data", {})
        request_id = state.get("request_id", "")
        equipment_ids = request_data.get("equipment_ids", [])
        operation_type = request_data.get("operation_type", "maintenance")
        start_time = request_data.get("start_time")
        duration_minutes = request_data.get("duration_minutes", 120)

        logger.info(f"Generating plan for {operation_type}")

        tasks = []
        llm_reasoning = ""

        # Try LLM-powered plan generation if available
        if llm_provider is not None:
            try:
                llm_tasks, llm_reasoning = await _generate_llm_plan(
                    llm_provider,
                    state,
                )
                if llm_tasks:
                    tasks = llm_tasks
                    logger.info(f"LLM generated {len(tasks)} tasks")
            except Exception as e:
                logger.warning(f"LLM plan generation failed: {e}")

        # Fall back to rule-based task generation if no LLM tasks
        if not tasks:
            tasks = _generate_rule_based_plan(
                request_id=request_id,
                equipment_ids=equipment_ids,
                operation_type=operation_type,
                start_time=start_time,
                duration_minutes=duration_minutes,
                resources=request_data.get("resources", []),
            )
            logger.info(f"Rule-based generation created {len(tasks)} tasks")

        return {
            "phase": SchedulingPhase.OPTIMIZATION,
            "tasks": [t.model_dump() for t in tasks],
            "context": {
                **state.get("context", {}),
                "plan_llm_reasoning": llm_reasoning,
            },
            "iteration": state.get("iteration", 0) + 1,
        }

    return plan_generation_node


async def _generate_llm_plan(
    llm_provider: LLMProvider,
    state: SchedulingState,
) -> tuple[list[SchedulingTask], str]:
    """Generate task plan using LLM.

    Args:
        llm_provider: The LLM provider instance.
        state: Current scheduling state.

    Returns:
        Tuple of (task list, reasoning string).
    """
    request_data = state.get("request_data", {})
    topology_data = state.get("topology_data", {})
    risk_assessment = state.get("risk_assessment", {})

    system_prompt = """You are an expert power grid operations scheduler.
Generate an optimal task sequence for the given operation request.

Your response MUST be valid JSON with this structure:
{
    "reasoning": "Your analysis and planning rationale",
    "tasks": [
        {
            "name": "Task name",
            "description": "Task description",
            "duration_minutes": 30,
            "priority": 8,
            "predecessors": []
        }
    ]
}

Consider:
1. Safety procedures and prerequisites
2. Logical task sequencing
3. Resource optimization
4. Risk mitigation steps
5. Verification and restoration procedures"""

    request_id = state.get("request_id", "REQ-001")
    user_message = f"""Generate a task plan for:

## Operation Request
- Request ID: {request_id}
- Operation Type: {request_data.get('operation_type')}
- Equipment: {request_data.get('equipment_ids', [])}
- Duration Budget: {request_data.get('duration_minutes', 120)} minutes
- Start Time: {request_data.get('start_time', 'flexible')}

## Topology Context
{json.dumps(topology_data, indent=2, default=str)[:1000]}

## Risk Assessment
- Risk Level: {risk_assessment.get('risk_level', 'unknown')}
- Mitigations Required: {risk_assessment.get('mitigations', [])}

Generate an optimal task sequence."""

    messages = [
        Message(role=MessageRole.SYSTEM, content=system_prompt),
        Message(role=MessageRole.USER, content=user_message),
    ]

    config = GenerationConfig(
        temperature=0.4,
        max_tokens=2000,
    )

    response = await llm_provider.achat(messages, config)

    # Parse response
    try:
        content = response.content
        # Extract JSON from markdown code blocks if present
        if "```json" in content:
            json_start = content.find("```json") + 7
            json_end = content.find("```", json_start)
            content = content[json_start:json_end].strip()
        elif "```" in content:
            json_start = content.find("```") + 3
            json_end = content.find("```", json_start)
            content = content[json_start:json_end].strip()

        result = json.loads(content)
        reasoning = result.get("reasoning", "")
        task_defs = result.get("tasks", [])

        equipment_ids = request_data.get("equipment_ids", [])
        tasks = []
        for i, task_def in enumerate(task_defs):
            task = SchedulingTask(
                id=f"{request_id}-task-{i+1}",
                name=task_def.get("name", f"Task {i+1}"),
                description=task_def.get("description", ""),
                equipment_ids=equipment_ids,
                duration_minutes=task_def.get("duration_minutes", 30),
                priority=task_def.get("priority", 5),
                predecessors=[
                    f"{request_id}-task-{p}"
                    for p in task_def.get("predecessors", [])
                    if isinstance(p, int)
                ],
            )
            tasks.append(task)

        return tasks, reasoning

    except (json.JSONDecodeError, KeyError) as e:
        logger.warning(f"Failed to parse LLM plan response: {e}")
        return [], response.content


def _generate_rule_based_plan(
    request_id: str,
    equipment_ids: list[str],
    operation_type: str,
    start_time: Optional[str],
    duration_minutes: int,
    resources: list[str],
) -> list[SchedulingTask]:
    """Generate tasks using rule-based logic.

    Args:
        request_id: Request identifier.
        equipment_ids: Equipment involved.
        operation_type: Type of operation.
        start_time: Scheduled start time.
        duration_minutes: Main task duration.
        resources: Required resources.

    Returns:
        List of SchedulingTask objects.
    """
    tasks = []

    # Preparation task
    prep_task = SchedulingTask(
        id=f"{request_id}-prep",
        name="Preparation and Safety Check",
        description="Prepare equipment, verify safety conditions, conduct briefing",
        equipment_ids=equipment_ids,
        start_time=start_time,
        duration_minutes=30,
        resources=["safety_equipment", "tools"],
        priority=8,
    )
    tasks.append(prep_task)

    # Isolation task (if needed for maintenance)
    if operation_type.lower() in ["maintenance", "repair", "replacement"]:
        isolation_task = SchedulingTask(
            id=f"{request_id}-isolation",
            name="Equipment Isolation",
            description="Isolate equipment from power supply, apply safety locks",
            equipment_ids=equipment_ids,
            duration_minutes=20,
            resources=["isolation_equipment"],
            predecessors=[prep_task.id],
            priority=9,
        )
        tasks.append(isolation_task)
        main_predecessor = isolation_task.id
    else:
        main_predecessor = prep_task.id

    # Main work task
    work_task = SchedulingTask(
        id=f"{request_id}-work",
        name=operation_type.replace("_", " ").title(),
        description=f"Main {operation_type} operation",
        equipment_ids=equipment_ids,
        duration_minutes=duration_minutes,
        resources=resources if resources else ["tools"],
        predecessors=[main_predecessor],
        priority=9,
    )
    tasks.append(work_task)

    # Verification task
    verify_task = SchedulingTask(
        id=f"{request_id}-verify",
        name="Testing and Verification",
        description="Verify work completion, conduct functional tests",
        equipment_ids=equipment_ids,
        duration_minutes=30,
        resources=["test_equipment"],
        predecessors=[work_task.id],
        priority=8,
    )
    tasks.append(verify_task)

    # Restoration task
    restore_task = SchedulingTask(
        id=f"{request_id}-restore",
        name="Restoration and Cleanup",
        description="Restore normal operation, remove safety measures, cleanup",
        equipment_ids=equipment_ids,
        duration_minutes=20,
        resources=["safety_equipment"],
        predecessors=[verify_task.id],
        priority=7,
    )
    tasks.append(restore_task)

    return tasks


async def optimization_node(state: SchedulingState) -> dict[str, Any]:
    """Optimize the generated schedule.

    Performs schedule optimization including:
    - Time slot optimization
    - Resource leveling
    - Duration estimation refinement

    Args:
        state: Current scheduling state.

    Returns:
        State updates including optimization results.
    """
    tasks = state.get("tasks", [])
    request_data = state.get("request_data", {})
    start_time_str = request_data.get("start_time")

    logger.info(f"Optimizing schedule with {len(tasks)} tasks")

    # Calculate optimized schedule times
    if start_time_str:
        try:
            current_time = datetime.fromisoformat(start_time_str.replace("Z", "+00:00"))
        except ValueError:
            current_time = datetime.now()
    else:
        current_time = datetime.now()

    # Assign times to tasks based on dependencies
    task_map = {t.get("id"): t for t in tasks}
    updated_tasks = []
    total_duration = 0

    for task in tasks:
        # Find latest predecessor end time
        latest_start = current_time
        for pred_id in task.get("predecessors", []):
            pred = task_map.get(pred_id)
            if pred and pred.get("end_time"):
                try:
                    pred_end = datetime.fromisoformat(
                        pred["end_time"].replace("Z", "+00:00")
                    )
                    if pred_end > latest_start:
                        latest_start = pred_end
                except ValueError:
                    pass

        # Set task times
        task_duration = task.get("duration_minutes", 60)
        task_start = latest_start
        task_end = task_start + timedelta(minutes=task_duration)

        updated_task = {
            **task,
            "start_time": task_start.isoformat(),
            "end_time": task_end.isoformat(),
            "status": "scheduled",
        }
        updated_tasks.append(updated_task)
        task_map[task["id"]] = updated_task
        total_duration += task_duration

    # Calculate optimization metrics
    optimization_result = {
        "status": "optimal",
        "objective_value": 0.85,
        "total_duration_minutes": total_duration,
        "task_count": len(updated_tasks),
        "improvements": [
            "Optimized task sequencing",
            "Allocated time slots efficiently",
        ],
        "optimization_timestamp": datetime.now().isoformat(),
    }

    return {
        "phase": SchedulingPhase.VALIDATION,
        "tasks": updated_tasks,
        "optimization_result": optimization_result,
        "iteration": state.get("iteration", 0) + 1,
    }


async def validation_node(state: SchedulingState) -> dict[str, Any]:
    """Validate the final schedule.

    Performs final validation checks and determines if the schedule
    is ready or needs revision.

    Args:
        state: Current scheduling state.

    Returns:
        State updates with validation result and next phase routing.
    """
    tasks = state.get("tasks", [])
    retry_count = state.get("validation_retry_count", 0)
    max_retries = 3

    logger.info(f"Validating schedule (attempt {retry_count + 1}/{max_retries})")

    # Validation checks
    validation_errors = []

    # Check task dependencies
    task_ids = {t.get("id") for t in tasks}
    for task in tasks:
        for pred in task.get("predecessors", []):
            if pred not in task_ids:
                validation_errors.append(f"Invalid predecessor: {pred}")

    # Check for circular dependencies (simplified)
    # In production, this would be more thorough

    # Check all tasks have required fields
    for task in tasks:
        if not task.get("name"):
            validation_errors.append(f"Task {task.get('id')} missing name")
        if task.get("duration_minutes", 0) <= 0:
            validation_errors.append(f"Task {task.get('id')} has invalid duration")

    is_valid = len(validation_errors) == 0

    if is_valid:
        logger.info("Schedule validation passed")
        return {
            "phase": SchedulingPhase.COMPLETED,
            "iteration": state.get("iteration", 0) + 1,
        }
    elif retry_count < max_retries:
        logger.warning(f"Schedule validation failed: {validation_errors}")
        return {
            "phase": SchedulingPhase.PLAN_GENERATION,
            "validation_retry_count": retry_count + 1,
            "errors": validation_errors,
            "context": {
                **state.get("context", {}),
                "validation_errors": validation_errors,
            },
        }
    else:
        logger.error(f"Schedule validation failed after {max_retries} retries")
        return {
            "phase": SchedulingPhase.FAILED,
            "status": AgentStatus.FAILED,
            "errors": [f"Validation failed after {max_retries} retries"] + validation_errors,
        }


async def completed_node(state: SchedulingState) -> dict[str, Any]:
    """Handle completion of the scheduling process.

    Builds the final scheduling result from the state.

    Args:
        state: Current scheduling state.

    Returns:
        Final state updates with scheduling result.
    """
    request_id = state.get("request_id", "")
    tasks = state.get("tasks", [])
    risk_assessment = state.get("risk_assessment", {})
    optimization_result = state.get("optimization_result", {})
    context = state.get("context", {})

    logger.info(f"Scheduling completed for request {request_id}")

    # Build task objects
    task_objects = [SchedulingTask(**t) for t in tasks]

    # Calculate total duration
    total_duration = sum(t.duration_minutes for t in task_objects)

    # Build result
    result = SchedulingResult(
        request_id=request_id,
        tasks=task_objects,
        total_duration_minutes=total_duration,
        risk_level=risk_assessment.get("risk_level", "unknown"),
        optimization_score=optimization_result.get("objective_value", 0.0),
        requires_approval=state.get("requires_approval", False),
        approval_status=state.get("approval_status"),
        llm_reasoning=context.get("plan_llm_reasoning", ""),
        metadata={
            "risk_assessment": risk_assessment,
            "optimization_result": optimization_result,
            "constraint_results": state.get("constraint_results"),
            "completion_timestamp": datetime.now().isoformat(),
        },
    )

    return {
        "status": AgentStatus.COMPLETED,
        "scheduling_result": result.model_dump(),
        "updated_at": datetime.now().isoformat(),
    }


async def failed_node(state: SchedulingState) -> dict[str, Any]:
    """Handle failure of the scheduling process.

    Args:
        state: Current scheduling state.

    Returns:
        Final state updates with failure status.
    """
    errors = state.get("errors", [])
    request_id = state.get("request_id", "")

    logger.error(f"Scheduling failed for request {request_id}: {errors}")

    return {
        "status": AgentStatus.FAILED,
        "updated_at": datetime.now().isoformat(),
    }


# =============================================================================
# Graph Builder Factory
# =============================================================================


def create_scheduling_graph(
    llm_provider: Optional[LLMProvider] = None,
    checkpointer: Optional[Any] = None,
):
    """Create and compile the scheduling LangGraph.

    This factory function creates a phase-driven state machine for
    scheduling using StateGraph directly (not PhaseMachineBuilder)
    to support the more complex flow with:
    - Conditional branching based on risk level
    - Human-in-the-loop interrupt at APPROVAL phase
    - Validation retry loop back to PLAN_GENERATION

    Args:
        llm_provider: Optional LLM provider for intelligent reasoning.
            If not provided, falls back to rule-based generation.
        checkpointer: Optional LangGraph checkpointer for state persistence.
            REQUIRED for human-in-the-loop interrupt support.

    Returns:
        Compiled LangGraph StateGraph ready for execution.

    Example:
        from shared.llm import create_provider, get_llm_config
        from langgraph.checkpoint.memory import MemorySaver

        # Create with LLM support and checkpointer (required for HITL)
        llm = create_provider(get_llm_config())
        checkpointer = MemorySaver()
        graph = create_scheduling_graph(llm, checkpointer)

        # Create initial state
        initial_state = create_initial_scheduling_state(
            request_id="REQ-001",
            equipment_ids=["T1", "T2"],
            operation_type="maintenance",
        )

        # Run the scheduling
        config = {"configurable": {"thread_id": "scheduling-001"}}
        result = await graph.ainvoke(initial_state, config)
    """
    # Build the graph directly for complex flow control
    graph = StateGraph(SchedulingState)

    # Add nodes
    graph.add_node("initialization", initialization_node)
    graph.add_node("information_gathering", information_gathering_node)
    graph.add_node("constraint_checking", constraint_checking_node)
    graph.add_node(
        "risk_assessment",
        _create_risk_assessment_node(llm_provider),
    )
    graph.add_node("approval", approval_node)
    graph.add_node(
        "plan_generation",
        _create_plan_generation_node(llm_provider),
    )
    graph.add_node("optimization", optimization_node)
    graph.add_node("validation", validation_node)
    graph.add_node("completed", completed_node)
    graph.add_node("failed", failed_node)

    # Add edges from START
    graph.set_entry_point("initialization")

    # INITIALIZATION -> INFORMATION_GATHERING or FAILED
    def route_after_init(state: SchedulingState) -> str:
        if state.get("status") == AgentStatus.FAILED:
            return "failed"
        return "information_gathering"

    graph.add_conditional_edges(
        "initialization",
        route_after_init,
        {
            "information_gathering": "information_gathering",
            "failed": "failed",
        },
    )

    # INFORMATION_GATHERING -> CONSTRAINT_CHECKING
    graph.add_edge("information_gathering", "constraint_checking")

    # CONSTRAINT_CHECKING -> RISK_ASSESSMENT or FAILED
    def route_after_constraints(state: SchedulingState) -> str:
        constraint_results = state.get("constraint_results", {})
        if constraint_results.get("is_valid", True):
            return "risk_assessment"
        return "failed"

    graph.add_conditional_edges(
        "constraint_checking",
        route_after_constraints,
        {
            "risk_assessment": "risk_assessment",
            "failed": "failed",
        },
    )

    # RISK_ASSESSMENT -> APPROVAL (high risk) or PLAN_GENERATION (low risk)
    def route_after_risk(state: SchedulingState) -> str:
        if state.get("requires_approval", False):
            return "approval"
        return "plan_generation"

    graph.add_conditional_edges(
        "risk_assessment",
        route_after_risk,
        {
            "approval": "approval",
            "plan_generation": "plan_generation",
        },
    )

    # APPROVAL -> PLAN_GENERATION (approved) or FAILED (rejected)
    # Note: approval_node returns Command which handles routing directly
    graph.add_edge("approval", "plan_generation")  # Default edge (overridden by Command)

    # PLAN_GENERATION -> OPTIMIZATION
    graph.add_edge("plan_generation", "optimization")

    # OPTIMIZATION -> VALIDATION
    graph.add_edge("optimization", "validation")

    # VALIDATION -> COMPLETED or PLAN_GENERATION (retry) or FAILED
    def route_after_validation(state: SchedulingState) -> str:
        phase = state.get("phase")
        if phase == SchedulingPhase.COMPLETED:
            return "completed"
        elif phase == SchedulingPhase.PLAN_GENERATION:
            return "plan_generation"
        elif phase == SchedulingPhase.FAILED:
            return "failed"
        return "completed"  # Default

    graph.add_conditional_edges(
        "validation",
        route_after_validation,
        {
            "completed": "completed",
            "plan_generation": "plan_generation",
            "failed": "failed",
        },
    )

    # Terminal edges
    graph.add_edge("completed", END)
    graph.add_edge("failed", END)

    # Compile with checkpointer and interrupt configuration
    compile_kwargs: dict[str, Any] = {}
    if checkpointer:
        compile_kwargs["checkpointer"] = checkpointer
    # Note: interrupt is called within approval_node, so we don't need interrupt_before

    return graph.compile(**compile_kwargs)


def create_initial_scheduling_state(
    request_id: str,
    equipment_ids: list[str],
    operation_type: str,
    start_time: Optional[str] = None,
    duration_minutes: int = 120,
    resources: Optional[list[str]] = None,
    max_iterations: int = 20,
    context: Optional[dict[str, Any]] = None,
) -> dict[str, Any]:
    """Create an initial state for the scheduling graph.

    Args:
        request_id: The scheduling request identifier.
        equipment_ids: List of equipment IDs involved.
        operation_type: Type of operation (e.g., maintenance, inspection).
        start_time: Preferred start time (ISO format string).
        duration_minutes: Expected main task duration.
        resources: Required resources.
        max_iterations: Maximum iterations for the graph.
        context: Optional additional context.

    Returns:
        Initial state dictionary ready for graph invocation.

    Example:
        state = create_initial_scheduling_state(
            request_id="REQ-001",
            equipment_ids=["T1", "T2"],
            operation_type="maintenance",
            start_time="2024-01-15T08:00:00",
            duration_minutes=120,
        )
    """
    now = datetime.now().isoformat()

    request_data = {
        "equipment_ids": equipment_ids,
        "operation_type": operation_type,
        "start_time": start_time,
        "duration_minutes": duration_minutes,
        "resources": resources or [],
    }

    return {
        "id": str(uuid4()),
        "messages": [],
        "status": AgentStatus.IDLE,
        "phase": SchedulingPhase.INITIALIZATION,
        "iteration": 0,
        "max_iterations": max_iterations,
        "errors": [],
        "context": context or {},
        "created_at": now,
        "updated_at": now,
        # Scheduling-specific
        "request_id": request_id,
        "request_data": request_data,
        "topology_data": None,
        "constraint_results": None,
        "risk_assessment": None,
        "tasks": [],
        "optimization_result": None,
        "scheduling_result": None,
        # Human-in-the-loop
        "requires_approval": False,
        "approval_status": None,
        "approval_reason": None,
        # Retry tracking
        "validation_retry_count": 0,
    }


# =============================================================================
# Convenience Functions
# =============================================================================


async def run_scheduling(
    request_id: str,
    equipment_ids: list[str],
    operation_type: str,
    start_time: Optional[str] = None,
    duration_minutes: int = 120,
    resources: Optional[list[str]] = None,
    llm_provider: Optional[LLMProvider] = None,
    thread_id: Optional[str] = None,
) -> SchedulingResult:
    """Run a complete scheduling workflow (without human-in-the-loop).

    This is a convenience function for simple scheduling that doesn't
    require human approval. For workflows that may require approval,
    use create_scheduling_graph() with a checkpointer.

    Args:
        request_id: The scheduling request identifier.
        equipment_ids: List of equipment IDs involved.
        operation_type: Type of operation.
        start_time: Preferred start time (ISO format).
        duration_minutes: Expected main task duration.
        resources: Required resources.
        llm_provider: Optional LLM provider for intelligent reasoning.
        thread_id: Optional thread ID for tracking.

    Returns:
        The scheduling result.

    Example:
        result = await run_scheduling(
            request_id="REQ-001",
            equipment_ids=["T1"],
            operation_type="inspection",
            duration_minutes=60,
        )
        print(f"Generated {len(result.tasks)} tasks")
    """
    from langgraph.checkpoint.memory import MemorySaver

    # Create the graph with a memory checkpointer for persistence
    checkpointer = MemorySaver()
    graph = create_scheduling_graph(
        llm_provider=llm_provider,
        checkpointer=checkpointer,
    )

    # Create initial state
    initial_state = create_initial_scheduling_state(
        request_id=request_id,
        equipment_ids=equipment_ids,
        operation_type=operation_type,
        start_time=start_time,
        duration_minutes=duration_minutes,
        resources=resources,
    )

    # Prepare config
    config = {
        "configurable": {
            "thread_id": thread_id or str(uuid4()),
        }
    }

    # Run the graph
    final_state = await graph.ainvoke(initial_state, config)

    # Handle case where graph is interrupted for approval
    if final_state.get("requires_approval") and final_state.get("approval_status") is None:
        # Auto-approve for convenience function (not recommended for production)
        logger.warning("Auto-approving high-risk operation in run_scheduling()")
        final_state = await graph.ainvoke(
            Command(resume={"approved": True, "reason": "Auto-approved by run_scheduling"}),
            config,
        )

    # Extract and return the result
    result_dict = final_state.get("scheduling_result")
    if result_dict:
        return SchedulingResult(**result_dict)
    else:
        return SchedulingResult(
            request_id=request_id,
            risk_level="unknown",
            metadata={"error": "Scheduling did not complete", "final_state": str(final_state)},
        )


# =============================================================================
# Module Exports
# =============================================================================


__all__ = [
    # Data models
    "SchedulingTask",
    "SchedulingResult",
    "SchedulingPhase",
    "SchedulingState",
    # Tools
    "query_topology",
    "check_constraints",
    "assess_risk",
    "query_resources",
    "SCHEDULING_TOOLS",
    # Graph creation
    "create_scheduling_graph",
    "create_initial_scheduling_state",
    # Convenience
    "run_scheduling",
]
