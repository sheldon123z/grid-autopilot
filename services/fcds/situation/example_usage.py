"""
Example usage of FCDS Situation Awareness Service

This script demonstrates how to use the situation awareness service API.
"""

import asyncio
from datetime import datetime
from pprint import pprint

import sys
from pathlib import Path

# Add parent directory to path for imports
sys.path.insert(0, str(Path(__file__).parent))

from situation_encoder import (
    GridSituation,
    TopologyState,
    MeasurementState,
    AlarmState,
    DeviceType,
    SituationEncoder
)
from situation_evaluator import SituationEvaluator, SituationLevel
from risk_predictor import RiskPredictor, TimeHorizon
from stgnn import MockSTGNN
from config import config


def create_normal_situation() -> GridSituation:
    """Create a normal grid situation"""
    return GridSituation(
        timestamp=datetime.now(),
        topology_state=TopologyState(
            node_states={
                "bus1": 1,
                "bus2": 1,
                "bus3": 1,
                "bus4": 1,
                "transformer1": 1,
                "transformer2": 1,
                "breaker1": 1,
                "breaker2": 1
            },
            edge_states={
                "line1": 1,
                "line2": 1,
                "line3": 1,
                "line4": 1
            },
            device_types={
                "bus1": DeviceType.BUS,
                "bus2": DeviceType.BUS,
                "bus3": DeviceType.BUS,
                "bus4": DeviceType.BUS,
                "transformer1": DeviceType.TRANSFORMER,
                "transformer2": DeviceType.TRANSFORMER,
                "breaker1": DeviceType.BREAKER,
                "breaker2": DeviceType.BREAKER
            }
        ),
        measurement_state=MeasurementState(
            voltages={
                "bus1": 1.00,
                "bus2": 1.01,
                "bus3": 0.99,
                "bus4": 1.00
            },
            currents={
                "line1": 400.0,
                "line2": 350.0,
                "line3": 300.0,
                "line4": 250.0
            },
            active_powers={
                "bus1": 45.0,
                "bus2": 38.0,
                "bus3": 30.0,
                "bus4": 25.0
            },
            reactive_powers={
                "bus1": 8.0,
                "bus2": 7.0,
                "bus3": 5.0,
                "bus4": 4.0
            },
            frequencies={
                "bus1": 50.0,
                "bus2": 50.0,
                "bus3": 50.0,
                "bus4": 50.0
            }
        ),
        alarm_state=AlarmState(
            active_alarms=[],
            alarm_counts={},
            alarm_severities={}
        )
    )


def create_critical_situation() -> GridSituation:
    """Create a critical grid situation"""
    return GridSituation(
        timestamp=datetime.now(),
        topology_state=TopologyState(
            node_states={
                "bus1": 1,
                "bus2": 0,  # Offline
                "bus3": 1,
                "bus4": 1,
                "transformer1": 1,
                "transformer2": 0,  # Offline
                "breaker1": 0,  # Offline
                "breaker2": 1
            },
            edge_states={
                "line1": 1,
                "line2": 0,  # Open
                "line3": 1,
                "line4": 0   # Open
            },
            device_types={
                "bus1": DeviceType.BUS,
                "bus2": DeviceType.BUS,
                "bus3": DeviceType.BUS,
                "bus4": DeviceType.BUS,
                "transformer1": DeviceType.TRANSFORMER,
                "transformer2": DeviceType.TRANSFORMER,
                "breaker1": DeviceType.BREAKER,
                "breaker2": DeviceType.BREAKER
            }
        ),
        measurement_state=MeasurementState(
            voltages={
                "bus1": 0.91,  # Violation
                "bus2": 0.0,   # Offline
                "bus3": 1.09,  # Violation
                "bus4": 0.93   # Violation
            },
            currents={
                "line1": 890.0,  # Overload
                "line2": 0.0,
                "line3": 920.0,  # Overload
                "line4": 0.0
            },
            active_powers={
                "bus1": 85.0,
                "bus3": 78.0,
                "bus4": 65.0
            },
            reactive_powers={
                "bus1": 22.0,
                "bus3": 18.0,
                "bus4": 15.0
            },
            frequencies={
                "bus1": 50.35,  # Deviation
                "bus3": 49.68,  # Deviation
                "bus4": 50.28   # Deviation
            }
        ),
        alarm_state=AlarmState(
            active_alarms=["alarm1", "alarm2", "alarm3", "alarm4", "alarm5"],
            alarm_counts={
                "bus1": 3,
                "bus3": 2,
                "bus4": 1,
                "transformer1": 2,
                "breaker2": 1
            },
            alarm_severities={
                "bus1": 0.85,
                "bus3": 0.72,
                "bus4": 0.55,
                "transformer1": 0.90,
                "breaker2": 0.65
            }
        )
    )


