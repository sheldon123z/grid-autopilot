"""
Situation Encoding Module

Encodes grid situation from multi-source data into feature representations
for ST-GNN processing.
"""

import numpy as np
from typing import Dict, List, Optional
from pydantic import BaseModel, Field
from datetime import datetime
from enum import Enum

from .stgnn import GraphData


class DeviceType(str, Enum):
    """Device type enumeration"""
    TRANSFORMER = "transformer"
    BREAKER = "breaker"
    BUS = "bus"
    LINE = "line"
    GENERATOR = "generator"
    LOAD = "load"


class SituationFeature(BaseModel):
    """Individual situation feature"""

    feature_id: str = Field(..., description="Feature identifier")
    feature_type: str = Field(..., description="Feature type (topology/measurement/alarm)")
    value: float = Field(..., description="Feature value")
    timestamp: datetime = Field(default_factory=datetime.now, description="Feature timestamp")
    confidence: float = Field(default=1.0, ge=0.0, le=1.0, description="Feature confidence")


class TopologyState(BaseModel):
    """Grid topology state"""

    node_states: Dict[str, int] = Field(
        default_factory=dict,
        description="Node states (0=offline, 1=online)"
    )
    edge_states: Dict[str, int] = Field(
        default_factory=dict,
        description="Edge states (0=open, 1=closed)"
    )
    device_types: Dict[str, DeviceType] = Field(
        default_factory=dict,
        description="Device type mapping"
    )


class MeasurementState(BaseModel):
    """Grid measurement state"""

    voltages: Dict[str, float] = Field(default_factory=dict, description="Voltage measurements (p.u.)")
    currents: Dict[str, float] = Field(default_factory=dict, description="Current measurements (A)")
    active_powers: Dict[str, float] = Field(default_factory=dict, description="Active power (MW)")
    reactive_powers: Dict[str, float] = Field(default_factory=dict, description="Reactive power (MVar)")
    frequencies: Dict[str, float] = Field(default_factory=dict, description="Frequency (Hz)")


class AlarmState(BaseModel):
    """Grid alarm state"""

    active_alarms: List[str] = Field(default_factory=list, description="Active alarm IDs")
    alarm_counts: Dict[str, int] = Field(default_factory=dict, description="Alarm counts per device")
    alarm_severities: Dict[str, float] = Field(
        default_factory=dict,
        description="Alarm severity scores (0-1)"
    )


class GridSituation(BaseModel):
    """Complete grid situation snapshot"""

    timestamp: datetime = Field(default_factory=datetime.now, description="Situation timestamp")
    topology_state: TopologyState = Field(
        default_factory=TopologyState,
        description="Topology state"
    )
    measurement_state: MeasurementState = Field(
        default_factory=MeasurementState,
        description="Measurement state"
    )
    alarm_state: AlarmState = Field(
        default_factory=AlarmState,
        description="Alarm state"
    )

    # Historical data for temporal analysis
    historical_measurements: Optional[List[MeasurementState]] = Field(
        default=None,
        description="Historical measurement snapshots"
    )


