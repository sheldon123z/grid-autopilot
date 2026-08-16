"""Grid-specific agents for autonomous operation.

This module provides specialized agents for:
- Scheduling: Intelligent plan generation and optimization
- Diagnosis: Fault analysis and root cause identification
- Decision: Operational decision support

Agent Versions:
- V1 (Original): Class-based agents using shared.agent.base
- V2 (LangGraph): Graph-based agents using LangGraph with LLM integration
"""

from services.isdp.autopilot.agents.decision_agent import (
    DecisionRecommendation,
    DecisionState,
    GridDecisionAgent,
)
from services.isdp.autopilot.agents.decision_agent_v2 import (  # Data models; Graph creation; Tools; Convenience
    DECISION_TOOLS,
    DecisionOption,
    DecisionPhase,
)
from services.isdp.autopilot.agents.decision_agent_v2 import (
    DecisionRecommendation as DecisionRecommendationV2,
)
from services.isdp.autopilot.agents.decision_agent_v2 import (
    DecisionState as DecisionStateV2,
)
from services.isdp.autopilot.agents.decision_agent_v2 import (  # Data models; Graph creation; Tools; Convenience
    analyze_option_risk,
    check_policies,
    create_decision_graph,
    create_initial_decision_state,
    gather_context,
    run_decision,
    simulate_option,
)
from services.isdp.autopilot.agents.diagnosis_agent import (
    DiagnosisResult,
    DiagnosisState,
    GridDiagnosisAgent,
)

# V2 LangGraph-based agents
from services.isdp.autopilot.agents.diagnosis_agent_v2 import (  # Data models; Tools; Graph creation; Convenience
    DIAGNOSIS_TOOLS,
    AlarmInfo,
    DiagnosisPhase,
)
from services.isdp.autopilot.agents.diagnosis_agent_v2 import (
    DiagnosisResult as DiagnosisResultV2,
)
from services.isdp.autopilot.agents.diagnosis_agent_v2 import (
    DiagnosisState as DiagnosisStateV2,
)
from services.isdp.autopilot.agents.diagnosis_agent_v2 import (  # Data models; Tools; Graph creation; Convenience
    analyze_alarms,
    correlate_events,
    create_diagnosis_graph,
    create_initial_diagnosis_state,
    query_fault_knowledge,
    query_fault_topology,
    run_diagnosis,
)
from services.isdp.autopilot.agents.scheduling_agent import (
    GridSchedulingAgent,
    SchedulingState,
    SchedulingTask,
)
from services.isdp.autopilot.agents.scheduling_agent_v2 import (  # Graph creation; Tools; Convenience
    SCHEDULING_TOOLS,
    SchedulingPhase,
    SchedulingResult,
)
from services.isdp.autopilot.agents.scheduling_agent_v2 import (
    SchedulingState as SchedulingStateV2,
)
from services.isdp.autopilot.agents.scheduling_agent_v2 import (
    SchedulingTask as SchedulingTaskV2,  # Data models
)
from services.isdp.autopilot.agents.scheduling_agent_v2 import (  # Graph creation; Tools; Convenience
    assess_risk,
    check_constraints,
    create_initial_scheduling_state,
    create_scheduling_graph,
    query_resources,
    query_topology,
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
