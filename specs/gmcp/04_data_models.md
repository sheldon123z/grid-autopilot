# GMCP技术规范 - 数据模型规范

[返回目录](./00_README.md) | [上一章：服务模块规范](./03_services/README.md)

---

## 4.1 核心实体模型

```python
# shared/models/topology.py

from dataclasses import dataclass, field
from typing import List, Dict, Optional
from datetime import datetime
from enum import Enum

class VoltageLevel(Enum):
    V500KV = "500kV"
    V220KV = "220kV"
    V110KV = "110kV"
    V35KV = "35kV"
    V10KV = "10kV"
    V380V = "380V"

class DeviceStatus(Enum):
    NORMAL = "normal"
    FAULT = "fault"
    MAINTENANCE = "maintenance"
    RETIRED = "retired"

class SwitchPosition(Enum):
    OPEN = "open"
    CLOSED = "closed"
    UNKNOWN = "unknown"

@dataclass
class BaseEntity:
    """基础实体"""
    id: str
    name: str
    created_at: datetime = field(default_factory=datetime.now)
    updated_at: datetime = field(default_factory=datetime.now)
    properties: Dict = field(default_factory=dict)

@dataclass
class Substation(BaseEntity):
    """变电站"""
    voltage_levels: List[VoltageLevel] = field(default_factory=list)
    region: str = ""
    latitude: float = 0.0
    longitude: float = 0.0
    status: DeviceStatus = DeviceStatus.NORMAL

@dataclass
class Transformer(BaseEntity):
    """变压器"""
    substation_id: str = ""
    rated_capacity_mva: float = 0.0
    voltage_ratio: str = ""
    winding_type: str = "two_winding"
    cooling_type: str = ""
    status: DeviceStatus = DeviceStatus.NORMAL

@dataclass
class Busbar(BaseEntity):
    """母线"""
    substation_id: str = ""
    voltage_level: VoltageLevel = VoltageLevel.V110KV
    busbar_type: str = "single"
    status: DeviceStatus = DeviceStatus.NORMAL

@dataclass
class Switch(BaseEntity):
    """开关"""
    substation_id: str = ""
    switch_type: str = "circuit_breaker"
    position: SwitchPosition = SwitchPosition.UNKNOWN
    controllable: bool = True
    rated_current_a: float = 0.0
    rated_voltage_kv: float = 0.0

@dataclass
class Line(BaseEntity):
    """线路"""
    from_substation_id: str = ""
    to_substation_id: str = ""
    voltage_level: VoltageLevel = VoltageLevel.V110KV
    length_km: float = 0.0
    conductor_type: str = ""
    line_type: str = "overhead"
    status: DeviceStatus = DeviceStatus.NORMAL

@dataclass
class TopologyEdge:
    """拓扑边"""
    id: str
    source_id: str
    target_id: str
    edge_type: str
    impedance_r: float = 0.0
    impedance_x: float = 0.0
    impedance_b: float = 0.0
    through_switch_id: Optional[str] = None
```

## 4.2 量测数据模型

```python
# shared/models/measurement.py

from dataclasses import dataclass
from datetime import datetime
from enum import Enum
from typing import Optional

class MeasurementType(Enum):
    VOLTAGE = "voltage"
    CURRENT = "current"
    ACTIVE_POWER = "active_power"
    REACTIVE_POWER = "reactive_power"
    FREQUENCY = "frequency"
    POWER_FACTOR = "power_factor"
    TEMPERATURE = "temperature"

class QualityCode(Enum):
    GOOD = 0
    SUSPECT = 1
    BAD = 2
    INVALID = 3
    ESTIMATED = 4
    SUBSTITUTED = 5

@dataclass
class Measurement:
    """量测数据"""
    measurement_id: str
    device_id: str
    measurement_type: MeasurementType
    value: float
    timestamp: datetime
    quality: QualityCode = QualityCode.GOOD
    unit: str = ""
    source: str = ""

@dataclass
class MeasurementSeries:
    """量测时间序列"""
    measurement_id: str
    device_id: str
    measurement_type: MeasurementType
    values: list  # List of (timestamp, value, quality)
    start_time: datetime
    end_time: datetime
    interval_seconds: int = 1

@dataclass
class SwitchStatus:
    """开关状态"""
    switch_id: str
    position: str  # "open", "closed", "unknown"
    timestamp: datetime
    source: str = ""
    quality: QualityCode = QualityCode.GOOD

@dataclass
class AlarmEvent:
    """告警事件"""
    alarm_id: str
    device_id: str
    alarm_type: str
    severity: str  # critical, major, minor, warning, info
    description: str
    timestamp: datetime
    acknowledged: bool = False
    acknowledged_by: Optional[str] = None
    acknowledged_at: Optional[datetime] = None
    cleared: bool = False
    cleared_at: Optional[datetime] = None
```

---

[下一章：API接口规范](./05_api.md)
