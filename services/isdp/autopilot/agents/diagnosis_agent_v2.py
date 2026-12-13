"""Grid Diagnosis Agent V2 - LangGraph Implementation.

This module implements an intelligent diagnosis agent using LangGraph
with integrated LLM reasoning capabilities. It performs systematic
fault analysis through alarm pattern analysis, event correlation,
topology analysis, and LLM-powered root cause identification.
"""

import contextlib
import json
import logging
from datetime import datetime
from enum import Enum, StrEnum
from typing import Annotated, Any, Optional
from uuid import uuid4

from langchain_core.tools import tool
from langgraph.graph.message import AnyMessage, add_messages
from pydantic import BaseModel, Field
from typing_extensions import TypedDict

from shared.agent.core import AgentStatus, add_errors
from shared.agent.graphs import PhaseMachineBuilder
from shared.llm import LLMProvider

from .utils import (build_completion_node, build_failure_node,
                    call_llm_for_analysis, create_base_state,
                    format_context_for_prompt, increment_iteration)

logger = logging.getLogger(__name__)


# =============================================================================
# Data Models
# =============================================================================


class AlarmInfo(BaseModel):
    """Information about an alarm."""

    id: str = Field(description="Alarm ID")
    equipment_id: str = Field(description="Equipment ID")
    alarm_type: str = Field(description="Alarm type")
    severity: str = Field(default="warning", description="Severity level")
    timestamp: datetime = Field(default_factory=datetime.now)
    message: str = Field(default="", description="Alarm message")
    is_active: bool = Field(default=True, description="Is alarm active")

    class Config:
        json_encoders = {datetime: lambda v: v.isoformat()}


class DiagnosisResult(BaseModel):
    """Result of fault diagnosis."""

    fault_id: str = Field(description="Fault ID")
    root_cause: str = Field(description="Identified root cause")
    confidence: float = Field(default=0.0, ge=0.0, le=1.0)
    affected_equipment: list[str] = Field(default_factory=list)
    impact_level: str = Field(default="unknown")
    recommended_actions: list[str] = Field(default_factory=list)
    evidence: list[str] = Field(default_factory=list)
    llm_reasoning: str = Field(default="", description="LLM reasoning chain")
    metadata: dict[str, Any] = Field(default_factory=dict)


class DiagnosisPhase(StrEnum):
    """Phases of the diagnosis process."""

    INITIALIZATION = "initialization"
    ALARM_ANALYSIS = "alarm_analysis"
    EVENT_CORRELATION = "event_correlation"
    TOPOLOGY_ANALYSIS = "topology_analysis"
    ROOT_CAUSE_IDENTIFICATION = "root_cause_identification"
    IMPACT_ASSESSMENT = "impact_assessment"
    REPORT_GENERATION = "report_generation"
    COMPLETED = "completed"
    FAILED = "failed"


# =============================================================================
# State Definition
# =============================================================================


class DiagnosisState(TypedDict, total=False):
    """LangGraph-compatible state for diagnosis agent."""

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

    # Diagnosis-specific fields
    phase: DiagnosisPhase
    incident_id: str
    alarms: list[dict[str, Any]]
    alarm_analysis: dict[str, Any] | None
    correlated_events: list[dict[str, Any]]
    topology_analysis: dict[str, Any] | None
    root_cause_candidates: list[dict[str, Any]]
    impact_analysis: dict[str, Any] | None
    diagnosis_result: dict[str, Any] | None
    knowledge_base_results: dict[str, Any] | None


# =============================================================================
# Tool Definitions
# =============================================================================


@tool
async def analyze_alarms(
    alarm_ids: list[str],
    time_window_minutes: int = 5,
) -> dict[str, Any]:
    """Analyze alarm patterns and sequences."""
    logger.info(f"Analyzing {len(alarm_ids)} alarms with {time_window_minutes}min window")
    return {
        "patterns": [
            {
                "type": "cascade",
                "description": "Sequential alarm cascade detected",
                "alarm_ids": alarm_ids[:3] if len(alarm_ids) >= 3 else alarm_ids,
            }
        ],
        "sequence": alarm_ids,
        "first_alarm": alarm_ids[0] if alarm_ids else None,
        "time_correlation": 0.92,
        "pattern_confidence": 0.85,
        "analysis_timestamp": datetime.now().isoformat(),
    }


