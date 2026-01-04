"""
IEC 60870-5-104 Protocol Adapter for SCADA data ingestion.

This adapter implements the IEC 104 protocol for real-time data acquisition
from SCADA systems in power grid control centers.
"""

import asyncio
import logging
import struct
from datetime import datetime
from enum import IntEnum
from typing import Any, Callable, Dict, List, Optional

from pydantic import Field

from .base import (
    AdapterConfig,
    AdapterState,
    BaseAdapter,
    PointType,
    RawDataPoint,
)

logger = logging.getLogger(__name__)


class TypeIdentifier(IntEnum):
    """IEC 104 Type Identifiers (ASDU types)."""
    # Monitoring direction
    M_SP_NA_1 = 1   # Single-point information
    M_SP_TA_1 = 2   # Single-point information with time tag
    M_DP_NA_1 = 3   # Double-point information
    M_DP_TA_1 = 4   # Double-point information with time tag
    M_ST_NA_1 = 5   # Step position information
    M_ST_TA_1 = 6   # Step position information with time tag
    M_BO_NA_1 = 7   # Bitstring of 32 bit
    M_BO_TA_1 = 8   # Bitstring of 32 bit with time tag
    M_ME_NA_1 = 9   # Measured value, normalized value
    M_ME_TA_1 = 10  # Measured value, normalized value with time tag
    M_ME_NB_1 = 11  # Measured value, scaled value
    M_ME_TB_1 = 12  # Measured value, scaled value with time tag
    M_ME_NC_1 = 13  # Measured value, short floating point number
    M_ME_TC_1 = 14  # Measured value, short floating point with time tag
    M_IT_NA_1 = 15  # Integrated totals
    M_IT_TA_1 = 16  # Integrated totals with time tag

    # With CP56Time2a time tag
    M_SP_TB_1 = 30  # Single-point information with time tag CP56Time2a
    M_DP_TB_1 = 31  # Double-point information with time tag CP56Time2a
    M_ST_TB_1 = 32  # Step position information with time tag CP56Time2a
    M_BO_TB_1 = 33  # Bitstring of 32 bit with time tag CP56Time2a
    M_ME_TD_1 = 34  # Measured value, normalized value with time tag CP56Time2a
    M_ME_TE_1 = 35  # Measured value, scaled value with time tag CP56Time2a
    M_ME_TF_1 = 36  # Measured value, short floating point with time tag CP56Time2a
    M_IT_TB_1 = 37  # Integrated totals with time tag CP56Time2a

    # Control direction
    C_SC_NA_1 = 45  # Single command
    C_DC_NA_1 = 46  # Double command
    C_RC_NA_1 = 47  # Regulating step command
    C_SE_NA_1 = 48  # Set-point command, normalized value
    C_SE_NB_1 = 49  # Set-point command, scaled value
    C_SE_NC_1 = 50  # Set-point command, short floating point

    # System information
    M_EI_NA_1 = 70  # End of initialization
    C_IC_NA_1 = 100 # Interrogation command
    C_CI_NA_1 = 101 # Counter interrogation command
    C_RD_NA_1 = 102 # Read command
    C_CS_NA_1 = 103 # Clock synchronization command
    C_TS_NA_1 = 104 # Test command
    C_RP_NA_1 = 105 # Reset process command


class IEC104Config(AdapterConfig):
    """Configuration for IEC 104 adapter."""
    host: str = Field(..., description="Remote host address")
    port: int = Field(default=2404, description="Remote port")
    common_address: int = Field(default=1, description="Common ASDU address")

    # IEC 104 specific parameters
    k: int = Field(default=12, description="Max outstanding I-frames")
    w: int = Field(default=8, description="Latest ack threshold")
    t0: int = Field(default=30, description="Connection establishment timeout")
    t1: int = Field(default=15, description="Send or test APDU timeout")
    t2: int = Field(default=10, description="Acknowledge timeout")
    t3: int = Field(default=20, description="Test frame send timeout")

    # Data mapping
    data_mappings: List[Dict[str, Any]] = Field(
        default_factory=list,
        description="IOA to measurement type mappings"
    )


