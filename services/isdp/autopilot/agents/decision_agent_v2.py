"""Grid Decision Agent V2 - LangGraph Implementation.

This module implements an intelligent decision support agent using LangGraph
with integrated LLM reasoning capabilities. It supports operational decision-making
through:
- Context gathering for situational awareness
- LLM-powered option generation
- Multi-criteria option evaluation
- Risk analysis and policy compliance checking
- Recommendation formulation with confidence scores
- LLM-powered explanation generation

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


class DecisionOption(BaseModel):
    """A decision option to evaluate.

    Attributes:
        id: Option identifier.
        name: Option name.
        description: Option description.
        actions: List of actions in this option.
        estimated_duration_minutes: Estimated duration.
        resource_requirements: Required resources.
        risk_level: Risk level (low, medium, high).
        benefits: Expected benefits.
        drawbacks: Potential drawbacks.
        score: Overall score (0-1).
    """

    id: str = Field(description="Option ID")
    name: str = Field(description="Option name")
    description: str = Field(default="", description="Description")
    actions: list[str] = Field(default_factory=list)
    estimated_duration_minutes: int = Field(default=0)
    resource_requirements: list[str] = Field(default_factory=list)
    risk_level: str = Field(default="medium")
    benefits: list[str] = Field(default_factory=list)
    drawbacks: list[str] = Field(default_factory=list)
    score: float = Field(default=0.0, ge=0.0, le=1.0)


class DecisionRecommendation(BaseModel):
    """A decision recommendation.

    Attributes:
        decision_id: Decision identifier.
        recommended_option: Recommended option.
        confidence: Confidence level (0-1).
        rationale: Decision rationale.
        alternatives: Alternative options.
        risk_mitigation: Risk mitigation measures.
        success_criteria: Criteria for success.
        monitoring_points: What to monitor.
        llm_reasoning: LLM's reasoning chain.
        metadata: Additional metadata.
    """

    decision_id: str = Field(description="Decision ID")
    recommended_option: DecisionOption = Field(description="Recommended option")
    confidence: float = Field(default=0.0, ge=0.0, le=1.0)
    rationale: str = Field(default="", description="Decision rationale")
    alternatives: list[DecisionOption] = Field(default_factory=list)
    risk_mitigation: list[str] = Field(default_factory=list)
    success_criteria: list[str] = Field(default_factory=list)
    monitoring_points: list[str] = Field(default_factory=list)
    llm_reasoning: str = Field(default="", description="LLM reasoning chain")
    metadata: dict[str, Any] = Field(default_factory=dict)


class DecisionPhase(str, Enum):
    """Phases of the decision process."""

    INITIALIZATION = "initialization"
    CONTEXT_GATHERING = "context_gathering"
    OPTION_GENERATION = "option_generation"
    OPTION_EVALUATION = "option_evaluation"
    RISK_ANALYSIS = "risk_analysis"
    RECOMMENDATION = "recommendation"
    EXPLANATION = "explanation"
    COMPLETED = "completed"
    FAILED = "failed"


# =============================================================================
# State Definition (LangGraph TypedDict)
# =============================================================================


class DecisionState(TypedDict, total=False):
    """LangGraph-compatible state for decision agent.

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

    # Decision-specific fields
    phase: DecisionPhase
    decision_id: str
    problem_statement: str
    constraints: list[str]
    objectives: list[str]
    decision_context: dict[str, Any]
    options: list[dict[str, Any]]  # Serialized DecisionOption
    evaluation_results: dict[str, Any]
    risk_analysis: dict[str, Any]
    recommendation: Optional[dict[str, Any]]  # Serialized DecisionRecommendation


# =============================================================================
# Tool Definitions (LangChain @tool decorator)
# =============================================================================


@tool
async def gather_context(
    equipment_ids: list[str],
    include_history: bool = True,
) -> dict[str, Any]:
    """Gather operational context for decision making.

    Args:
        equipment_ids: List of equipment IDs to gather context for.
        include_history: Whether to include historical data.

    Returns:
        Dictionary containing current status, recent events, load conditions,
        and weather information.
    """
    logger.info(f"Gathering context for {len(equipment_ids)} equipment")

    # In production, this would query the SCADA/EMS and other systems
    return {
        "current_status": {
            "equipment_states": {eid: "normal" for eid in equipment_ids},
            "system_load_percent": 75.5,
            "available_reserve_mw": 150.0,
        },
        "recent_events": [
            {
                "event_id": "EVT-001",
                "type": "fault",
                "equipment_id": equipment_ids[0] if equipment_ids else "unknown",
                "timestamp": datetime.now().isoformat(),
            }
        ],
        "load_conditions": {
            "peak_load_mw": 850.0,
            "current_load_mw": 642.0,
            "forecast_next_hour_mw": 680.0,
        },
        "weather": {
            "temperature_c": 28.5,
            "humidity_percent": 65,
            "wind_speed_ms": 3.2,
            "conditions": "partly_cloudy",
        },
        "context_timestamp": datetime.now().isoformat(),
    }


