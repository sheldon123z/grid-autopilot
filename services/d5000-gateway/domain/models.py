from enum import Enum
from typing import Optional, List, Dict, Any
from datetime import datetime
from pydantic import BaseModel, Field


class MeasurementType(str, Enum):
    VOLTAGE = "voltage"
    CURRENT = "current"
    ACTIVE_POWER = "active_power"
    REACTIVE_POWER = "reactive_power"
    FREQUENCY = "frequency"
    SWITCH_POSITION = "switch_position"  # 遥信
    TRANSFORMER_TAP = "transformer_tap"


class QualityCode(str, Enum):
    GOOD = "good"
    INVALID = "invalid"
    QUESTIONABLE = "questionable"
    SUBSTITUTED = "substituted"


class Measurement(BaseModel):
    device_id: str
    device_name: str = ""
    measurement_type: MeasurementType
    value: float
    unit: str = ""
    quality: QualityCode = QualityCode.GOOD
    timestamp: datetime = Field(default_factory=datetime.utcnow)
    ioa: Optional[int] = None            # 原始 IOA 地址（仅供参考）
    source: str = "d5000_gateway"


class SwitchPosition(str, Enum):
    OPEN = "open"
    CLOSED = "closed"
    INTERMEDIATE = "intermediate"
    UNDEFINED = "undefined"


class Switch(BaseModel):
    id: str
    name: str
    position: SwitchPosition = SwitchPosition.UNDEFINED
    switch_type: str = "circuit_breaker"
    controllable: bool = True
    rated_current_a: Optional[float] = None


class BusbarStatus(str, Enum):
    ENERGIZED = "energized"
    DE_ENERGIZED = "de_energized"
    UNKNOWN = "unknown"


class Busbar(BaseModel):
    id: str
    name: str
    voltage_level: str = ""
    status: BusbarStatus = BusbarStatus.UNKNOWN


class Substation(BaseModel):
    id: str
    name: str
    voltage_levels: List[str] = Field(default_factory=list)
    switches: List[Switch] = Field(default_factory=list)
    busbars: List[Busbar] = Field(default_factory=list)
    region: str = ""
    status: str = "normal"


class Line(BaseModel):
    id: str
    name: str
    from_substation_id: str
    to_substation_id: str
    voltage_level: str = ""
    length_km: float = 0.0
    status: str = "energized"
    measurements: Dict[str, float] = Field(default_factory=dict)


class TopologySnapshot(BaseModel):
    snapshot_id: str = Field(default_factory=lambda: f"snap_{datetime.utcnow().strftime('%Y%m%d_%H%M%S')}")
    generated_at: datetime = Field(default_factory=datetime.utcnow)
    substations: List[Substation]
    lines: List[Line]
    topology_version: str = "v001"
    source_mode: str = "mock"      # "mock" | "real"
    cim_source: str = ""


class AlarmSeverity(str, Enum):
    CRITICAL = "critical"
    WARNING = "warning"
    INFO = "info"


class AlarmType(str, Enum):
    OVERLOAD = "overload"
    OVERVOLTAGE = "overvoltage"
    UNDERVOLTAGE = "undervoltage"
    TRANSFORMER_TRIP = "transformer_trip"
    LINE_TRIP = "line_trip"
    BUS_VOLTAGE_LOSS = "bus_voltage_loss"
    PROTECTION_ACTION = "protection_action"
    RENEWABLE_OUTPUT_DROP = "renewable_output_drop"
    COMMUNICATION_LOSS = "communication_loss"


class Alarm(BaseModel):
    alarm_id: str = Field(default_factory=lambda: f"alm_{datetime.utcnow().timestamp():.0f}")
    alarm_type: AlarmType
    severity: AlarmSeverity
    device_id: str
    device_name: str = ""
    message: str = ""
    value: Optional[float] = None
    threshold: Optional[float] = None
    timestamp: datetime = Field(default_factory=datetime.utcnow)
    source: str = "d5000_gateway"
    properties: Dict[str, Any] = Field(default_factory=dict)