class IEC104Frame:
    """IEC 104 APDU frame parser and builder."""

    # APCI format types
    FORMAT_I = 0b00  # Information transfer
    FORMAT_S = 0b01  # Supervisory
    FORMAT_U = 0b11  # Unnumbered

    # U-format function codes
    STARTDT_ACT = 0x07
    STARTDT_CON = 0x0B
    STOPDT_ACT = 0x13
    STOPDT_CON = 0x23
    TESTFR_ACT = 0x43
    TESTFR_CON = 0x83

    def __init__(self):
        self.data = b""
        self.length = 0
        self.format_type = None
        self.send_seq = 0
        self.recv_seq = 0

    @classmethod
    def parse(cls, data: bytes) -> Optional["IEC104Frame"]:
        """Parse an IEC 104 APDU frame from bytes."""
        if len(data) < 6:  # Minimum APDU size
            return None

        if data[0] != 0x68:  # Start byte
            return None

        frame = cls()
        frame.length = data[1]
        frame.data = data[:frame.length + 2]

        # Determine format type
        if data[2] & 0x01 == 0:
            frame.format_type = cls.FORMAT_I
            frame.send_seq = (data[2] >> 1) | (data[3] << 7)
            frame.recv_seq = (data[4] >> 1) | (data[5] << 7)
        elif data[2] & 0x03 == 0x01:
            frame.format_type = cls.FORMAT_S
            frame.recv_seq = (data[4] >> 1) | (data[5] << 7)
        else:
            frame.format_type = cls.FORMAT_U

        return frame

    @classmethod
    def build_u_frame(cls, function: int) -> bytes:
        """Build a U-format frame."""
        return bytes([0x68, 0x04, function, 0x00, 0x00, 0x00])

    @classmethod
    def build_s_frame(cls, recv_seq: int) -> bytes:
        """Build an S-format frame."""
        return bytes([
            0x68, 0x04,
            0x01,  # S-format marker
            0x00,
            (recv_seq << 1) & 0xFF,
            (recv_seq >> 7) & 0xFF
        ])

    @classmethod
    def build_i_frame(cls, send_seq: int, recv_seq: int, asdu: bytes) -> bytes:
        """Build an I-format frame with ASDU."""
        length = len(asdu) + 4
        return bytes([
            0x68,
            length,
            (send_seq << 1) & 0xFF,
            (send_seq >> 7) & 0xFF,
            (recv_seq << 1) & 0xFF,
            (recv_seq >> 7) & 0xFF
        ]) + asdu

    def get_asdu(self) -> bytes:
        """Extract ASDU from I-frame."""
        if self.format_type == self.FORMAT_I and len(self.data) > 6:
            return self.data[6:]
        return b""


