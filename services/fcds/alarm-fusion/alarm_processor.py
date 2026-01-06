"""
Alarm Processor for FCDS Alarm Fusion Service.

Handles alarm event processing including:
- Alarm event model definition
- Deduplication logic
- Enrichment with device information
- Alarm lifecycle management
"""

import asyncio
import hashlib
from collections import defaultdict
from datetime import datetime, timedelta
from enum import Enum
from typing import Any, Callable, Optional

from pydantic import BaseModel, Field, field_validator

from shared.models import AlarmSeverity, AlarmType, generate_uuid


class ProcessingStatus(str, Enum):
    """Alarm processing status."""
    RECEIVED = "received"
    DEDUPLICATED = "deduplicated"
    ENRICHED = "enriched"
    CORRELATED = "correlated"
    AGGREGATED = "aggregated"
    PUBLISHED = "published"
    REJECTED = "rejected"


class AlarmEvent(BaseModel):
    """
    Alarm event model for the alarm fusion service.

    Extends the base alarm model with processing-specific fields.
    """

    # Core identification
    alarm_id: str = Field(
        default_factory=generate_uuid,
        description="Unique identifier for the alarm"
    )
    device_id: str = Field(
        ...,
        min_length=1,
        description="ID of the device that triggered the alarm"
    )
    alarm_type: AlarmType = Field(
        ...,
        description="Type of alarm"
    )
    severity: AlarmSeverity = Field(
        ...,
        description="Severity level of the alarm"
    )

    # Timing
    timestamp: datetime = Field(
        default_factory=datetime.now,
        description="Timestamp when the alarm occurred"
    )
    received_at: datetime = Field(
        default_factory=datetime.now,
        description="Timestamp when the alarm was received by the service"
    )

    # Content
    description: str = Field(
        default="",
        max_length=1000,
        description="Human-readable description of the alarm"
    )
    source: str = Field(
        default="",
        max_length=100,
        description="Source system that generated the alarm"
    )

    # Measurements
    measured_value: Optional[float] = Field(
        default=None,
        description="Measured value that triggered the alarm"
    )
    threshold_value: Optional[float] = Field(
        default=None,
        description="Threshold value that was exceeded"
    )

    # Processing metadata
    processing_status: ProcessingStatus = Field(
        default=ProcessingStatus.RECEIVED,
        description="Current processing status"
    )
    dedupe_key: Optional[str] = Field(
        default=None,
        description="Deduplication key"
    )
    is_duplicate: bool = Field(
        default=False,
        description="Whether this is a duplicate alarm"
    )
    original_alarm_id: Optional[str] = Field(
        default=None,
        description="Original alarm ID if this is a duplicate"
    )

    # Enrichment data
    device_name: Optional[str] = Field(
        default=None,
        description="Device name from enrichment"
    )
    device_type: Optional[str] = Field(
        default=None,
        description="Device type from enrichment"
    )
    substation_id: Optional[str] = Field(
        default=None,
        description="Substation ID from enrichment"
    )
    substation_name: Optional[str] = Field(
        default=None,
        description="Substation name from enrichment"
    )
    voltage_level: Optional[str] = Field(
        default=None,
        description="Voltage level from enrichment"
    )
    location: Optional[dict[str, float]] = Field(
        default=None,
        description="Geographic location (lat, lon)"
    )

    # Correlation data
    correlation_id: Optional[str] = Field(
        default=None,
        description="Correlation group ID"
    )
    related_alarm_ids: list[str] = Field(
        default_factory=list,
        description="IDs of related alarms"
    )
    is_root_cause: bool = Field(
        default=False,
        description="Whether this is identified as root cause"
    )
    root_cause_confidence: float = Field(
        default=0.0,
        ge=0.0,
        le=1.0,
        description="Confidence score for root cause identification"
    )

    # State
    acknowledged: bool = Field(
        default=False,
        description="Whether the alarm has been acknowledged"
    )
    acknowledged_by: Optional[str] = Field(
        default=None,
        description="User who acknowledged the alarm"
    )
    acknowledged_at: Optional[datetime] = Field(
        default=None,
        description="Timestamp when acknowledged"
    )
    cleared: bool = Field(
        default=False,
        description="Whether the alarm has been cleared"
    )
    cleared_at: Optional[datetime] = Field(
        default=None,
        description="Timestamp when cleared"
    )

    # Additional properties
    properties: dict[str, Any] = Field(
        default_factory=dict,
        description="Additional alarm properties"
    )

    @field_validator("severity", mode="before")
    @classmethod
    def validate_severity(cls, v: Any) -> AlarmSeverity:
        """Validate and convert severity."""
        if isinstance(v, str):
            return AlarmSeverity(v.lower())
        return v

    @field_validator("alarm_type", mode="before")
    @classmethod
    def validate_alarm_type(cls, v: Any) -> AlarmType:
        """Validate and convert alarm type."""
        if isinstance(v, str):
            return AlarmType(v.lower())
        return v

    def generate_dedupe_key(self, fields: list[str]) -> str:
        """Generate deduplication key from specified fields."""
        values = []
        for field in sorted(fields):
            value = getattr(self, field, None)
            if value is not None:
                if isinstance(value, Enum):
                    values.append(str(value.value))
                else:
                    values.append(str(value))
        key_string = "|".join(values)
        return hashlib.sha256(key_string.encode()).hexdigest()[:16]

    def is_active(self) -> bool:
        """Check if the alarm is still active."""
        return not self.cleared

    def severity_value(self) -> int:
        """Get numeric severity value (lower = more severe)."""
        severity_map = {
            AlarmSeverity.CRITICAL: 1,
            AlarmSeverity.MAJOR: 2,
            AlarmSeverity.MINOR: 3,
            AlarmSeverity.WARNING: 4,
            AlarmSeverity.INFO: 5,
        }
        return severity_map.get(self.severity, 5)

    def to_dict(self) -> dict[str, Any]:
        """Convert to dictionary for serialization."""
        data = self.model_dump()
        # Convert datetime objects to ISO strings
        for key, value in data.items():
            if isinstance(value, datetime):
                data[key] = value.isoformat()
        return data