@tool
async def simulate_option(
    option_id: str,
    actions: list[str],
    parameters: dict[str, Any],
) -> dict[str, Any]:
    """Simulate an operational option to assess feasibility.

    Args:
        option_id: The option identifier.
        actions: List of actions to simulate.
        parameters: Additional simulation parameters.

    Returns:
        Dictionary containing simulation results including feasibility,
        duration estimates, power flow status, and potential violations.
    """
    logger.info(f"Simulating option {option_id} with {len(actions)} actions")

    # In production, this would run power flow simulation
    return {
        "option_id": option_id,
        "feasible": True,
        "estimated_duration_minutes": 30,
        "power_flow_ok": True,
        "voltage_violations": [],
        "overloads": [],
        "thermal_margins": {
            "min_margin_percent": 15.0,
            "critical_elements": [],
        },
        "stability_ok": True,
        "simulation_timestamp": datetime.now().isoformat(),
    }


@tool
async def analyze_option_risk(
    option_id: str,
    actions: list[str],
) -> dict[str, Any]:
    """Analyze risk associated with an operational option.

    Args:
        option_id: The option identifier.
        actions: List of actions to analyze.

    Returns:
        Dictionary containing risk assessment including score, level,
        risk factors, and recommended mitigations.
    """
    logger.info(f"Analyzing risk for option {option_id}")

    # In production, this would perform comprehensive risk analysis
    return {
        "option_id": option_id,
        "risk_score": 0.3,
        "risk_level": "low",
        "risk_factors": [
            {
                "factor": "switching_complexity",
                "severity": "low",
                "description": "Standard switching sequence",
            }
        ],
        "mitigations": [
            "Verify breaker status before switching",
            "Confirm load levels before transfer",
            "Have backup plan ready",
        ],
        "safety_score": 0.85,
        "environmental_impact": "minimal",
        "analysis_timestamp": datetime.now().isoformat(),
    }


@tool
async def check_policies(
    option_id: str,
    actions: list[str],
) -> dict[str, Any]:
    """Check option against operational policies and procedures.

    Args:
        option_id: The option identifier.
        actions: List of actions to check.

    Returns:
        Dictionary containing compliance status, any violations,
        warnings, and required approvals.
    """
    logger.info(f"Checking policies for option {option_id}")

    # In production, this would check against operational procedures
    return {
        "option_id": option_id,
        "compliant": True,
        "violations": [],
        "warnings": [
            {
                "code": "WARN-001",
                "message": "Action may require coordination with adjacent area",
                "severity": "info",
            }
        ],
        "approvals_required": [],
        "relevant_procedures": [
            "OP-101: Standard Switching Procedures",
            "OP-203: Load Transfer Guidelines",
        ],
        "check_timestamp": datetime.now().isoformat(),
    }


# List of all tools for external access
DECISION_TOOLS = [
    gather_context,
    simulate_option,
    analyze_option_risk,
    check_policies,
]


# =============================================================================
# Phase Node Functions
# =============================================================================


async def initialization_node(state: DecisionState) -> dict[str, Any]:
    """Initialize the decision process.

    Validates inputs and prepares the state for analysis.

    Args:
        state: Current decision state.

    Returns:
        State updates including phase transition.
    """
    decision_id = state.get("decision_id", "unknown")
    problem_statement = state.get("problem_statement", "")

    logger.info(f"Initializing decision {decision_id}: {problem_statement}")

    if not problem_statement:
        return {
            "phase": DecisionPhase.FAILED,
            "status": AgentStatus.FAILED,
            "errors": ["No problem statement provided for decision"],
        }

    return {
        "phase": DecisionPhase.CONTEXT_GATHERING,
        "status": AgentStatus.RUNNING,
        "iteration": state.get("iteration", 0) + 1,
    }


