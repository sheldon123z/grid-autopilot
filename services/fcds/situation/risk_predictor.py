"""
Risk Prediction Module

Predicts future grid risk using temporal patterns and ST-GNN forecasting.
"""

from datetime import datetime, timedelta
from enum import Enum
from typing import Dict, List, Optional

import numpy as np
from pydantic import BaseModel, Field

from .config import SituationConfig
from .situation_encoder import GridSituation
from .situation_evaluator import SituationLevel
from .stgnn import STGNN, GraphData, MockSTGNN


class TimeHorizon(str, Enum):
    """Prediction time horizon"""
    IMMEDIATE = "immediate"  # 5 minutes
    SHORT_TERM = "short_term"  # 15 minutes
    LONG_TERM = "long_term"  # 60 minutes


class RiskTrend(str, Enum):
    """Risk trend direction"""
    DECREASING = "decreasing"
    STABLE = "stable"
    INCREASING = "increasing"
    VOLATILE = "volatile"


class NodeRiskPrediction(BaseModel):
    """Risk prediction for individual node"""

    node_id: str = Field(..., description="Node identifier")
    current_risk: float = Field(..., ge=0.0, le=1.0, description="Current risk score")
    predicted_risk: float = Field(..., ge=0.0, le=1.0, description="Predicted risk score")
    risk_change: float = Field(..., description="Risk change (predicted - current)")
    confidence: float = Field(..., ge=0.0, le=1.0, description="Prediction confidence")


class RiskPrediction(BaseModel):
    """Future risk prediction"""

    timestamp: datetime = Field(default_factory=datetime.now, description="Prediction timestamp")
    prediction_time: datetime = Field(..., description="Time point being predicted")
    time_horizon: TimeHorizon = Field(..., description="Prediction horizon")

    # Overall predictions
    current_risk: float = Field(..., ge=0.0, le=1.0, description="Current overall risk")
    predicted_risk: float = Field(..., ge=0.0, le=1.0, description="Predicted overall risk")
    risk_trend: RiskTrend = Field(..., description="Risk trend direction")

    # Predicted situation level
    predicted_level: SituationLevel = Field(..., description="Predicted situation level")

    # Confidence metrics
    prediction_confidence: float = Field(..., ge=0.0, le=1.0, description="Overall prediction confidence")
    uncertainty: float = Field(..., ge=0.0, description="Prediction uncertainty (std dev)")

    # Node-level predictions
    node_predictions: List[NodeRiskPrediction] = Field(
        default_factory=list,
        description="Risk predictions for individual nodes"
    )

    # Contributing factors
    risk_factors: Dict[str, float] = Field(
        default_factory=dict,
        description="Contributing risk factors"
    )

    # Warnings
    warnings: List[str] = Field(
        default_factory=list,
        description="Prediction warnings and caveats"
    )