@tool
async def correlate_events(
    equipment_ids: list[str],
    start_time: str,
    end_time: str,
) -> dict[str, Any]:
    """Correlate events across multiple equipment."""
    logger.info(f"Correlating events for {len(equipment_ids)} equipment")
    return {
        "correlated_groups": [
            {
                "group_id": str(uuid4())[:8],
                "equipment_ids": equipment_ids[:2] if len(equipment_ids) >= 2 else equipment_ids,
                "event_type": "protection_operation",
                "correlation_strength": 0.88,
            }
        ],
        "correlation_score": 0.85,
        "primary_equipment": equipment_ids[0] if equipment_ids else None,
        "event_count": len(equipment_ids) * 3,
        "correlation_timestamp": datetime.now().isoformat(),
    }


@tool
async def query_fault_topology(
    equipment_id: str,
    depth: int = 2,
) -> dict[str, Any]:
    """Query topology for fault propagation analysis."""
    logger.info(f"Querying topology for {equipment_id} with depth {depth}")
    return {
        "equipment_id": equipment_id,
        "equipment_type": "transformer",
        "voltage_level": "110kV",
        "upstream": [
            {"id": f"{equipment_id}_UP_1", "type": "busbar", "distance": 1},
            {"id": f"{equipment_id}_UP_2", "type": "line", "distance": 2},
        ],
        "downstream": [
            {"id": f"{equipment_id}_DN_1", "type": "breaker", "distance": 1},
            {"id": f"{equipment_id}_DN_2", "type": "load", "distance": 2},
        ],
        "protection_zones": [
            {"zone": "zone1", "coverage": ["main_protection"]},
            {"zone": "zone2", "coverage": ["backup_protection"]},
        ],
        "connected_substations": [f"SS_{equipment_id[:3]}"],
        "query_timestamp": datetime.now().isoformat(),
    }


@tool
async def query_fault_knowledge(
    fault_type: str,
    equipment_type: str,
) -> dict[str, Any]:
    """Query knowledge base for similar faults and diagnostic guidance."""
    logger.info(f"Querying knowledge for {fault_type} on {equipment_type}")
    return {
        "similar_cases": [
            {
                "case_id": "CASE-001",
                "similarity": 0.85,
                "root_cause": "Insulation degradation",
                "resolution": "Equipment replacement",
            },
            {
                "case_id": "CASE-002",
                "similarity": 0.72,
                "root_cause": "Overload condition",
                "resolution": "Load redistribution",
            },
        ],
        "common_causes": [
            {"cause": "Insulation failure", "probability": 0.35},
            {"cause": "Overload", "probability": 0.25},
            {"cause": "External fault", "probability": 0.20},
            {"cause": "Equipment aging", "probability": 0.15},
            {"cause": "Environmental factors", "probability": 0.05},
        ],
        "recommended_diagnostics": [
            "Insulation resistance test",
            "Thermal imaging",
            "Oil analysis (for transformers)",
            "Contact resistance measurement",
        ],
        "equipment_type": equipment_type,
        "fault_type": fault_type,
        "query_timestamp": datetime.now().isoformat(),
    }


DIAGNOSIS_TOOLS = [analyze_alarms, correlate_events, query_fault_topology, query_fault_knowledge]


# =============================================================================
# Phase Node Functions
# =============================================================================


async def initialization_node(state: DiagnosisState) -> dict[str, Any]:
    """Initialize the diagnosis process."""
    logger.info(f"Initializing diagnosis for incident {state.get('incident_id', 'unknown')}")

    if not state.get("alarms"):
        return {
            "phase": DiagnosisPhase.FAILED,
            "status": AgentStatus.FAILED,
            "errors": ["No alarms provided for diagnosis"],
        }

    return {
        "phase": DiagnosisPhase.ALARM_ANALYSIS,
        "status": AgentStatus.RUNNING,
        **increment_iteration(state),
    }