async def context_gathering_node(state: DecisionState) -> dict[str, Any]:
    """Gather operational context for the decision.

    Args:
        state: Current decision state.

    Returns:
        State updates including gathered context.
    """
    decision_context = state.get("decision_context", {})
    equipment_ids = decision_context.get("equipment_ids", [])

    logger.info(f"Gathering context for {len(equipment_ids)} equipment")

    try:
        context_result = await gather_context.ainvoke(
            {
                "equipment_ids": equipment_ids,
                "include_history": True,
            }
        )

        # Merge with existing context
        updated_context = {**decision_context, **context_result}

        return {
            "phase": DecisionPhase.OPTION_GENERATION,
            "decision_context": updated_context,
            "iteration": state.get("iteration", 0) + 1,
        }

    except Exception as e:
        logger.error(f"Context gathering failed: {e}")
        return {
            "errors": [f"Context gathering error: {str(e)}"],
            "phase": DecisionPhase.OPTION_GENERATION,  # Continue despite error
        }


def _create_option_generation_node(llm_provider: Optional[LLMProvider] = None):
    """Create the option generation node with optional LLM.

    Args:
        llm_provider: Optional LLM provider for intelligent option generation.

    Returns:
        Async node function for option generation.
    """

    async def option_generation_node(state: DecisionState) -> dict[str, Any]:
        """Generate decision options using LLM.

        This node uses LLM to generate context-aware decision options
        based on the problem statement, constraints, and objectives.

        Args:
            state: Current decision state.

        Returns:
            State updates including generated options.
        """
        decision_id = state.get("decision_id", str(uuid4())[:8])
        problem_statement = state.get("problem_statement", "")
        constraints = state.get("constraints", [])
        objectives = state.get("objectives", [])
        decision_context = state.get("decision_context", {})

        options = []

        # Use LLM for intelligent option generation if available
        if llm_provider is not None:
            try:
                options = await _generate_options_with_llm(
                    llm_provider,
                    decision_id,
                    problem_statement,
                    constraints,
                    objectives,
                    decision_context,
                )
                logger.info(f"LLM generated {len(options)} options")
            except Exception as e:
                logger.warning(f"LLM option generation failed, using fallback: {e}")
                options = _generate_default_options(decision_id, problem_statement)
        else:
            # Fall back to default option generation
            options = _generate_default_options(decision_id, problem_statement)

        # Convert to serializable format
        options_dict = [opt.model_dump() for opt in options]

        return {
            "phase": DecisionPhase.OPTION_EVALUATION,
            "options": options_dict,
            "iteration": state.get("iteration", 0) + 1,
        }

    return option_generation_node


async def _generate_options_with_llm(
    llm_provider: LLMProvider,
    decision_id: str,
    problem_statement: str,
    constraints: list[str],
    objectives: list[str],
    context: dict[str, Any],
) -> list[DecisionOption]:
    """Generate decision options using LLM.

    Args:
        llm_provider: The LLM provider instance.
        decision_id: Decision identifier for option IDs.
        problem_statement: The problem to solve.
        constraints: Decision constraints.
        objectives: Decision objectives.
        context: Operational context.

    Returns:
        List of generated DecisionOption objects.
    """
    system_prompt = """You are an expert power grid operations decision support system.
Generate feasible operational options to address the given problem.

For each option, consider:
1. Technical feasibility and safety
2. Duration and resource requirements
3. Risk level and potential issues
4. Benefits and drawbacks

Respond in JSON format with the following structure:
{
    "options": [
        {
            "name": "Option name",
            "description": "Detailed description",
            "actions": ["Action 1", "Action 2", ...],
            "estimated_duration_minutes": 30,
            "resource_requirements": ["Resource 1", ...],
            "risk_level": "low|medium|high",
            "benefits": ["Benefit 1", ...],
            "drawbacks": ["Drawback 1", ...]
        }
    ]
}

Generate 3-4 distinct options with varying trade-offs between speed, safety, and resource usage."""

    user_message = f"""Please generate operational options for the following decision:

## Problem Statement
{problem_statement}

## Constraints
{json.dumps(constraints, indent=2) if constraints else "No specific constraints"}

## Objectives
{json.dumps(objectives, indent=2) if objectives else "No specific objectives"}

## Current Context
{json.dumps(context, indent=2, default=str)}

Generate feasible options to address this problem."""

    messages = [
        Message(role=MessageRole.SYSTEM, content=system_prompt),
        Message(role=MessageRole.USER, content=user_message),
    ]

    config = GenerationConfig(
        temperature=0.5,  # Allow some creativity for option generation
        max_tokens=2000,
    )

    response = await llm_provider.achat(messages, config)

    # Parse the response
    try:
        content = response.content
        # Extract JSON from potential markdown code blocks
        if "```json" in content:
            json_start = content.find("```json") + 7
            json_end = content.find("```", json_start)
            content = content[json_start:json_end].strip()
        elif "```" in content:
            json_start = content.find("```") + 3
            json_end = content.find("```", json_start)
            content = content[json_start:json_end].strip()

        result = json.loads(content)
        raw_options = result.get("options", [])

        options = []
        for i, opt in enumerate(raw_options):
            options.append(
                DecisionOption(
                    id=f"{decision_id}-opt{i+1}",
                    name=opt.get("name", f"Option {i+1}"),
                    description=opt.get("description", ""),
                    actions=opt.get("actions", []),
                    estimated_duration_minutes=opt.get("estimated_duration_minutes", 30),
                    resource_requirements=opt.get("resource_requirements", []),
                    risk_level=opt.get("risk_level", "medium"),
                    benefits=opt.get("benefits", []),
                    drawbacks=opt.get("drawbacks", []),
                )
            )

        return options

    except (json.JSONDecodeError, KeyError) as e:
        logger.warning(f"Failed to parse LLM response: {e}")
        return []


