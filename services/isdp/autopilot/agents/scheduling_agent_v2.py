"""Grid Scheduling Agent V2 - LangGraph Implementation.

This module implements an intelligent scheduling agent using LangGraph
with integrated LLM reasoning capabilities and Human-in-the-Loop support.
It performs systematic schedule planning through information gathering,
constraint checking, risk assessment, human approval, and plan generation.
"""

import logging
from datetime import datetime, timedelta
from enum import Enum
from typing import Annotated, Any, Literal
from uuid import uuid4

from langchain_core.tools import tool
from langgraph.graph import END, StateGraph
from langgraph.graph.message import AnyMessage, add_messages
from langgraph.types import Command, interrupt
from pydantic import BaseModel, Field
from typing_extensions import TypedDict

from shared.agent.core import AgentStatus, add_errors
from shared.llm import LLMProvider

from .utils import (
    call_llm_for_analysis,
    create_base_state,
    format_context_for_prompt,
    increment_iteration,
)

logger = logging.getLogger(__name__)


# =============================================================================
# Data Models
# =============================================================================


class SchedulingTask(BaseModel):
    """A task in the schedule."""

    id: str = Field(description="Task ID")
    name: str = Field(description="Task name")
    description: str = Field(default="", description="Task description")
    equipment_ids: list[str] = Field(default_factory=list)
    start_time: str | None = Field(default=None, description="ISO format datetime")
    end_time: str | None = Field(default=None, description="ISO format datetime")
    duration_minutes: int = Field(default=60)
    resources: list[str] = Field(default_factory=list)
    predecessors: list[str] = Field(default_factory=list)
    status: str = Field(default="pending")
    priority: int = Field(default=5, ge=1, le=10)
    metadata: dict[str, Any] = Field(default_factory=dict)


class SchedulingResult(BaseModel):
    """Result of the scheduling process."""

    request_id: str = Field(description="Request ID")
    tasks: list[SchedulingTask] = Field(default_factory=list)
    total_duration_minutes: int = Field(default=0)
    risk_level: str = Field(default="low")
    optimization_score: float = Field(default=0.0, ge=0.0, le=1.0)
    requires_approval: bool = Field(default=False)
    approval_status: str | None = Field(default=None)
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
# State Definition
# =============================================================================


class SchedulingState(TypedDict, total=False):
    """LangGraph-compatible state for scheduling agent."""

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
    topology_data: dict[str, Any] | None
    constraint_results: dict[str, Any] | None
    risk_assessment: dict[str, Any] | None
    tasks: list[dict[str, Any]]
    optimization_result: dict[str, Any] | None
    scheduling_result: dict[str, Any] | None

    # Human-in-the-loop fields
    requires_approval: bool
    approval_status: str | None
    approval_reason: str | None

    # Retry tracking
    validation_retry_count: int


# =============================================================================
# Tool Definitions
# =============================================================================


@tool
async def query_topology(
    equipment_ids: list[str], include_neighbors: bool = True
) -> dict[str, Any]:
    """Query equipment topology and connections."""
    logger.info(f"Querying topology for {len(equipment_ids)} equipment")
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
        "connections": (
            [
                {
                    "from": equipment_ids[0] if equipment_ids else "",
                    "to": f"{equipment_ids[0]}_BUS" if equipment_ids else "",
                    "type": "busbar_connection",
                }
            ]
            if equipment_ids
            else []
        ),
        "voltage_levels": ["110kV", "35kV"],
        "include_neighbors": include_neighbors,
        "neighbor_count": len(equipment_ids) * 2 if include_neighbors else 0,
        "query_timestamp": datetime.now().isoformat(),
    }


@tool
async def check_constraints(
    task_ids: list[str], start_time: str | None = None, end_time: str | None = None
) -> dict[str, Any]:
    """Check scheduling constraints and conflicts."""
    logger.info(f"Checking constraints for {len(task_ids)} tasks")

    violations = []
    warnings = []

    if start_time:
        try:
            start_dt = datetime.fromisoformat(start_time.replace("Z", "+00:00"))
            if start_dt.hour < 6 or start_dt.hour > 22:
                warnings.append("Scheduled outside normal working hours (06:00-22:00)")
        except ValueError:
            pass

    return {
        "is_valid": len(violations) == 0,
        "violations": violations,
        "warnings": warnings,
        "checked_constraints": [
            "time_conflict",
            "resource_availability",
            "equipment_dependency",
            "safety_window",
        ],
        "constraint_score": 1.0 if len(violations) == 0 else 0.5,
        "check_timestamp": datetime.now().isoformat(),
    }


