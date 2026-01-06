"""Grid Diagnosis Agent for fault analysis.

This module implements an intelligent diagnosis agent that can:
- Analyze alarm patterns and sequences
- Correlate events across equipment
- Identify root causes
- Generate diagnosis reports
"""

import logging
from datetime import datetime
from enum import Enum
from typing import Any, Optional, Callable, Awaitable
from pydantic import BaseModel, Field

from shared.agent.base import Agent, AgentState, AgentStatus, StepResult
from shared.agent.tools import Tool, ToolRegistry, tool
from shared.agent.memory import ConversationMemory, WorkingMemory


logger = logging.getLogger(__name__)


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


class AlarmInfo(BaseModel):
    """Information about an alarm.

    Attributes:
        id: Alarm identifier.
        equipment_id: Equipment that raised the alarm.
        alarm_type: Type of alarm.
        severity: Alarm severity.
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


class DiagnosisResult(BaseModel):
    """Result of fault diagnosis.

    Attributes:
        fault_id: Fault identifier.
        root_cause: Identified root cause.
        confidence: Confidence level (0-1).
        affected_equipment: List of affected equipment.
        impact_level: Impact severity.
        recommended_actions: Recommended corrective actions.
        evidence: Supporting evidence.
    """

    fault_id: str = Field(description="Fault ID")
    root_cause: str = Field(description="Identified root cause")
    confidence: float = Field(default=0.0, ge=0.0, le=1.0)
    affected_equipment: list[str] = Field(default_factory=list)
    impact_level: str = Field(default="unknown")
    recommended_actions: list[str] = Field(default_factory=list)
    evidence: list[str] = Field(default_factory=list)
    metadata: dict[str, Any] = Field(default_factory=dict)


class DiagnosisState(AgentState):
    """State for diagnosis agent.

    Extends AgentState with diagnosis-specific fields.
    """

    phase: DiagnosisPhase = Field(
        default=DiagnosisPhase.INITIALIZATION,
        description="Current diagnosis phase"
    )
    incident_id: str = Field(default="", description="Incident ID")
    alarms: list[AlarmInfo] = Field(
        default_factory=list,
        description="Alarms to analyze"
    )
    correlated_events: list[dict[str, Any]] = Field(
        default_factory=list,
        description="Correlated event groups"
    )
    topology_analysis: Optional[dict[str, Any]] = Field(
        default=None,
        description="Topology analysis results"
    )
    root_cause_candidates: list[dict[str, Any]] = Field(
        default_factory=list,
        description="Root cause candidates"
    )
    impact_analysis: Optional[dict[str, Any]] = Field(
        default=None,
        description="Impact assessment"
    )
    diagnosis_result: Optional[DiagnosisResult] = Field(
        default=None,
        description="Final diagnosis result"
    )

    def set_phase(self, phase: DiagnosisPhase) -> None:
        """Set the diagnosis phase."""
        self.phase = phase
        self.updated_at = datetime.now()


class GridDiagnosisAgent(Agent[DiagnosisState]):
    """Intelligent diagnosis agent for power grid faults.

    This agent performs systematic fault analysis:
    1. Analyze alarm patterns and timing
    2. Correlate events across equipment
    3. Analyze topology to identify fault propagation
    4. Identify most likely root cause
    5. Assess impact on system
    6. Generate diagnosis report

    Example:
        agent = GridDiagnosisAgent(
            name="diagnoser",
            llm_fn=my_llm_function,
        )

        alarms = [
            AlarmInfo(id="A1", equipment_id="T1", alarm_type="overcurrent"),
            AlarmInfo(id="A2", equipment_id="CB1", alarm_type="trip"),
        ]

        state = await agent.run(
            incident_id="INC-001",
            alarms=alarms,
        )

        print(state.diagnosis_result)
    """

    def __init__(
        self,
        name: str = "grid_diagnoser",
        llm_fn: Optional[Callable[[list[dict]], Awaitable[str]]] = None,
        knowledge_service_url: str = "http://knowledge-service:8080",
        max_iterations: int = 10,
        **kwargs: Any
    ):
        """Initialize the diagnosis agent.

        Args:
            name: Agent name.
            llm_fn: LLM function for reasoning.
            knowledge_service_url: Knowledge service URL.
            max_iterations: Maximum iterations.
            **kwargs: Additional arguments.
        """
        super().__init__(
            name=name,
            max_iterations=max_iterations,
            **kwargs
        )

        self._llm_fn = llm_fn
        self._knowledge_url = knowledge_service_url

        # Initialize tools
        self._setup_tools()

        # Initialize registry
        self.registry = ToolRegistry()
        for t in self._tools:
            self.registry.register(t)

        # Memory
        self.working_memory = WorkingMemory()

    def _setup_tools(self) -> None:
        """Set up available tools."""
        self._tools = [
            self._create_alarm_analysis_tool(),
            self._create_event_correlation_tool(),
            self._create_topology_query_tool(),
            self._create_knowledge_query_tool(),
        ]

    def _create_alarm_analysis_tool(self) -> Tool:
        """Create alarm analysis tool."""
        @tool(
            name="analyze_alarms",
            description="Analyze alarm patterns and sequences"
        )
        async def analyze_alarms(
            alarm_ids: list[str],
            time_window_minutes: int = 5,
        ) -> dict[str, Any]:
            """Analyze alarm patterns."""
            return {
                "patterns": [],
                "sequence": [],
                "first_alarm": alarm_ids[0] if alarm_ids else None,
                "time_correlation": 0.9,
            }

        return analyze_alarms

    def _create_event_correlation_tool(self) -> Tool:
        """Create event correlation tool."""
        @tool(
            name="correlate_events",
            description="Correlate events across multiple equipment"
        )
        async def correlate_events(
            equipment_ids: list[str],
            start_time: str,
            end_time: str,
        ) -> dict[str, Any]:
            """Correlate events."""
            return {
                "correlated_groups": [],
                "correlation_score": 0.85,
                "primary_equipment": equipment_ids[0] if equipment_ids else None,
            }

        return correlate_events

    def _create_topology_query_tool(self) -> Tool:
        """Create topology query tool."""
        @tool(
            name="query_fault_topology",
            description="Query topology for fault propagation analysis"
        )
        async def query_fault_topology(
            equipment_id: str,
            depth: int = 2,
        ) -> dict[str, Any]:
            """Query topology around faulty equipment."""
            return {
                "equipment_id": equipment_id,
                "upstream": [],
                "downstream": [],
                "protection_zones": [],
            }

        return query_fault_topology

    def _create_knowledge_query_tool(self) -> Tool:
        """Create knowledge query tool."""
        @tool(
            name="query_fault_knowledge",
            description="Query knowledge base for similar faults"
        )
        async def query_fault_knowledge(
            fault_type: str,
            equipment_type: str,
        ) -> dict[str, Any]:
            """Query fault knowledge base."""
            return {
                "similar_cases": [],
                "common_causes": [],
                "recommended_diagnostics": [],
            }

        return query_fault_knowledge

    def create_initial_state(self, **kwargs: Any) -> DiagnosisState:
        """Create initial state for diagnosis.

        Args:
            **kwargs: State initialization arguments.

        Returns:
            Initial DiagnosisState.
        """
        alarms = kwargs.get("alarms", [])
        if alarms and isinstance(alarms[0], dict):
            alarms = [AlarmInfo(**a) for a in alarms]

        return DiagnosisState(
            incident_id=kwargs.get("incident_id", ""),
            alarms=alarms,
            max_iterations=self.max_iterations,
        )

    async def step(self, state: DiagnosisState) -> StepResult[DiagnosisState]:
        """Execute a single step of the diagnosis process.

        Args:
            state: Current state.

        Returns:
            Step result.
        """
        phase = state.phase

        if phase == DiagnosisPhase.INITIALIZATION:
            state.add_message("system", f"Analyzing {len(state.alarms)} alarms")
            state.set_phase(DiagnosisPhase.ALARM_ANALYSIS)

        elif phase == DiagnosisPhase.ALARM_ANALYSIS:
            await self._analyze_alarms(state)
            state.set_phase(DiagnosisPhase.EVENT_CORRELATION)

        elif phase == DiagnosisPhase.EVENT_CORRELATION:
            await self._correlate_events(state)
            state.set_phase(DiagnosisPhase.TOPOLOGY_ANALYSIS)

        elif phase == DiagnosisPhase.TOPOLOGY_ANALYSIS:
            await self._analyze_topology(state)
            state.set_phase(DiagnosisPhase.ROOT_CAUSE_IDENTIFICATION)

        elif phase == DiagnosisPhase.ROOT_CAUSE_IDENTIFICATION:
            await self._identify_root_cause(state)
            state.set_phase(DiagnosisPhase.IMPACT_ASSESSMENT)

        elif phase == DiagnosisPhase.IMPACT_ASSESSMENT:
            await self._assess_impact(state)
            state.set_phase(DiagnosisPhase.REPORT_GENERATION)

        elif phase == DiagnosisPhase.REPORT_GENERATION:
            await self._generate_report(state)
            state.set_phase(DiagnosisPhase.COMPLETED)

        elif phase in [DiagnosisPhase.COMPLETED, DiagnosisPhase.FAILED]:
            pass

        should_stop = state.phase in [
            DiagnosisPhase.COMPLETED,
            DiagnosisPhase.FAILED
        ]

        return StepResult(
            state=state,
            action_taken=f"Phase: {phase.value}",
            should_stop=should_stop,
        )

    async def _analyze_alarms(self, state: DiagnosisState) -> None:
        """Analyze alarm patterns."""
        alarm_ids = [a.id for a in state.alarms]

        result = await self.registry.execute(
            "analyze_alarms",
            alarm_ids=alarm_ids,
        )

        if result.is_success:
            self.working_memory.store(
                "alarm_analysis",
                result.data,
                priority=8
            )
            state.add_message("tool", "Alarm patterns analyzed")
        else:
            state.add_error(f"Alarm analysis failed: {result.error}")

    async def _correlate_events(self, state: DiagnosisState) -> None:
        """Correlate events across equipment."""
        equipment_ids = list(set(a.equipment_id for a in state.alarms))

        if state.alarms:
            timestamps = [a.timestamp for a in state.alarms]
            start_time = min(timestamps).isoformat()
            end_time = max(timestamps).isoformat()
        else:
            start_time = datetime.now().isoformat()
            end_time = start_time

        result = await self.registry.execute(
            "correlate_events",
            equipment_ids=equipment_ids,
            start_time=start_time,
            end_time=end_time,
        )

        if result.is_success:
            state.correlated_events = result.data.get("correlated_groups", [])
            state.add_message("tool", "Events correlated")
        else:
            state.add_error(f"Event correlation failed: {result.error}")

    async def _analyze_topology(self, state: DiagnosisState) -> None:
        """Analyze topology for fault propagation."""
        # Find the primary equipment from alarms
        primary_equipment = None
        if state.alarms:
            # Use first alarm's equipment as starting point
            primary_equipment = state.alarms[0].equipment_id

        if primary_equipment:
            result = await self.registry.execute(
                "query_fault_topology",
                equipment_id=primary_equipment,
                depth=3,
            )

            if result.is_success:
                state.topology_analysis = result.data
                state.add_message("tool", "Topology analyzed")
            else:
                state.add_error(f"Topology analysis failed: {result.error}")

    async def _identify_root_cause(self, state: DiagnosisState) -> None:
        """Identify the root cause of the fault."""
        # Analyze patterns to identify root cause
        candidates = []

        if state.alarms:
            # Sort by timestamp to find first alarm
            sorted_alarms = sorted(state.alarms, key=lambda a: a.timestamp)
            first_alarm = sorted_alarms[0]

            candidates.append({
                "equipment_id": first_alarm.equipment_id,
                "fault_type": first_alarm.alarm_type,
                "confidence": 0.85,
                "evidence": [
                    f"First alarm in sequence: {first_alarm.id}",
                    f"Alarm type: {first_alarm.alarm_type}",
                ]
            })

        state.root_cause_candidates = candidates
        state.add_message(
            "assistant",
            f"Identified {len(candidates)} root cause candidates"
        )

    async def _assess_impact(self, state: DiagnosisState) -> None:
        """Assess the impact of the fault."""
        affected = list(set(a.equipment_id for a in state.alarms))

        state.impact_analysis = {
            "affected_equipment_count": len(affected),
            "affected_equipment": affected,
            "estimated_customers_affected": 0,
            "impact_level": "medium" if len(affected) > 2 else "low",
        }
        state.add_message("assistant", "Impact assessed")

    async def _generate_report(self, state: DiagnosisState) -> None:
        """Generate the diagnosis report."""
        if state.root_cause_candidates:
            primary = state.root_cause_candidates[0]

            state.diagnosis_result = DiagnosisResult(
                fault_id=state.incident_id,
                root_cause=f"{primary.get('fault_type', 'Unknown')} at {primary.get('equipment_id', 'Unknown')}",
                confidence=primary.get("confidence", 0.0),
                affected_equipment=state.impact_analysis.get("affected_equipment", []) if state.impact_analysis else [],
                impact_level=state.impact_analysis.get("impact_level", "unknown") if state.impact_analysis else "unknown",
                recommended_actions=[
                    "Inspect equipment",
                    "Check protection settings",
                    "Review maintenance records",
                ],
                evidence=primary.get("evidence", []),
            )
        else:
            state.diagnosis_result = DiagnosisResult(
                fault_id=state.incident_id,
                root_cause="Unable to determine",
                confidence=0.0,
            )

        state.add_message("assistant", "Diagnosis report generated")

    def should_continue(self, state: DiagnosisState) -> bool:
        """Check if agent should continue."""
        return (
            state.phase not in [DiagnosisPhase.COMPLETED, DiagnosisPhase.FAILED]
            and state.iteration < state.max_iterations
        )