def _generate_default_options(decision_id: str, problem_statement: str) -> list[DecisionOption]:
    """Generate default options as fallback.

    Args:
        decision_id: Decision identifier.
        problem_statement: Problem description (used for context).

    Returns:
        List of default DecisionOption objects.
    """
    return [
        DecisionOption(
            id=f"{decision_id}-opt1",
            name="Quick Restoration",
            description="Fast restoration using backup paths",
            actions=[
                "Isolate faulted section",
                "Close backup tie switch",
                "Verify voltage levels",
            ],
            estimated_duration_minutes=30,
            resource_requirements=["switching_operator"],
            risk_level="low",
            benefits=["Fast restoration", "Minimal customer impact"],
            drawbacks=["May reduce reserve capacity"],
        ),
        DecisionOption(
            id=f"{decision_id}-opt2",
            name="Thorough Restoration",
            description="Complete restoration with inspection",
            actions=[
                "Isolate faulted section",
                "Inspect affected equipment",
                "Repair if possible",
                "Restore through normal path",
            ],
            estimated_duration_minutes=120,
            resource_requirements=["switching_operator", "line_crew", "inspector"],
            risk_level="low",
            benefits=["Complete repair", "Normal configuration"],
            drawbacks=["Longer outage duration"],
        ),
        DecisionOption(
            id=f"{decision_id}-opt3",
            name="Load Transfer",
            description="Transfer load to adjacent feeders",
            actions=[
                "Open affected feeder",
                "Close inter-tie switches",
                "Balance load across feeders",
            ],
            estimated_duration_minutes=45,
            resource_requirements=["switching_operator", "dispatcher"],
            risk_level="medium",
            benefits=["Flexible", "Maintains some redundancy"],
            drawbacks=["Increased loading on other feeders"],
        ),
    ]


async def option_evaluation_node(state: DecisionState) -> dict[str, Any]:
    """Evaluate each generated option.

    Args:
        state: Current decision state.

    Returns:
        State updates including evaluation results.
    """
    options = state.get("options", [])
    evaluation_results = {}

    logger.info(f"Evaluating {len(options)} options")

    for option_dict in options:
        option_id = option_dict.get("id", "unknown")
        actions = option_dict.get("actions", [])

        try:
            # Simulate the option
            sim_result = await simulate_option.ainvoke(
                {
                    "option_id": option_id,
                    "actions": actions,
                    "parameters": {},
                }
            )

            # Check policies
            policy_result = await check_policies.ainvoke(
                {
                    "option_id": option_id,
                    "actions": actions,
                }
            )

            feasible = sim_result.get("feasible", False)
            compliant = policy_result.get("compliant", False)

            # Calculate score based on multiple factors
            score = 0.0
            if feasible and compliant:
                # Duration factor (shorter is better)
                duration = option_dict.get("estimated_duration_minutes", 60)
                duration_score = max(0, 1 - (duration / 240))  # 4 hour baseline

                # Risk factor
                risk_scores = {"low": 0.9, "medium": 0.6, "high": 0.3}
                risk_level = option_dict.get("risk_level", "medium")
                risk_score = risk_scores.get(risk_level, 0.5)

                # Resource factor (fewer resources is simpler)
                resources = option_dict.get("resource_requirements", [])
                resource_score = max(0, 1 - (len(resources) / 5))

                score = (duration_score + risk_score + resource_score) / 3

            evaluation_results[option_id] = {
                "feasible": feasible,
                "compliant": compliant,
                "score": score,
                "simulation": sim_result,
                "policy": policy_result,
            }

            # Update the option with its score
            option_dict["score"] = score

        except Exception as e:
            logger.warning(f"Error evaluating option {option_id}: {e}")
            evaluation_results[option_id] = {
                "feasible": False,
                "compliant": False,
                "score": 0.0,
                "error": str(e),
            }

    return {
        "phase": DecisionPhase.RISK_ANALYSIS,
        "options": options,  # Updated with scores
        "evaluation_results": evaluation_results,
        "iteration": state.get("iteration", 0) + 1,
    }