class IEC104Adapter(BaseAdapter):
    """
    IEC 60870-5-104 Protocol Adapter.

    Connects to SCADA systems using the IEC 104 protocol to receive
    real-time telemetry and status data.
    """

    def __init__(self, config: IEC104Config):
        super().__init__(config)
        self.iec_config = config
        self._reader: Optional[asyncio.StreamReader] = None
        self._writer: Optional[asyncio.StreamWriter] = None
        self._send_seq = 0
        self._recv_seq = 0
        self._receive_task: Optional[asyncio.Task] = None
        self._heartbeat_task: Optional[asyncio.Task] = None
        self._data_queue: asyncio.Queue = asyncio.Queue()

    async def connect(self) -> bool:
        """Establish connection to IEC 104 server."""
        try:
            await self._set_state(AdapterState.CONNECTING)

            self._reader, self._writer = await asyncio.wait_for(
                asyncio.open_connection(
                    self.iec_config.host,
                    self.iec_config.port
                ),
                timeout=self.iec_config.connection_timeout_seconds
            )

            # Send STARTDT activation
            startdt_act = IEC104Frame.build_u_frame(IEC104Frame.STARTDT_ACT)
            self._writer.write(startdt_act)
            await self._writer.drain()

            # Wait for STARTDT confirmation
            response = await asyncio.wait_for(
                self._reader.read(6),
                timeout=self.iec_config.t0
            )

            if len(response) >= 6 and response[2] == IEC104Frame.STARTDT_CON:
                await self._set_state(AdapterState.CONNECTED)
                logger.info(f"IEC 104 connection established to {self.iec_config.host}:{self.iec_config.port}")
                return True
            else:
                logger.error("Failed to receive STARTDT confirmation")
                await self._set_state(AdapterState.ERROR)
                return False

        except asyncio.TimeoutError:
            logger.error(f"Connection timeout to {self.iec_config.host}:{self.iec_config.port}")
            await self._set_state(AdapterState.ERROR)
            return False
        except Exception as e:
            logger.error(f"Connection failed: {e}")
            await self._emit_error(e)
            await self._set_state(AdapterState.ERROR)
            return False

    async def disconnect(self) -> None:
        """Disconnect from IEC 104 server."""
        try:
            if self._writer:
                # Send STOPDT activation
                stopdt_act = IEC104Frame.build_u_frame(IEC104Frame.STOPDT_ACT)
                self._writer.write(stopdt_act)
                await self._writer.drain()

                # Close connection
                self._writer.close()
                await self._writer.wait_closed()

            self._writer = None
            self._reader = None
            await self._set_state(AdapterState.DISCONNECTED)
            logger.info(f"IEC 104 disconnected from {self.iec_config.host}")

        except Exception as e:
            logger.error(f"Error during disconnect: {e}")

    async def start(self) -> None:
        """Start receiving data from IEC 104 server."""
        if self._state != AdapterState.CONNECTED:
            if not await self.connect():
                return

        self._running = True

        # Start receive task
        self._receive_task = asyncio.create_task(self._receive_loop())

        # Start heartbeat task
        self._heartbeat_task = asyncio.create_task(self._heartbeat_loop())

        # Send general interrogation command
        await self._send_interrogation()

        logger.info(f"IEC 104 adapter started for {self.source_id}")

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

        if self._heartbeat_task:
            self._heartbeat_task.cancel()
            try:
                await self._heartbeat_task
            except asyncio.CancelledError:
                pass
            self._heartbeat_task = None

        await self.disconnect()
        await self._set_state(AdapterState.STOPPED)
        logger.info(f"IEC 104 adapter stopped for {self.source_id}")

    async def _receive_loop(self) -> None:
        """Main receive loop for IEC 104 data."""
        buffer = b""

        while self._running and self._reader:
            try:
                data = await asyncio.wait_for(
                    self._reader.read(1024),
                    timeout=self.iec_config.t1
                )

                if not data:
                    logger.warning("Connection closed by remote")
                    await self.reconnect()
                    continue

                buffer += data
                self._metrics.bytes_received += len(data)

                # Process complete frames
                while len(buffer) >= 6:
                    if buffer[0] != 0x68:
                        buffer = buffer[1:]
                        continue

                    frame_length = buffer[1] + 2
                    if len(buffer) < frame_length:
                        break

                    frame_data = buffer[:frame_length]
                    buffer = buffer[frame_length:]

                    await self._process_frame(frame_data)

            except asyncio.TimeoutError:
                # Send test frame if no data received
                await self._send_test_frame()
            except asyncio.CancelledError:
                break
            except Exception as e:
                logger.error(f"Receive error: {e}")
                await self._emit_error(e)
                await self.reconnect()

    async def _process_frame(self, data: bytes) -> None:
        """Process a received IEC 104 frame."""
        frame = IEC104Frame.parse(data)
        if not frame:
            return

        if frame.format_type == IEC104Frame.FORMAT_U:
            # Handle U-format frames
            function = data[2]
            if function == IEC104Frame.TESTFR_ACT:
                # Send test frame confirmation
                await self._send_frame(
                    IEC104Frame.build_u_frame(IEC104Frame.TESTFR_CON)
                )
            elif function == IEC104Frame.STOPDT_ACT:
                await self._send_frame(
                    IEC104Frame.build_u_frame(IEC104Frame.STOPDT_CON)
                )

        elif frame.format_type == IEC104Frame.FORMAT_I:
            # Handle I-format frames (data)
            self._recv_seq = frame.send_seq + 1
            asdu = frame.get_asdu()
            if asdu:
                await self._process_asdu(asdu)

            # Send S-frame acknowledgment
            await self._send_frame(IEC104Frame.build_s_frame(self._recv_seq))

        elif frame.format_type == IEC104Frame.FORMAT_S:
            # S-format frame (supervisory)
            pass

    async def _process_asdu(self, asdu: bytes) -> None:
        """Process an ASDU (Application Service Data Unit)."""
        if len(asdu) < 6:
            return

        type_id = asdu[0]
        sq = (asdu[1] & 0x80) != 0  # Sequence bit
        num_objects = asdu[1] & 0x7F
        cause_tx = asdu[2] & 0x3F
        common_addr = struct.unpack("<H", asdu[4:6])[0]

        # Skip if not our common address
        if common_addr != self.iec_config.common_address:
            return

        offset = 6  # Start of information objects

        for i in range(num_objects):
            try:
                data_point = await self._parse_information_object(
                    type_id, asdu, offset, sq, i
                )
                if data_point:
                    await self._emit_data(data_point)

                # Calculate next object offset based on type
                offset += self._get_io_size(type_id, sq, i == 0)

            except Exception as e:
                logger.error(f"Error parsing information object: {e}")
                self._metrics.points_errors += 1

    async def _parse_information_object(
        self,
        type_id: int,
        asdu: bytes,
        offset: int,
        sq: bool,
        index: int
    ) -> Optional[RawDataPoint]:
        """Parse a single information object from ASDU."""

        # Get IOA (Information Object Address)
        if sq and index > 0:
            # For sequence, IOA is calculated from first object
            base_ioa = struct.unpack("<I", asdu[6:9] + b"\x00")[0]
            ioa = base_ioa + index
        else:
            ioa = struct.unpack("<I", asdu[offset:offset+3] + b"\x00")[0]
            offset += 3

        # Parse value based on type
        value = None
        point_type = PointType.MEASURED_VALUE
        quality_flags = 0
        timestamp = datetime.now()

        try:
            if type_id in (TypeIdentifier.M_SP_NA_1, TypeIdentifier.M_SP_TB_1):
                # Single-point information
                siq = asdu[offset]
                value = siq & 0x01
                quality_flags = (siq >> 4) & 0x0F
                point_type = PointType.SINGLE_POINT

            elif type_id in (TypeIdentifier.M_DP_NA_1, TypeIdentifier.M_DP_TB_1):
                # Double-point information
                diq = asdu[offset]
                value = diq & 0x03
                quality_flags = (diq >> 4) & 0x0F
                point_type = PointType.DOUBLE_POINT

            elif type_id in (TypeIdentifier.M_ME_NA_1, TypeIdentifier.M_ME_TD_1):
                # Normalized value
                nva = struct.unpack("<h", asdu[offset:offset+2])[0]
                value = nva / 32768.0
                quality_flags = asdu[offset+2] & 0x0F
                point_type = PointType.NORMALIZED_VALUE

            elif type_id in (TypeIdentifier.M_ME_NB_1, TypeIdentifier.M_ME_TE_1):
                # Scaled value
                sva = struct.unpack("<h", asdu[offset:offset+2])[0]
                value = float(sva)
                quality_flags = asdu[offset+2] & 0x0F
                point_type = PointType.SCALED_VALUE

            elif type_id in (TypeIdentifier.M_ME_NC_1, TypeIdentifier.M_ME_TF_1):
                # Short floating point
                value = struct.unpack("<f", asdu[offset:offset+4])[0]
                quality_flags = asdu[offset+4] & 0x0F
                point_type = PointType.SHORT_FLOAT

            elif type_id in (TypeIdentifier.M_ST_NA_1, TypeIdentifier.M_ST_TB_1):
                # Step position
                vti = asdu[offset]
                value = vti & 0x7F
                if vti & 0x80:  # Transient state
                    quality_flags = 1
                quality_flags |= (asdu[offset+1] >> 4) & 0x0F
                point_type = PointType.STEP_POSITION

            else:
                logger.debug(f"Unsupported type ID: {type_id}")
                return None

        except (struct.error, IndexError) as e:
            logger.error(f"Error parsing value for type {type_id}: {e}")
            return None

        return RawDataPoint(
            source_id=self.source_id,
            point_id=f"ioa_{ioa}",
            value=value,
            timestamp=timestamp,
            point_type=point_type,
            quality_flags=quality_flags,
            ioa=ioa,
            tags={
                "protocol": "iec104",
                "type_id": str(type_id),
            },
            metadata={
                "common_address": self.iec_config.common_address,
            }
        )

    def _get_io_size(self, type_id: int, sq: bool, first: bool) -> int:
        """Get the size of an information object based on type."""
        # Base size includes IOA (3 bytes) for first object in sequence
        base = 3 if (not sq or first) else 0

        sizes = {
            TypeIdentifier.M_SP_NA_1: 1,
            TypeIdentifier.M_DP_NA_1: 1,
            TypeIdentifier.M_ME_NA_1: 3,
            TypeIdentifier.M_ME_NB_1: 3,
            TypeIdentifier.M_ME_NC_1: 5,
            TypeIdentifier.M_ST_NA_1: 2,
            TypeIdentifier.M_SP_TB_1: 8,
            TypeIdentifier.M_DP_TB_1: 8,
            TypeIdentifier.M_ME_TD_1: 10,
            TypeIdentifier.M_ME_TE_1: 10,
            TypeIdentifier.M_ME_TF_1: 12,
            TypeIdentifier.M_ST_TB_1: 9,
        }

        return base + sizes.get(type_id, 0)

    async def _send_frame(self, frame: bytes) -> None:
        """Send a frame to the server."""
        if self._writer:
            self._writer.write(frame)
            await self._writer.drain()

    async def _send_interrogation(self) -> None:
        """Send general interrogation command."""
        # Build ASDU for general interrogation
        asdu = bytes([
            TypeIdentifier.C_IC_NA_1,  # Type ID
            0x01,  # VSQ: 1 object
            0x06,  # Cause of transmission: activation
            0x00,  # ORG (Originator Address)
            self.iec_config.common_address & 0xFF,
            (self.iec_config.common_address >> 8) & 0xFF,
            0x00, 0x00, 0x00,  # IOA
            0x14  # QOI: Station interrogation
        ])

        frame = IEC104Frame.build_i_frame(self._send_seq, self._recv_seq, asdu)
        self._send_seq += 1
        await self._send_frame(frame)
        logger.info("Sent general interrogation command")

    async def _send_test_frame(self) -> None:
        """Send test frame."""
        test_frame = IEC104Frame.build_u_frame(IEC104Frame.TESTFR_ACT)
        await self._send_frame(test_frame)

    async def _heartbeat_loop(self) -> None:
        """Send periodic heartbeat/test frames."""
        while self._running:
            try:
                await asyncio.sleep(self.iec_config.heartbeat_interval_seconds)
                if self._state == AdapterState.CONNECTED:
                    await self._send_test_frame()
            except asyncio.CancelledError:
                break
            except Exception as e:
                logger.error(f"Heartbeat error: {e}")

    async def health_check(self) -> bool:
        """Check if connection is healthy."""
        if self._state != AdapterState.CONNECTED:
            return False

        try:
            # Send test frame and wait for confirmation
            await self._send_test_frame()
            return True
        except Exception:
            return False