async def alarm_analysis_node(state: DiagnosisState) -> dict[str, Any]:
    """Analyze alarm patterns and sequences."""
    alarms = state.get("alarms", [])
    alarm_ids = [a.get("id", "") for a in alarms]

    logger.info(f"Analyzing {len(alarm_ids)} alarms")

    try:
        analysis_result = await analyze_alarms.ainvoke(
            {"alarm_ids": alarm_ids, "time_window_minutes": 10}
        )
        return {
            "phase": DiagnosisPhase.EVENT_CORRELATION,
            "alarm_analysis": analysis_result,
            **increment_iteration(state),
        }
    except Exception as e:
        logger.error(f"Alarm analysis failed: {e}")
        return {
            "errors": [f"Alarm analysis error: {str(e)}"],
            "phase": DiagnosisPhase.EVENT_CORRELATION,
        }


async def event_correlation_node(state: DiagnosisState) -> dict[str, Any]:
    """Correlate events across equipment."""
    alarms = state.get("alarms", [])
    equipment_ids = list({a.get("equipment_id", "") for a in alarms if a.get("equipment_id")})

    if not equipment_ids:
        return {"phase": DiagnosisPhase.TOPOLOGY_ANALYSIS, "correlated_events": []}

    # Calculate time range from alarms
    timestamps = []
    for alarm in alarms:
        ts = alarm.get("timestamp")
        if isinstance(ts, str):
            with contextlib.suppress(ValueError):
                timestamps.append(datetime.fromisoformat(ts.replace("Z", "+00:00")))
        elif isinstance(ts, datetime):
            timestamps.append(ts)

    now = datetime.now()
    start_time = min(timestamps).isoformat() if timestamps else now.isoformat()
    end_time = max(timestamps).isoformat() if timestamps else now.isoformat()

    logger.info(f"Correlating events for {len(equipment_ids)} equipment")

    try:
        result = await correlate_events.ainvoke(
            {"equipment_ids": equipment_ids, "start_time": start_time, "end_time": end_time}
        )
        return {
            "phase": DiagnosisPhase.TOPOLOGY_ANALYSIS,
            "correlated_events": result.get("correlated_groups", []),
            **increment_iteration(state),
        }
    except Exception as e:
        logger.error(f"Event correlation failed: {e}")
        return {
            "errors": [f"Event correlation error: {str(e)}"],
            "phase": DiagnosisPhase.TOPOLOGY_ANALYSIS,
        }


async def topology_analysis_node(state: DiagnosisState) -> dict[str, Any]:
    """Analyze topology for fault propagation."""
    alarms = state.get("alarms", [])
    primary_equipment = alarms[0].get("equipment_id") if alarms else None

    if not primary_equipment:
        return {"phase": DiagnosisPhase.ROOT_CAUSE_IDENTIFICATION, "topology_analysis": None}

    logger.info(f"Analyzing topology around {primary_equipment}")

    try:
        result = await query_fault_topology.ainvoke({"equipment_id": primary_equipment, "depth": 3})
        return {
            "phase": DiagnosisPhase.ROOT_CAUSE_IDENTIFICATION,
            "topology_analysis": result,
            **increment_iteration(state),
        }
    except Exception as e:
        logger.error(f"Topology analysis failed: {e}")
        return {
            "errors": [f"Topology analysis error: {str(e)}"],
            "phase": DiagnosisPhase.ROOT_CAUSE_IDENTIFICATION,
        }


# =============================================================================
# LLM-Powered Root Cause Analysis
# =============================================================================

ROOT_CAUSE_SYSTEM_PROMPT = """You are an expert power grid fault diagnosis system.
Analyze the provided alarm data, event correlations, topology information, and
historical knowledge to identify the most likely root cause of the fault.

Your analysis should consider:
1. Temporal sequence of alarms
2. Correlation patterns between equipment
3. Fault propagation paths based on topology
4. Similar historical cases
5. Confidence levels for each potential root cause

Respond in JSON format:
{
    "reasoning": "Your step-by-step analysis",
    "root_causes": [
        {
            "equipment_id": "ID",
            "fault_type": "Type",
            "confidence": 0.0-1.0,
            "evidence": ["List of evidence"],
            "mechanism": "Explanation"
        }
    ]
}"""


def _build_root_cause_prompt(state: DiagnosisState) -> str:
    """Build the user message for root cause analysis."""
    return f"""Analyze this fault data and identify the root cause:

## Alarm Information
{format_context_for_prompt({"alarms": state.get("alarms", [])})}

## Alarm Pattern Analysis
{format_context_for_prompt(state.get("alarm_analysis") or {})}

## Correlated Events
{format_context_for_prompt({"events": state.get("correlated_events", [])})}

## Topology Information
{format_context_for_prompt(state.get("topology_analysis") or {})}

## Knowledge Base Results
{format_context_for_prompt(state.get("knowledge_base_results") or {})}

Identify the most likely root cause(s)."""