async def risk_analysis_node(state: DecisionState) -> dict[str, Any]:
    """Analyze risks for top options.

    Args:
        state: Current decision state.

    Returns:
        State updates including risk analysis results.
    """
    options = state.get("options", [])
    risk_analysis = {}

    # Sort options by score and analyze top 3
    sorted_options = sorted(options, key=lambda o: o.get("score", 0), reverse=True)
    top_options = sorted_options[:3]

    logger.info(f"Analyzing risk for top {len(top_options)} options")

    for option in top_options:
        option_id = option.get("id", "unknown")
        actions = option.get("actions", [])

        try:
            result = await analyze_option_risk.ainvoke(
                {
                    "option_id": option_id,
                    "actions": actions,
                }
            )
            risk_analysis[option_id] = result

        except Exception as e:
            logger.warning(f"Risk analysis failed for {option_id}: {e}")
            risk_analysis[option_id] = {
                "risk_score": 0.5,
                "risk_level": "unknown",
                "error": str(e),
            }

    return {
        "phase": DecisionPhase.RECOMMENDATION,
        "risk_analysis": risk_analysis,
        "iteration": state.get("iteration", 0) + 1,
    }


async def recommendation_node(state: DecisionState) -> dict[str, Any]:
    """Make a decision recommendation.

    Args:
        state: Current decision state.

    Returns:
        State updates including recommendation or failure status.
    """
    decision_id = state.get("decision_id", str(uuid4())[:8])
    options = state.get("options", [])
    risk_analysis = state.get("risk_analysis", {})
    evaluation_results = state.get("evaluation_results", {})

    # Find feasible options with positive scores
    feasible_options = [
        o
        for o in options
        if evaluation_results.get(o.get("id", ""), {}).get("feasible", False)
        and o.get("score", 0) > 0
    ]

    if not feasible_options:
        logger.warning("No feasible options found")
        return {
            "phase": DecisionPhase.FAILED,
            "status": AgentStatus.FAILED,
            "errors": ["No feasible options available"],
        }

    # Select best option
    best_option_dict = max(feasible_options, key=lambda o: o.get("score", 0))
    best_option = DecisionOption(**best_option_dict)

    # Get alternatives
    alternatives = [DecisionOption(**o) for o in feasible_options if o.get("id") != best_option.id]
    alternatives.sort(key=lambda o: o.score, reverse=True)

    # Get risk mitigations
    risk_info = risk_analysis.get(best_option.id, {})
    mitigations = risk_info.get("mitigations", [])

    recommendation = DecisionRecommendation(
        decision_id=decision_id,
        recommended_option=best_option,
        confidence=best_option.score,
        alternatives=alternatives[:2],
        risk_mitigation=mitigations,
        success_criteria=[
            "Power restored to all customers",
            "No equipment overloads",
            "Voltage within limits",
        ],
        monitoring_points=[
            "Feeder loading",
            "Voltage levels",
            "Customer complaints",
        ],
        metadata={
            "evaluation_results": evaluation_results.get(best_option.id, {}),
            "risk_analysis": risk_info,
        },
    )

    logger.info(f"Recommendation prepared: {best_option.name} (score: {best_option.score:.2f})")

    return {
        "phase": DecisionPhase.EXPLANATION,
        "recommendation": recommendation.model_dump(),
        "iteration": state.get("iteration", 0) + 1,
    }