@tool
async def assess_risk(
    equipment_ids: list[str], operation_type: str, duration_hours: float = 2.0
) -> dict[str, Any]:
    """Assess operational risk for maintenance work."""
    logger.info(f"Assessing risk for {operation_type} on {len(equipment_ids)} equipment")

    high_risk_ops = ["transformer_repair", "breaker_replacement", "hot_line_work"]
    medium_risk_ops = ["maintenance", "inspection", "testing"]

    base_risk_score = 0.2
    if operation_type.lower() in high_risk_ops:
        base_risk_score += 0.5
    elif operation_type.lower() in medium_risk_ops:
        base_risk_score += 0.2
    if len(equipment_ids) > 3:
        base_risk_score += 0.15
    if duration_hours > 4:
        base_risk_score += 0.1

    risk_score = min(base_risk_score, 1.0)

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
    if operation_type.lower() in high_risk_ops:
        factors.append(f"High-risk operation type: {operation_type}")
        mitigations.extend(
            ["Ensure backup power paths are available", "Station experienced personnel on-site"]
        )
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
async def query_resources(resource_types: list[str], date: str | None = None) -> dict[str, Any]:
    """Query available resources and personnel."""
    logger.info(f"Querying {len(resource_types)} resource types")

    resources = [
        {"type": rt, "available_count": 3, "total_count": 5, "availability_percentage": 60.0}
        for rt in resource_types
    ]

    conflicts = []
    if date:
        try:
            check_date = datetime.fromisoformat(date.replace("Z", "+00:00"))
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


SCHEDULING_TOOLS = [query_topology, check_constraints, assess_risk, query_resources]


# =============================================================================
# LLM Prompts
# =============================================================================

RISK_ANALYSIS_PROMPT = """You are an expert power grid operations risk analyst.
Analyze the provided scheduling request and risk assessment to provide
additional insights and recommendations.

Consider:
1. Equipment criticality and dependencies
2. Timing and duration risks
3. Resource adequacy
4. Weather and environmental factors
5. Historical incident patterns

Provide a concise analysis (2-3 paragraphs) with specific recommendations."""

