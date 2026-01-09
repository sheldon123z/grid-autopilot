"""
Scene domain models for 3D scene configuration.
"""

from datetime import datetime
from typing import Any

from pydantic import BaseModel, Field


class Vector3(BaseModel):
    """3D vector for position and scale."""

    x: float = 0.0
    y: float = 0.0
    z: float = 0.0


class Quaternion(BaseModel):
    """Quaternion for rotation representation."""

    x: float = 0.0
    y: float = 0.0
    z: float = 0.0
    w: float = 1.0


class Transform(BaseModel):
    """3D transformation (position, rotation, scale)."""

    position: Vector3 = Field(default_factory=Vector3)
    rotation: Quaternion = Field(default_factory=Quaternion)
    scale: Vector3 = Field(default_factory=lambda: Vector3(x=1.0, y=1.0, z=1.0))


class CameraConfig(BaseModel):
    """Camera configuration for scene viewing."""

    position: Vector3 = Field(default_factory=lambda: Vector3(x=0, y=100, z=200))
    target: Vector3 = Field(default_factory=Vector3)
    fov: float = Field(default=60.0, description="Field of view in degrees")
    near: float = Field(default=0.1, description="Near clipping plane")
    far: float = Field(default=10000.0, description="Far clipping plane")


class LightConfig(BaseModel):
    """Light configuration."""

    light_type: str = Field(default="directional", description="Light type")
    color: str = Field(default="#ffffff", description="Light color (hex)")
    intensity: float = Field(default=1.0)
    position: Vector3 | None = None
    cast_shadow: bool = Field(default=True)


class LightingConfig(BaseModel):
    """Scene lighting configuration."""

    ambient_color: str = Field(default="#404040", description="Ambient light color")
    ambient_intensity: float = Field(default=0.4)
    directional_lights: list[LightConfig] = Field(default_factory=list)


class EnvironmentConfig(BaseModel):
    """Scene environment configuration."""

    background_color: str = Field(default="#1a1a2e", description="Background color")
    skybox_url: str | None = Field(None, description="Skybox texture URL")
    fog_enabled: bool = Field(default=False)
    fog_color: str | None = None
    fog_near: float | None = None
    fog_far: float | None = None


class SceneConfig(BaseModel):
    """Scene configuration including camera, lighting, and environment."""

    camera: CameraConfig = Field(default_factory=CameraConfig)
    lighting: LightingConfig = Field(default_factory=LightingConfig)
    environment: EnvironmentConfig = Field(default_factory=EnvironmentConfig)


class StateMapping(BaseModel):
    """Mapping from equipment state property to 3D model property."""

    source_property: str = Field(..., description="Property path from equipment state")
    target_property: str = Field(
        ..., description="Property on 3D model (color, visibility, animation)"
    )
    transform_function: str = Field(
        default="direct",
        description="Transform function: direct, threshold, range_map, lookup",
    )
    transform_config: dict[str, Any] = Field(default_factory=dict)


class EquipmentAssetMapping(BaseModel):
    """Mapping between grid equipment and 3D asset."""

    id: str = Field(..., description="Mapping ID (UUID)")
    equipment_id: str = Field(..., description="Equipment ID from topology service")
    asset_id: str = Field(..., description="3D asset ID")
    transform: Transform = Field(default_factory=Transform)
    state_mappings: list[StateMapping] = Field(default_factory=list)
    created_at: datetime = Field(default_factory=datetime.now)


class SceneObject(BaseModel):
    """Object within a scene."""

    id: str
    object_type: str
    equipment_id: str | None = None
    asset_id: str | None = None
    name: str
    transform: Transform = Field(default_factory=Transform)
    children: list["SceneObject"] = Field(default_factory=list)
    properties: dict[str, Any] = Field(default_factory=dict)


class Scene(BaseModel):
    """Scene definition with configuration and objects."""

    id: str = Field(..., description="Scene ID (UUID)")
    name: str = Field(..., description="Scene name")
    description: str = Field(default="")
    region: str | None = Field(None, description="Grid region this scene covers")
    voltage_levels: list[str] = Field(
        default_factory=list, description="Voltage levels included"
    )
    config: SceneConfig = Field(default_factory=SceneConfig)
    root_objects: list[SceneObject] = Field(default_factory=list)
    created_at: datetime = Field(default_factory=datetime.now)
    updated_at: datetime = Field(default_factory=datetime.now)

    class Config:
        from_attributes = True


class SceneCreateRequest(BaseModel):
    """Request to create a new scene."""

    name: str = Field(..., min_length=1, max_length=255)
    description: str = Field(default="", max_length=1000)
    region: str | None = None
    voltage_levels: list[str] = Field(default_factory=list)
    config: SceneConfig | None = None


class SceneUpdateRequest(BaseModel):
    """Request to update a scene."""

    name: str | None = Field(None, min_length=1, max_length=255)
    description: str | None = Field(None, max_length=1000)
    config: SceneConfig | None = None


class SceneListResponse(BaseModel):
    """Response for scene list endpoint."""

    items: list[Scene]
    total: int
