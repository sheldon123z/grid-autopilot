"""
IEC 61850 Protocol Adapter for substation automation data ingestion.

This adapter implements the IEC 61850 MMS protocol for real-time data
acquisition from intelligent electronic devices (IEDs) in substations.
"""

import asyncio
import logging
from datetime import datetime
from enum import Enum
from typing import Any, Dict, List, Optional

from pydantic import Field

from .base import (
    AdapterConfig,
    AdapterState,
    BaseAdapter,
    PointType,
    RawDataPoint,
)

logger = logging.getLogger(__name__)


class FunctionalConstraint(str, Enum):
    """IEC 61850 Functional Constraints."""
    ST = "ST"  # Status
    MX = "MX"  # Measured value
    SP = "SP"  # Setpoint
    SV = "SV"  # Substituted value
    CF = "CF"  # Configuration
    DC = "DC"  # Description
    SG = "SG"  # Setting group
    SE = "SE"  # Setting group editable
    SR = "SR"  # Service response
    OR = "OR"  # Operate received
    BL = "BL"  # Blocking
    EX = "EX"  # Extended


class DataAttributeType(str, Enum):
    """IEC 61850 Data Attribute Types."""
    BOOLEAN = "boolean"
    INT8 = "int8"
    INT16 = "int16"
    INT32 = "int32"
    INT64 = "int64"
    INT8U = "int8u"
    INT16U = "int16u"
    INT32U = "int32u"
    FLOAT32 = "float32"
    FLOAT64 = "float64"
    VISIBLE_STRING = "visible_string"
    OCTET_STRING = "octet_string"
    UNICODE_STRING = "unicode_string"
    TIMESTAMP = "timestamp"
    QUALITY = "quality"
    DBPOS = "dbpos"  # Double bit position


class IEC61850Config(AdapterConfig):
    """Configuration for IEC 61850 adapter."""
    host: str = Field(..., description="IED host address")
    port: int = Field(default=102, description="MMS port")
    ap_title: Optional[str] = Field(default=None, description="Application process title")
    ae_qualifier: int = Field(default=12, description="Application entity qualifier")

    # IED information
    ied_name: str = Field(default="", description="IED name")
    access_point: str = Field(default="", description="Access point name")

    # Dataset and report configuration
    datasets: List[str] = Field(default_factory=list, description="Datasets to subscribe")
    report_control_blocks: List[str] = Field(default_factory=list, description="RCB references")

    # Polling configuration
    polling_interval_ms: int = Field(default=1000, description="Polling interval in milliseconds")
    enable_reports: bool = Field(default=True, description="Enable report-based updates")


class MmsQuality:
    """IEC 61850 Quality descriptor parser."""

    VALIDITY_GOOD = 0
    VALIDITY_INVALID = 1
    VALIDITY_RESERVED = 2
    VALIDITY_QUESTIONABLE = 3

    def __init__(self, raw_value: int = 0):
        self.raw = raw_value
        self.validity = raw_value & 0x03
        self.overflow = bool(raw_value & 0x04)
        self.out_of_range = bool(raw_value & 0x08)
        self.bad_reference = bool(raw_value & 0x10)
        self.oscillatory = bool(raw_value & 0x20)
        self.failure = bool(raw_value & 0x40)
        self.old_data = bool(raw_value & 0x80)
        self.inconsistent = bool(raw_value & 0x100)
        self.inaccurate = bool(raw_value & 0x200)
        self.source_substituted = bool(raw_value & 0x400)
        self.test = bool(raw_value & 0x800)
        self.operator_blocked = bool(raw_value & 0x1000)

    def is_good(self) -> bool:
        """Check if quality indicates good data."""
        return self.validity == self.VALIDITY_GOOD and not self.failure

    def to_quality_flags(self) -> int:
        """Convert to generic quality flags."""
        if self.is_good():
            return 0
        if self.validity == self.VALIDITY_INVALID or self.failure:
            return 2  # Bad
        return 1  # Suspect


