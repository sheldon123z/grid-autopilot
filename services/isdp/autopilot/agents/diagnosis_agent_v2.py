"""Grid Diagnosis Agent V2 - LangGraph Implementation.

This module implements an intelligent diagnosis agent using LangGraph
with integrated LLM reasoning capabilities. It performs systematic
fault analysis through:
- Alarm pattern analysis
- Event correlation across equipment
- Topology analysis for fault propagation
- LLM-powered root cause identification
- Impact assessment
- Report generation

The agent is built on the PhaseMachineBuilder for declarative phase
management and uses the shared LLM provider for intelligent reasoning.
"""

import json
import logging
from datetime import datetime
from enum import Enum
from typing import Annotated, Any, Optional
from uuid import uuid4

from langchain_core.tools import tool
from langgraph.graph.message import AnyMessage, add_messages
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


class AlarmInfo(BaseModel):
    """Information about an alarm.

    Attributes:
        id: Alarm identifier.
        equipment_id: Equipment that raised the alarm.
        alarm_type: Type of alarm.
        severity: Alarm severity (critical, major, minor, warning).
        timestamp: When the alarm occurred.
        message: Alarm message.
        is_active: Whether alarm is still active.
    """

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
    """Result of fault diagnosis.

    Attributes:
        fault_id: Fault identifier.
        root_cause: Identified root cause.
        confidence: Confidence level (0-1).
        affected_equipment: List of affected equipment.
        impact_level: Impact severity (high, medium, low).
        recommended_actions: Recommended corrective actions.
        evidence: Supporting evidence.
        llm_reasoning: LLM's reasoning chain.
        metadata: Additional metadata.
    """

    fault_id: str = Field(description="Fault ID")
    root_cause: str = Field(description="Identified root cause")
    confidence: float = Field(default=0.0, ge=0.0, le=1.0)
    affected_equipment: list[str] = Field(default_factory=list)
    impact_level: str = Field(default="unknown")
    recommended_actions: list[str] = Field(default_factory=list)
    evidence: list[str] = Field(default_factory=list)
    llm_reasoning: str = Field(default="", description="LLM reasoning chain")
    metadata: dict[str, Any] = Field(default_factory=dict)


class DiagnosisPhase(str, Enum):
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
# State Definition (LangGraph TypedDict)
# =============================================================================


