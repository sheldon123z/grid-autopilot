"""
Test script for FCDS Decision Service

Run this to test the decision generation functionality.
"""

import sys
from pathlib import Path
from typing import Any

# Add parent directory to path for imports
sys.path.insert(0, str(Path(__file__).parent.parent.parent.parent))

from services.fcds.decision.action_validator import ActionValidator
from services.fcds.decision.config import ServiceConfig
from services.fcds.decision.decision_generator import (DecisionGenerator,
                                                       DecisionRequest)
from services.fcds.decision.environment import MockGridEnvironment
from services.fcds.decision.mappo_agent import MAPPOCoordinator


def print_section(title: str) -> None:
    """Print section header."""
    print("\n" + "=" * 80)
    print(f"  {title}")
    print("=" * 80)


def print_decision(decision: Any) -> None:
    """Print decision summary."""
    print(f"\nDecision ID: {decision.decision_id}")
    print(f"Type: {decision.decision_type}")
    print(f"Steps: {len(decision.steps)}")
    print(f"Confidence: {decision.confidence_score:.2f}")
    print(f"Risk: {decision.risk_score:.2f}")
    print(f"Valid: {decision.is_valid}")
    print(f"Expected Load Restored: {decision.expected_load_restored:.1f} MW")
    print(f"Expected Cost: {decision.expected_cost:.0f} yuan")
    print(f"Estimated Duration: {decision.estimated_total_duration:.0f} seconds")


def test_basic_decision() -> None:
    """Test basic decision generation."""
    print_section("Test 1: Basic Decision Generation")

    # Initialize components
    config = ServiceConfig()
    environment = MockGridEnvironment(config=config.environment)
    coordinator = MAPPOCoordinator(
        num_agents=config.mappo.num_agents,
        observation_dim=config.environment.observation_dim,
        action_dim=config.environment.action_dim,
        config=config.mappo,
    )
    validator = ActionValidator(strict_mode=True)
    generator = DecisionGenerator(
        config=config, environment=environment, coordinator=coordinator, validator=validator
    )

    # Create decision request
    request = DecisionRequest(
        fault_id="FAULT_TEST_001",
        fault_scenario={
            "location": "Line_5",
            "type": "three_phase_short_circuit",
            "severity": "high",
        },
        max_steps=5,
    )

    # Generate decision
    print("\nGenerating decision...")
    decision = generator.generate(request)

    print_decision(decision)

    # Print steps
    print("\nDecision Steps:")
    for step in decision.steps:
        print(f"\n  Step {step.step_number}: {step.decision_type}")
        print(f"    Actions: {len(step.actions)}")
        print(f"    Priority: {step.priority}")
        print(f"    Duration: {step.estimated_duration}s")
        print(f"    Outcome: {step.expected_outcome}")

        if step.validation_result:
            print(f"    Valid: {step.validation_result.valid}")
            if step.validation_result.violations:
                print(f"    Violations: {len(step.validation_result.violations)}")

    # Get explanation
    print("\nGenerating explanation...")
    explanation = generator.explain_decision(decision)

    print(f"\nSummary: {explanation['summary']}")
    print(f"Rationale: {explanation['rationale']}")
    print("\nMetrics:")
    for key, value in explanation["metrics"].items():
        print(f"  {key}: {value}")


def test_validation() -> None:
    """Test action validation."""
    print_section("Test 2: Action Validation")

    from services.fcds.decision.environment import (Action, GridState,
                                                    OperationType)

    # Create test state
    state = GridState(
        num_substations=10,
        num_lines=20,
        num_breakers=40,
        breaker_states=[1] * 40,
        line_power_flow=[50.0] * 20,
        bus_voltages=[1.0] * 10,
        bus_loads=[100.0] * 10,
        fault_location="Line_5",
        fault_type="three_phase_short_circuit",
    )

    validator = ActionValidator(strict_mode=True)

    # Test 1: Valid action
    print("\nTest 1: Valid isolation action")
    action = Action(
        agent_id=0,
        operation_type=OperationType.OPEN_BREAKER,
        target_element="Breaker_10",
        parameters={},
    )

    result = validator.validate_single_action(action, state)
    print(f"Valid: {result.valid}")
    print(f"Violations: {len(result.violations)}")

    # Test 2: Invalid action (closing breaker while fault not isolated)
    print("\nTest 2: Invalid restoration action (fault not isolated)")
    action = Action(
        agent_id=0,
        operation_type=OperationType.CLOSE_BREAKER,
        target_element="Breaker_5",
        parameters={},
    )

    result = validator.validate_single_action(action, state)
    print(f"Valid: {result.valid}")
    print(f"Violations: {len(result.violations)}")
    for violation in result.violations:
        print(f"  - {violation.rule_name}: {violation.message}")

    # Test 3: Resource constraint violation
    print("\nTest 3: Resource constraint violation")
    actions = [
        Action(
            agent_id=i,
            operation_type=OperationType.OPEN_BREAKER,
            target_element=f"Breaker_{i}",
            parameters={},
        )
        for i in range(10)  # Too many simultaneous operations
    ]

    result = validator.validate(actions, state)
    print(f"Valid: {result.valid}")
    print(f"Violations: {len(result.violations)}")
    for violation in result.violations:
        print(f"  - {violation.rule_name}: {violation.message}")