def _create_explanation_node(llm_provider: Optional[LLMProvider] = None):
    """Create the explanation generation node with optional LLM.

    Args:
        llm_provider: Optional LLM provider for intelligent explanation.

    Returns:
        Async node function for explanation generation.
    """

    async def explanation_node(state: DecisionState) -> dict[str, Any]:
        """Generate explanation for the recommendation using LLM.

        Args:
            state: Current decision state.

        Returns:
            State updates including rationale and LLM reasoning.
        """
        recommendation_dict = state.get("recommendation")
        if recommendation_dict is None:
            return {
                "phase": DecisionPhase.FAILED,
                "status": AgentStatus.FAILED,
                "errors": ["No recommendation to explain"],
            }

        problem_statement = state.get("problem_statement", "")
        constraints = state.get("constraints", [])
        objectives = state.get("objectives", [])
        options = state.get("options", [])

        recommendation = DecisionRecommendation(**recommendation_dict)
        opt = recommendation.recommended_option

        # Use LLM for intelligent explanation if available
        if llm_provider is not None:
            try:
                rationale, llm_reasoning = await _generate_explanation_with_llm(
                    llm_provider,
                    problem_statement,
                    constraints,
                    objectives,
                    options,
                    recommendation,
                )
                recommendation.rationale = rationale
                recommendation.llm_reasoning = llm_reasoning
                logger.info("LLM explanation generated successfully")

            except Exception as e:
                logger.warning(f"LLM explanation failed, using default: {e}")
                recommendation.rationale = _generate_default_rationale(opt)
        else:
            # Generate default explanation
            recommendation.rationale = _generate_default_rationale(opt)

        return {
            "phase": DecisionPhase.COMPLETED,
            "status": AgentStatus.COMPLETED,
            "recommendation": recommendation.model_dump(),
            "iteration": state.get("iteration", 0) + 1,
        }

    return explanation_node


async def _generate_explanation_with_llm(
    llm_provider: LLMProvider,
    problem_statement: str,
    constraints: list[str],
    objectives: list[str],
    options: list[dict[str, Any]],
    recommendation: DecisionRecommendation,
) -> tuple[str, str]:
    """Generate explanation using LLM.

    Args:
        llm_provider: The LLM provider instance.
        problem_statement: The original problem.
        constraints: Decision constraints.
        objectives: Decision objectives.
        options: All evaluated options.
        recommendation: The recommendation to explain.

    Returns:
        Tuple of (rationale, reasoning_chain).
    """
    system_prompt = """You are an expert power grid operations decision analyst.
Explain why a particular operational option was recommended over alternatives.

Your explanation should:
1. Clearly state the recommended action
2. Explain the key factors that led to this recommendation
3. Address how it meets the stated objectives and constraints
4. Acknowledge trade-offs and limitations
5. Provide confidence in the recommendation

Respond in JSON format:
{
    "rationale": "A clear, concise explanation suitable for operators (2-3 paragraphs)",
    "reasoning_chain": "Your detailed step-by-step reasoning process"
}"""

    opt = recommendation.recommended_option
    alternatives_summary = [
        {"name": alt.name, "score": alt.score} for alt in recommendation.alternatives
    ]

    user_message = f"""Please explain the following decision recommendation:

## Problem
{problem_statement}

## Constraints
{json.dumps(constraints, indent=2) if constraints else "None specified"}

## Objectives
{json.dumps(objectives, indent=2) if objectives else "None specified"}

## Recommended Option
- Name: {opt.name}
- Description: {opt.description}
- Actions: {json.dumps(opt.actions)}
- Duration: {opt.estimated_duration_minutes} minutes
- Risk Level: {opt.risk_level}
- Score: {opt.score:.2f}
- Benefits: {json.dumps(opt.benefits)}
- Drawbacks: {json.dumps(opt.drawbacks)}

## Alternatives Considered
{json.dumps(alternatives_summary, indent=2)}

## Risk Mitigations
{json.dumps(recommendation.risk_mitigation, indent=2)}

Explain why this option was recommended."""

    messages = [
        Message(role=MessageRole.SYSTEM, content=system_prompt),
        Message(role=MessageRole.USER, content=user_message),
    ]

    config = GenerationConfig(
        temperature=0.3,
        max_tokens=1500,
    )

    response = await llm_provider.achat(messages, config)

    try:
        content = response.content
        if "```json" in content:
            json_start = content.find("```json") + 7
            json_end = content.find("```", json_start)
            content = content[json_start:json_end].strip()
        elif "```" in content:
            json_start = content.find("```") + 3
            json_end = content.find("```", json_start)
            content = content[json_start:json_end].strip()

        result = json.loads(content)
        return result.get("rationale", ""), result.get("reasoning_chain", "")

    except (json.JSONDecodeError, KeyError):
        # Return the raw response as rationale
        return response.content, ""


