"""Grid Decision Agent V2 - LangGraph Implementation.

This module implements an intelligent decision support agent using LangGraph
with integrated LLM reasoning capabilities. It supports operational decision-making
through context gathering, option generation, evaluation, risk analysis,
and recommendation formulation.
"""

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


class DecisionOption(BaseModel):
    """A decision option to evaluate."""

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
    """A decision recommendation."""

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


class DecisionPhase(StrEnum):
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
# State Definition
# =============================================================================


class DecisionState(TypedDict, total=False):
    """LangGraph-compatible state for decision agent."""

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
    options: list[dict[str, Any]]
    evaluation_results: dict[str, Any]
    risk_analysis: dict[str, Any]
    recommendation: dict[str, Any] | None


# =============================================================================
# Tool Definitions
# =============================================================================


@tool
async def gather_context(
    equipment_ids: list[str],
    include_history: bool = True,
) -> dict[str, Any]:
    """Gather operational context for decision making."""
    logger.info(f"Gathering context for {len(equipment_ids)} equipment")
    return {
        "current_status": {
            "equipment_states": dict.fromkeys(equipment_ids, "normal"),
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
    """Simulate an operational option to assess feasibility."""
    logger.info(f"Simulating option {option_id} with {len(actions)} actions")
    return {
        "option_id": option_id,
        "feasible": True,
        "estimated_duration_minutes": 30,
        "power_flow_ok": True,
        "voltage_violations": [],
        "overloads": [],
        "thermal_margins": {"min_margin_percent": 15.0, "critical_elements": []},
        "stability_ok": True,
        "simulation_timestamp": datetime.now().isoformat(),
    }


@tool
async def analyze_option_risk(option_id: str, actions: list[str]) -> dict[str, Any]:
    """Analyze risk associated with an operational option."""
    logger.info(f"Analyzing risk for option {option_id}")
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
async def check_policies(option_id: str, actions: list[str]) -> dict[str, Any]:
    """Check option against operational policies and procedures."""
    logger.info(f"Checking policies for option {option_id}")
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


DECISION_TOOLS = [gather_context, simulate_option, analyze_option_risk, check_policies]


# =============================================================================
# Default Options
# =============================================================================


def _generate_default_options(decision_id: str) -> list[DecisionOption]:
    """Generate default options as fallback."""
    return [
        DecisionOption(
            id=f"{decision_id}-opt1",
            name="Quick Restoration",
            description="Fast restoration using backup paths",
            actions=["Isolate faulted section", "Close backup tie switch", "Verify voltage levels"],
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


# =============================================================================
# LLM Prompts
# =============================================================================

OPTION_GENERATION_PROMPT = """You are an expert power grid operations decision support system.
Generate feasible operational options to address the given problem.

For each option, consider:
1. Technical feasibility and safety
2. Duration and resource requirements
3. Risk level and potential issues
4. Benefits and drawbacks

Respond in JSON format:
{
    "options": [
        {
            "name": "Option name",
            "description": "Detailed description",
            "actions": ["Action 1", "Action 2"],
            "estimated_duration_minutes": 30,
            "resource_requirements": ["Resource 1"],
            "risk_level": "low|medium|high",
            "benefits": ["Benefit 1"],
            "drawbacks": ["Drawback 1"]
        }
    ]
}

Generate 3-4 distinct options with varying trade-offs."""

EXPLANATION_PROMPT = """You are an expert power grid operations decision analyst.
Explain why a particular operational option was recommended over alternatives.

Your explanation should:
1. Clearly state the recommended action
2. Explain key factors that led to this recommendation
3. Address how it meets objectives and constraints
4. Acknowledge trade-offs and limitations

Respond in JSON format:
{
    "rationale": "Clear explanation suitable for operators (2-3 paragraphs)",
    "reasoning_chain": "Your detailed step-by-step reasoning process"
}"""


# =============================================================================
# Phase Node Functions
# =============================================================================


async def initialization_node(state: DecisionState) -> dict[str, Any]:
    """Initialize the decision process."""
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
        **increment_iteration(state),
    }


async def context_gathering_node(state: DecisionState) -> dict[str, Any]:
    """Gather operational context for the decision."""
    decision_context = state.get("decision_context", {})
    equipment_ids = decision_context.get("equipment_ids", [])

    logger.info(f"Gathering context for {len(equipment_ids)} equipment")

    try:
        context_result = await gather_context.ainvoke(
            {"equipment_ids": equipment_ids, "include_history": True}
        )
        return {
            "phase": DecisionPhase.OPTION_GENERATION,
            "decision_context": {**decision_context, **context_result},
            **increment_iteration(state),
        }
    except Exception as e:
        logger.error(f"Context gathering failed: {e}")
        return {
            "errors": [f"Context gathering error: {str(e)}"],
            "phase": DecisionPhase.OPTION_GENERATION,
        }


def _create_option_generation_node(llm_provider: LLMProvider | None = None):
    """Create the option generation node."""

    async def option_generation_node(state: DecisionState) -> dict[str, Any]:
        decision_id = state.get("decision_id", str(uuid4())[:8])
        problem_statement = state.get("problem_statement", "")
        constraints = state.get("constraints", [])
        objectives = state.get("objectives", [])
        decision_context = state.get("decision_context", {})

        options = []

        if llm_provider is not None:
            try:
                user_msg = f"""Generate operational options for:

## Problem Statement
{problem_statement}

## Constraints
{json.dumps(constraints, indent=2) if constraints else "No specific constraints"}

## Objectives
{json.dumps(objectives, indent=2) if objectives else "No specific objectives"}

## Current Context
{format_context_for_prompt(decision_context)}

Generate feasible options."""

                _, parsed = await call_llm_for_analysis(
                    llm_provider, OPTION_GENERATION_PROMPT, user_msg, temperature=0.5
                )
                if parsed:
                    for i, opt in enumerate(parsed.get("options", [])):
                        options.append(
                            DecisionOption(
                                id=f"{decision_id}-opt{i+1}",
                                name=opt.get("name", f"Option {i+1}"),
                                description=opt.get("description", ""),
                                actions=opt.get("actions", []),
                                estimated_duration_minutes=opt.get(
                                    "estimated_duration_minutes", 30
                                ),
                                resource_requirements=opt.get("resource_requirements", []),
                                risk_level=opt.get("risk_level", "medium"),
                                benefits=opt.get("benefits", []),
                                drawbacks=opt.get("drawbacks", []),
                            )
                        )
                    logger.info(f"LLM generated {len(options)} options")
            except Exception as e:
                logger.warning(f"LLM option generation failed: {e}")

        if not options:
            options = _generate_default_options(decision_id)

        return {
            "phase": DecisionPhase.OPTION_EVALUATION,
            "options": [opt.model_dump() for opt in options],
            **increment_iteration(state),
        }

    return option_generation_node


async def option_evaluation_node(state: DecisionState) -> dict[str, Any]:
    """Evaluate each generated option."""
    options = state.get("options", [])
    evaluation_results = {}

    logger.info(f"Evaluating {len(options)} options")

    for option_dict in options:
        option_id = option_dict.get("id", "unknown")
        actions = option_dict.get("actions", [])

        try:
            sim_result = await simulate_option.ainvoke(
                {"option_id": option_id, "actions": actions, "parameters": {}}
            )
            policy_result = await check_policies.ainvoke(
                {"option_id": option_id, "actions": actions}
            )

            feasible = sim_result.get("feasible", False)
            compliant = policy_result.get("compliant", False)

            score = 0.0
            if feasible and compliant:
                duration = option_dict.get("estimated_duration_minutes", 60)
                duration_score = max(0, 1 - (duration / 240))

                risk_scores = {"low": 0.9, "medium": 0.6, "high": 0.3}
                risk_score = risk_scores.get(option_dict.get("risk_level", "medium"), 0.5)

                resource_score = max(0, 1 - (len(option_dict.get("resource_requirements", [])) / 5))
                score = (duration_score + risk_score + resource_score) / 3

            evaluation_results[option_id] = {
                "feasible": feasible,
                "compliant": compliant,
                "score": score,
                "simulation": sim_result,
                "policy": policy_result,
            }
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
        "options": options,
        "evaluation_results": evaluation_results,
        **increment_iteration(state),
    }


async def risk_analysis_node(state: DecisionState) -> dict[str, Any]:
    """Analyze risks for top options."""
    options = state.get("options", [])
    risk_analysis = {}

    sorted_options = sorted(options, key=lambda o: o.get("score", 0), reverse=True)[:3]
    logger.info(f"Analyzing risk for top {len(sorted_options)} options")

    for option in sorted_options:
        option_id = option.get("id", "unknown")
        try:
            result = await analyze_option_risk.ainvoke(
                {"option_id": option_id, "actions": option.get("actions", [])}
            )
            risk_analysis[option_id] = result
        except Exception as e:
            logger.warning(f"Risk analysis failed for {option_id}: {e}")
            risk_analysis[option_id] = {"risk_score": 0.5, "risk_level": "unknown", "error": str(e)}

    return {
        "phase": DecisionPhase.RECOMMENDATION,
        "risk_analysis": risk_analysis,
        **increment_iteration(state),
    }


async def recommendation_node(state: DecisionState) -> dict[str, Any]:
    """Make a decision recommendation."""
    decision_id = state.get("decision_id", str(uuid4())[:8])
    options = state.get("options", [])
    risk_analysis = state.get("risk_analysis", {})
    evaluation_results = state.get("evaluation_results", {})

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

    best_option_dict = max(feasible_options, key=lambda o: o.get("score", 0))
    best_option = DecisionOption(**best_option_dict)
    alternatives = [DecisionOption(**o) for o in feasible_options if o.get("id") != best_option.id]
    alternatives.sort(key=lambda o: o.score, reverse=True)

    risk_info = risk_analysis.get(best_option.id, {})

    recommendation = DecisionRecommendation(
        decision_id=decision_id,
        recommended_option=best_option,
        confidence=best_option.score,
        alternatives=alternatives[:2],
        risk_mitigation=risk_info.get("mitigations", []),
        success_criteria=[
            "Power restored to all customers",
            "No equipment overloads",
            "Voltage within limits",
        ],
        monitoring_points=["Feeder loading", "Voltage levels", "Customer complaints"],
        metadata={
            "evaluation_results": evaluation_results.get(best_option.id, {}),
            "risk_analysis": risk_info,
        },
    )

    logger.info(f"Recommendation prepared: {best_option.name} (score: {best_option.score:.2f})")

    return {
        "phase": DecisionPhase.EXPLANATION,
        "recommendation": recommendation.model_dump(),
        **increment_iteration(state),
    }


def _create_explanation_node(llm_provider: LLMProvider | None = None):
    """Create the explanation generation node."""

    async def explanation_node(state: DecisionState) -> dict[str, Any]:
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

        recommendation = DecisionRecommendation(**recommendation_dict)
        opt = recommendation.recommended_option

        if llm_provider is not None:
            try:
                alternatives_summary = [
                    {"name": alt.name, "score": alt.score} for alt in recommendation.alternatives
                ]
                user_msg = f"""Explain this decision recommendation:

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

                _, parsed = await call_llm_for_analysis(
                    llm_provider, EXPLANATION_PROMPT, user_msg, max_tokens=1500
                )
                if parsed:
                    recommendation.rationale = parsed.get("rationale", "")
                    recommendation.llm_reasoning = parsed.get("reasoning_chain", "")
                    logger.info("LLM explanation generated")
            except Exception as e:
                logger.warning(f"LLM explanation failed: {e}")

        if not recommendation.rationale:
            recommendation.rationale = (
                f"Recommended option '{opt.name}' was selected because: "
                f"(1) It has the highest overall score of {opt.score:.2f}. "
                f"(2) Estimated completion time is {opt.estimated_duration_minutes} minutes. "
                f"(3) Risk level is {opt.risk_level}. "
                f"Benefits include: {', '.join(opt.benefits)}."
            )

        return {
            "phase": DecisionPhase.COMPLETED,
            "status": AgentStatus.COMPLETED,
            "recommendation": recommendation.model_dump(),
            **increment_iteration(state),
        }

    return explanation_node


# =============================================================================
# Graph Builder
# =============================================================================


def create_decision_graph(
    llm_provider: LLMProvider | None = None,
    checkpointer: Any | None = None,
):
    """Create and compile the decision LangGraph."""
    builder = PhaseMachineBuilder(DecisionState, DecisionPhase)
    builder.set_entry_phase(DecisionPhase.INITIALIZATION)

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
        DecisionPhase.RISK_ANALYSIS, risk_analysis_node, next_phase=DecisionPhase.RECOMMENDATION
    )
    builder.add_phase(
        DecisionPhase.RECOMMENDATION,
        recommendation_node,
        conditional=lambda s: (
            DecisionPhase.FAILED
            if s.get("status") == AgentStatus.FAILED
            else DecisionPhase.EXPLANATION
        ),
    )
    builder.add_phase(
        DecisionPhase.EXPLANATION,
        _create_explanation_node(llm_provider),
        next_phase=DecisionPhase.COMPLETED,
    )

    builder.add_terminal_phase(DecisionPhase.COMPLETED, build_completion_node())
    builder.add_terminal_phase(DecisionPhase.FAILED, build_failure_node())
    builder.set_error_handler(build_failure_node(), error_phase=DecisionPhase.FAILED)

    return builder.build(checkpointer=checkpointer)


def create_initial_decision_state(
    decision_id: str,
    problem_statement: str,
    constraints: list[str] | None = None,
    objectives: list[str] | None = None,
    equipment_ids: list[str] | None = None,
    max_iterations: int = 15,
    context: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Create an initial state for the decision graph."""
    decision_context = context.copy() if context else {}
    if equipment_ids:
        decision_context["equipment_ids"] = equipment_ids

    return {
        **create_base_state(max_iterations, {}),
        "phase": DecisionPhase.INITIALIZATION,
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


async def run_decision(
    decision_id: str,
    problem_statement: str,
    constraints: list[str] | None = None,
    objectives: list[str] | None = None,
    equipment_ids: list[str] | None = None,
    llm_provider: LLMProvider | None = None,
    thread_id: str | None = None,
) -> DecisionRecommendation:
    """Run a complete decision workflow."""
    graph = create_decision_graph(llm_provider=llm_provider)
    initial_state = create_initial_decision_state(
        decision_id=decision_id,
        problem_statement=problem_statement,
        constraints=constraints,
        objectives=objectives,
        equipment_ids=equipment_ids,
    )

    config = {"configurable": {"thread_id": thread_id}} if thread_id else {}
    final_state = await graph.ainvoke(initial_state, config)

    result_dict = final_state.get("recommendation")
    if result_dict:
        return DecisionRecommendation(**result_dict)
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


__all__ = [
    "DecisionOption",
    "DecisionRecommendation",
    "DecisionPhase",
    "DecisionState",
    "gather_context",
    "simulate_option",
    "analyze_option_risk",
    "check_policies",
    "DECISION_TOOLS",
    "create_decision_graph",
    "create_initial_decision_state",
    "run_decision",
]