def _perform_rule_based_analysis(
    alarms: list[dict[str, Any]],
    alarm_analysis: dict[str, Any],
    knowledge_results: dict[str, Any],
) -> list[dict[str, Any]]:
    """Perform rule-based root cause analysis as fallback."""
    if not alarms:
        return []

    sorted_alarms = sorted(alarms, key=lambda a: a.get("timestamp", datetime.now().isoformat()))
    first_alarm = sorted_alarms[0]

    confidence = 0.70
    if alarm_analysis.get("time_correlation", 0) > 0.8:
        confidence += 0.10

    similar_cases = knowledge_results.get("similar_cases", [])
    if similar_cases and similar_cases[0].get("similarity", 0) > 0.7:
        confidence += 0.10
        root_cause_text = similar_cases[0].get("root_cause", first_alarm.get("alarm_type"))
    else:
        root_cause_text = first_alarm.get("alarm_type", "Unknown fault")

    candidates = [
        {
            "equipment_id": first_alarm.get("equipment_id", "unknown"),
            "fault_type": root_cause_text,
            "confidence": min(confidence, 0.95),
            "evidence": [
                f"First alarm: {first_alarm.get('id', 'unknown')}",
                f"Alarm type: {first_alarm.get('alarm_type', 'unknown')}",
                f"Time correlation: {alarm_analysis.get('time_correlation', 'N/A')}",
            ],
            "source": "rule_based_analysis",
        }
    ]

    # Add knowledge-based candidates
    for cause in knowledge_results.get("common_causes", [])[:2]:
        candidates.append(
            {
                "equipment_id": first_alarm.get("equipment_id", "unknown"),
                "fault_type": cause.get("cause", "Unknown"),
                "confidence": cause.get("probability", 0.2),
                "evidence": ["From historical knowledge base"],
                "source": "knowledge_base",
            }
        )

    return candidates


def _create_root_cause_node(llm_provider: LLMProvider | None = None):
    """Create the root cause identification node."""

    async def root_cause_identification_node(state: DiagnosisState) -> dict[str, Any]:
        alarms = state.get("alarms", [])
        alarm_analysis = state.get("alarm_analysis", {})
        topology_analysis = state.get("topology_analysis", {})

        # Query knowledge base
        knowledge_results = {}
        if alarms:
            first_alarm = alarms[0]
            try:
                knowledge_results = await query_fault_knowledge.ainvoke(
                    {
                        "fault_type": first_alarm.get("alarm_type", "unknown"),
                        "equipment_type": (
                            topology_analysis.get("equipment_type", "unknown")
                            if topology_analysis
                            else "unknown"
                        ),
                    }
                )
            except Exception as e:
                logger.warning(f"Knowledge query failed: {e}")

        candidates = []
        llm_reasoning = ""

        if llm_provider is not None:
            try:
                raw_content, parsed = await call_llm_for_analysis(
                    llm_provider,
                    ROOT_CAUSE_SYSTEM_PROMPT,
                    _build_root_cause_prompt(
                        {**state, "knowledge_base_results": knowledge_results}
                    ),
                )
                if parsed:
                    llm_reasoning = parsed.get("reasoning", "")
                    for rc in parsed.get("root_causes", []):
                        candidates.append({**rc, "source": "llm_analysis"})
                    logger.info("LLM root cause analysis completed")
                else:
                    llm_reasoning = raw_content
            except Exception as e:
                logger.warning(f"LLM analysis failed: {e}")

        if not candidates:
            candidates = _perform_rule_based_analysis(alarms, alarm_analysis, knowledge_results)

        return {
            "phase": DiagnosisPhase.IMPACT_ASSESSMENT,
            "root_cause_candidates": candidates,
            "knowledge_base_results": knowledge_results,
            "context": {**state.get("context", {}), "llm_reasoning": llm_reasoning},
            **increment_iteration(state),
        }

    return root_cause_identification_node


