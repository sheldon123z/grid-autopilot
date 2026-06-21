"""
Error definitions for Digital Twin Service.

Provides standardized error codes, exceptions, and response models.
"""

from datetime import datetime
from enum import Enum, StrEnum

from fastapi import status
from pydantic import BaseModel, Field


class ErrorCode(StrEnum):
    """Application error codes."""

    # Asset errors (1xxx)
    ASSET_NOT_FOUND = "ASSET_NOT_FOUND"
    ASSET_INVALID_FORMAT = "ASSET_INVALID_FORMAT"
    ASSET_UPLOAD_FAILED = "ASSET_UPLOAD_FAILED"
    ASSET_TOO_LARGE = "ASSET_TOO_LARGE"

    # Mapping errors (12xx)
    MAPPING_NOT_FOUND = "MAPPING_NOT_FOUND"
    MAPPING_DUPLICATE = "MAPPING_DUPLICATE"

    # Scene errors (2xxx)
    SCENE_NOT_FOUND = "SCENE_NOT_FOUND"
    SCENE_INVALID_CONFIG = "SCENE_INVALID_CONFIG"

    # State errors (3xxx)
    EQUIPMENT_NOT_FOUND = "EQUIPMENT_NOT_FOUND"
    STATE_UPDATE_FAILED = "STATE_UPDATE_FAILED"

    # Simulation errors (4xxx)
    SCENARIO_NOT_FOUND = "SCENARIO_NOT_FOUND"
    SIMULATION_NOT_FOUND = "SIMULATION_NOT_FOUND"
    SIMULATION_ALREADY_RUNNING = "SIMULATION_ALREADY_RUNNING"
    SIMULATION_CONTROL_FAILED = "SIMULATION_CONTROL_FAILED"
    SIMULATION_LIMIT_REACHED = "SIMULATION_LIMIT_REACHED"

    # Integration errors (5xxx)
    TOPOLOGY_SERVICE_ERROR = "TOPOLOGY_SERVICE_ERROR"
    KNOWLEDGE_SERVICE_ERROR = "KNOWLEDGE_SERVICE_ERROR"
    RISK_CHECK_SERVICE_ERROR = "RISK_CHECK_SERVICE_ERROR"
    KAFKA_CONNECTION_ERROR = "KAFKA_CONNECTION_ERROR"
    EXTERNAL_SERVICE_TIMEOUT = "EXTERNAL_SERVICE_TIMEOUT"

    # WebSocket errors (6xxx)
    WEBSOCKET_CONNECTION_FAILED = "WEBSOCKET_CONNECTION_FAILED"
    WEBSOCKET_CONNECTION_LIMIT = "WEBSOCKET_CONNECTION_LIMIT"

    # Internal errors (9xxx)
    INTERNAL_ERROR = "INTERNAL_ERROR"
    DATABASE_ERROR = "DATABASE_ERROR"
    CACHE_ERROR = "CACHE_ERROR"
    VALIDATION_ERROR = "VALIDATION_ERROR"


class ErrorResponse(BaseModel):
    """Standard error response model."""

    error_code: ErrorCode = Field(..., description="Error code")
    message: str = Field(..., description="Human-readable error message")
    detail: str | None = Field(None, description="Detailed error information")
    timestamp: datetime = Field(default_factory=datetime.now)
    request_id: str | None = Field(None, description="Request correlation ID")
    path: str | None = Field(None, description="Request path")


class AppException(Exception):
    """
    Base application exception.

    All application-specific exceptions should inherit from this class.
    """

    def __init__(
        self,
        error_code: ErrorCode,
        message: str,
        detail: str | None = None,
        status_code: int = status.HTTP_500_INTERNAL_SERVER_ERROR,
    ):
        self.error_code = error_code
        self.message = message
        self.detail = detail
        self.status_code = status_code
        super().__init__(message)

    def to_response(self, request_id: str | None = None, path: str | None = None) -> ErrorResponse:
        """Convert exception to error response."""
        return ErrorResponse(
            error_code=self.error_code,
            message=self.message,
            detail=self.detail,
            request_id=request_id,
            path=path,
        )


# Asset Exceptions