class DiagnosisState(TypedDict, total=False):
    """LangGraph-compatible state for diagnosis agent.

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

    # Diagnosis-specific fields
    phase: DiagnosisPhase
    incident_id: str
    alarms: list[dict[str, Any]]  # Serialized AlarmInfo
    alarm_analysis: Optional[dict[str, Any]]
    correlated_events: list[dict[str, Any]]
    topology_analysis: Optional[dict[str, Any]]
    root_cause_candidates: list[dict[str, Any]]
    impact_analysis: Optional[dict[str, Any]]
    diagnosis_result: Optional[dict[str, Any]]  # Serialized DiagnosisResult
    knowledge_base_results: Optional[dict[str, Any]]


# =============================================================================
# Tool Definitions (LangChain @tool decorator)
# =============================================================================


@tool
async def analyze_alarms(
    alarm_ids: list[str],
    time_window_minutes: int = 5,
) -> dict[str, Any]:
    """Analyze alarm patterns and sequences.

    Args:
        alarm_ids: List of alarm IDs to analyze.
        time_window_minutes: Time window for pattern analysis in minutes.

    Returns:
        Dictionary containing alarm patterns, sequences, and correlations.
    """
    # In production, this would query the alarm management system
    # For now, return simulated analysis results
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
    """Correlate events across multiple equipment.

    Args:
        equipment_ids: List of equipment IDs to correlate events for.
        start_time: Start time for event correlation (ISO format).
        end_time: End time for event correlation (ISO format).

    Returns:
        Dictionary containing correlated event groups and scores.
    """
    logger.info(
        f"Correlating events for {len(equipment_ids)} equipment " f"from {start_time} to {end_time}"
    )

    # In production, this would query the SCADA/EMS system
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
        "event_count": len(equipment_ids) * 3,  # Simulated
        "correlation_timestamp": datetime.now().isoformat(),
    }


@tool
async def query_fault_topology(
    equipment_id: str,
    depth: int = 2,
) -> dict[str, Any]:
    """Query topology for fault propagation analysis.

    Args:
        equipment_id: The equipment ID to analyze topology around.
        depth: Depth of topology traversal (default 2 levels).

    Returns:
        Dictionary containing upstream/downstream equipment and protection zones.
    """
    logger.info(f"Querying topology for {equipment_id} with depth {depth}")

    # In production, this would query the topology service
    return {
        "equipment_id": equipment_id,
        "equipment_type": "transformer",  # Simulated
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
    """Query knowledge base for similar faults and diagnostic guidance.

    Args:
        fault_type: Type of fault (e.g., overcurrent, overvoltage).
        equipment_type: Type of equipment (e.g., transformer, breaker).

    Returns:
        Dictionary containing similar cases, common causes, and recommendations.
    """
    logger.info(f"Querying knowledge for {fault_type} on {equipment_type}")

    # In production, this would query the knowledge graph service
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


# List of all tools for external access
DIAGNOSIS_TOOLS = [
    analyze_alarms,
    correlate_events,
    query_fault_topology,
    query_fault_knowledge,
]


# =============================================================================
# Phase Node Functions
# =============================================================================


async def initialization_node(state: DiagnosisState) -> dict[str, Any]:
    """Initialize the diagnosis process.

    Validates inputs and prepares the state for analysis.

    Args:
        state: Current diagnosis state.

    Returns:
        State updates including phase transition.
    """
    logger.info(f"Initializing diagnosis for incident {state.get('incident_id', 'unknown')}")

    alarms = state.get("alarms", [])

    if not alarms:
        return {
            "phase": DiagnosisPhase.FAILED,
            "status": AgentStatus.FAILED,
            "errors": ["No alarms provided for diagnosis"],
        }

    return {
        "phase": DiagnosisPhase.ALARM_ANALYSIS,
        "status": AgentStatus.RUNNING,
        "iteration": state.get("iteration", 0) + 1,
    }


async def alarm_analysis_node(state: DiagnosisState) -> dict[str, Any]:
    """Analyze alarm patterns and sequences.

    Args:
        state: Current diagnosis state.

    Returns:
        State updates including alarm analysis results.
    """
    alarms = state.get("alarms", [])
    alarm_ids = [a.get("id", "") for a in alarms]

    logger.info(f"Analyzing {len(alarm_ids)} alarms")

    try:
        # Execute the alarm analysis tool
        analysis_result = await analyze_alarms.ainvoke(
            {
                "alarm_ids": alarm_ids,
                "time_window_minutes": 10,
            }
        )

        return {
            "phase": DiagnosisPhase.EVENT_CORRELATION,
            "alarm_analysis": analysis_result,
            "iteration": state.get("iteration", 0) + 1,
        }

    except Exception as e:
        logger.error(f"Alarm analysis failed: {e}")
        return {
            "errors": [f"Alarm analysis error: {str(e)}"],
            "phase": DiagnosisPhase.EVENT_CORRELATION,  # Continue despite error
        }


async def event_correlation_node(state: DiagnosisState) -> dict[str, Any]:
    """Correlate events across equipment.

    Args:
        state: Current diagnosis state.

    Returns:
        State updates including correlated events.
    """
    alarms = state.get("alarms", [])
    equipment_ids = list(set(a.get("equipment_id", "") for a in alarms if a.get("equipment_id")))

    if not equipment_ids:
        return {
            "phase": DiagnosisPhase.TOPOLOGY_ANALYSIS,
            "correlated_events": [],
        }

    # Calculate time range from alarms
    timestamps = []
    for alarm in alarms:
        ts = alarm.get("timestamp")
        if isinstance(ts, str):
            try:
                timestamps.append(datetime.fromisoformat(ts.replace("Z", "+00:00")))
            except ValueError:
                pass
        elif isinstance(ts, datetime):
            timestamps.append(ts)

    if timestamps:
        start_time = min(timestamps).isoformat()
        end_time = max(timestamps).isoformat()
    else:
        now = datetime.now()
        start_time = now.isoformat()
        end_time = now.isoformat()

    logger.info(f"Correlating events for {len(equipment_ids)} equipment")

    try:
        correlation_result = await correlate_events.ainvoke(
            {
                "equipment_ids": equipment_ids,
                "start_time": start_time,
                "end_time": end_time,
            }
        )

        return {
            "phase": DiagnosisPhase.TOPOLOGY_ANALYSIS,
            "correlated_events": correlation_result.get("correlated_groups", []),
            "iteration": state.get("iteration", 0) + 1,
        }

    except Exception as e:
        logger.error(f"Event correlation failed: {e}")
        return {
            "errors": [f"Event correlation error: {str(e)}"],
            "phase": DiagnosisPhase.TOPOLOGY_ANALYSIS,
        }


async def topology_analysis_node(state: DiagnosisState) -> dict[str, Any]:
    """Analyze topology for fault propagation.

    Args:
        state: Current diagnosis state.

    Returns:
        State updates including topology analysis.
    """
    alarms = state.get("alarms", [])

    # Find primary equipment from first alarm
    primary_equipment = None
    if alarms:
        primary_equipment = alarms[0].get("equipment_id")

    if not primary_equipment:
        return {
            "phase": DiagnosisPhase.ROOT_CAUSE_IDENTIFICATION,
            "topology_analysis": None,
        }

    logger.info(f"Analyzing topology around {primary_equipment}")

    try:
        topology_result = await query_fault_topology.ainvoke(
            {
                "equipment_id": primary_equipment,
                "depth": 3,
            }
        )

        return {
            "phase": DiagnosisPhase.ROOT_CAUSE_IDENTIFICATION,
            "topology_analysis": topology_result,
            "iteration": state.get("iteration", 0) + 1,
        }

    except Exception as e:
        logger.error(f"Topology analysis failed: {e}")
        return {
            "errors": [f"Topology analysis error: {str(e)}"],
            "phase": DiagnosisPhase.ROOT_CAUSE_IDENTIFICATION,
        }


def _create_root_cause_node(llm_provider: Optional[LLMProvider] = None):
    """Create the root cause identification node with optional LLM.

    Args:
        llm_provider: Optional LLM provider for intelligent reasoning.

    Returns:
        Async node function for root cause identification.
    """

    async def root_cause_identification_node(state: DiagnosisState) -> dict[str, Any]:
        """Identify the root cause using LLM reasoning.

        This node integrates LLM capabilities to analyze:
        - Alarm patterns and sequences
        - Event correlations
        - Topology information
        - Historical knowledge

        Args:
            state: Current diagnosis state.

        Returns:
            State updates including root cause candidates.
        """
        alarms = state.get("alarms", [])
        alarm_analysis = state.get("alarm_analysis", {})
        correlated_events = state.get("correlated_events", [])
        topology_analysis = state.get("topology_analysis", {})

        # Query knowledge base for similar faults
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

        # Prepare context for LLM analysis
        analysis_context = {
            "alarms": alarms,
            "alarm_analysis": alarm_analysis,
            "correlated_events": correlated_events,
            "topology": topology_analysis,
            "knowledge_base": knowledge_results,
        }

        candidates = []
        llm_reasoning = ""

        # Use LLM for intelligent root cause analysis if available
        if llm_provider is not None:
            try:
                llm_reasoning, candidates = await _perform_llm_analysis(
                    llm_provider, analysis_context
                )
                logger.info("LLM root cause analysis completed successfully")
            except Exception as e:
                logger.warning(f"LLM analysis failed, falling back to rule-based: {e}")
                candidates = _perform_rule_based_analysis(alarms, alarm_analysis, knowledge_results)
        else:
            # Fall back to rule-based analysis
            candidates = _perform_rule_based_analysis(alarms, alarm_analysis, knowledge_results)

        return {
            "phase": DiagnosisPhase.IMPACT_ASSESSMENT,
            "root_cause_candidates": candidates,
            "knowledge_base_results": knowledge_results,
            "context": {
                **state.get("context", {}),
                "llm_reasoning": llm_reasoning,
            },
            "iteration": state.get("iteration", 0) + 1,
        }

    return root_cause_identification_node


async def _perform_llm_analysis(
    llm_provider: LLMProvider,
    analysis_context: dict[str, Any],
) -> tuple[str, list[dict[str, Any]]]:
    """Perform LLM-powered root cause analysis.

    Args:
        llm_provider: The LLM provider instance.
        analysis_context: Context containing all analysis data.

    Returns:
        Tuple of (reasoning_chain, root_cause_candidates).
    """
    # Build the analysis prompt
    system_prompt = """You are an expert power grid fault diagnosis system.