async def impact_assessment_node(state: DiagnosisState) -> dict[str, Any]:
    """Assess the impact of the identified fault."""
    alarms = state.get("alarms", [])
    topology_analysis = state.get("topology_analysis", {})

    affected = list({a.get("equipment_id", "") for a in alarms if a.get("equipment_id")})
    if topology_analysis:
        affected.extend(
            d.get("id", "") for d in topology_analysis.get("downstream", []) if d.get("id")
        )
    affected = list(set(affected))

    critical_count = sum(1 for a in alarms if a.get("severity", "").lower() == "critical")
    major_count = sum(1 for a in alarms if a.get("severity", "").lower() == "major")

    if critical_count > 0 or len(affected) > 5:
        impact_level = "high"
    elif major_count > 0 or len(affected) > 2:
        impact_level = "medium"
    else:
        impact_level = "low"

    logger.info(f"Impact assessment: {impact_level} ({len(affected)} equipment affected)")

    return {
        "phase": DiagnosisPhase.REPORT_GENERATION,
        "impact_analysis": {
            "affected_equipment_count": len(affected),
            "affected_equipment": affected,
            "estimated_customers_affected": len(affected) * 500,
            "impact_level": impact_level,
            "critical_alarms": critical_count,
            "major_alarms": major_count,
            "voltage_levels_affected": (
                [topology_analysis.get("voltage_level", "unknown")] if topology_analysis else []
            ),
            "substations_affected": (
                topology_analysis.get("connected_substations", []) if topology_analysis else []
            ),
            "assessment_timestamp": datetime.now().isoformat(),
        },
        **increment_iteration(state),
    }


async def report_generation_node(state: DiagnosisState) -> dict[str, Any]:
    """Generate the final diagnosis report."""
    incident_id = state.get("incident_id", str(uuid4())[:8])
    root_cause_candidates = state.get("root_cause_candidates", [])
    impact_analysis = state.get("impact_analysis", {})
    knowledge_results = state.get("knowledge_base_results", {})
    context = state.get("context", {})

    if root_cause_candidates:
        primary = root_cause_candidates[0]
        recommended_actions = [
            f"Inspect {primary.get('equipment_id', 'affected equipment')}",
            "Review protection relay settings and operation logs",
            "Conduct insulation and continuity tests",
        ]
        recommended_actions.extend(knowledge_results.get("recommended_diagnostics", [])[:3])
        recommended_actions = list(dict.fromkeys(recommended_actions))[:6]

        result = DiagnosisResult(
            fault_id=incident_id,
            root_cause=f"{primary.get('fault_type', 'Unknown')} at {primary.get('equipment_id', 'Unknown')}",
            confidence=primary.get("confidence", 0.0),
            affected_equipment=impact_analysis.get("affected_equipment", []),
            impact_level=impact_analysis.get("impact_level", "unknown"),
            recommended_actions=recommended_actions,
            evidence=primary.get("evidence", []),
            llm_reasoning=context.get("llm_reasoning", ""),
            metadata={
                "all_candidates": root_cause_candidates,
                "analysis_source": primary.get("source", "unknown"),
                "knowledge_base_cases": knowledge_results.get("similar_cases", []),
                "report_timestamp": datetime.now().isoformat(),
            },
        )
    else:
        result = DiagnosisResult(
            fault_id=incident_id,
            root_cause="Unable to determine root cause",
            confidence=0.0,
            affected_equipment=impact_analysis.get("affected_equipment", []),
            impact_level=impact_analysis.get("impact_level", "unknown"),
            recommended_actions=[
                "Manual inspection required",
                "Review all alarm logs",
                "Check equipment status",
            ],
        )

    logger.info(f"Diagnosis complete: {result.root_cause} (confidence: {result.confidence:.2f})")

    return {
        "phase": DiagnosisPhase.COMPLETED,
        "status": AgentStatus.COMPLETED,
        "diagnosis_result": result.model_dump(),
    }


# =============================================================================
# Graph Builder
# =============================================================================


