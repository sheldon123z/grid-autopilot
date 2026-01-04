"""
Shared data models for Grid AutoPilot.

This module provides Pydantic v2 models for the core domain entities
used across the Grid AutoPilot system, including equipment, measurements,
topology, and events.
"""

# Base models and enums
from .base import (
    AlarmSeverity,
    Coordinates,
    DeviceStatus,
    EventType,
    GridBaseModel,
    MeasurementType,
    NamedEntity,
    QualityCode,
    SwitchPosition,
    TimeRange,
    VoltageLevel,
    generate_uuid,
)

# Equipment models
from .equipment import (
    Busbar,
    Line,
    Substation,
    Switch,
    Transformer,
)

# Measurement models
from .measurement import (
    Measurement,
    MeasurementSeries,
    MeasurementValue,
    SwitchStatus,
)

# Topology models
from .topology import (
    EdgeType,
    NodeType,
    TopologyEdge,
    TopologyGraph,
    TopologyIsland,
    TopologyNode,
)

# Event models
from .event import (
    AlarmEvent,
    AlarmType,
    ChangeEvent,
    ChangeType,
    EventBatch,
    OperationEvent,
    OperationType,
)

__all__ = [
    # Base models and enums
    "AlarmSeverity",
    "Coordinates",
    "DeviceStatus",
    "EventType",
    "GridBaseModel",
    "MeasurementType",
    "NamedEntity",
    "QualityCode",
    "SwitchPosition",
    "TimeRange",
    "VoltageLevel",
    "generate_uuid",
    # Equipment models
    "Busbar",
    "Line",
    "Substation",
    "Switch",
    "Transformer",
    # Measurement models
    "Measurement",
    "MeasurementSeries",
    "MeasurementValue",
    "SwitchStatus",
    # Topology models
    "EdgeType",
    "NodeType",
    "TopologyEdge",
    "TopologyGraph",
    "TopologyIsland",
    "TopologyNode",
    # Event models
    "AlarmEvent",
    "AlarmType",
    "ChangeEvent",
    "ChangeType",
    "EventBatch",
    "OperationEvent",
    "OperationType",
]
