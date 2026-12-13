"""
Asset domain models for 3D model management.
"""

from datetime import datetime
from enum import Enum, StrEnum
from typing import Any

from pydantic import BaseModel, Field


class AssetType(StrEnum):
    """Types of 3D assets for grid equipment."""

    TRANSFORMER = "transformer"
    SWITCH = "switch"
    BUSBAR = "busbar"
    LINE = "line"
    SUBSTATION = "substation"
    GENERATOR = "generator"
    LOAD = "load"
    CAPACITOR = "capacitor"
    REACTOR = "reactor"
    OTHER = "other"


class AssetFormat(StrEnum):
    """Supported 3D model formats."""

    GLTF = "gltf"
    GLB = "glb"


class AssetMetadata(BaseModel):
    """Additional metadata for 3D assets."""

    manufacturer: str | None = None
    model_number: str | None = None
    voltage_rating: str | None = None
    lod_levels: int = Field(default=1, description="Levels of detail available")
    polygon_count: int | None = None
    texture_count: int | None = None
    animation_count: int | None = None
    custom: dict[str, Any] = Field(default_factory=dict)


class Asset(BaseModel):
    """3D asset model representing a grid equipment model."""

    id: str = Field(..., description="Unique asset identifier (UUID)")
    name: str = Field(..., description="Human-readable asset name")
    description: str = Field(default="", description="Asset description")
    asset_type: AssetType = Field(..., description="Type of grid equipment")
    format: AssetFormat = Field(..., description="3D model format")
    file_path: str | None = Field(None, description="Path to model file")
    file_size_bytes: int = Field(default=0, description="File size in bytes")
    thumbnail_url: str | None = Field(None, description="URL to thumbnail image")
    metadata: AssetMetadata = Field(default_factory=AssetMetadata)
    created_at: datetime = Field(default_factory=datetime.now)
    updated_at: datetime = Field(default_factory=datetime.now)

    class Config:
        from_attributes = True


class AssetCreateRequest(BaseModel):
    """Request to create a new asset."""

    name: str = Field(..., min_length=1, max_length=255)
    description: str = Field(default="", max_length=1000)
    asset_type: AssetType
    format: AssetFormat = Field(default=AssetFormat.GLB)
    metadata: AssetMetadata | None = None


class AssetUpdateRequest(BaseModel):
    """Request to update asset metadata."""

    name: str | None = Field(None, min_length=1, max_length=255)
    description: str | None = Field(None, max_length=1000)
    metadata: AssetMetadata | None = None


class AssetListResponse(BaseModel):
    """Response for asset list endpoint."""

    items: list[Asset]
    total: int
    limit: int
    offset: int