async def main():
    """Main demonstration function"""
    print("=" * 80)
    print("FCDS Situation Awareness Service - Example Usage")
    print("=" * 80)
    print()

    # Initialize components
    stgnn_model = MockSTGNN(config.stgnn)
    encoder = SituationEncoder(feature_dim=config.stgnn.hidden_dim)
    evaluator = SituationEvaluator(stgnn_model, config.situation)
    predictor = RiskPredictor(stgnn_model, config.situation)

    print("Components initialized successfully")
    print()

    # Example 1: Evaluate normal situation
    print("-" * 80)
    print("Example 1: Normal Grid Situation")
    print("-" * 80)

    normal_situation = create_normal_situation()
    normal_graph = encoder.encode(normal_situation)

    print(f"Grid has {normal_graph.node_features.shape[0]} nodes")
    print(f"Graph has {normal_graph.edge_index.shape[1] if normal_graph.edge_index.size > 0 else 0} edges")
    print()

    normal_score = evaluator.evaluate(normal_situation, normal_graph)

    print(f"Overall Score: {normal_score.overall_score:.3f}")
    print(f"Situation Level: {normal_score.situation_level}")
    print(f"Confidence: {normal_score.confidence:.3f}")
    print()

    print("Factor Scores:")
    for factor in normal_score.factor_scores:
        print(f"  {factor.factor_name:12s}: {factor.score:.3f} (weight: {factor.weight:.2f})")
    print()

    print("High Risk Nodes:")
    if normal_score.high_risk_nodes:
        for node in normal_score.high_risk_nodes[:5]:
            risk = normal_score.node_risks.get(node, 0.0)
            print(f"  {node}: {risk:.3f}")
    else:
        print("  None")
    print()

    print("Recommendations:")
    for rec in normal_score.recommendations[:3]:
        print(f"  - {rec}")
    print()

    # Example 2: Evaluate critical situation
    print("-" * 80)
    print("Example 2: Critical Grid Situation")
    print("-" * 80)

    critical_situation = create_critical_situation()
    critical_graph = encoder.encode(critical_situation)

    critical_score = evaluator.evaluate(critical_situation, critical_graph)

    print(f"Overall Score: {critical_score.overall_score:.3f}")
    print(f"Situation Level: {critical_score.situation_level}")
    print(f"Confidence: {critical_score.confidence:.3f}")
    print()

    print("Factor Scores:")
    for factor in critical_score.factor_scores:
        print(f"  {factor.factor_name:12s}: {factor.score:.3f} (details: {factor.details})")
    print()

    print("High Risk Nodes:")
    for node in critical_score.high_risk_nodes[:5]:
        risk = critical_score.node_risks.get(node, 0.0)
        print(f"  {node}: {risk:.3f}")
    print()

    print("Recommendations:")
    for rec in critical_score.recommendations:
        print(f"  - {rec}")
    print()

    # Example 3: Risk prediction
    print("-" * 80)
    print("Example 3: Risk Prediction (Normal Situation)")
    print("-" * 80)

    predictions = predictor.predict_multiple_horizons(
        normal_situation,
        normal_graph,
        current_risk=normal_score.overall_score
    )

    for horizon, prediction in predictions.items():
        print(f"\n{horizon.upper()} Prediction:")
        print(f"  Prediction Time: {prediction.prediction_time.strftime('%Y-%m-%d %H:%M:%S')}")
        print(f"  Current Risk: {prediction.current_risk:.3f}")
        print(f"  Predicted Risk: {prediction.predicted_risk:.3f}")
        print(f"  Risk Change: {prediction.predicted_risk - prediction.current_risk:+.3f}")
        print(f"  Risk Trend: {prediction.risk_trend}")
        print(f"  Predicted Level: {prediction.predicted_level}")
        print(f"  Confidence: {prediction.prediction_confidence:.3f}")
        print(f"  Uncertainty: {prediction.uncertainty:.3f}")

        if prediction.warnings:
            print(f"  Warnings:")
            for warning in prediction.warnings[:2]:
                print(f"    - {warning}")

    print()

    # Example 4: Risk prediction for critical situation
    print("-" * 80)
    print("Example 4: Risk Prediction (Critical Situation)")
    print("-" * 80)

    critical_prediction = predictor.predict(
        critical_situation,
        critical_graph,
        TimeHorizon.SHORT_TERM,
        current_risk=critical_score.overall_score
    )

    print(f"Prediction for {critical_prediction.time_horizon} horizon:")
    print(f"  Current Risk: {critical_prediction.current_risk:.3f}")
    print(f"  Predicted Risk: {critical_prediction.predicted_risk:.3f}")
    print(f"  Risk Trend: {critical_prediction.risk_trend}")
    print(f"  Predicted Level: {critical_prediction.predicted_level}")
    print()

    print("Top 5 High-Risk Nodes:")
    for i, node_pred in enumerate(critical_prediction.node_predictions[:5], 1):
        print(f"  {i}. {node_pred.node_id}:")
        print(f"     Current: {node_pred.current_risk:.3f}")
        print(f"     Predicted: {node_pred.predicted_risk:.3f}")
        print(f"     Change: {node_pred.risk_change:+.3f}")
        print(f"     Confidence: {node_pred.confidence:.3f}")
    print()

    print("Risk Factors:")
    for factor, value in critical_prediction.risk_factors.items():
        print(f"  {factor:25s}: {value:.3f}")
    print()

    print("Warnings:")
    for warning in critical_prediction.warnings:
        print(f"  - {warning}")
    print()

    print("=" * 80)
    print("Example Usage Completed Successfully")
    print("=" * 80)


if __name__ == "__main__":
    asyncio.run(main())