Analyze the provided alarm data, event correlations, topology information, and
historical knowledge to identify the most likely root cause of the fault.

Your analysis should:
1. Consider the temporal sequence of alarms
2. Analyze correlation patterns between equipment
3. Evaluate fault propagation paths based on topology
4. Compare with similar historical cases
5. Provide confidence levels for each potential root cause

Respond in JSON format with the following structure:
{
    "reasoning": "Your step-by-step analysis and reasoning chain",
    "root_causes": [
        {
            "equipment_id": "ID of the suspected faulty equipment",
            "fault_type": "Type of fault identified",
            "confidence": 0.0-1.0,
            "evidence": ["List of supporting evidence"],
            "mechanism": "Explanation of the fault mechanism"
        }
    ]
}"""

    # Format the context for the LLM
    user_message = f"""Please analyze the following fault data and identify the root cause:

## Alarm Information
{json.dumps(analysis_context['alarms'], indent=2, default=str)}

## Alarm Pattern Analysis
{json.dumps(analysis_context['alarm_analysis'], indent=2, default=str)}

## Correlated Events
{json.dumps(analysis_context['correlated_events'], indent=2, default=str)}

## Topology Information
{json.dumps(analysis_context['topology'], indent=2, default=str)}

## Similar Historical Cases
{json.dumps(analysis_context['knowledge_base'], indent=2, default=str)}