class RiskPredictor:
    """
    Predicts future grid risk using spatio-temporal analysis
    """

    def __init__(
        self,
        stgnn_model: STGNN | MockSTGNN,
        config: SituationConfig
    ):
        """
        Initialize risk predictor

        Args:
            stgnn_model: Spatio-temporal GNN model
            config: Situation configuration
        """
        self.stgnn_model = stgnn_model
        self.config = config
        self.prediction_horizons = config.prediction_horizons

    def predict(
        self,
        situation: GridSituation,
        graph_data: GraphData,
        time_horizon: TimeHorizon = TimeHorizon.SHORT_TERM,
        current_risk: Optional[float] = None
    ) -> RiskPrediction:
        """
        Predict future grid risk

        Args:
            situation: Current grid situation
            graph_data: Encoded graph representation
            time_horizon: Prediction time horizon
            current_risk: Current overall risk score (optional)

        Returns:
            Risk prediction with confidence metrics
        """
        # Determine prediction steps based on horizon
        minutes_ahead = self.prediction_horizons[time_horizon.value]
        steps_ahead = self._minutes_to_steps(minutes_ahead)

        # Get prediction time
        prediction_time = situation.timestamp + timedelta(minutes=minutes_ahead)

        # Run ST-GNN forward pass to get current state
        current_output = self.stgnn_model.forward(graph_data, return_attention=True)
        current_node_risks = self.stgnn_model.predict_risk(current_output["node_embeddings"])

        # Predict future risk
        future_risks = self.stgnn_model.predict_future(graph_data, steps_ahead)

        # Get final prediction (last time step)
        predicted_node_risks = future_risks[-1]

        # Calculate overall risk scores
        if current_risk is None:
            current_risk = float(np.mean(current_node_risks))

        predicted_risk = float(np.mean(predicted_node_risks))

        # Determine risk trend
        risk_trend = self._determine_risk_trend(
            current_node_risks,
            future_risks
        )

        # Calculate prediction confidence
        prediction_confidence, uncertainty = self._calculate_confidence(
            future_risks,
            situation,
            time_horizon
        )

        # Predict situation level
        predicted_level = self._predict_situation_level(predicted_risk)

        # Generate node-level predictions
        nodes = self._extract_nodes(situation)
        node_predictions = self._generate_node_predictions(
            nodes,
            current_node_risks,
            predicted_node_risks,
            prediction_confidence
        )

        # Identify risk factors
        risk_factors = self._identify_risk_factors(
            situation,
            current_node_risks,
            predicted_node_risks
        )

        # Generate warnings
        warnings = self._generate_warnings(
            situation,
            predicted_risk,
            risk_trend,
            prediction_confidence,
            time_horizon
        )

        return RiskPrediction(
            timestamp=situation.timestamp,
            prediction_time=prediction_time,
            time_horizon=time_horizon,
            current_risk=current_risk,
            predicted_risk=predicted_risk,
            risk_trend=risk_trend,
            predicted_level=predicted_level,
            prediction_confidence=prediction_confidence,
            uncertainty=uncertainty,
            node_predictions=node_predictions,
            risk_factors=risk_factors,
            warnings=warnings
        )

    def predict_multiple_horizons(
        self,
        situation: GridSituation,
        graph_data: GraphData,
        current_risk: Optional[float] = None
    ) -> Dict[TimeHorizon, RiskPrediction]:
        """
        Predict risk for multiple time horizons

        Args:
            situation: Current grid situation
            graph_data: Encoded graph representation
            current_risk: Current overall risk score (optional)

        Returns:
            Dictionary mapping time horizons to predictions
        """
        predictions = {}

        for horizon in TimeHorizon:
            predictions[horizon] = self.predict(
                situation,
                graph_data,
                horizon,
                current_risk
            )

        return predictions

    def _extract_nodes(self, situation: GridSituation) -> List[str]:
        """Extract node list from situation"""
        nodes = set()
        nodes.update(situation.topology_state.node_states.keys())
        nodes.update(situation.measurement_state.voltages.keys())
        nodes.update(situation.alarm_state.alarm_counts.keys())
        return sorted(list(nodes))

    def _minutes_to_steps(self, minutes: int) -> int:
        """Convert minutes to prediction steps (assuming 5-minute intervals)"""
        return max(1, minutes // 5)

    def _determine_risk_trend(
        self,
        current_risks: np.ndarray,
        future_risks: np.ndarray
    ) -> RiskTrend:
        """Determine overall risk trend from predictions"""
        # Calculate mean risk at each time step
        time_series = np.concatenate([
            [np.mean(current_risks)],
            np.mean(future_risks, axis=1)
        ])

        # Calculate trend slope
        x = np.arange(len(time_series))
        slope = np.polyfit(x, time_series, 1)[0]

        # Calculate volatility
        volatility = np.std(np.diff(time_series))

        # Determine trend
        if volatility > 0.1:
            return RiskTrend.VOLATILE
        elif slope > 0.02:
            return RiskTrend.INCREASING
        elif slope < -0.02:
            return RiskTrend.DECREASING
        else:
            return RiskTrend.STABLE

    def _calculate_confidence(
        self,
        future_risks: np.ndarray,
        situation: GridSituation,
        time_horizon: TimeHorizon
    ) -> tuple[float, float]:
        """
        Calculate prediction confidence and uncertainty

        Returns:
            (confidence, uncertainty) tuple
        """
        confidence_factors = []

        # 1. Historical data availability
        if situation.historical_measurements:
            history_length = len(situation.historical_measurements)
            history_confidence = min(history_length / 12.0, 1.0)
            confidence_factors.append(history_confidence)
        else:
            confidence_factors.append(0.4)  # Low confidence without history

        # 2. Data completeness
        total_nodes = len(situation.topology_state.device_types)
        measurement_coverage = len(situation.measurement_state.voltages) / max(total_nodes, 1)
        confidence_factors.append(measurement_coverage)

        # 3. Prediction stability (lower variance = higher confidence)
        risk_variance = np.var(future_risks)
        stability_confidence = 1.0 / (1.0 + 10.0 * risk_variance)
        confidence_factors.append(stability_confidence)

        # 4. Time horizon penalty (longer horizon = lower confidence)
        horizon_penalties = {
            TimeHorizon.IMMEDIATE: 1.0,
            TimeHorizon.SHORT_TERM: 0.8,
            TimeHorizon.LONG_TERM: 0.6
        }
        horizon_confidence = horizon_penalties[time_horizon]
        confidence_factors.append(horizon_confidence)

        # Calculate overall confidence
        confidence = float(np.mean(confidence_factors))

        # Calculate uncertainty (standard deviation of predictions)
        uncertainty = float(np.std(future_risks))

        return confidence, uncertainty

    def _predict_situation_level(self, predicted_risk: float) -> SituationLevel:
        """Predict situation level from risk score"""
        thresholds = self.config.risk_thresholds

        if predicted_risk >= thresholds["emergency"]:
            return SituationLevel.EMERGENCY
        elif predicted_risk >= thresholds["critical"]:
            return SituationLevel.CRITICAL
        elif predicted_risk >= thresholds["warning"]:
            return SituationLevel.WARNING
        elif predicted_risk >= thresholds["attention"]:
            return SituationLevel.ATTENTION
        else:
            return SituationLevel.NORMAL

    def _generate_node_predictions(
        self,
        nodes: List[str],
        current_risks: np.ndarray,
        predicted_risks: np.ndarray,
        overall_confidence: float
    ) -> List[NodeRiskPrediction]:
        """Generate node-level risk predictions"""
        node_predictions = []

        for i, node in enumerate(nodes):
            current_risk = float(current_risks[i])
            predicted_risk = float(predicted_risks[i])
            risk_change = predicted_risk - current_risk

            # Node confidence based on risk stability
            node_confidence = overall_confidence * (1.0 - min(abs(risk_change), 0.5) / 0.5 * 0.3)

            node_predictions.append(
                NodeRiskPrediction(
                    node_id=node,
                    current_risk=current_risk,
                    predicted_risk=predicted_risk,
                    risk_change=risk_change,
                    confidence=node_confidence
                )
            )

        # Sort by predicted risk (descending)
        node_predictions.sort(key=lambda x: x.predicted_risk, reverse=True)

        return node_predictions

    def _identify_risk_factors(
        self,
        situation: GridSituation,
        current_risks: np.ndarray,
        predicted_risks: np.ndarray
    ) -> Dict[str, float]:
        """Identify and quantify contributing risk factors"""
        risk_factors = {}

        # 1. Alarm contribution
        active_alarms = len(situation.alarm_state.active_alarms)
        alarm_factor = min(active_alarms / 10.0, 1.0)
        risk_factors["active_alarms"] = alarm_factor

        # 2. Topology degradation
        offline_nodes = sum(
            1 for state in situation.topology_state.node_states.values()
            if state == 0
        )
        topology_factor = min(offline_nodes / 5.0, 1.0)
        risk_factors["topology_degradation"] = topology_factor

        # 3. Measurement violations
        voltage_violations = sum(
            1 for v in situation.measurement_state.voltages.values()
            if v < 0.95 or v > 1.05
        )
        measurement_factor = min(voltage_violations / 5.0, 1.0)
        risk_factors["measurement_violations"] = measurement_factor

        # 4. Risk escalation rate
        avg_current_risk = float(np.mean(current_risks))
        avg_predicted_risk = float(np.mean(predicted_risks))
        escalation_rate = max(0.0, avg_predicted_risk - avg_current_risk)
        risk_factors["escalation_rate"] = escalation_rate

        # 5. Spatial risk spread
        high_risk_nodes = np.sum(predicted_risks > 0.7)
        spread_factor = min(high_risk_nodes / 10.0, 1.0)
        risk_factors["spatial_spread"] = spread_factor

        return risk_factors

    def _generate_warnings(
        self,
        situation: GridSituation,
        predicted_risk: float,
        risk_trend: RiskTrend,
        confidence: float,
        time_horizon: TimeHorizon
    ) -> List[str]:
        """Generate prediction warnings and caveats"""
        warnings = []

        # Low confidence warnings
        if confidence < 0.5:
            warnings.append(
                f"Low prediction confidence ({confidence:.2f}) - "
                "prediction should be validated with additional data"
            )

        # Insufficient historical data
        if not situation.historical_measurements:
            warnings.append(
                "No historical data available - prediction based on current snapshot only"
            )
        elif len(situation.historical_measurements) < 6:
            warnings.append(
                f"Limited historical data ({len(situation.historical_measurements)} snapshots) - "
                "prediction may be less accurate"
            )

        # High risk warnings
        if predicted_risk > 0.8:
            warnings.append(
                f"HIGH RISK predicted for {time_horizon.value} horizon - "
                "immediate attention recommended"
            )

        # Trend warnings
        if risk_trend == RiskTrend.INCREASING:
            warnings.append(
                "Risk is trending upward - situation may deteriorate further"
            )
        elif risk_trend == RiskTrend.VOLATILE:
            warnings.append(
                "Risk is volatile - predictions have higher uncertainty"
            )

        # Data quality warnings
        total_nodes = len(situation.topology_state.device_types)
        measurement_coverage = len(situation.measurement_state.voltages) / max(total_nodes, 1)
        if measurement_coverage < 0.7:
            warnings.append(
                f"Incomplete measurement coverage ({measurement_coverage:.1%}) - "
                "some nodes may not be accurately assessed"
            )

        # Long-term prediction caveat
        if time_horizon == TimeHorizon.LONG_TERM:
            warnings.append(
                "Long-term predictions are subject to higher uncertainty - "
                "use for planning purposes only"
            )

        return warnings
