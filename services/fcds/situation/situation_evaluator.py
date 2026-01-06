"""
Situation Evaluation Module

Evaluates grid situation and assigns risk levels based on multi-factor analysis.
"""

import numpy as np
from typing import Dict, List, Optional, Any
from pydantic import BaseModel, Field
from datetime import datetime
from enum import Enum

from .situation_encoder import GridSituation
from .stgnn import MockSTGNN, GraphData
from .config import SituationConfig


class SituationLevel(str, Enum):
    """Situation severity levels"""
    NORMAL = "normal"
    ATTENTION = "attention"
    WARNING = "warning"
    CRITICAL = "critical"
    EMERGENCY = "emergency"


class FactorScore(BaseModel):
    """Score for individual factor"""

    factor_name: str = Field(..., description="Factor name")
    score: float = Field(..., ge=0.0, le=1.0, description="Factor score (0-1)")
    weight: float = Field(..., ge=0.0, le=1.0, description="Factor weight")
    weighted_score: float = Field(..., description="Weighted score")
    details: Dict[str, Any] = Field(default_factory=dict, description="Detailed breakdown")


class SituationScore(BaseModel):
    """Overall situation assessment score"""

    timestamp: datetime = Field(default_factory=datetime.now, description="Evaluation timestamp")
    overall_score: float = Field(..., ge=0.0, le=1.0, description="Overall situation score")
    situation_level: SituationLevel = Field(..., description="Situation severity level")
    confidence: float = Field(..., ge=0.0, le=1.0, description="Assessment confidence")

    # Factor-wise scores
    factor_scores: List[FactorScore] = Field(
        default_factory=list,
        description="Individual factor scores"
    )

    # Node-level details
    node_risks: Dict[str, float] = Field(
        default_factory=dict,
        description="Risk score for each node"
    )
    high_risk_nodes: List[str] = Field(
        default_factory=list,
        description="Nodes with high risk (>0.7)"
    )

    # Recommendations
    recommendations: List[str] = Field(
        default_factory=list,
        description="Recommended actions"
    )