class DeviceInfo(BaseModel):
    """Device information for alarm enrichment."""

    device_id: str
    device_name: str
    device_type: str
    substation_id: Optional[str] = None
    substation_name: Optional[str] = None
    voltage_level: Optional[str] = None
    location: Optional[dict[str, float]] = None
    properties: dict[str, Any] = Field(default_factory=dict)


class ProcessingResult(BaseModel):
    """Result of alarm processing."""

    alarm: AlarmEvent
    success: bool = True
    error_message: Optional[str] = None
    processing_time_ms: float = 0.0
    actions_taken: list[str] = Field(default_factory=list)


class AlarmProcessor:
    """
    Processes alarm events through the fusion pipeline.

    Handles deduplication, enrichment, and preparation for
    correlation and aggregation.
    """

    def __init__(
        self,
        dedupe_enabled: bool = True,
        dedupe_window_seconds: int = 5,
        dedupe_fields: Optional[list[str]] = None,
        enrichment_enabled: bool = True,
        device_info_provider: Optional[Callable[[str], Optional[DeviceInfo]]] = None,
    ):
        """
        Initialize the alarm processor.

        Args:
            dedupe_enabled: Enable deduplication
            dedupe_window_seconds: Time window for deduplication
            dedupe_fields: Fields to use for deduplication key
            enrichment_enabled: Enable device info enrichment
            device_info_provider: Async function to fetch device info
        """
        self.dedupe_enabled = dedupe_enabled
        self.dedupe_window_seconds = dedupe_window_seconds
        self.dedupe_fields = dedupe_fields or ["device_id", "alarm_type", "severity"]
        self.enrichment_enabled = enrichment_enabled
        self.device_info_provider = device_info_provider

        # Deduplication state
        self._dedupe_cache: dict[str, tuple[str, datetime]] = {}
        self._dedupe_lock = asyncio.Lock()

        # Metrics
        self._metrics = {
            "total_processed": 0,
            "duplicates_detected": 0,
            "enrichments_applied": 0,
            "processing_errors": 0,
        }

        # Device info cache
        self._device_cache: dict[str, tuple[DeviceInfo, datetime]] = {}
        self._device_cache_ttl_seconds = 300

    async def process(self, alarm: AlarmEvent) -> ProcessingResult:
        """
        Process a single alarm event.

        Args:
            alarm: The alarm event to process

        Returns:
            ProcessingResult with the processed alarm and metadata
        """
        start_time = datetime.now()
        actions_taken = []

        try:
            # Step 1: Deduplication
            if self.dedupe_enabled:
                is_duplicate, original_id = await self._check_duplicate(alarm)
                if is_duplicate:
                    alarm.is_duplicate = True
                    alarm.original_alarm_id = original_id
                    alarm.processing_status = ProcessingStatus.DEDUPLICATED
                    actions_taken.append("deduplicated")
                    self._metrics["duplicates_detected"] += 1

                    return ProcessingResult(
                        alarm=alarm,
                        success=True,
                        processing_time_ms=self._elapsed_ms(start_time),
                        actions_taken=actions_taken,
                    )

            # Step 2: Enrichment
            if self.enrichment_enabled:
                enriched = await self._enrich_alarm(alarm)
                if enriched:
                    actions_taken.append("enriched")
                    self._metrics["enrichments_applied"] += 1

            alarm.processing_status = ProcessingStatus.ENRICHED
            self._metrics["total_processed"] += 1

            return ProcessingResult(
                alarm=alarm,
                success=True,
                processing_time_ms=self._elapsed_ms(start_time),
                actions_taken=actions_taken,
            )

        except Exception as e:
            self._metrics["processing_errors"] += 1
            alarm.processing_status = ProcessingStatus.REJECTED
            return ProcessingResult(
                alarm=alarm,
                success=False,
                error_message=str(e),
                processing_time_ms=self._elapsed_ms(start_time),
                actions_taken=actions_taken,
            )

    async def process_batch(
        self, alarms: list[AlarmEvent]
    ) -> list[ProcessingResult]:
        """
        Process a batch of alarm events.

        Args:
            alarms: List of alarm events to process

        Returns:
            List of ProcessingResult for each alarm
        """
        results = await asyncio.gather(
            *[self.process(alarm) for alarm in alarms],
            return_exceptions=True,
        )

        processed_results = []
        for i, result in enumerate(results):
            if isinstance(result, Exception):
                processed_results.append(
                    ProcessingResult(
                        alarm=alarms[i],
                        success=False,
                        error_message=str(result),
                    )
                )
            else:
                processed_results.append(result)

        return processed_results

    async def _check_duplicate(
        self, alarm: AlarmEvent
    ) -> tuple[bool, Optional[str]]:
        """
        Check if an alarm is a duplicate.

        Args:
            alarm: The alarm to check

        Returns:
            Tuple of (is_duplicate, original_alarm_id)
        """
        dedupe_key = alarm.generate_dedupe_key(self.dedupe_fields)
        alarm.dedupe_key = dedupe_key

        async with self._dedupe_lock:
            # Clean expired entries
            await self._clean_dedupe_cache()

            # Check if key exists
            if dedupe_key in self._dedupe_cache:
                original_id, _ = self._dedupe_cache[dedupe_key]
                return True, original_id

            # Add to cache
            self._dedupe_cache[dedupe_key] = (alarm.alarm_id, datetime.now())
            return False, None

    async def _clean_dedupe_cache(self) -> None:
        """Remove expired entries from deduplication cache."""
        cutoff = datetime.now() - timedelta(seconds=self.dedupe_window_seconds)
        expired_keys = [
            key for key, (_, timestamp) in self._dedupe_cache.items()
            if timestamp < cutoff
        ]
        for key in expired_keys:
            del self._dedupe_cache[key]

    async def _enrich_alarm(self, alarm: AlarmEvent) -> bool:
        """
        Enrich alarm with device information.

        Args:
            alarm: The alarm to enrich

        Returns:
            True if enrichment was applied
        """
        if not self.device_info_provider:
            return False

        # Check cache first
        device_info = await self._get_cached_device_info(alarm.device_id)
        if not device_info:
            # Fetch from provider
            device_info = self.device_info_provider(alarm.device_id)
            if device_info:
                self._cache_device_info(alarm.device_id, device_info)

        if device_info:
            alarm.device_name = device_info.device_name
            alarm.device_type = device_info.device_type
            alarm.substation_id = device_info.substation_id
            alarm.substation_name = device_info.substation_name
            alarm.voltage_level = device_info.voltage_level
            alarm.location = device_info.location
            return True

        return False

    async def _get_cached_device_info(
        self, device_id: str
    ) -> Optional[DeviceInfo]:
        """Get device info from cache if not expired."""
        if device_id in self._device_cache:
            device_info, cached_at = self._device_cache[device_id]
            if datetime.now() - cached_at < timedelta(
                seconds=self._device_cache_ttl_seconds
            ):
                return device_info
            else:
                del self._device_cache[device_id]
        return None

    def _cache_device_info(self, device_id: str, device_info: DeviceInfo) -> None:
        """Cache device info."""
        self._device_cache[device_id] = (device_info, datetime.now())

    def _elapsed_ms(self, start_time: datetime) -> float:
        """Calculate elapsed time in milliseconds."""
        return (datetime.now() - start_time).total_seconds() * 1000

    def get_metrics(self) -> dict[str, Any]:
        """Get processor metrics."""
        return {
            **self._metrics,
            "dedupe_cache_size": len(self._dedupe_cache),
            "device_cache_size": len(self._device_cache),
        }

    async def clear_caches(self) -> None:
        """Clear all caches."""
        async with self._dedupe_lock:
            self._dedupe_cache.clear()
        self._device_cache.clear()