def create_diagnosis_graph(
    llm_provider: LLMProvider | None = None,
    checkpointer: Any | None = None,
):
    """Create and compile the diagnosis LangGraph."""
    builder = PhaseMachineBuilder(DiagnosisState, DiagnosisPhase)
    builder.set_entry_phase(DiagnosisPhase.INITIALIZATION)

    builder.add_phase(
        DiagnosisPhase.INITIALIZATION,
        initialization_node,
        conditional=lambda s: (
            DiagnosisPhase.FAILED
            if s.get("status") == AgentStatus.FAILED
            else DiagnosisPhase.ALARM_ANALYSIS
        ),
    )
    builder.add_phase(
        DiagnosisPhase.ALARM_ANALYSIS,
        alarm_analysis_node,
        next_phase=DiagnosisPhase.EVENT_CORRELATION,
    )
    builder.add_phase(
        DiagnosisPhase.EVENT_CORRELATION,
        event_correlation_node,
        next_phase=DiagnosisPhase.TOPOLOGY_ANALYSIS,
    )
    builder.add_phase(
        DiagnosisPhase.TOPOLOGY_ANALYSIS,
        topology_analysis_node,
        next_phase=DiagnosisPhase.ROOT_CAUSE_IDENTIFICATION,
    )
    builder.add_phase(
        DiagnosisPhase.ROOT_CAUSE_IDENTIFICATION,
        _create_root_cause_node(llm_provider),
        next_phase=DiagnosisPhase.IMPACT_ASSESSMENT,
    )
    builder.add_phase(
        DiagnosisPhase.IMPACT_ASSESSMENT,
        impact_assessment_node,
        next_phase=DiagnosisPhase.REPORT_GENERATION,
    )
    builder.add_phase(
        DiagnosisPhase.REPORT_GENERATION,
        report_generation_node,
        next_phase=DiagnosisPhase.COMPLETED,
    )

    builder.add_terminal_phase(DiagnosisPhase.COMPLETED, build_completion_node())
    builder.add_terminal_phase(DiagnosisPhase.FAILED, build_failure_node())
    builder.set_error_handler(build_failure_node(), error_phase=DiagnosisPhase.FAILED)

    return builder.build(checkpointer=checkpointer)


def create_initial_diagnosis_state(
    incident_id: str,
    alarms: list[dict[str, Any] | AlarmInfo],
    max_iterations: int = 20,
    context: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Create an initial state for the diagnosis graph."""
    alarm_dicts = []
    for alarm in alarms:
        if isinstance(alarm, AlarmInfo):
            alarm_dicts.append(alarm.model_dump(mode="json"))
        elif isinstance(alarm, dict):
            if "timestamp" in alarm and isinstance(alarm["timestamp"], datetime):
                alarm = {**alarm, "timestamp": alarm["timestamp"].isoformat()}
            alarm_dicts.append(alarm)
        else:
            raise ValueError(f"Invalid alarm type: {type(alarm)}")

    return {
        **create_base_state(max_iterations, context),
        "phase": DiagnosisPhase.INITIALIZATION,
        "incident_id": incident_id,
        "alarms": alarm_dicts,
        "alarm_analysis": None,
        "correlated_events": [],
        "topology_analysis": None,
        "root_cause_candidates": [],
        "impact_analysis": None,
        "diagnosis_result": None,
        "knowledge_base_results": None,
    }


async def run_diagnosis(
    incident_id: str,
    alarms: list[dict[str, Any] | AlarmInfo],
    llm_provider: LLMProvider | None = None,
    thread_id: str | None = None,
) -> DiagnosisResult:
    """Run a complete diagnosis workflow."""
    graph = create_diagnosis_graph(llm_provider=llm_provider)
    initial_state = create_initial_diagnosis_state(incident_id=incident_id, alarms=alarms)

    config = {"configurable": {"thread_id": thread_id}} if thread_id else {}
    final_state = await graph.ainvoke(initial_state, config)

    result_dict = final_state.get("diagnosis_result")
    if result_dict:
        return DiagnosisResult(**result_dict)
    return DiagnosisResult(
        fault_id=incident_id, root_cause="Diagnosis did not complete", confidence=0.0
    )


__all__ = [
    "AlarmInfo",
    "DiagnosisResult",
    "DiagnosisPhase",
    "DiagnosisState",
    "analyze_alarms",
    "correlate_events",
    "query_fault_topology",
    "query_fault_knowledge",
    "DIAGNOSIS_TOOLS",
    "create_diagnosis_graph",
    "create_initial_diagnosis_state",
    "run_diagnosis",
]