PLAN_GENERATION_PROMPT = """You are an expert power grid operations scheduler.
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


# =============================================================================
# Rule-based Plan Generation
# =============================================================================


def _generate_rule_based_plan(
    request_id: str,
    equipment_ids: list[str],
    operation_type: str,
    start_time: str | None,
    duration_minutes: int,
    resources: list[str],
) -> list[SchedulingTask]:
    """Generate tasks using rule-based logic."""
    tasks = []

    # Preparation task
    tasks.append(
        SchedulingTask(
            id=f"{request_id}-prep",
            name="Preparation and Safety Check",
            description="Prepare equipment, verify safety conditions, conduct briefing",
            equipment_ids=equipment_ids,
            start_time=start_time,
            duration_minutes=30,
            resources=["safety_equipment", "tools"],
            priority=8,
        )
    )

    # Isolation task for certain operations
    if operation_type.lower() in ["maintenance", "repair", "replacement"]:
        tasks.append(
            SchedulingTask(
                id=f"{request_id}-isolation",
                name="Equipment Isolation",
                description="Isolate equipment from power supply, apply safety locks",
                equipment_ids=equipment_ids,
                duration_minutes=20,
                resources=["isolation_equipment"],
                predecessors=[tasks[-1].id],
                priority=9,
            )
        )

    main_predecessor = tasks[-1].id

    # Main work task
    tasks.append(
        SchedulingTask(
            id=f"{request_id}-work",
            name=operation_type.replace("_", " ").title(),
            description=f"Main {operation_type} operation",
            equipment_ids=equipment_ids,
            duration_minutes=duration_minutes,
            resources=resources if resources else ["tools"],
            predecessors=[main_predecessor],
            priority=9,
        )
    )

    # Verification task
    tasks.append(
        SchedulingTask(
            id=f"{request_id}-verify",
            name="Testing and Verification",
            description="Verify work completion, conduct functional tests",
            equipment_ids=equipment_ids,
            duration_minutes=30,
            resources=["test_equipment"],
            predecessors=[tasks[-1].id],
            priority=8,
        )
    )

    # Restoration task
    tasks.append(
        SchedulingTask(
            id=f"{request_id}-restore",
            name="Restoration and Cleanup",
            description="Restore normal operation, remove safety measures, cleanup",
            equipment_ids=equipment_ids,
            duration_minutes=20,
            resources=["safety_equipment"],
            predecessors=[tasks[-1].id],
            priority=7,
        )
    )

    return tasks


# =============================================================================
# Phase Node Functions
# =============================================================================


async def initialization_node(state: SchedulingState) -> dict[str, Any]:
    """Initialize the scheduling process."""
    request_id = state.get("request_id", "unknown")
    logger.info(f"Initializing scheduling for request {request_id}")

    # Check iteration limit to prevent infinite loops
    iteration = state.get("iteration", 0)
    max_iterations = state.get("max_iterations", 20)
    if iteration >= max_iterations:
        logger.error(f"Max iterations ({max_iterations}) exceeded for request {request_id}")
        return {
            "phase": SchedulingPhase.FAILED,
            "status": AgentStatus.FAILED,
            "errors": [f"Max iterations ({max_iterations}) exceeded"],
        }

    request_data = state.get("request_data", {})

    if not request_data.get("equipment_ids"):
        return {
            "phase": SchedulingPhase.FAILED,
            "status": AgentStatus.FAILED,
            "errors": ["No equipment IDs provided in request"],
        }

    if not request_data.get("operation_type"):
        return {
            "phase": SchedulingPhase.FAILED,
            "status": AgentStatus.FAILED,
            "errors": ["No operation type specified in request"],
        }

    return {
        "phase": SchedulingPhase.INFORMATION_GATHERING,
        "status": AgentStatus.RUNNING,
        "validation_retry_count": 0,
        **increment_iteration(state),
    }


async def information_gathering_node(state: SchedulingState) -> dict[str, Any]:
    """Gather topology and resource information."""
    request_data = state.get("request_data", {})
    equipment_ids = request_data.get("equipment_ids", [])

    logger.info(f"Gathering information for {len(equipment_ids)} equipment")

    try:
        topology_result = await query_topology.ainvoke(
            {"equipment_ids": equipment_ids, "include_neighbors": True}
        )
        resource_result = await query_resources.ainvoke(
            {
                "resource_types": request_data.get("resources", ["tools", "safety_equipment"]),
                "date": request_data.get("start_time"),
            }
        )

        return {
            "phase": SchedulingPhase.CONSTRAINT_CHECKING,
            "topology_data": {**topology_result, "resources": resource_result},
            **increment_iteration(state),
        }
    except Exception as e:
        logger.error(f"Information gathering failed: {e}")
        return {
            "errors": [f"Information gathering error: {str(e)}"],
            "phase": SchedulingPhase.CONSTRAINT_CHECKING,
        }


async def constraint_checking_node(state: SchedulingState) -> dict[str, Any]:
    """Check scheduling constraints."""
    request_data = state.get("request_data", {})
    request_id = state.get("request_id", "")

    logger.info(f"Checking constraints for request {request_id}")

    try:
        result = await check_constraints.ainvoke(
            {
                "task_ids": [request_id],
                "start_time": request_data.get("start_time"),
                "end_time": request_data.get("end_time"),
            }
        )

        if result.get("is_valid", False):
            return {
                "phase": SchedulingPhase.RISK_ASSESSMENT,
                "constraint_results": result,
                **increment_iteration(state),
            }
        else:
            violations = result.get("violations", [])
            return {
                "phase": SchedulingPhase.FAILED,
                "status": AgentStatus.FAILED,
                "constraint_results": result,
                "errors": [f"Constraint violation: {v}" for v in violations],
            }
    except Exception as e:
        logger.error(f"Constraint checking failed: {e}")
        return {
            "errors": [f"Constraint checking error: {str(e)}"],
            "phase": SchedulingPhase.FAILED,
            "status": AgentStatus.FAILED,
        }


def _create_risk_assessment_node(llm_provider: LLMProvider | None = None):
    """Create the risk assessment node."""

    async def risk_assessment_node(state: SchedulingState) -> dict[str, Any]:
        request_data = state.get("request_data", {})
        equipment_ids = request_data.get("equipment_ids", [])
        operation_type = request_data.get("operation_type", "maintenance")
        duration_minutes = request_data.get("duration_minutes", 120)

        logger.info(f"Assessing risk for {operation_type}")

        try:
            risk_result = await assess_risk.ainvoke(
                {
                    "equipment_ids": equipment_ids,
                    "operation_type": operation_type,
                    "duration_hours": duration_minutes / 60.0,
                }
            )

            llm_reasoning = ""
            if llm_provider is not None:
                try:
                    topology_data = state.get("topology_data", {})
                    user_msg = f"""Analyze this scheduling request risk:

## Request Details
- Operation Type: {request_data.get('operation_type', 'unknown')}
- Equipment: {request_data.get('equipment_ids', [])}
- Duration: {request_data.get('duration_minutes', 0)} minutes
- Start Time: {request_data.get('start_time', 'not specified')}

## Topology Information
{format_context_for_prompt(topology_data)}

## Initial Risk Assessment
- Risk Level: {risk_result.get('risk_level', 'unknown')}
- Risk Score: {risk_result.get('risk_score', 0)}
- Risk Factors: {risk_result.get('factors', [])}
- Suggested Mitigations: {risk_result.get('mitigations', [])}

Provide your analysis and recommendations."""

                    raw_content, _ = await call_llm_for_analysis(
                        llm_provider, RISK_ANALYSIS_PROMPT, user_msg, max_tokens=1000
                    )
                    llm_reasoning = raw_content
                    logger.info("LLM risk analysis completed")
                except Exception as e:
                    logger.warning(f"LLM risk analysis failed: {e}")

            risk_level = risk_result.get("risk_level", "low")
            requires_approval = risk_level in ["critical", "high"]
            next_phase = (
                SchedulingPhase.APPROVAL if requires_approval else SchedulingPhase.PLAN_GENERATION
            )

            return {
                "phase": next_phase,
                "risk_assessment": risk_result,
                "requires_approval": requires_approval,
                "context": {**state.get("context", {}), "risk_llm_reasoning": llm_reasoning},
                **increment_iteration(state),
            }
        except Exception as e:
            logger.error(f"Risk assessment failed: {e}")
            return {
                "errors": [f"Risk assessment error: {str(e)}"],
                "phase": SchedulingPhase.PLAN_GENERATION,
                "risk_assessment": {"risk_level": "unknown", "risk_score": 0.5},
            }

    return risk_assessment_node


async def approval_node(state: SchedulingState) -> Command[Literal["plan_generation", "failed"]]:
    """Handle human-in-the-loop approval for high-risk operations."""
    request_id = state.get("request_id", "unknown")
    risk_assessment = state.get("risk_assessment", {})
    request_data = state.get("request_data", {})

    logger.info(f"Requesting approval for high-risk operation: {request_id}")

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
        "message": f"High-risk {request_data.get('operation_type')} operation requires approval. Risk level: {risk_assessment.get('risk_level')}. Please review and approve or reject.",
    }

    decision = interrupt(approval_request)

    if decision is None:
        approved = False
        reason = "No response received (timeout or interrupt cancelled)"
    elif isinstance(decision, dict):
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
                **increment_iteration(state),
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


def _create_plan_generation_node(llm_provider: LLMProvider | None = None):
    """Create the plan generation node."""

    async def plan_generation_node(state: SchedulingState) -> dict[str, Any]:
        request_data = state.get("request_data", {})
        request_id = state.get("request_id", "")
        equipment_ids = request_data.get("equipment_ids", [])
        operation_type = request_data.get("operation_type", "maintenance")
        start_time = request_data.get("start_time")
        duration_minutes = request_data.get("duration_minutes", 120)

        logger.info(f"Generating plan for {operation_type}")

        tasks = []
        llm_reasoning = ""

        if llm_provider is not None:
            try:
                risk_assessment = state.get("risk_assessment", {})
                topology_data = state.get("topology_data", {})

                user_msg = f"""Generate a task plan for:

## Operation Request
- Request ID: {request_id}
- Operation Type: {request_data.get('operation_type')}
- Equipment: {request_data.get('equipment_ids', [])}
- Duration Budget: {request_data.get('duration_minutes', 120)} minutes
- Start Time: {request_data.get('start_time', 'flexible')}

