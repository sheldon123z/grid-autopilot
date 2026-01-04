"""
Base adapter interface for protocol adapters.

All protocol adapters (IEC 104, IEC 61850, MQTT, CDC) must implement this interface.
"""

import asyncio
import logging
from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum
from typing import Any, AsyncIterator, Callable, Dict, List, Optional

from pydantic import BaseModel, Field

logger = logging.getLogger(__name__)


class AdapterState(str, Enum):
    """Adapter connection state."""
    UNKNOWN = "unknown"
    CONNECTING = "connecting"
    CONNECTED = "connected"
    DISCONNECTED = "disconnected"
    RECONNECTING = "reconnecting"
    ERROR = "error"
    STOPPED = "stopped"


class PointType(str, Enum):
    """Data point types from various protocols."""
    SINGLE_POINT = "single_point"
    DOUBLE_POINT = "double_point"
    MEASURED_VALUE = "measured_value"
    SCALED_VALUE = "scaled_value"
    SHORT_FLOAT = "short_float"
    STEP_POSITION = "step_position"
    BITSTRING = "bitstring"
    NORMALIZED_VALUE = "normalized_value"
    COMMAND = "command"
    SETPOINT = "setpoint"


@dataclass
class RawDataPoint:
    """
    Raw data point from protocol adapter.

    This is the common data structure that all adapters produce
    before data processing and normalization.
    """
    source_id: str
    point_id: str
    value: Any
    timestamp: datetime = field(default_factory=datetime.now)
    point_type: PointType = PointType.MEASURED_VALUE
    quality_flags: int = 0
    ioa: Optional[int] = None  # Information Object Address for IEC protocols
    tags: Dict[str, str] = field(default_factory=dict)
    metadata: Dict[str, Any] = field(default_factory=dict)

    def is_quality_good(self) -> bool:
        """Check if quality flags indicate good quality."""
        # Common quality flags: 0 = good, non-zero = has quality issues
        return self.quality_flags == 0

    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary representation."""
        return {
            "source_id": self.source_id,
            "point_id": self.point_id,
            "value": self.value,
            "timestamp": self.timestamp.isoformat(),
            "point_type": self.point_type.value,
            "quality_flags": self.quality_flags,
            "ioa": self.ioa,
            "tags": self.tags,
            "metadata": self.metadata,
        }


class AdapterConfig(BaseModel):
    """Base configuration for all adapters."""
    source_id: str = Field(..., description="Unique identifier for the data source")
    name: str = Field(..., description="Human-readable name")
    enabled: bool = Field(default=True, description="Whether the adapter is enabled")
    reconnect_interval_seconds: float = Field(default=10.0, description="Reconnection interval")
    heartbeat_interval_seconds: float = Field(default=30.0, description="Heartbeat interval")
    max_retry: int = Field(default=3, description="Maximum retry attempts")
    connection_timeout_seconds: float = Field(default=30.0, description="Connection timeout")
    read_timeout_seconds: float = Field(default=60.0, description="Read timeout")


@dataclass
class AdapterMetrics:
    """Metrics for adapter monitoring."""
    source_id: str
    state: AdapterState = AdapterState.UNKNOWN
    points_received: int = 0
    points_errors: int = 0
    bytes_received: int = 0
    last_data_time: Optional[datetime] = None
    last_error: Optional[str] = None
    last_error_time: Optional[datetime] = None
    connect_count: int = 0
    disconnect_count: int = 0
    uptime_seconds: float = 0.0

    def to_dict(self) -> Dict[str, Any]:
        """Convert metrics to dictionary."""
        return {
            "source_id": self.source_id,
            "state": self.state.value,
            "points_received": self.points_received,
            "points_errors": self.points_errors,
            "bytes_received": self.bytes_received,
            "last_data_time": self.last_data_time.isoformat() if self.last_data_time else None,
            "last_error": self.last_error,
            "last_error_time": self.last_error_time.isoformat() if self.last_error_time else None,
            "connect_count": self.connect_count,
            "disconnect_count": self.disconnect_count,
            "uptime_seconds": self.uptime_seconds,
        }


class BaseAdapter(ABC):
    """
    Abstract base class for protocol adapters.

    All protocol adapters must implement this interface to provide
    a consistent way to connect to data sources and receive data points.
    """

    def __init__(self, config: AdapterConfig):
        """
        Initialize the adapter.

        Args:
            config: Adapter configuration
        """
        self.config = config
        self._state = AdapterState.UNKNOWN
        self._metrics = AdapterMetrics(source_id=config.source_id)
        self._data_callback: Optional[Callable[[RawDataPoint], None]] = None
        self._error_callback: Optional[Callable[[Exception], None]] = None
        self._state_callback: Optional[Callable[[AdapterState], None]] = None
        self._running = False
        self._connected_at: Optional[datetime] = None
        self._lock = asyncio.Lock()

    @property
    def source_id(self) -> str:
        """Get the source ID."""
        return self.config.source_id

    @property
    def state(self) -> AdapterState:
        """Get the current adapter state."""
        return self._state

    @property
    def metrics(self) -> AdapterMetrics:
        """Get the adapter metrics."""
        if self._connected_at and self._state == AdapterState.CONNECTED:
            self._metrics.uptime_seconds = (
                datetime.now() - self._connected_at
            ).total_seconds()
        return self._metrics

    def on_data(self, callback: Callable[[RawDataPoint], None]) -> None:
        """
        Register a callback for data points.

        Args:
            callback: Function to call when data is received
        """
        self._data_callback = callback

    def on_error(self, callback: Callable[[Exception], None]) -> None:
        """
        Register a callback for errors.

        Args:
            callback: Function to call when an error occurs
        """
        self._error_callback = callback

    def on_state_change(self, callback: Callable[[AdapterState], None]) -> None:
        """
        Register a callback for state changes.

        Args:
            callback: Function to call when state changes
        """
        self._state_callback = callback

    async def _set_state(self, state: AdapterState) -> None:
        """
        Update adapter state and notify callback.

        Args:
            state: New adapter state
        """
        if self._state != state:
            old_state = self._state
            self._state = state
            self._metrics.state = state

            if state == AdapterState.CONNECTED:
                self._connected_at = datetime.now()
                self._metrics.connect_count += 1
            elif state == AdapterState.DISCONNECTED:
                self._metrics.disconnect_count += 1
                self._connected_at = None

            logger.info(
                f"Adapter {self.source_id} state changed: {old_state.value} -> {state.value}"
            )

            if self._state_callback:
                try:
                    self._state_callback(state)
                except Exception as e:
                    logger.error(f"State callback error: {e}")

    async def _emit_data(self, data_point: RawDataPoint) -> None:
        """
        Emit a data point to the registered callback.

        Args:
            data_point: Raw data point to emit
        """
        self._metrics.points_received += 1
        self._metrics.last_data_time = datetime.now()

        if self._data_callback:
            try:
                self._data_callback(data_point)
            except Exception as e:
                logger.error(f"Data callback error: {e}")
                self._metrics.points_errors += 1

    async def _emit_error(self, error: Exception) -> None:
        """
        Emit an error to the registered callback.

        Args:
            error: Exception to emit
        """
        self._metrics.last_error = str(error)
        self._metrics.last_error_time = datetime.now()

        if self._error_callback:
            try:
                self._error_callback(error)
            except Exception as e:
                logger.error(f"Error callback error: {e}")

    @abstractmethod
    async def connect(self) -> bool:
        """
        Establish connection to the data source.

        Returns:
            True if connection was successful, False otherwise
        """
        pass

    @abstractmethod
    async def disconnect(self) -> None:
        """Disconnect from the data source."""
        pass

    @abstractmethod
    async def start(self) -> None:
        """
        Start receiving data from the source.

        This should begin the data collection loop and emit
        data points via the registered callback.
        """
        pass

    @abstractmethod
    async def stop(self) -> None:
        """
        Stop receiving data from the source.

        This should cleanly stop data collection and release resources.
        """
        pass

    async def reconnect(self) -> bool:
        """
        Attempt to reconnect to the data source.

        Returns:
            True if reconnection was successful
        """
        await self._set_state(AdapterState.RECONNECTING)
        await self.disconnect()

        for attempt in range(self.config.max_retry):
            try:
                logger.info(
                    f"Adapter {self.source_id} reconnect attempt "
                    f"{attempt + 1}/{self.config.max_retry}"
                )
                if await self.connect():
                    return True
            except Exception as e:
                logger.error(f"Reconnect attempt {attempt + 1} failed: {e}")

            await asyncio.sleep(self.config.reconnect_interval_seconds)

        await self._set_state(AdapterState.ERROR)
        return False

    @abstractmethod
    async def health_check(self) -> bool:
        """
        Check if the connection is healthy.

        Returns:
            True if connection is healthy
        """
        pass

    async def read_data(self) -> AsyncIterator[RawDataPoint]:
        """
        Async generator for reading data points.

        Yields:
            RawDataPoint objects as they are received
        """
        # Default implementation - subclasses can override
        raise NotImplementedError("Subclass must implement read_data or override start()")

    def get_status(self) -> Dict[str, Any]:
        """
        Get the current adapter status.

        Returns:
            Dictionary with adapter status information
        """
        return {
            "source_id": self.source_id,
            "name": self.config.name,
            "enabled": self.config.enabled,
            "state": self._state.value,
            "metrics": self.metrics.to_dict(),
        }
