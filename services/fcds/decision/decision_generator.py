"""
Decision Generation for Grid Fault Handling

Generates multi-step decision plans using MAPPO agents.
"""

from datetime import datetime, timezone
from enum import Enum
from typing import Any

import numpy as np
from pydantic import BaseModel, Field

from .action_validator import ActionValidator, ValidationResult
from .config import ServiceConfig
from .environment import Action, GridState, MockGridEnvironment, OperationType
from .mappo_agent import MAPPOCoordinator


class DecisionType(str, Enum):
    """Types of grid decisions."""

    ISOLATION = "isolation"  # Isolate faulty equipment
    RESTORATION = "restoration"  # Restore service
    LOAD_TRANSFER = "load_transfer"  # Transfer load
    TOPOLOGY_RECONFIGURATION = "topology_reconfiguration"  # Reconfigure network
    EMERGENCY_CONTROL = "emergency_control"  # Emergency control actions


class DecisionStep(BaseModel):
    """Single step in a decision plan."""

    step_number: int = Field(ge=1, description="Step number in sequence")
    decision_type: DecisionType
    actions: list[Action] = Field(description="Actions to execute")
    expected_outcome: str = Field(description="Expected outcome of this step")
    preconditions: list[str] = Field(
        default_factory=list,
        description="Conditions that must be met before execution"
    )
    estimated_duration: float = Field(
        default=5.0,
        ge=0.0,
        description="Estimated execution time (seconds)"
    )
    priority: int = Field(default=5, ge=1, le=10, description="Priority (1=lowest, 10=highest)")
    validation_result: ValidationResult | None = Field(
        default=None,
        description="Validation result for this step"
    )

    class Config:
        use_enum_values = True


class Decision(BaseModel):
    """Complete decision plan for fault handling."""

    decision_id: str = Field(description="Unique decision identifier")
    fault_id: str = Field(description="Associated fault identifier")
    decision_type: DecisionType
    steps: list[DecisionStep] = Field(description="Ordered sequence of steps")

    # Metadata
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    confidence_score: float = Field(default=0.0, ge=0.0, le=1.0, description="Decision confidence")
    estimated_total_duration: float = Field(default=0.0, ge=0.0, description="Total estimated time (seconds)")

    # Evaluation metrics
    expected_load_restored: float = Field(default=0.0, ge=0.0, description="Expected load restored (MW)")
    expected_cost: float = Field(default=0.0, ge=0.0, description="Expected operational cost (yuan)")
    risk_score: float = Field(default=0.0, ge=0.0, le=1.0, description="Risk score")

    # Validation
    is_valid: bool = Field(default=True, description="Whether all steps are valid")
    validation_summary: dict[str, Any] = Field(
        default_factory=dict,
        description="Summary of validation results"
    )

    class Config:
        use_enum_values = True

    def calculate_metrics(self) -> None:
        """Calculate decision metrics from steps."""
        self.estimated_total_duration = sum(step.estimated_duration for step in self.steps)

        # Check overall validity
        self.is_valid = all(
            step.validation_result is None or step.validation_result.valid
            for step in self.steps
        )

        # Count violations
        total_violations = sum(
            len(step.validation_result.violations)
            for step in self.steps
            if step.validation_result
        )

        self.validation_summary = {
            "total_steps": len(self.steps),
            "valid_steps": sum(
                1 for step in self.steps
                if step.validation_result and step.validation_result.valid
            ),
            "total_violations": total_violations,
        }


class DecisionRequest(BaseModel):
    """Request for decision generation."""

    fault_id: str = Field(description="Fault identifier")
    fault_scenario: dict[str, Any] = Field(description="Fault scenario information")
    current_state: GridState | None = Field(default=None, description="Current grid state")
    constraints: dict[str, Any] = Field(default_factory=dict, description="Additional constraints")
    max_steps: int = Field(default=10, ge=1, le=50, description="Maximum decision steps")