def _generate_default_rationale(opt: DecisionOption) -> str:
    """Generate a default rationale without LLM.

    Args:
        opt: The recommended option.

    Returns:
        Default rationale string.
    """
    return (
        f"Recommended option '{opt.name}' was selected because: "
        f"(1) It has the highest overall score of {opt.score:.2f}. "
        f"(2) Estimated completion time is {opt.estimated_duration_minutes} minutes. "
        f"(3) Risk level is {opt.risk_level}. "
        f"Benefits include: {', '.join(opt.benefits)}."
    )


async def completed_node(state: DecisionState) -> dict[str, Any]:
    """Handle completion of the decision process.

    Args:
        state: Current decision state.

    Returns:
        Final state updates.
    """
    decision_id = state.get("decision_id", "unknown")
    logger.info(f"Decision completed for {decision_id}")

    return {
        "status": AgentStatus.COMPLETED,
        "updated_at": datetime.now().isoformat(),
    }


async def failed_node(state: DecisionState) -> dict[str, Any]:
    """Handle failure of the decision process.

    Args:
        state: Current decision state.

    Returns:
        Final state updates with failure status.
    """
    errors = state.get("errors", [])
    logger.error(f"Decision failed: {errors}")

    return {
        "status": AgentStatus.FAILED,
        "updated_at": datetime.now().isoformat(),
    }


# =============================================================================
# Graph Builder Factory
# =============================================================================


def create_decision_graph(
    llm_provider: Optional[LLMProvider] = None,
    checkpointer: Optional[Any] = None,
):
    """Create and compile the decision LangGraph.

    This factory function creates a phase-driven state machine for operational
    decision support using PhaseMachineBuilder. The graph supports:
    - Linear phase transitions through the decision workflow
    - LLM-powered option generation (when provider is supplied)
    - LLM-powered explanation generation (when provider is supplied)
    - Conditional branch to FAILED when no feasible options exist
    - Optional checkpointing for persistence

    Args:
        llm_provider: Optional LLM provider for intelligent reasoning.
            If not provided, falls back to rule-based option generation.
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
        graph = create_decision_graph(llm, checkpointer)

        # Create initial state
        initial_state = create_initial_decision_state(
            decision_id="DEC-001",
            problem_statement="How to restore power after fault on Line-1",
            constraints=["Must restore within 2 hours"],
            objectives=["Minimize outage duration", "Ensure safety"],
        )

        # Run the decision
        config = {"configurable": {"thread_id": "decision-001"}}
        result = await graph.ainvoke(initial_state, config)
    """
    builder = PhaseMachineBuilder(DecisionState, DecisionPhase)

    # Set entry phase
    builder.set_entry_phase(DecisionPhase.INITIALIZATION)

    # Add phases with transitions
    builder.add_phase(
        DecisionPhase.INITIALIZATION,
        initialization_node,
        conditional=lambda s: (
            DecisionPhase.FAILED
            if s.get("status") == AgentStatus.FAILED
            else DecisionPhase.CONTEXT_GATHERING
        ),
    )

    builder.add_phase(
        DecisionPhase.CONTEXT_GATHERING,
        context_gathering_node,
        next_phase=DecisionPhase.OPTION_GENERATION,
    )

    # Option generation with LLM integration
    builder.add_phase(
        DecisionPhase.OPTION_GENERATION,
        _create_option_generation_node(llm_provider),
        next_phase=DecisionPhase.OPTION_EVALUATION,
    )

    builder.add_phase(
        DecisionPhase.OPTION_EVALUATION,
        option_evaluation_node,
        next_phase=DecisionPhase.RISK_ANALYSIS,
    )

    builder.add_phase(
        DecisionPhase.RISK_ANALYSIS,
        risk_analysis_node,
        next_phase=DecisionPhase.RECOMMENDATION,
    )

    # Recommendation with conditional branch (no feasible options -> FAILED)
    builder.add_phase(
        DecisionPhase.RECOMMENDATION,
        recommendation_node,
        conditional=lambda s: (
            DecisionPhase.FAILED
            if s.get("status") == AgentStatus.FAILED
            else DecisionPhase.EXPLANATION
        ),
    )

    # Explanation with LLM integration
    builder.add_phase(
        DecisionPhase.EXPLANATION,
        _create_explanation_node(llm_provider),
        next_phase=DecisionPhase.COMPLETED,
    )

    # Terminal phases
    builder.add_terminal_phase(DecisionPhase.COMPLETED, completed_node)
    builder.add_terminal_phase(DecisionPhase.FAILED, failed_node)

    # Set error handler
    builder.set_error_handler(failed_node, error_phase=DecisionPhase.FAILED)

    # Build and compile the graph
    return builder.build(checkpointer=checkpointer)


