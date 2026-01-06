"""Grid Decision Agent for operational decision support.

This module implements an intelligent decision agent that can:
- Evaluate operational options
- Assess risks and benefits
- Generate recommendations
- Explain decision rationale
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


class DecisionOption(BaseModel):
    """A decision option to evaluate.

    Attributes:
        id: Option identifier.
        name: Option name.
        description: Option description.
        actions: List of actions in this option.
        estimated_duration_minutes: Estimated duration.
        resource_requirements: Required resources.
        risk_level: Risk level.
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
    """

    decision_id: str = Field(description="Decision ID")
    recommended_option: DecisionOption = Field(description="Recommended option")
    confidence: float = Field(default=0.0, ge=0.0, le=1.0)
    rationale: str = Field(default="", description="Decision rationale")
    alternatives: list[DecisionOption] = Field(default_factory=list)
    risk_mitigation: list[str] = Field(default_factory=list)
    success_criteria: list[str] = Field(default_factory=list)
    monitoring_points: list[str] = Field(default_factory=list)
    metadata: dict[str, Any] = Field(default_factory=dict)


class DecisionState(AgentState):
    """State for decision agent.

    Extends AgentState with decision-specific fields.
    """

    phase: DecisionPhase = Field(
        default=DecisionPhase.INITIALIZATION,
        description="Current decision phase"
    )
    decision_id: str = Field(default="", description="Decision ID")
    decision_context: dict[str, Any] = Field(
        default_factory=dict,
        description="Decision context"
    )
    problem_statement: str = Field(
        default="",
        description="Problem to solve"
    )
    constraints: list[str] = Field(
        default_factory=list,
        description="Decision constraints"
    )
    objectives: list[str] = Field(
        default_factory=list,
        description="Decision objectives"
    )
    options: list[DecisionOption] = Field(
        default_factory=list,
        description="Generated options"
    )
    evaluation_results: dict[str, Any] = Field(
        default_factory=dict,
        description="Option evaluation results"
    )
    risk_analysis: dict[str, Any] = Field(
        default_factory=dict,
        description="Risk analysis results"
    )
    recommendation: Optional[DecisionRecommendation] = Field(
        default=None,
        description="Final recommendation"
    )

    def set_phase(self, phase: DecisionPhase) -> None:
        """Set the decision phase."""
        self.phase = phase
        self.updated_at = datetime.now()

    def add_option(self, option: DecisionOption) -> None:
        """Add an option to evaluate."""
        self.options.append(option)
        self.updated_at = datetime.now()


class GridDecisionAgent(Agent[DecisionState]):
    """Intelligent decision support agent for power grid operations.

    This agent helps operators make informed decisions by:
    1. Gathering context about the situation
    2. Generating feasible options
    3. Evaluating each option
    4. Analyzing risks
    5. Making recommendations with explanations

    Example:
        agent = GridDecisionAgent(
            name="decision_support",
            llm_fn=my_llm_function,
        )

        state = await agent.run(
            decision_id="DEC-001",
            problem_statement="How to restore power after fault on Line-1",
            constraints=["Must restore within 2 hours"],
            objectives=["Minimize outage duration", "Ensure safety"],
        )

        print(state.recommendation)
    """

    def __init__(
        self,
        name: str = "grid_decision",
        llm_fn: Optional[Callable[[list[dict]], Awaitable[str]]] = None,
        max_iterations: int = 12,
        **kwargs: Any
    ):
        """Initialize the decision agent.

        Args:
            name: Agent name.
            llm_fn: LLM function for reasoning.
            max_iterations: Maximum iterations.
            **kwargs: Additional arguments.
        """
        super().__init__(
            name=name,
            max_iterations=max_iterations,
            **kwargs
        )

        self._llm_fn = llm_fn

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
            self._create_context_tool(),
            self._create_simulation_tool(),
            self._create_risk_tool(),
            self._create_policy_tool(),
        ]

    def _create_context_tool(self) -> Tool:
        """Create context gathering tool."""
        @tool(
            name="gather_context",
            description="Gather operational context for decision"
        )
        async def gather_context(
            equipment_ids: list[str],
            include_history: bool = True,
        ) -> dict[str, Any]:
            """Gather context information."""
            return {
                "current_status": {},
                "recent_events": [],
                "load_conditions": {},
                "weather": {},
            }

        return gather_context

    def _create_simulation_tool(self) -> Tool:
        """Create simulation tool."""
        @tool(
            name="simulate_option",
            description="Simulate an operational option"
        )
        async def simulate_option(
            option_id: str,
            actions: list[str],
            parameters: dict[str, Any],
        ) -> dict[str, Any]:
            """Simulate an option."""
            return {
                "feasible": True,
                "estimated_duration_minutes": 30,
                "power_flow_ok": True,
                "voltage_violations": [],
                "overloads": [],
            }

        return simulate_option

    def _create_risk_tool(self) -> Tool:
        """Create risk analysis tool."""
        @tool(
            name="analyze_option_risk",
            description="Analyze risk of an operational option"
        )
        async def analyze_option_risk(
            option_id: str,
            actions: list[str],
        ) -> dict[str, Any]:
            """Analyze option risk."""
            return {
                "risk_score": 0.3,
                "risk_level": "low",
                "risk_factors": [],
                "mitigations": [],
            }

        return analyze_option_risk

    def _create_policy_tool(self) -> Tool:
        """Create policy checking tool."""
        @tool(
            name="check_policies",
            description="Check option against operational policies"
        )
        async def check_policies(
            option_id: str,
            actions: list[str],
        ) -> dict[str, Any]:
            """Check policies."""
            return {
                "compliant": True,
                "violations": [],
                "warnings": [],
                "approvals_required": [],
            }

        return check_policies

    def create_initial_state(self, **kwargs: Any) -> DecisionState:
        """Create initial state for decision.

        Args:
            **kwargs: State initialization arguments.

        Returns:
            Initial DecisionState.
        """
        return DecisionState(
            decision_id=kwargs.get("decision_id", ""),
            problem_statement=kwargs.get("problem_statement", ""),
            constraints=kwargs.get("constraints", []),
            objectives=kwargs.get("objectives", []),
            decision_context=kwargs,
            max_iterations=self.max_iterations,
        )

    async def step(self, state: DecisionState) -> StepResult[DecisionState]:
        """Execute a single step of the decision process.

        Args:
            state: Current state.

        Returns:
            Step result.
        """
        phase = state.phase

        if phase == DecisionPhase.INITIALIZATION:
            state.add_message(
                "system",
                f"Analyzing decision: {state.problem_statement}"
            )
            state.set_phase(DecisionPhase.CONTEXT_GATHERING)

        elif phase == DecisionPhase.CONTEXT_GATHERING:
            await self._gather_context(state)
            state.set_phase(DecisionPhase.OPTION_GENERATION)

        elif phase == DecisionPhase.OPTION_GENERATION:
            await self._generate_options(state)
            state.set_phase(DecisionPhase.OPTION_EVALUATION)

        elif phase == DecisionPhase.OPTION_EVALUATION:
            await self._evaluate_options(state)
            state.set_phase(DecisionPhase.RISK_ANALYSIS)

        elif phase == DecisionPhase.RISK_ANALYSIS:
            await self._analyze_risks(state)
            state.set_phase(DecisionPhase.RECOMMENDATION)

        elif phase == DecisionPhase.RECOMMENDATION:
            await self._make_recommendation(state)
            state.set_phase(DecisionPhase.EXPLANATION)

        elif phase == DecisionPhase.EXPLANATION:
            await self._generate_explanation(state)
            state.set_phase(DecisionPhase.COMPLETED)

        elif phase in [DecisionPhase.COMPLETED, DecisionPhase.FAILED]:
            pass

        should_stop = state.phase in [
            DecisionPhase.COMPLETED,
            DecisionPhase.FAILED
        ]

        return StepResult(
            state=state,
            action_taken=f"Phase: {phase.value}",
            should_stop=should_stop,
        )

    async def _gather_context(self, state: DecisionState) -> None:
        """Gather context for the decision."""
        equipment_ids = state.decision_context.get("equipment_ids", [])

        result = await self.registry.execute(
            "gather_context",
            equipment_ids=equipment_ids,
        )

        if result.is_success:
            state.decision_context.update(result.data)
            state.add_message("tool", "Context gathered")
        else:
            state.add_error(f"Context gathering failed: {result.error}")

    async def _generate_options(self, state: DecisionState) -> None:
        """Generate decision options."""
        # Generate standard options based on problem type
        # In production, this would use LLM + domain knowledge

        option1 = DecisionOption(
            id=f"{state.decision_id}-opt1",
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
        )
        state.add_option(option1)

        option2 = DecisionOption(
            id=f"{state.decision_id}-opt2",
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
        )
        state.add_option(option2)

        option3 = DecisionOption(
            id=f"{state.decision_id}-opt3",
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
        )
        state.add_option(option3)

        state.add_message(
            "assistant",
            f"Generated {len(state.options)} options"
        )

    async def _evaluate_options(self, state: DecisionState) -> None:
        """Evaluate each option."""
        evaluation_results = {}

        for option in state.options:
            # Simulate the option
            sim_result = await self.registry.execute(
                "simulate_option",
                option_id=option.id,
                actions=option.actions,
                parameters={},
            )

            # Check policies
            policy_result = await self.registry.execute(
                "check_policies",
                option_id=option.id,
                actions=option.actions,
            )

            if sim_result.is_success and policy_result.is_success:
                feasible = sim_result.data.get("feasible", False)
                compliant = policy_result.data.get("compliant", False)

                # Calculate score based on multiple factors
                score = 0.0
                if feasible and compliant:
                    # Duration factor (shorter is better)
                    duration = option.estimated_duration_minutes
                    duration_score = max(0, 1 - (duration / 240))  # 4 hour baseline

                    # Risk factor
                    risk_scores = {"low": 0.9, "medium": 0.6, "high": 0.3}
                    risk_score = risk_scores.get(option.risk_level, 0.5)

                    # Resource factor (fewer resources is simpler)
                    resource_score = max(0, 1 - (len(option.resource_requirements) / 5))

                    score = (duration_score + risk_score + resource_score) / 3

                option.score = score
                evaluation_results[option.id] = {
                    "feasible": feasible,
                    "compliant": compliant,
                    "score": score,
                    "simulation": sim_result.data,
                    "policy": policy_result.data,
                }

        state.evaluation_results = evaluation_results
        state.add_message("assistant", "Options evaluated")

    async def _analyze_risks(self, state: DecisionState) -> None:
        """Analyze risks for top options."""
        risk_analysis = {}

        # Analyze top 3 options by score
        sorted_options = sorted(state.options, key=lambda o: o.score, reverse=True)
        top_options = sorted_options[:3]

        for option in top_options:
            result = await self.registry.execute(
                "analyze_option_risk",
                option_id=option.id,
                actions=option.actions,
            )

            if result.is_success:
                risk_analysis[option.id] = result.data

        state.risk_analysis = risk_analysis
        state.add_message("assistant", "Risk analysis completed")

    async def _make_recommendation(self, state: DecisionState) -> None:
        """Make a decision recommendation."""
        # Find best option
        best_option = max(state.options, key=lambda o: o.score, default=None)

        if best_option is None:
            state.add_error("No feasible options found")
            state.set_phase(DecisionPhase.FAILED)
            return

        # Get alternatives
        alternatives = [
            o for o in state.options
            if o.id != best_option.id and o.score > 0
        ]
        alternatives.sort(key=lambda o: o.score, reverse=True)

        # Get risk mitigations
        risk_info = state.risk_analysis.get(best_option.id, {})
        mitigations = risk_info.get("mitigations", [])

        state.recommendation = DecisionRecommendation(
            decision_id=state.decision_id,
            recommended_option=best_option,
            confidence=best_option.score,
            alternatives=alternatives[:2],  # Top 2 alternatives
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
        )
        state.add_message("assistant", "Recommendation prepared")

    async def _generate_explanation(self, state: DecisionState) -> None:
        """Generate explanation for the recommendation."""
        if state.recommendation is None:
            return

        opt = state.recommendation.recommended_option

        rationale = (
            f"Recommended option '{opt.name}' was selected because: "
            f"(1) It has the highest overall score of {opt.score:.2f}. "
            f"(2) Estimated completion time is {opt.estimated_duration_minutes} minutes. "
            f"(3) Risk level is {opt.risk_level}. "
            f"Benefits include: {', '.join(opt.benefits)}."
        )

        state.recommendation.rationale = rationale
        state.add_message("assistant", "Explanation generated")

    def should_continue(self, state: DecisionState) -> bool:
        """Check if agent should continue."""
        return (
            state.phase not in [DecisionPhase.COMPLETED, DecisionPhase.FAILED]
            and state.iteration < state.max_iterations
        )