def test_reward_calculation() -> None:
    """Test reward calculation."""
    print_section("Test 3: Reward Calculation")

    from services.fcds.decision.reward import (GridMetrics, RewardCalculator,
                                               RewardConfig)

    # Create reward calculator
    config = RewardConfig()
    calculator = RewardCalculator(config)

    # Test scenario 1: Good restoration
    print("\nScenario 1: Successful restoration")
    metrics = GridMetrics(
        voltage_deviation=0.02,
        frequency_deviation=0.1,
        power_flow_balance=0.95,
        restoration_time=30.0,
        num_steps_taken=3,
        safety_violations=0,
        constraint_satisfaction=1.0,
        operational_cost=5000.0,
        switching_cost=1500.0,
        load_balance_score=0.9,
        overload_ratio=0.0,
        equipment_stress=0.15,
    )

    breakdown = calculator.calculate(metrics, done=True)
    print(f"Total Reward: {breakdown.total_reward:.3f}")
    print("\nComponent Rewards:")
    for component, score in breakdown.component_scores.items():
        print(f"  {component}: {score:.3f}")

    # Test scenario 2: Problematic restoration
    print("\nScenario 2: Problematic restoration with violations")
    metrics = GridMetrics(
        voltage_deviation=0.15,
        frequency_deviation=0.3,
        power_flow_balance=0.7,
        restoration_time=120.0,
        num_steps_taken=15,
        safety_violations=2,
        constraint_satisfaction=0.6,
        operational_cost=20000.0,
        switching_cost=5000.0,
        load_balance_score=0.5,
        overload_ratio=0.3,
        equipment_stress=0.6,
    )

    breakdown = calculator.calculate(metrics, done=True)
    print(f"Total Reward: {breakdown.total_reward:.3f}")
    print(f"Penalty: {breakdown.penalty:.3f}")
    print("\nComponent Rewards:")
    for component, score in breakdown.component_scores.items():
        print(f"  {component}: {score:.3f}")


def test_environment() -> None:
    """Test grid environment."""
    print_section("Test 4: Grid Environment Simulation")

    from services.fcds.decision.environment import (Action,
                                                    MockGridEnvironment,
                                                    OperationType)

    env = MockGridEnvironment()

    # Reset environment
    print("\nResetting environment with fault scenario...")
    obs, info = env.reset(
        fault_scenario={"location": "Line_5", "type": "three_phase_short_circuit"}
    )

    print(f"Initial observation shape: {obs.shape}")
    print(f"Fault location: {env.state.fault_location}")
    print(f"Initial load served: {env.state.total_load_served:.1f} MW")
    print(f"Initial load shed: {env.state.total_load_shed:.1f} MW")

    # Take some actions
    print("\nExecuting restoration actions...")
    for i in range(3):
        actions = [
            Action(
                agent_id=0,
                operation_type=OperationType.CLOSE_BREAKER,
                target_element=f"Breaker_{i + 10}",
                parameters={},
            )
        ]

        result = env.step(actions)
        print(f"\nStep {i + 1}:")
        print(f"  Reward: {result.reward:.3f}")
        print(f"  Load served: {env.state.total_load_served:.1f} MW")
        print(f"  Done: {result.done}")

        if result.done:
            print("  Episode completed successfully!")
            break


def main() -> None:
    """Run all tests."""
    print("\n" + "=" * 80)
    print("  FCDS Decision Service - Test Suite")
    print("=" * 80)

    try:
        test_basic_decision()
        test_validation()
        test_reward_calculation()
        test_environment()

        print("\n" + "=" * 80)
        print("  All tests completed successfully!")
        print("=" * 80 + "\n")

    except Exception as e:
        print(f"\n\nError during testing: {e}")
        import traceback

        traceback.print_exc()


if __name__ == "__main__":
    main()