class DecisionGenerator:
    """Generates decisions using MAPPO agents."""

    def __init__(
        self,
        config: ServiceConfig | None = None,
        environment: MockGridEnvironment | None = None,
        coordinator: MAPPOCoordinator | None = None,
        validator: ActionValidator | None = None
    ):
        """Initialize decision generator.

        Args:
            config: Service configuration
            environment: Grid environment
            coordinator: MAPPO coordinator
            validator: Action validator
        """
        self.config = config or ServiceConfig()

        # Initialize components
        self.environment = environment or MockGridEnvironment(
            config=self.config.environment
        )

        self.coordinator = coordinator or MAPPOCoordinator(
            num_agents=self.config.mappo.num_agents,
            observation_dim=self.config.environment.observation_dim,
            action_dim=self.config.environment.action_dim,
            config=self.config.mappo
        )

        self.validator = validator or ActionValidator(
            strict_mode=self.config.strict_mode
        )

        # Statistics
        self.decisions_generated = 0
        self.successful_decisions = 0

    def generate(
        self,
        request: DecisionRequest
    ) -> Decision:
        """Generate decision plan for fault handling.

        Args:
            request: Decision request with fault information

        Returns:
            Complete decision plan
        """
        # Reset environment with fault scenario
        obs, info = self.environment.reset(fault_scenario=request.fault_scenario)

        # Initialize decision
        decision_id = f"DEC_{request.fault_id}_{self.decisions_generated:06d}"
        decision = Decision(
            decision_id=decision_id,
            fault_id=request.fault_id,
            decision_type=self._determine_decision_type(request.fault_scenario),
            steps=[]
        )

        # Generate steps using MAPPO
        current_obs = obs
        step_number = 1
        done = False

        while not done and step_number <= request.max_steps:
            # Prepare observations for all agents (same obs for simplicity)
            observations = [current_obs] * self.coordinator.num_agents

            # Select actions
            actions, infos = self.coordinator.select_actions(
                observations,
                deterministic=False
            )

            # Filter out NO_OP actions
            active_actions = [
                a for a in actions
                if a.operation_type != OperationType.NO_OP
            ]

            if not active_actions:
                # No more actions needed
                break

            # Validate actions
            validation_result = self.validator.validate(
                actions=active_actions,
                state=self.environment.state
            )

            # Create decision step
            step = DecisionStep(
                step_number=step_number,
                decision_type=self._classify_step_type(active_actions),
                actions=active_actions,
                expected_outcome=self._describe_expected_outcome(active_actions),
                preconditions=self._generate_preconditions(step_number, active_actions),
                estimated_duration=len(active_actions) * 5.0,  # 5 seconds per action
                priority=self._calculate_priority(step_number, active_actions),
                validation_result=validation_result
            )

            decision.steps.append(step)

            # Execute in environment if valid
            if validation_result.valid:
                result = self.environment.step(active_actions)
                current_obs = result.observation
                done = result.done

                # Update expected metrics
                if self.environment.state:
                    decision.expected_load_restored = self.environment.state.total_load_served

            else:
                # Cannot proceed with invalid step
                break

            step_number += 1

        # Calculate final decision metrics
        decision.calculate_metrics()
        decision.confidence_score = self._calculate_confidence(decision)
        decision.expected_cost = sum(
            len(step.actions) * 1500.0  # 1500 yuan per action
            for step in decision.steps
        )
        decision.risk_score = self._calculate_risk(decision)

        # Update statistics
        self.decisions_generated += 1
        if decision.is_valid:
            self.successful_decisions += 1

        return decision

    def _determine_decision_type(self, fault_scenario: dict[str, Any]) -> DecisionType:
        """Determine primary decision type from fault scenario."""
        fault_type = fault_scenario.get("type", "")

        if "short_circuit" in fault_type or "fault" in fault_type:
            return DecisionType.ISOLATION
        elif "overload" in fault_type:
            return DecisionType.LOAD_TRANSFER
        elif "topology" in fault_type:
            return DecisionType.TOPOLOGY_RECONFIGURATION
        else:
            return DecisionType.RESTORATION

    def _classify_step_type(self, actions: list[Action]) -> DecisionType:
        """Classify step type based on actions."""
        # Count action types
        open_breakers = sum(1 for a in actions if a.operation_type == OperationType.OPEN_BREAKER)
        close_breakers = sum(1 for a in actions if a.operation_type == OperationType.CLOSE_BREAKER)
        load_transfers = sum(1 for a in actions if a.operation_type == OperationType.TRANSFER_LOAD)

        if open_breakers > close_breakers:
            return DecisionType.ISOLATION
        elif load_transfers > 0:
            return DecisionType.LOAD_TRANSFER
        elif close_breakers > 0:
            return DecisionType.RESTORATION
        else:
            return DecisionType.TOPOLOGY_RECONFIGURATION

    def _describe_expected_outcome(self, actions: list[Action]) -> str:
        """Generate expected outcome description."""
        if not actions:
            return "No actions"

        action_summary = {}
        for action in actions:
            action_summary[action.operation_type] = action_summary.get(action.operation_type, 0) + 1

        parts = []
        for op_type, count in action_summary.items():
            parts.append(f"{count}x {op_type.replace('_', ' ')}")

        return f"Execute {', '.join(parts)}"

    def _generate_preconditions(
        self,
        step_number: int,
        actions: list[Action]
    ) -> list[str]:
        """Generate preconditions for step."""
        preconditions = []

        if step_number > 1:
            preconditions.append(f"Previous step (#{step_number - 1}) completed successfully")

        for action in actions:
            if action.operation_type == OperationType.CLOSE_BREAKER:
                preconditions.append(f"Fault on {action.target_element} is isolated")

            elif action.operation_type == OperationType.TRANSFER_LOAD:
                preconditions.append(
                    f"Target bus has sufficient capacity for load transfer"
                )

        return preconditions

    def _calculate_priority(
        self,
        step_number: int,
        actions: list[Action]
    ) -> int:
        """Calculate step priority (1-10)."""
        # Earlier steps have higher priority
        base_priority = max(1, 10 - step_number)

        # Isolation and safety actions have highest priority
        has_isolation = any(
            a.operation_type == OperationType.OPEN_BREAKER
            for a in actions
        )

        if has_isolation:
            base_priority = min(10, base_priority + 2)

        return base_priority

    def _calculate_confidence(self, decision: Decision) -> float:
        """Calculate confidence score for decision."""
        if not decision.steps:
            return 0.0

        # Base confidence on validity and completeness
        validity_score = 1.0 if decision.is_valid else 0.5

        # Penalize for many steps (complexity)
        complexity_penalty = min(0.3, len(decision.steps) * 0.03)

        # Reward for high-priority steps
        priority_score = np.mean([step.priority / 10.0 for step in decision.steps])

        confidence = validity_score * priority_score * (1.0 - complexity_penalty)
        return max(0.0, min(1.0, confidence))

    def _calculate_risk(self, decision: Decision) -> float:
        """Calculate risk score for decision."""
        if not decision.steps:
            return 0.0

        # Risk factors
        num_violations = decision.validation_summary.get("total_violations", 0)
        num_steps = len(decision.steps)

        # More violations and steps = higher risk
        violation_risk = min(1.0, num_violations * 0.2)
        complexity_risk = min(1.0, num_steps * 0.05)

        total_risk = (violation_risk + complexity_risk) / 2.0
        return max(0.0, min(1.0, total_risk))

    def explain_decision(self, decision: Decision) -> dict[str, Any]:
        """Generate explanation for decision.

        Args:
            decision: Decision to explain

        Returns:
            Explanation dictionary
        """
        explanation = {
            "decision_id": decision.decision_id,
            "summary": f"{decision.decision_type.replace('_', ' ').title()} plan with {len(decision.steps)} steps",
            "rationale": self._generate_rationale(decision),
            "steps": [],
            "metrics": {
                "confidence": decision.confidence_score,
                "risk": decision.risk_score,
                "expected_duration": decision.estimated_total_duration,
                "expected_cost": decision.expected_cost,
            },
            "validation": decision.validation_summary,
        }

        # Explain each step
        for step in decision.steps:
            step_explanation = {
                "step": step.step_number,
                "type": step.decision_type,
                "actions": [
                    {
                        "operation": a.operation_type,
                        "target": a.target_element,
                        "parameters": a.parameters,
                    }
                    for a in step.actions
                ],
                "outcome": step.expected_outcome,
                "preconditions": step.preconditions,
                "valid": step.validation_result.valid if step.validation_result else True,
            }
            explanation["steps"].append(step_explanation)

        return explanation

    def _generate_rationale(self, decision: Decision) -> str:
        """Generate human-readable rationale for decision."""
        rationales = []

        # Decision type rationale
        if decision.decision_type == DecisionType.ISOLATION:
            rationales.append(
                "Fault isolation is required to prevent cascade failures and protect equipment."
            )
        elif decision.decision_type == DecisionType.RESTORATION:
            rationales.append(
                "Service restoration plan to minimize load shedding and restore normal operations."
            )
        elif decision.decision_type == DecisionType.LOAD_TRANSFER:
            rationales.append(
                "Load transfer is necessary to balance the system and prevent overloads."
            )

        # Metrics rationale
        if decision.confidence_score > 0.8:
            rationales.append(
                f"High confidence ({decision.confidence_score:.2f}) based on validation and feasibility."
            )
        elif decision.confidence_score < 0.5:
            rationales.append(
                f"Low confidence ({decision.confidence_score:.2f}) - manual review recommended."
            )

        if decision.risk_score > 0.6:
            rationales.append(
                f"Elevated risk level ({decision.risk_score:.2f}) - proceed with caution."
            )

        return " ".join(rationales)