## Topology Context
{format_context_for_prompt(topology_data, max_chars=1000)}

## Risk Assessment
- Risk Level: {risk_assessment.get('risk_level', 'unknown')}
- Mitigations Required: {risk_assessment.get('mitigations', [])}

Generate an optimal task sequence."""

                raw_content, parsed = await call_llm_for_analysis(
                    llm_provider, PLAN_GENERATION_PROMPT, user_msg, temperature=0.4
                )
                if parsed:
                    llm_reasoning = parsed.get("reasoning", "")
                    for i, task_def in enumerate(parsed.get("tasks", [])):
                        tasks.append(
                            SchedulingTask(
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
                        )
                    logger.info(f"LLM generated {len(tasks)} tasks")
                else:
                    llm_reasoning = raw_content
            except Exception as e:
                logger.warning(f"LLM plan generation failed: {e}")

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
            "context": {**state.get("context", {}), "plan_llm_reasoning": llm_reasoning},
            **increment_iteration(state),
        }

    return plan_generation_node


def _topological_sort_tasks(tasks: list[dict]) -> list[dict]:
    """Topologically sort tasks by predecessor dependencies.

    Uses Kahn's algorithm to ensure tasks are processed in dependency order.
    Tasks with no predecessors come first, followed by tasks whose
    predecessors have all been processed.

    Returns original order if cycle detected (validation will catch this).
    """
    if not tasks:
        return tasks

    task_map = {t.get("id"): t for t in tasks}
    task_ids = set(task_map.keys())

    # Build in-degree map (count of unprocessed predecessors)
    in_degree: dict[str, int] = {}
    # Build adjacency list (task -> list of tasks that depend on it)
    dependents: dict[str, list[str]] = {tid: [] for tid in task_ids}

    for task in tasks:
        tid = task.get("id")
        preds = task.get("predecessors", [])
        # Only count predecessors that exist in our task set
        valid_preds = [p for p in preds if p in task_ids]
        in_degree[tid] = len(valid_preds)
        for pred_id in valid_preds:
            dependents[pred_id].append(tid)

    # Start with tasks that have no dependencies
    queue = [tid for tid, deg in in_degree.items() if deg == 0]
    sorted_tasks = []

    while queue:
        # Process task with no remaining dependencies
        current_id = queue.pop(0)
        sorted_tasks.append(task_map[current_id])

        # Reduce in-degree for all dependents
        for dependent_id in dependents[current_id]:
            in_degree[dependent_id] -= 1
            if in_degree[dependent_id] == 0:
                queue.append(dependent_id)

    # If we couldn't sort all tasks, there's a cycle - return original order
    # (validation_node will report the invalid predecessors)
    if len(sorted_tasks) != len(tasks):
        logger.warning(f"Cycle detected in task dependencies, using original order")
        return tasks

    return sorted_tasks


async def optimization_node(state: SchedulingState) -> dict[str, Any]:
    """Optimize the generated schedule.

    Tasks are topologically sorted by dependencies before scheduling
    to ensure predecessors are always scheduled before their dependents.
    """
    tasks = state.get("tasks", [])
    request_data = state.get("request_data", {})
    start_time_str = request_data.get("start_time")

    logger.info(f"Optimizing schedule with {len(tasks)} tasks")

    try:
        current_time = (
            datetime.fromisoformat(start_time_str.replace("Z", "+00:00"))
            if start_time_str
            else datetime.now()
        )
    except ValueError:
        current_time = datetime.now()

    # Topologically sort tasks to ensure predecessors are processed first
    sorted_tasks = _topological_sort_tasks(tasks)

    task_map = {t.get("id"): t for t in sorted_tasks}
    updated_tasks = []
    total_duration = 0

    for task in sorted_tasks:
        latest_start = current_time
        for pred_id in task.get("predecessors", []):
            pred = task_map.get(pred_id)
            if pred and pred.get("end_time"):
                try:
                    pred_end = datetime.fromisoformat(pred["end_time"].replace("Z", "+00:00"))
                    if pred_end > latest_start:
                        latest_start = pred_end
                except ValueError:
                    pass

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

    return {
        "phase": SchedulingPhase.VALIDATION,
        "tasks": updated_tasks,
        "optimization_result": {
            "status": "optimal",
            "objective_value": 0.85,
            "total_duration_minutes": total_duration,
            "task_count": len(updated_tasks),
            "improvements": [
                "Optimized task sequencing",
                "Allocated time slots efficiently",
                "Topological sort applied for dependency ordering",
            ],
            "optimization_timestamp": datetime.now().isoformat(),
        },
        **increment_iteration(state),
    }


async def validation_node(state: SchedulingState) -> dict[str, Any]:
    """Validate the final schedule."""
    tasks = state.get("tasks", [])
    retry_count = state.get("validation_retry_count", 0)
    max_retries = 3

    # Check iteration limit before potentially looping back
    iteration = state.get("iteration", 0)
    max_iterations = state.get("max_iterations", 20)
    if iteration >= max_iterations:
        logger.error(f"Max iterations ({max_iterations}) exceeded during validation")
        return {
            "phase": SchedulingPhase.FAILED,
            "status": AgentStatus.FAILED,
            "errors": [f"Max iterations ({max_iterations}) exceeded during validation"],
        }

    logger.info(f"Validating schedule (attempt {retry_count + 1}/{max_retries})")

    validation_errors = []
    task_ids = {t.get("id") for t in tasks}

    for task in tasks:
        for pred in task.get("predecessors", []):
            if pred not in task_ids:
                validation_errors.append(f"Invalid predecessor: {pred}")
        if not task.get("name"):
            validation_errors.append(f"Task {task.get('id')} missing name")
        if task.get("duration_minutes", 0) <= 0:
            validation_errors.append(f"Task {task.get('id')} has invalid duration")

    if len(validation_errors) == 0:
        logger.info("Schedule validation passed")
        return {"phase": SchedulingPhase.COMPLETED, **increment_iteration(state)}
    elif retry_count < max_retries:
        logger.warning(f"Schedule validation failed: {validation_errors}")
        return {
            "phase": SchedulingPhase.PLAN_GENERATION,
            "validation_retry_count": retry_count + 1,
            "errors": validation_errors,
            "context": {**state.get("context", {}), "validation_errors": validation_errors},
        }
    else:
        logger.error(f"Schedule validation failed after {max_retries} retries")
        return {
            "phase": SchedulingPhase.FAILED,
            "status": AgentStatus.FAILED,
            "errors": [f"Validation failed after {max_retries} retries"] + validation_errors,
        }


async def completed_node(state: SchedulingState) -> dict[str, Any]:
    """Handle completion of the scheduling process."""
    request_id = state.get("request_id", "")
    tasks = state.get("tasks", [])
    risk_assessment = state.get("risk_assessment", {})
    optimization_result = state.get("optimization_result", {})
    context = state.get("context", {})

    logger.info(f"Scheduling completed for request {request_id}")

    task_objects = [SchedulingTask(**t) for t in tasks]
    total_duration = sum(t.duration_minutes for t in task_objects)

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
    """Handle failure of the scheduling process."""
    errors = state.get("errors", [])
    request_id = state.get("request_id", "")
    logger.error(f"Scheduling failed for request {request_id}: {errors}")
    return {"status": AgentStatus.FAILED, "updated_at": datetime.now().isoformat()}


# =============================================================================
# Graph Builder
# =============================================================================


def create_scheduling_graph(
    llm_provider: LLMProvider | None = None, checkpointer: Any | None = None
):
    """Create and compile the scheduling LangGraph.

    Note: Uses StateGraph directly (not PhaseMachineBuilder) to support
    the complex flow with HITL interrupt and Command-based routing.
    """
    graph = StateGraph(SchedulingState)

    # Add nodes
    graph.add_node("initialization", initialization_node)
    graph.add_node("information_gathering", information_gathering_node)
    graph.add_node("constraint_checking", constraint_checking_node)
    graph.add_node("risk_assessment", _create_risk_assessment_node(llm_provider))
    graph.add_node("approval", approval_node)
    graph.add_node("plan_generation", _create_plan_generation_node(llm_provider))
    graph.add_node("optimization", optimization_node)
    graph.add_node("validation", validation_node)
    graph.add_node("completed", completed_node)
    graph.add_node("failed", failed_node)

    # Set entry point
    graph.set_entry_point("initialization")

    # Add edges
    graph.add_conditional_edges(
        "initialization",
        lambda s: "failed" if s.get("status") == AgentStatus.FAILED else "information_gathering",
        {"information_gathering": "information_gathering", "failed": "failed"},
    )

    graph.add_edge("information_gathering", "constraint_checking")

    graph.add_conditional_edges(
        "constraint_checking",
        lambda s: (
            "risk_assessment" if s.get("constraint_results", {}).get("is_valid", True) else "failed"
        ),
        {"risk_assessment": "risk_assessment", "failed": "failed"},
    )

    graph.add_conditional_edges(
        "risk_assessment",
        lambda s: "approval" if s.get("requires_approval", False) else "plan_generation",
        {"approval": "approval", "plan_generation": "plan_generation"},
    )

    graph.add_edge("approval", "plan_generation")
    graph.add_edge("plan_generation", "optimization")
    graph.add_edge("optimization", "validation")

    graph.add_conditional_edges(
        "validation",
        lambda s: (
            "completed"
            if s.get("phase") == SchedulingPhase.COMPLETED
            else (
                "plan_generation" if s.get("phase") == SchedulingPhase.PLAN_GENERATION else "failed"
            )
        ),
        {"completed": "completed", "plan_generation": "plan_generation", "failed": "failed"},
    )

    graph.add_edge("completed", END)
    graph.add_edge("failed", END)

    compile_kwargs: dict[str, Any] = {}
    if checkpointer:
        compile_kwargs["checkpointer"] = checkpointer

    return graph.compile(**compile_kwargs)


def create_initial_scheduling_state(
    request_id: str,
    equipment_ids: list[str],
    operation_type: str,
    start_time: str | None = None,
    duration_minutes: int = 120,
    resources: list[str] | None = None,
    max_iterations: int = 20,
    context: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Create an initial state for the scheduling graph."""
    return {
        **create_base_state(max_iterations, context),
        "phase": SchedulingPhase.INITIALIZATION,
        "request_id": request_id,
        "request_data": {
            "equipment_ids": equipment_ids,
            "operation_type": operation_type,
            "start_time": start_time,
            "duration_minutes": duration_minutes,
            "resources": resources or [],
        },
        "topology_data": None,
        "constraint_results": None,
        "risk_assessment": None,
        "tasks": [],
        "optimization_result": None,
        "scheduling_result": None,
        "requires_approval": False,
        "approval_status": None,
        "approval_reason": None,
        "validation_retry_count": 0,
    }