def create_initial_decision_state(
    decision_id: str,
    problem_statement: str,
    constraints: Optional[list[str]] = None,
    objectives: Optional[list[str]] = None,
    equipment_ids: Optional[list[str]] = None,
    max_iterations: int = 15,
    context: Optional[dict[str, Any]] = None,
) -> dict[str, Any]:
    """Create an initial state for the decision graph.

    Args:
        decision_id: The decision identifier.
        problem_statement: The problem to solve.
        constraints: Decision constraints.
        objectives: Decision objectives.
        equipment_ids: Equipment IDs involved in the decision.
        max_iterations: Maximum iterations for the graph.
        context: Optional additional context.

    Returns:
        Initial state dictionary ready for graph invocation.

    Example:
        state = create_initial_decision_state(
            decision_id="DEC-001",
            problem_statement="How to restore power after fault on Line-1",
            constraints=["Must restore within 2 hours", "Safety first"],
            objectives=["Minimize outage duration", "Ensure safety"],
            equipment_ids=["LINE-001", "XFMR-002"],
        )
    """
    now = datetime.now().isoformat()

    decision_context = context.copy() if context else {}
    if equipment_ids:
        decision_context["equipment_ids"] = equipment_ids

    return {
        "id": str(uuid4()),
        "messages": [],
        "status": AgentStatus.IDLE,
        "phase": DecisionPhase.INITIALIZATION,
        "iteration": 0,
        "max_iterations": max_iterations,
        "errors": [],
        "context": {},
        "created_at": now,
        "updated_at": now,
        # Decision-specific
        "decision_id": decision_id,
        "problem_statement": problem_statement,
        "constraints": constraints or [],
        "objectives": objectives or [],
        "decision_context": decision_context,
        "options": [],
        "evaluation_results": {},
        "risk_analysis": {},
        "recommendation": None,
    }


# =============================================================================
# Convenience Functions
# =============================================================================


async def run_decision(
    decision_id: str,
    problem_statement: str,
    constraints: Optional[list[str]] = None,
    objectives: Optional[list[str]] = None,
    equipment_ids: Optional[list[str]] = None,
    llm_provider: Optional[LLMProvider] = None,
    thread_id: Optional[str] = None,
) -> DecisionRecommendation:
    """Run a complete decision workflow.

    This is a convenience function that creates the graph, initializes state,
    and runs the decision to completion.

    Args:
        decision_id: The decision identifier.
        problem_statement: The problem to solve.
        constraints: Decision constraints.
        objectives: Decision objectives.
        equipment_ids: Equipment IDs involved.
        llm_provider: Optional LLM provider for intelligent reasoning.
        thread_id: Optional thread ID for checkpointing.

    Returns:
        The decision recommendation.

    Example:
        result = await run_decision(
            decision_id="DEC-001",
            problem_statement="How to restore power after fault on Line-1",
            constraints=["Must restore within 2 hours"],
            objectives=["Minimize outage duration"],
            llm_provider=my_llm_provider,
        )
        print(f"Recommendation: {result.recommended_option.name}")
    """
    # Create the graph (without checkpointer for simple usage)
    graph = create_decision_graph(llm_provider=llm_provider)

    # Create initial state
    initial_state = create_initial_decision_state(
        decision_id=decision_id,
        problem_statement=problem_statement,
        constraints=constraints,
        objectives=objectives,
        equipment_ids=equipment_ids,
    )

    # Prepare config
    config = {}
    if thread_id:
        config["configurable"] = {"thread_id": thread_id}

    # Run the graph
    final_state = await graph.ainvoke(initial_state, config)

    # Extract and return the result
    result_dict = final_state.get("recommendation")
    if result_dict:
        return DecisionRecommendation(**result_dict)
    else:
        # Return a minimal recommendation indicating failure
        return DecisionRecommendation(
            decision_id=decision_id,
            recommended_option=DecisionOption(
                id="none",
                name="No recommendation",
                description="Decision process did not complete successfully",
            ),
            confidence=0.0,
            rationale="Decision process failed - see errors for details",
        )


# =============================================================================
# Module Exports
# =============================================================================


__all__ = [
    # Data models
    "DecisionOption",
    "DecisionRecommendation",
    "DecisionPhase",
    "DecisionState",
    # Tools
    "gather_context",
    "simulate_option",
    "analyze_option_risk",
    "check_policies",
    "DECISION_TOOLS",
    # Graph creation
    "create_decision_graph",
    "create_initial_decision_state",
    # Convenience
    "run_decision",
]