class AssetNotFoundException(AppException):
    """Raised when an asset is not found."""

    def __init__(self, asset_id: str):
        super().__init__(
            error_code=ErrorCode.ASSET_NOT_FOUND,
            message=f"Asset not found: {asset_id}",
            status_code=status.HTTP_404_NOT_FOUND,
        )


class AssetInvalidFormatException(AppException):
    """Raised when an asset has invalid format."""

    def __init__(self, format: str, allowed: list[str]):
        super().__init__(
            error_code=ErrorCode.ASSET_INVALID_FORMAT,
            message=f"Invalid asset format: {format}. Allowed: {allowed}",
            status_code=status.HTTP_400_BAD_REQUEST,
        )


class AssetTooLargeException(AppException):
    """Raised when an asset exceeds size limit."""

    def __init__(self, size_mb: float, limit_mb: int):
        super().__init__(
            error_code=ErrorCode.ASSET_TOO_LARGE,
            message=f"Asset too large: {size_mb:.1f}MB. Limit: {limit_mb}MB",
            status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
        )


# Scene Exceptions


class SceneNotFoundException(AppException):
    """Raised when a scene is not found."""

    def __init__(self, scene_id: str):
        super().__init__(
            error_code=ErrorCode.SCENE_NOT_FOUND,
            message=f"Scene not found: {scene_id}",
            status_code=status.HTTP_404_NOT_FOUND,
        )


# Simulation Exceptions


class ScenarioNotFoundException(AppException):
    """Raised when a scenario is not found."""

    def __init__(self, scenario_id: str):
        super().__init__(
            error_code=ErrorCode.SCENARIO_NOT_FOUND,
            message=f"Scenario not found: {scenario_id}",
            status_code=status.HTTP_404_NOT_FOUND,
        )


class SimulationNotFoundException(AppException):
    """Raised when a simulation is not found."""

    def __init__(self, simulation_id: str):
        super().__init__(
            error_code=ErrorCode.SIMULATION_NOT_FOUND,
            message=f"Simulation not found: {simulation_id}",
            status_code=status.HTTP_404_NOT_FOUND,
        )


class SimulationLimitReachedException(AppException):
    """Raised when simulation limit is reached."""

    def __init__(self, limit: int):
        super().__init__(
            error_code=ErrorCode.SIMULATION_LIMIT_REACHED,
            message=f"Maximum concurrent simulations ({limit}) reached",
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
        )


# External Service Exceptions


class ExternalServiceException(AppException):
    """Raised when an external service call fails."""

    def __init__(
        self,
        service_name: str,
        error_code: ErrorCode,
        detail: str | None = None,
    ):
        super().__init__(
            error_code=error_code,
            message=f"External service error: {service_name}",
            detail=detail,
            status_code=status.HTTP_502_BAD_GATEWAY,
        )


class TopologyServiceException(ExternalServiceException):
    """Raised when topology service call fails."""

    def __init__(self, detail: str | None = None):
        super().__init__(
            service_name="gmcp-topology",
            error_code=ErrorCode.TOPOLOGY_SERVICE_ERROR,
            detail=detail,
        )


class KnowledgeServiceException(ExternalServiceException):
    """Raised when knowledge service call fails."""

    def __init__(self, detail: str | None = None):
        super().__init__(
            service_name="gmcp-knowledge",
            error_code=ErrorCode.KNOWLEDGE_SERVICE_ERROR,
            detail=detail,
        )


class RiskCheckServiceException(ExternalServiceException):
    """Raised when risk-check service call fails."""

    def __init__(self, detail: str | None = None):
        super().__init__(
            service_name="isdp-risk-check",
            error_code=ErrorCode.RISK_CHECK_SERVICE_ERROR,
            detail=detail,
        )


# WebSocket Exceptions


class WebSocketConnectionLimitException(AppException):
    """Raised when WebSocket connection limit is reached."""

    def __init__(self, scene_id: str, limit: int):
        super().__init__(
            error_code=ErrorCode.WEBSOCKET_CONNECTION_LIMIT,
            message=f"Connection limit ({limit}) reached for scene {scene_id}",
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
        )