class IEC61850Adapter(BaseAdapter):
    """
    IEC 61850 MMS Protocol Adapter.

    Connects to IEDs using MMS (Manufacturing Message Specification)
    protocol to receive real-time data via reports or polling.
    """

    def __init__(self, config: IEC61850Config):
        super().__init__(config)
        self.iec_config = config
        self._connection = None
        self._subscribed_datasets: Dict[str, List[str]] = {}
        self._receive_task: Optional[asyncio.Task] = None
        self._poll_task: Optional[asyncio.Task] = None

    async def connect(self) -> bool:
        """Establish connection to IEC 61850 server."""
        try:
            await self._set_state(AdapterState.CONNECTING)

            # Note: In a real implementation, you would use a library like
            # libiec61850 or iec61850-python. This is a simplified simulation.
            self._connection = await self._create_mms_connection()

            if self._connection:
                await self._set_state(AdapterState.CONNECTED)
                logger.info(
                    f"IEC 61850 connection established to "
                    f"{self.iec_config.host}:{self.iec_config.port}"
                )

                # Read IED information
                await self._read_ied_info()

                return True
            else:
                await self._set_state(AdapterState.ERROR)
                return False

        except Exception as e:
            logger.error(f"IEC 61850 connection failed: {e}")
            await self._emit_error(e)
            await self._set_state(AdapterState.ERROR)
            return False

    async def _create_mms_connection(self) -> Optional[Any]:
        """
        Create MMS connection to IED.

        Note: This is a placeholder. Real implementation would use
        libiec61850 or similar library.
        """
        try:
            # Simulate connection attempt
            await asyncio.sleep(0.1)

            # In real implementation:
            # from iec61850 import IedConnection
            # connection = IedConnection()
            # connection.connect(self.iec_config.host, self.iec_config.port)

            # Return a mock connection object
            return {"connected": True, "host": self.iec_config.host}

        except Exception as e:
            logger.error(f"Failed to create MMS connection: {e}")
            return None

    async def _read_ied_info(self) -> None:
        """Read IED information and available data models."""
        try:
            # In real implementation:
            # - Read server directory
            # - Get logical device list
            # - Get logical node list
            # - Read datasets
            logger.info(f"Reading IED information from {self.iec_config.ied_name}")

        except Exception as e:
            logger.error(f"Failed to read IED info: {e}")

    async def disconnect(self) -> None:
        """Disconnect from IEC 61850 server."""
        try:
            if self._connection:
                # In real implementation:
                # self._connection.close()
                self._connection = None

            await self._set_state(AdapterState.DISCONNECTED)
            logger.info(f"IEC 61850 disconnected from {self.iec_config.host}")

        except Exception as e:
            logger.error(f"Error during disconnect: {e}")

    async def start(self) -> None:
        """Start receiving data from IEC 61850 server."""
        if self._state != AdapterState.CONNECTED:
            if not await self.connect():
                return

        self._running = True

        # Subscribe to datasets/reports
        if self.iec_config.enable_reports:
            await self._subscribe_reports()
            self._receive_task = asyncio.create_task(self._receive_reports_loop())
        else:
            self._poll_task = asyncio.create_task(self._polling_loop())

        logger.info(f"IEC 61850 adapter started for {self.source_id}")

    async def stop(self) -> None:
        """Stop receiving data."""
        self._running = False

        if self._receive_task:
            self._receive_task.cancel()
            try:
                await self._receive_task
            except asyncio.CancelledError:
                pass
            self._receive_task = None

        if self._poll_task:
            self._poll_task.cancel()
            try:
                await self._poll_task
            except asyncio.CancelledError:
                pass
            self._poll_task = None

        await self.disconnect()
        await self._set_state(AdapterState.STOPPED)
        logger.info(f"IEC 61850 adapter stopped for {self.source_id}")

    async def _subscribe_reports(self) -> None:
        """Subscribe to buffered/unbuffered reports."""
        for rcb_ref in self.iec_config.report_control_blocks:
            try:
                # In real implementation:
                # self._connection.get_rcb_values(rcb_ref)
                # self._connection.set_rcb_values(rcb_ref, enable=True)
                logger.info(f"Subscribed to report: {rcb_ref}")

            except Exception as e:
                logger.error(f"Failed to subscribe to {rcb_ref}: {e}")

    async def _receive_reports_loop(self) -> None:
        """Receive and process IEC 61850 reports."""
        while self._running:
            try:
                # In real implementation:
                # report = await self._connection.get_next_report()
                # if report:
                #     await self._process_report(report)

                # Simulation: Generate sample data points
                await asyncio.sleep(1.0)

                # Generate sample measurement
                sample_point = RawDataPoint(
                    source_id=self.source_id,
                    point_id=f"{self.iec_config.ied_name}/MMXU1.MX.PhV.phsA.mag.f",
                    value=220.5,
                    timestamp=datetime.now(),
                    point_type=PointType.SHORT_FLOAT,
                    quality_flags=0,
                    tags={
                        "protocol": "iec61850",
                        "ied": self.iec_config.ied_name,
                        "fc": FunctionalConstraint.MX.value,
                    },
                    metadata={
                        "logical_device": "MMXU1",
                        "data_object": "PhV.phsA",
                        "data_attribute": "mag.f",
                    }
                )
                await self._emit_data(sample_point)

            except asyncio.CancelledError:
                break
            except Exception as e:
                logger.error(f"Report receive error: {e}")
                await self._emit_error(e)
                await asyncio.sleep(1.0)

    async def _polling_loop(self) -> None:
        """Poll data from IED."""
        while self._running:
            try:
                for dataset in self.iec_config.datasets:
                    await self._read_dataset(dataset)

                await asyncio.sleep(self.iec_config.polling_interval_ms / 1000.0)

            except asyncio.CancelledError:
                break
            except Exception as e:
                logger.error(f"Polling error: {e}")
                await self._emit_error(e)
                await asyncio.sleep(1.0)

    async def _read_dataset(self, dataset_ref: str) -> None:
        """Read a dataset from the IED."""
        try:
            # In real implementation:
            # values = self._connection.read_dataset(dataset_ref)
            # for entry in values:
            #     data_point = self._parse_data_attribute(entry)
            #     await self._emit_data(data_point)

            logger.debug(f"Read dataset: {dataset_ref}")

        except Exception as e:
            logger.error(f"Failed to read dataset {dataset_ref}: {e}")

    async def read_data_attribute(
        self,
        object_reference: str,
        fc: FunctionalConstraint = FunctionalConstraint.MX
    ) -> Optional[RawDataPoint]:
        """
        Read a specific data attribute from the IED.

        Args:
            object_reference: Full reference to the data attribute
            fc: Functional constraint

        Returns:
            RawDataPoint if successful, None otherwise
        """
        try:
            # In real implementation:
            # value = self._connection.read_value(object_reference, fc)
            # quality = self._connection.read_value(f"{object_reference}$q", fc)
            # timestamp = self._connection.read_value(f"{object_reference}$t", fc)

            # Simulated read
            value = 0.0
            quality = MmsQuality(0)
            timestamp = datetime.now()

            return RawDataPoint(
                source_id=self.source_id,
                point_id=object_reference,
                value=value,
                timestamp=timestamp,
                point_type=PointType.SHORT_FLOAT,
                quality_flags=quality.to_quality_flags(),
                tags={
                    "protocol": "iec61850",
                    "ied": self.iec_config.ied_name,
                    "fc": fc.value,
                },
            )

        except Exception as e:
            logger.error(f"Failed to read {object_reference}: {e}")
            return None

    async def write_data_attribute(
        self,
        object_reference: str,
        value: Any,
        fc: FunctionalConstraint = FunctionalConstraint.SP
    ) -> bool:
        """
        Write a value to a data attribute.

        Args:
            object_reference: Full reference to the data attribute
            value: Value to write
            fc: Functional constraint

        Returns:
            True if successful
        """
        try:
            # In real implementation:
            # self._connection.write_value(object_reference, fc, value)
            logger.info(f"Write to {object_reference}: {value}")
            return True

        except Exception as e:
            logger.error(f"Failed to write {object_reference}: {e}")
            return False

    async def operate_control(
        self,
        control_reference: str,
        value: Any,
        operate_type: str = "direct"
    ) -> bool:
        """
        Operate a control (e.g., circuit breaker).

        Args:
            control_reference: Reference to the control object
            value: Control value (e.g., True for close, False for open)
            operate_type: "direct" or "sbo" (select-before-operate)

        Returns:
            True if successful
        """
        try:
            # In real implementation:
            # if operate_type == "sbo":
            #     self._connection.select(control_reference)
            # self._connection.operate(control_reference, value)
            logger.info(f"Control operate {control_reference}: {value} ({operate_type})")
            return True

        except Exception as e:
            logger.error(f"Control operation failed: {e}")
            return False

    async def health_check(self) -> bool:
        """Check if connection is healthy."""
        if self._state != AdapterState.CONNECTED:
            return False

        try:
            # In real implementation:
            # Read a known data attribute to verify connection
            # value = self._connection.read_value("...LLN0.Beh.stVal", FC.ST)
            return True

        except Exception:
            return False

    def _parse_goose_message(self, data: bytes) -> List[RawDataPoint]:
        """
        Parse a GOOSE message.

        Note: GOOSE messages are multicast and require different handling.
        This is a placeholder for GOOSE support.
        """
        data_points = []
        # GOOSE parsing logic would go here
        return data_points
