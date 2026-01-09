"""
Domain models for Digital Twin Service.
"""

from .asset import Asset, AssetType, AssetFormat, AssetMetadata
from .scene import Scene, SceneConfig, Transform, Vector3, Quaternion
from .state import EquipmentState, StateUpdate, AlarmInfo
from .simulation import (
    ScenarioTemplate,
    ScenarioEvent,
    Simulation,
    SimulationStatus,
    SimulationFrame,
)

__all__ = [
    # Asset models
    "Asset",
    "AssetType",
    "AssetFormat",
    "AssetMetadata",
    # Scene models
    "Scene",
    "SceneConfig",
    "Transform",
    "Vector3",
    "Quaternion",
    # State models
    "EquipmentState",
    "StateUpdate",
    "AlarmInfo",
    # Simulation models
    "ScenarioTemplate",
    "ScenarioEvent",
    "Simulation",
    "SimulationStatus",
    "SimulationFrame",
]