Based on this information, identify the most likely root cause(s) of this fault."""

    # Create messages for LLM
    messages = [
        Message(role=MessageRole.SYSTEM, content=system_prompt),
        Message(role=MessageRole.USER, content=user_message),
    ]

    # Configure generation parameters
    config = GenerationConfig(
        temperature=0.3,  # Lower temperature for more deterministic analysis
        max_tokens=2000,
    )

    # Call the LLM
    response = await llm_provider.achat(messages, config)

    # Parse the response
    try:
        # Try to extract JSON from the response
        content = response.content
        # Find JSON block if wrapped in markdown code blocks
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
        root_causes = result.get("root_causes", [])

        # Convert to standard candidate format
        candidates = []
        for rc in root_causes:
            candidates.append(
                {
                    "equipment_id": rc.get("equipment_id", "unknown"),
                    "fault_type": rc.get("fault_type", "unknown"),
                    "confidence": rc.get("confidence", 0.5),
                    "evidence": rc.get("evidence", []),
                    "mechanism": rc.get("mechanism", ""),
                    "source": "llm_analysis",
                }
            )

        return reasoning, candidates

    except (json.JSONDecodeError, KeyError) as e:
        logger.warning(f"Failed to parse LLM response as JSON: {e}")
        # Return the raw response as reasoning with empty candidates
        return response.content, []


def _perform_rule_based_analysis(
    alarms: list[dict[str, Any]],
    alarm_analysis: dict[str, Any],
    knowledge_results: dict[str, Any],
) -> list[dict[str, Any]]:
    """Perform rule-based root cause analysis as fallback.

    Args:
        alarms: List of alarm dictionaries.
        alarm_analysis: Alarm pattern analysis results.
        knowledge_results: Knowledge base query results.

    Returns:
        List of root cause candidates.
    """
    candidates = []

    if alarms:
        # Sort alarms by timestamp to find the first one
        sorted_alarms = sorted(
            alarms,
            key=lambda a: a.get("timestamp", datetime.now().isoformat()),
        )
        first_alarm = sorted_alarms[0]

        # Base confidence on various factors
        confidence = 0.70

        # Boost confidence if alarm analysis shows high correlation
        if alarm_analysis.get("time_correlation", 0) > 0.8:
            confidence += 0.10

        # Boost confidence if knowledge base has similar cases
        similar_cases = knowledge_results.get("similar_cases", [])
        if similar_cases and similar_cases[0].get("similarity", 0) > 0.7:
            confidence += 0.10
            # Use the root cause from similar case
            root_cause_text = similar_cases[0].get("root_cause", first_alarm.get("alarm_type"))
        else:
            root_cause_text = first_alarm.get("alarm_type", "Unknown fault")

        candidates.append(
            {
                "equipment_id": first_alarm.get("equipment_id", "unknown"),
                "fault_type": root_cause_text,
                "confidence": min(confidence, 0.95),
                "evidence": [
                    f"First alarm in sequence: {first_alarm.get('id', 'unknown')}",
                    f"Alarm type: {first_alarm.get('alarm_type', 'unknown')}",
                    f"Time correlation: {alarm_analysis.get('time_correlation', 'N/A')}",
                ],
                "source": "rule_based_analysis",
            }
        )

        # Add knowledge-based common causes as secondary candidates
        common_causes = knowledge_results.get("common_causes", [])
        for cause in common_causes[:2]:  # Top 2 causes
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


async def impact_assessment_node(state: DiagnosisState) -> dict[str, Any]:
    """Assess the impact of the identified fault.

    Args:
        state: Current diagnosis state.

    Returns:
        State updates including impact analysis.
    """
    alarms = state.get("alarms", [])
    topology_analysis = state.get("topology_analysis", {})
    state.get("root_cause_candidates", [])

    # Gather affected equipment
    affected = list(set(a.get("equipment_id", "") for a in alarms if a.get("equipment_id")))

    # Add downstream equipment from topology
    if topology_analysis:
        downstream = topology_analysis.get("downstream", [])
        affected.extend([d.get("id", "") for d in downstream if d.get("id")])

    affected = list(set(affected))  # Remove duplicates

    # Determine impact level based on severity and count
    critical_count = sum(1 for a in alarms if a.get("severity", "").lower() == "critical")
    major_count = sum(1 for a in alarms if a.get("severity", "").lower() == "major")

    if critical_count > 0 or len(affected) > 5:
        impact_level = "high"
    elif major_count > 0 or len(affected) > 2:
        impact_level = "medium"
    else:
        impact_level = "low"

    # Estimate affected customers (simulated)
    estimated_customers = len(affected) * 500  # Rough estimate

    impact_analysis = {
        "affected_equipment_count": len(affected),
        "affected_equipment": affected,
        "estimated_customers_affected": estimated_customers,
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
    }

    logger.info(f"Impact assessment: {impact_level} ({len(affected)} equipment affected)")

    return {
        "phase": DiagnosisPhase.REPORT_GENERATION,
        "impact_analysis": impact_analysis,
        "iteration": state.get("iteration", 0) + 1,
    }


async def report_generation_node(state: DiagnosisState) -> dict[str, Any]:
    """Generate the final diagnosis report.

    Args:
        state: Current diagnosis state.

    Returns:
        State updates including the final diagnosis result.
    """
    incident_id = state.get("incident_id", str(uuid4())[:8])
    root_cause_candidates = state.get("root_cause_candidates", [])
    impact_analysis = state.get("impact_analysis", {})
    knowledge_results = state.get("knowledge_base_results", {})
    context = state.get("context", {})

    # Build the diagnosis result
    if root_cause_candidates:
        primary_candidate = root_cause_candidates[0]

        # Generate recommended actions based on knowledge base and fault type
        recommended_actions = [
            f"Inspect {primary_candidate.get('equipment_id', 'affected equipment')}",
            "Review protection relay settings and operation logs",
            "Conduct insulation and continuity tests",
        ]

        # Add knowledge-based recommendations
        kb_diagnostics = knowledge_results.get("recommended_diagnostics", [])
        recommended_actions.extend(kb_diagnostics[:3])

        # Deduplicate and limit actions
        recommended_actions = list(dict.fromkeys(recommended_actions))[:6]

        result = DiagnosisResult(
            fault_id=incident_id,
            root_cause=(
                f"{primary_candidate.get('fault_type', 'Unknown')} at "
                f"{primary_candidate.get('equipment_id', 'Unknown')}"
            ),
            confidence=primary_candidate.get("confidence", 0.0),
            affected_equipment=impact_analysis.get("affected_equipment", []),
            impact_level=impact_analysis.get("impact_level", "unknown"),
            recommended_actions=recommended_actions,
            evidence=primary_candidate.get("evidence", []),
            llm_reasoning=context.get("llm_reasoning", ""),
            metadata={
                "all_candidates": root_cause_candidates,
                "analysis_source": primary_candidate.get("source", "unknown"),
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

    logger.info(
        f"Diagnosis complete: {result.root_cause} " f"(confidence: {result.confidence:.2f})"
    )

    return {
        "phase": DiagnosisPhase.COMPLETED,
        "status": AgentStatus.COMPLETED,
        "diagnosis_result": result.model_dump(),
    }


async def completed_node(state: DiagnosisState) -> dict[str, Any]:
    """Handle completion of the diagnosis process.

    Args:
        state: Current diagnosis state.

    Returns:
        Final state updates.
    """
    logger.info(f"Diagnosis completed for incident {state.get('incident_id', 'unknown')}")

    return {
        "status": AgentStatus.COMPLETED,
        "updated_at": datetime.now().isoformat(),
    }


async def failed_node(state: DiagnosisState) -> dict[str, Any]:
    """Handle failure of the diagnosis process.

    Args:
        state: Current diagnosis state.

    Returns:
        Final state updates with failure status.
    """
    errors = state.get("errors", [])
    logger.error(f"Diagnosis failed: {errors}")

    return {
        "status": AgentStatus.FAILED,
        "updated_at": datetime.now().isoformat(),
    }


# =============================================================================
# Graph Builder Factory
# =============================================================================


def create_diagnosis_graph(
    llm_provider: Optional[LLMProvider] = None,
    checkpointer: Optional[Any] = None,
):
    """Create and compile the diagnosis LangGraph.

    This factory function creates a phase-driven state machine for fault
    diagnosis using PhaseMachineBuilder. The graph supports:
    - Linear phase transitions through the diagnosis workflow
    - LLM-powered root cause identification (when provider is supplied)
    - Error handling with graceful degradation
    - Optional checkpointing for persistence

    Args:
        llm_provider: Optional LLM provider for intelligent reasoning.
            If not provided, falls back to rule-based analysis.
        checkpointer: Optional LangGraph checkpointer for state persistence.
            Required for features like human-in-the-loop and state recovery.

    Returns:
        Compiled LangGraph StateGraph ready for execution.

    Example:
        from shared.llm import create_provider, get_llm_config
        from langgraph.checkpoint.memory import MemorySaver

        # Create with LLM support
        llm = create_provider(get_llm_config())
        checkpointer = MemorySaver()
        graph = create_diagnosis_graph(llm, checkpointer)

        # Create initial state
        initial_state = create_initial_diagnosis_state(
            incident_id="INC-001",
            alarms=[
                {"id": "A1", "equipment_id": "T1", "alarm_type": "overcurrent"},
            ]
        )

        # Run the diagnosis
        config = {"configurable": {"thread_id": "diagnosis-001"}}
        result = await graph.ainvoke(initial_state, config)
    """
    builder = PhaseMachineBuilder(DiagnosisState, DiagnosisPhase)

    # Set entry phase
    builder.set_entry_phase(DiagnosisPhase.INITIALIZATION)

    # Add phases with transitions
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

    # Root cause identification with LLM integration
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

    # Terminal phases
    builder.add_terminal_phase(DiagnosisPhase.COMPLETED, completed_node)
    builder.add_terminal_phase(DiagnosisPhase.FAILED, failed_node)

    # Set error handler
    builder.set_error_handler(failed_node, error_phase=DiagnosisPhase.FAILED)

    # Build and compile the graph
    return builder.build(checkpointer=checkpointer)


def create_initial_diagnosis_state(
    incident_id: str,
    alarms: list[dict[str, Any] | AlarmInfo],
    max_iterations: int = 20,
    context: Optional[dict[str, Any]] = None,
) -> dict[str, Any]:
    """Create an initial state for the diagnosis graph.

    Args:
        incident_id: The incident identifier.
        alarms: List of alarms to analyze (dict or AlarmInfo).
        max_iterations: Maximum iterations for the graph.
        context: Optional additional context.

    Returns:
        Initial state dictionary ready for graph invocation.

    Example:
        state = create_initial_diagnosis_state(
            incident_id="INC-001",
            alarms=[
                {"id": "A1", "equipment_id": "T1", "alarm_type": "overcurrent",
                 "severity": "critical", "message": "Overcurrent detected"},
            ]
        )
    """
    # Convert AlarmInfo to dict if needed
    alarm_dicts = []
    for alarm in alarms:
        if isinstance(alarm, AlarmInfo):
            alarm_dicts.append(alarm.model_dump(mode="json"))
        elif isinstance(alarm, dict):
            # Ensure timestamp is ISO format string
            if "timestamp" in alarm and isinstance(alarm["timestamp"], datetime):
                alarm = {**alarm, "timestamp": alarm["timestamp"].isoformat()}
            alarm_dicts.append(alarm)
        else:
            raise ValueError(f"Invalid alarm type: {type(alarm)}")

    now = datetime.now().isoformat()

    return {
        "id": str(uuid4()),
        "messages": [],
        "status": AgentStatus.IDLE,
        "phase": DiagnosisPhase.INITIALIZATION,
        "iteration": 0,
        "max_iterations": max_iterations,
        "errors": [],
        "context": context or {},
        "created_at": now,
        "updated_at": now,
        # Diagnosis-specific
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


# =============================================================================
# Convenience Functions
# =============================================================================


async def run_diagnosis(
    incident_id: str,
    alarms: list[dict[str, Any] | AlarmInfo],
    llm_provider: Optional[LLMProvider] = None,
    thread_id: Optional[str] = None,
) -> DiagnosisResult:
    """Run a complete diagnosis workflow.

    This is a convenience function that creates the graph, initializes state,
    and runs the diagnosis to completion.

    Args:
        incident_id: The incident identifier.
        alarms: List of alarms to analyze.
        llm_provider: Optional LLM provider for intelligent reasoning.
        thread_id: Optional thread ID for checkpointing.

    Returns:
        The diagnosis result.

    Example:
        result = await run_diagnosis(
            incident_id="INC-001",
            alarms=[
                {"id": "A1", "equipment_id": "T1", "alarm_type": "overcurrent"},
            ],
            llm_provider=my_llm_provider,
        )
        print(f"Root cause: {result.root_cause}")
    """
    # Create the graph (without checkpointer for simple usage)
    graph = create_diagnosis_graph(llm_provider=llm_provider)

    # Create initial state
    initial_state = create_initial_diagnosis_state(
        incident_id=incident_id,
        alarms=alarms,
    )

    # Prepare config
    config = {}
    if thread_id:
        config["configurable"] = {"thread_id": thread_id}

    # Run the graph
    final_state = await graph.ainvoke(initial_state, config)

    # Extract and return the result
    result_dict = final_state.get("diagnosis_result")
    if result_dict:
        return DiagnosisResult(**result_dict)
    else:
        return DiagnosisResult(
            fault_id=incident_id,
            root_cause="Diagnosis did not complete",
            confidence=0.0,
        )


# =============================================================================
# Module Exports
# =============================================================================


__all__ = [
    # Data models
    "AlarmInfo",
    "DiagnosisResult",
    "DiagnosisPhase",
    "DiagnosisState",
    # Tools
    "analyze_alarms",
    "correlate_events",
    "query_fault_topology",
    "query_fault_knowledge",
    "DIAGNOSIS_TOOLS",
    # Graph creation
    "create_diagnosis_graph",
    "create_initial_diagnosis_state",
    # Convenience
    "run_diagnosis",
]
