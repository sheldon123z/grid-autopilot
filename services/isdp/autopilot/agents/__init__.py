"""Grid-specific agents for autonomous operation.

This module provides specialized agents for:
- Scheduling: Intelligent plan generation and optimization
- Diagnosis: Fault analysis and root cause identification
- Decision: Operational decision support

Agent Versions:
- V1 (Original): Class-based agents using shared.agent.base
- V2 (LangGraph): Graph-based agents using LangGraph with LLM integration
"""

from services.isdp.autopilot.agents.scheduling_agent import (
    GridSchedulingAgent,
    SchedulingState,
    SchedulingTask,
)
from services.isdp.autopilot.agents.diagnosis_agent import (
    GridDiagnosisAgent,
    DiagnosisState,
    DiagnosisResult,
)
from services.isdp.autopilot.agents.decision_agent import (
    GridDecisionAgent,
    DecisionState,
    DecisionRecommendation,
)

# V2 LangGraph-based agents
from services.isdp.autopilot.agents.diagnosis_agent_v2 import (
    # Data models
    AlarmInfo,
    DiagnosisResult as DiagnosisResultV2,
    DiagnosisPhase,
    DiagnosisState as DiagnosisStateV2,
    # Tools
    analyze_alarms,
    correlate_events,
    query_fault_topology,
    query_fault_knowledge,
    DIAGNOSIS_TOOLS,
    # Graph creation
    create_diagnosis_graph,
    create_initial_diagnosis_state,
    # Convenience
    run_diagnosis,
)

from services.isdp.autopilot.agents.decision_agent_v2 import (
    # Data models
    DecisionOption,
    DecisionRecommendation as DecisionRecommendationV2,
    DecisionPhase,
    DecisionState as DecisionStateV2,
    # Tools
    gather_context,
    simulate_option,
    analyze_option_risk,
    check_policies,
    DECISION_TOOLS,
    # Graph creation
    create_decision_graph,
    create_initial_decision_state,
    # Convenience
    run_decision,
)

from services.isdp.autopilot.agents.scheduling_agent_v2 import (
    # Data models
    SchedulingTask as SchedulingTaskV2,
    SchedulingResult,
    SchedulingPhase,
    SchedulingState as SchedulingStateV2,
    # Tools
    query_topology,
    check_constraints,
    assess_risk,
    query_resources,
    SCHEDULING_TOOLS,
    # Graph creation
    create_scheduling_graph,
    create_initial_scheduling_state,
    # Convenience
    run_scheduling,
)

__all__ = [
    # Scheduling (V1)
    "GridSchedulingAgent",
    "SchedulingState",
    "SchedulingTask",
    # Diagnosis (V1)
    "GridDiagnosisAgent",
    "DiagnosisState",
    "DiagnosisResult",
    # Decision (V1)
    "GridDecisionAgent",
    "DecisionState",
    "DecisionRecommendation",
    # Diagnosis V2 (LangGraph)
    "AlarmInfo",
    "DiagnosisResultV2",
    "DiagnosisPhase",
    "DiagnosisStateV2",
    "analyze_alarms",
    "correlate_events",
    "query_fault_topology",
    "query_fault_knowledge",
    "DIAGNOSIS_TOOLS",
    "create_diagnosis_graph",
    "create_initial_diagnosis_state",
    "run_diagnosis",
    # Decision V2 (LangGraph)
    "DecisionOption",
    "DecisionRecommendationV2",
    "DecisionPhase",
    "DecisionStateV2",
    "gather_context",
    "simulate_option",
    "analyze_option_risk",
    "check_policies",
    "DECISION_TOOLS",
    "create_decision_graph",
    "create_initial_decision_state",
    "run_decision",
    # Scheduling V2 (LangGraph)
    "SchedulingTaskV2",
    "SchedulingResult",
    "SchedulingPhase",
    "SchedulingStateV2",
    "query_topology",
    "check_constraints",
    "assess_risk",
    "query_resources",
    "SCHEDULING_TOOLS",
    "create_scheduling_graph",
    "create_initial_scheduling_state",
    "run_scheduling",
]