class SituationEvaluator:
    """
    Evaluates grid situation using multi-factor analysis and ST-GNN
    """

    def __init__(
        self,
        stgnn_model: MockSTGNN,
        config: SituationConfig
    ):
        """
        Initialize situation evaluator

        Args:
            stgnn_model: Spatio-temporal GNN model
            config: Situation evaluation configuration
        """
        self.stgnn_model = stgnn_model
        self.config = config
        self.risk_thresholds = config.risk_thresholds
        self.feature_weights = config.feature_weights

    def evaluate(
        self,
        situation: GridSituation,
        graph_data: GraphData
    ) -> SituationScore:
        """
        Evaluate grid situation and generate comprehensive score

        Args:
            situation: Grid situation snapshot
            graph_data: Encoded graph representation

        Returns:
            Situation score with detailed analysis
        """
        # Run ST-GNN forward pass
        stgnn_output = self.stgnn_model.forward(graph_data, return_attention=True)
        node_embeddings = stgnn_output["node_embeddings"]

        # Get node-level risk scores from ST-GNN
        node_risks = self.stgnn_model.predict_risk(node_embeddings)

        # Extract nodes for mapping
        nodes = self._extract_nodes(situation)
        node_risk_dict = {nodes[i]: float(node_risks[i]) for i in range(len(nodes))}

        # Calculate factor scores
        factor_scores = self._calculate_factor_scores(
            situation,
            node_risk_dict,
            stgnn_output
        )

        # Calculate overall score
        overall_score = sum(f.weighted_score for f in factor_scores)

        # Determine situation level
        situation_level = self._determine_situation_level(overall_score)

        # Calculate confidence
        confidence = self._calculate_confidence(situation, stgnn_output)

        # Identify high-risk nodes
        high_risk_nodes = [
            node for node, risk in node_risk_dict.items()
            if risk > 0.7
        ]

        # Generate recommendations
        recommendations = self._generate_recommendations(
            situation_level,
            high_risk_nodes,
            factor_scores,
            situation
        )

        return SituationScore(
            timestamp=situation.timestamp,
            overall_score=overall_score,
            situation_level=situation_level,
            confidence=confidence,
            factor_scores=factor_scores,
            node_risks=node_risk_dict,
            high_risk_nodes=high_risk_nodes,
            recommendations=recommendations
        )

    def _extract_nodes(self, situation: GridSituation) -> List[str]:
        """Extract node list from situation"""
        nodes = set()
        nodes.update(situation.topology_state.node_states.keys())
        nodes.update(situation.measurement_state.voltages.keys())
        nodes.update(situation.alarm_state.alarm_counts.keys())
        return sorted(list(nodes))

    def _calculate_factor_scores(
        self,
        situation: GridSituation,
        node_risks: Dict[str, float],
        stgnn_output: Dict
    ) -> List[FactorScore]:
        """Calculate scores for each evaluation factor"""
        factor_scores = []

        # 1. Topology factor
        topology_score = self._evaluate_topology(situation, node_risks)
        factor_scores.append(
            FactorScore(
                factor_name="topology",
                score=topology_score["score"],
                weight=self.feature_weights["topology"],
                weighted_score=topology_score["score"] * self.feature_weights["topology"],
                details=topology_score["details"]
            )
        )

        # 2. Measurement factor
        measurement_score = self._evaluate_measurements(situation, node_risks)
        factor_scores.append(
            FactorScore(
                factor_name="measurement",
                score=measurement_score["score"],
                weight=self.feature_weights["measurement"],
                weighted_score=measurement_score["score"] * self.feature_weights["measurement"],
                details=measurement_score["details"]
            )
        )

        # 3. Alarm factor
        alarm_score = self._evaluate_alarms(situation, node_risks)
        factor_scores.append(
            FactorScore(
                factor_name="alarm",
                score=alarm_score["score"],
                weight=self.feature_weights["alarm"],
                weighted_score=alarm_score["score"] * self.feature_weights["alarm"],
                details=alarm_score["details"]
            )
        )

        # 4. Trend factor
        trend_score = self._evaluate_trend(situation, stgnn_output)
        factor_scores.append(
            FactorScore(
                factor_name="trend",
                score=trend_score["score"],
                weight=self.feature_weights["trend"],
                weighted_score=trend_score["score"] * self.feature_weights["trend"],
                details=trend_score["details"]
            )
        )

        return factor_scores

    def _evaluate_topology(
        self,
        situation: GridSituation,
        node_risks: Dict[str, float]
    ) -> Dict:
        """Evaluate topology-related factors"""
        topology = situation.topology_state

        # Count offline nodes
        offline_nodes = sum(
            1 for state in topology.node_states.values() if state == 0
        )
        total_nodes = len(topology.node_states)

        # Count open edges
        open_edges = sum(
            1 for state in topology.edge_states.values() if state == 0
        )
        total_edges = len(topology.edge_states)

        # Calculate topology risk
        offline_ratio = offline_nodes / max(total_nodes, 1)
        open_ratio = open_edges / max(total_edges, 1)

        # Average risk of critical nodes (transformers, breakers)
        critical_device_types = ["transformer", "breaker"]
        critical_risks = [
            node_risks.get(node, 0.0)
            for node, dtype in topology.device_types.items()
            if dtype in critical_device_types
        ]
        avg_critical_risk = np.mean(critical_risks) if critical_risks else 0.0

        # Combined topology score
        topology_score = (
            0.3 * offline_ratio +
            0.3 * open_ratio +
            0.4 * avg_critical_risk
        )

        return {
            "score": float(np.clip(topology_score, 0.0, 1.0)),
            "details": {
                "offline_nodes": offline_nodes,
                "offline_ratio": offline_ratio,
                "open_edges": open_edges,
                "open_ratio": open_ratio,
                "avg_critical_risk": avg_critical_risk
            }
        }

    def _evaluate_measurements(
        self,
        situation: GridSituation,
        node_risks: Dict[str, float]
    ) -> Dict:
        """Evaluate measurement-related factors"""
        measurements = situation.measurement_state

        # Voltage violations
        voltage_violations = sum(
            1 for v in measurements.voltages.values()
            if v < 0.95 or v > 1.05
        )
        voltage_count = len(measurements.voltages)

        # Overload conditions
        overloads = sum(
            1 for i in measurements.currents.values()
            if i > 800  # Assuming 800A is nominal limit
        )
        current_count = len(measurements.currents)

        # Frequency deviations
        freq_deviations = sum(
            1 for f in measurements.frequencies.values()
            if abs(f - 50.0) > 0.2
        )
        freq_count = len(measurements.frequencies)

        # Calculate measurement risk
        voltage_violation_ratio = voltage_violations / max(voltage_count, 1)
        overload_ratio = overloads / max(current_count, 1)
        freq_deviation_ratio = freq_deviations / max(freq_count, 1)

        measurement_score = (
            0.4 * voltage_violation_ratio +
            0.4 * overload_ratio +
            0.2 * freq_deviation_ratio
        )

        return {
            "score": float(np.clip(measurement_score, 0.0, 1.0)),
            "details": {
                "voltage_violations": voltage_violations,
                "voltage_violation_ratio": voltage_violation_ratio,
                "overloads": overloads,
                "overload_ratio": overload_ratio,
                "freq_deviations": freq_deviations,
                "freq_deviation_ratio": freq_deviation_ratio
            }
        }

    def _evaluate_alarms(
        self,
        situation: GridSituation,
        node_risks: Dict[str, float]
    ) -> Dict:
        """Evaluate alarm-related factors"""
        alarms = situation.alarm_state

        # Active alarm count
        active_count = len(alarms.active_alarms)

        # Average alarm severity
        avg_severity = (
            np.mean(list(alarms.alarm_severities.values()))
            if alarms.alarm_severities
            else 0.0
        )

        # Max alarm severity
        max_severity = (
            max(alarms.alarm_severities.values())
            if alarms.alarm_severities
            else 0.0
        )

        # Nodes with multiple alarms
        multi_alarm_nodes = sum(
            1 for count in alarms.alarm_counts.values() if count > 1
        )

        # Normalized alarm score (0-1 scale)
        alarm_count_score = min(active_count / 10.0, 1.0)  # Normalize by 10 alarms

        alarm_score = (
            0.3 * alarm_count_score +
            0.3 * avg_severity +
            0.2 * max_severity +
            0.2 * min(multi_alarm_nodes / 5.0, 1.0)
        )

        return {
            "score": float(np.clip(alarm_score, 0.0, 1.0)),
            "details": {
                "active_alarms": active_count,
                "avg_severity": float(avg_severity),
                "max_severity": float(max_severity),
                "multi_alarm_nodes": multi_alarm_nodes
            }
        }

    def _evaluate_trend(
        self,
        situation: GridSituation,
        stgnn_output: Dict
    ) -> Dict:
        """Evaluate temporal trend factors"""
        # Check if temporal attention is available
        temporal_attention = stgnn_output.get("temporal_attention")

        if temporal_attention is None:
            # No historical data, assume stable
            return {
                "score": 0.1,
                "details": {
                    "trend": "stable",
                    "deterioration_rate": 0.0
                }
            }

        # Analyze temporal attention patterns
        # Higher attention on recent time steps suggests rapid change
        recent_attention = np.mean(temporal_attention[:, -3:]) if temporal_attention.shape[1] >= 3 else 0.5
        older_attention = np.mean(temporal_attention[:, :-3]) if temporal_attention.shape[1] >= 3 else 0.5

        # Calculate trend score based on attention shift
        attention_shift = recent_attention - older_attention

        # Positive shift (more attention on recent) suggests deterioration
        trend_score = max(0.0, attention_shift * 2.0)  # Scale to 0-1

        trend_label = "improving" if attention_shift < -0.1 else (
            "deteriorating" if attention_shift > 0.1 else "stable"
        )

        return {
            "score": float(np.clip(trend_score, 0.0, 1.0)),
            "details": {
                "trend": trend_label,
                "deterioration_rate": float(attention_shift),
                "recent_attention": float(recent_attention),
                "older_attention": float(older_attention)
            }
        }

    def _determine_situation_level(self, overall_score: float) -> SituationLevel:
        """Determine situation level from overall score"""
        if overall_score >= self.risk_thresholds["emergency"]:
            return SituationLevel.EMERGENCY
        elif overall_score >= self.risk_thresholds["critical"]:
            return SituationLevel.CRITICAL
        elif overall_score >= self.risk_thresholds["warning"]:
            return SituationLevel.WARNING
        elif overall_score >= self.risk_thresholds["attention"]:
            return SituationLevel.ATTENTION
        else:
            return SituationLevel.NORMAL

    def _calculate_confidence(
        self,
        situation: GridSituation,
        stgnn_output: Dict
    ) -> float:
        """Calculate confidence in the assessment"""
        confidence_factors = []

        # Data completeness
        total_possible_nodes = len(situation.topology_state.device_types)
        voltage_coverage = len(situation.measurement_state.voltages) / max(total_possible_nodes, 1)
        confidence_factors.append(voltage_coverage)

        # Temporal data availability
        if situation.historical_measurements:
            temporal_confidence = min(len(situation.historical_measurements) / 12.0, 1.0)
            confidence_factors.append(temporal_confidence)
        else:
            confidence_factors.append(0.5)  # Reduced confidence without history

        # Model confidence (based on attention entropy)
        spatial_attention = stgnn_output.get("spatial_attention", [])
        if spatial_attention:
            # Lower entropy suggests more confident predictions
            last_layer_attention = spatial_attention[-1]
            # Calculate normalized entropy
            entropy = -np.sum(
                last_layer_attention * np.log(last_layer_attention + 1e-10),
                axis=1
            )
            max_entropy = np.log(last_layer_attention.shape[1])
            normalized_entropy = np.mean(entropy) / max_entropy
            model_confidence = 1.0 - normalized_entropy
            confidence_factors.append(model_confidence)

        # Overall confidence
        return float(np.clip(np.mean(confidence_factors), 0.0, 1.0))

    def _generate_recommendations(
        self,
        situation_level: SituationLevel,
        high_risk_nodes: List[str],
        factor_scores: List[FactorScore],
        situation: GridSituation
    ) -> List[str]:
        """Generate actionable recommendations based on assessment"""
        recommendations = []

        # Level-based recommendations
        if situation_level == SituationLevel.EMERGENCY:
            recommendations.append("IMMEDIATE ACTION REQUIRED: Initiate emergency response procedures")
            recommendations.append("Alert all operators and dispatch field crews")
        elif situation_level == SituationLevel.CRITICAL:
            recommendations.append("Activate enhanced monitoring protocols")
            recommendations.append("Prepare contingency plans for potential failures")
        elif situation_level == SituationLevel.WARNING:
            recommendations.append("Increase monitoring frequency")
            recommendations.append("Review and update operational procedures")
        elif situation_level == SituationLevel.ATTENTION:
            recommendations.append("Monitor situation closely for changes")

        # Factor-specific recommendations
        for factor in factor_scores:
            if factor.score > 0.6:  # Significant factor contribution
                if factor.factor_name == "topology":
                    recommendations.append(
                        f"Topology risk elevated: Check {factor.details.get('offline_nodes', 0)} offline nodes"
                    )
                elif factor.factor_name == "measurement":
                    recommendations.append(
                        f"Measurement violations detected: {factor.details.get('voltage_violations', 0)} "
                        f"voltage issues, {factor.details.get('overloads', 0)} overloads"
                    )
                elif factor.factor_name == "alarm":
                    recommendations.append(
                        f"Active alarms require attention: {factor.details.get('active_alarms', 0)} alarms active"
                    )
                elif factor.factor_name == "trend":
                    trend = factor.details.get("trend", "unknown")
                    if trend == "deteriorating":
                        recommendations.append("Situation is deteriorating - consider preemptive actions")

        # Node-specific recommendations
        if high_risk_nodes:
            recommendations.append(
                f"High-risk nodes identified: {', '.join(high_risk_nodes[:5])}"
                f"{' and others' if len(high_risk_nodes) > 5 else ''}"
            )

        return recommendations