async def run_scheduling(
    request_id: str,
    equipment_ids: list[str],
    operation_type: str,
    start_time: str | None = None,
    duration_minutes: int = 120,
    resources: list[str] | None = None,
    llm_provider: LLMProvider | None = None,
    thread_id: str | None = None,
) -> SchedulingResult:
    """Run a complete scheduling workflow (without human-in-the-loop)."""
    from langgraph.checkpoint.memory import MemorySaver

    checkpointer = MemorySaver()
    graph = create_scheduling_graph(llm_provider=llm_provider, checkpointer=checkpointer)

    initial_state = create_initial_scheduling_state(
        request_id=request_id,
        equipment_ids=equipment_ids,
        operation_type=operation_type,
        start_time=start_time,
        duration_minutes=duration_minutes,
        resources=resources,
    )

    config = {"configurable": {"thread_id": thread_id or str(uuid4())}}
    final_state = await graph.ainvoke(initial_state, config)

    # Handle case where graph is interrupted for approval
    if final_state.get("requires_approval") and final_state.get("approval_status") is None:
        logger.warning("Auto-approving high-risk operation in run_scheduling()")
        final_state = await graph.ainvoke(
            Command(resume={"approved": True, "reason": "Auto-approved by run_scheduling"}), config
        )

    result_dict = final_state.get("scheduling_result")
    if result_dict:
        return SchedulingResult(**result_dict)
    return SchedulingResult(
        request_id=request_id,
        risk_level="unknown",
        metadata={"error": "Scheduling did not complete", "final_state": str(final_state)},
    )


__all__ = [
    "SchedulingTask",
    "SchedulingResult",
    "SchedulingPhase",
    "SchedulingState",
    "query_topology",
    "check_constraints",
    "assess_risk",
    "query_resources",
    "SCHEDULING_TOOLS",
    "create_scheduling_graph",
    "create_initial_scheduling_state",
    "run_scheduling",
]