class SituationEncoder:
    """
    Encodes grid situation into graph-based feature representation
    """

    def __init__(
        self,
        feature_dim: int = 64,
        normalize: bool = True
    ):
        """
        Initialize situation encoder

        Args:
            feature_dim: Dimension of encoded features
            normalize: Whether to normalize features
        """
        self.feature_dim = feature_dim
        self.normalize = normalize

        # Normalization statistics (would be learned from data in production)
        self.voltage_mean = 1.0
        self.voltage_std = 0.1
        self.current_mean = 500.0
        self.current_std = 200.0
        self.power_mean = 100.0
        self.power_std = 50.0
        self.frequency_mean = 50.0
        self.frequency_std = 0.5

    def encode(self, situation: GridSituation) -> GraphData:
        """
        Encode grid situation into graph representation

        Args:
            situation: Grid situation snapshot

        Returns:
            GraphData object for ST-GNN processing
        """
        # Extract node list
        nodes = self._extract_nodes(situation)
        num_nodes = len(nodes)

        # Create node ID mapping
        node_to_idx = {node: idx for idx, node in enumerate(nodes)}

        # Encode node features
        node_features = self._encode_node_features(
            nodes,
            situation.topology_state,
            situation.measurement_state,
            situation.alarm_state
        )

        # Encode edge connectivity
        edge_index = self._encode_edge_index(
            situation.topology_state,
            node_to_idx
        )

        # Encode temporal features if historical data available
        temporal_features = None
        if situation.historical_measurements:
            temporal_features = self._encode_temporal_features(
                nodes,
                situation.historical_measurements,
                situation.topology_state,
                situation.alarm_state
            )

        return GraphData(
            node_features=node_features,
            edge_index=edge_index,
            temporal_features=temporal_features
        )

    def _extract_nodes(self, situation: GridSituation) -> List[str]:
        """Extract unique node IDs from situation"""
        nodes = set()

        # From topology
        nodes.update(situation.topology_state.node_states.keys())
        nodes.update(situation.topology_state.device_types.keys())

        # From measurements
        nodes.update(situation.measurement_state.voltages.keys())
        nodes.update(situation.measurement_state.currents.keys())
        nodes.update(situation.measurement_state.active_powers.keys())

        # From alarms
        nodes.update(situation.alarm_state.alarm_counts.keys())

        return sorted(list(nodes))

    def _encode_node_features(
        self,
        nodes: List[str],
        topology: TopologyState,
        measurements: MeasurementState,
        alarms: AlarmState
    ) -> np.ndarray:
        """Encode features for each node"""
        num_nodes = len(nodes)
        features = np.zeros((num_nodes, self.feature_dim))

        for idx, node in enumerate(nodes):
            feature_vec = []

            # Topology features (5 dimensions)
            node_state = topology.node_states.get(node, 1)
            device_type = topology.device_types.get(node, DeviceType.BUS)
            feature_vec.extend(self._encode_device_type(device_type))
            feature_vec.append(node_state)

            # Measurement features (5 dimensions)
            voltage = measurements.voltages.get(node, 1.0)
            current = measurements.currents.get(node, 0.0)
            active_power = measurements.active_powers.get(node, 0.0)
            reactive_power = measurements.reactive_powers.get(node, 0.0)
            frequency = measurements.frequencies.get(node, 50.0)

            if self.normalize:
                voltage = (voltage - self.voltage_mean) / self.voltage_std
                current = (current - self.current_mean) / self.current_std
                active_power = (active_power - self.power_mean) / self.power_std
                reactive_power = (reactive_power - self.power_mean) / self.power_std
                frequency = (frequency - self.frequency_mean) / self.frequency_std

            feature_vec.extend([voltage, current, active_power, reactive_power, frequency])

            # Alarm features (3 dimensions)
            alarm_count = alarms.alarm_counts.get(node, 0)
            alarm_severity = alarms.alarm_severities.get(node, 0.0)
            is_alarmed = 1.0 if alarm_count > 0 else 0.0

            feature_vec.extend([alarm_count / 10.0, alarm_severity, is_alarmed])

            # Pad or truncate to feature_dim
            feature_vec = feature_vec[:self.feature_dim]
            if len(feature_vec) < self.feature_dim:
                feature_vec.extend([0.0] * (self.feature_dim - len(feature_vec)))

            features[idx] = np.array(feature_vec)

        return features

    def _encode_device_type(self, device_type: DeviceType) -> List[float]:
        """One-hot encode device type (returns 4-dim vector)"""
        encoding = {
            DeviceType.TRANSFORMER: [1, 0, 0, 0],
            DeviceType.BREAKER: [0, 1, 0, 0],
            DeviceType.LINE: [0, 0, 1, 0],
            DeviceType.BUS: [0, 0, 0, 1],
            DeviceType.GENERATOR: [1, 0, 0, 0],  # Similar to transformer
            DeviceType.LOAD: [0, 0, 0, 1],  # Similar to bus
        }
        return encoding.get(device_type, [0, 0, 0, 1])

    def _encode_edge_index(
        self,
        topology: TopologyState,
        node_to_idx: Dict[str, int]
    ) -> np.ndarray:
        """Encode edge connectivity matrix"""
        edges = []

        for edge_id, edge_state in topology.edge_states.items():
            if edge_state == 0:  # Skip open edges
                continue

            # Parse edge ID (assumed format: "node1-node2" or "node1_node2")
            parts = edge_id.replace('_', '-').split('-')
            if len(parts) >= 2:
                src, dst = parts[0], parts[1]

                if src in node_to_idx and dst in node_to_idx:
                    src_idx = node_to_idx[src]
                    dst_idx = node_to_idx[dst]

                    # Add both directions for undirected graph
                    edges.append([src_idx, dst_idx])
                    edges.append([dst_idx, src_idx])

        if edges:
            return np.array(edges).T
        else:
            # Return empty edge index
            return np.zeros((2, 0), dtype=np.int64)

    def _encode_temporal_features(
        self,
        nodes: List[str],
        historical_measurements: List[MeasurementState],
        topology: TopologyState,
        alarms: AlarmState
    ) -> np.ndarray:
        """Encode temporal features from historical data"""
        num_nodes = len(nodes)
        temporal_window = len(historical_measurements)

        # Create temporal feature array: (num_nodes, temporal_window, feature_dim)
        temporal_features = np.zeros((num_nodes, temporal_window, self.feature_dim))

        for t, measurements in enumerate(historical_measurements):
            # Encode features for this timestep
            timestep_features = self._encode_node_features(
                nodes,
                topology,
                measurements,
                alarms
            )
            temporal_features[:, t, :] = timestep_features

        return temporal_features

    def extract_features(self, situation: GridSituation) -> List[SituationFeature]:
        """
        Extract individual features from situation for analysis

        Args:
            situation: Grid situation

        Returns:
            List of situation features
        """
        features = []

        # Topology features
        for node, state in situation.topology_state.node_states.items():
            features.append(
                SituationFeature(
                    feature_id=f"topology_{node}_state",
                    feature_type="topology",
                    value=float(state),
                    timestamp=situation.timestamp
                )
            )

        # Measurement features
        for node, voltage in situation.measurement_state.voltages.items():
            features.append(
                SituationFeature(
                    feature_id=f"measurement_{node}_voltage",
                    feature_type="measurement",
                    value=voltage,
                    timestamp=situation.timestamp
                )
            )

        # Alarm features
        for node, severity in situation.alarm_state.alarm_severities.items():
            features.append(
                SituationFeature(
                    feature_id=f"alarm_{node}_severity",
                    feature_type="alarm",
                    value=severity,
                    timestamp=situation.timestamp
                )
            )

        return features
