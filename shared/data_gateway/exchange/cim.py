"""IEC 61970/61968 CIM (公共信息模型) 数据模型

基于 CIM 17 标准的核心电力系统设备模型，使用 Pydantic v2 实现。

层次结构:
    IdentifiedObject
    +-- PowerSystemResource
        +-- Equipment
            +-- ConductingEquipment
                +-- Switch (Breaker, Disconnector)
                +-- ACLineSegment
            +-- PowerTransformer
        +-- Substation
        +-- VoltageLevel
        +-- Bay
    +-- Measurement
        +-- Analog
        +-- Discrete
    +-- TopologicalNode
    +-- ConnectivityNode

References:
    - IEC 61970-301: CIM Base
    - IEC 61968-11: CIM for Distribution
"""

from __future__ import annotations

import uuid
from datetime import datetime
from enum import Enum
from typing import Any, Optional

from pydantic import BaseModel, Field


# ---------------------------------------------------------------------------
# CIM Enums
# ---------------------------------------------------------------------------

class PhaseCode(str, Enum):
    """相别编码 (IEC 61970-301)"""
    A = "A"
    B = "B"
    C = "C"
    AB = "AB"
    BC = "BC"
    AC = "AC"
    ABC = "ABC"
    N = "N"
    ABN = "ABN"
    BCN = "BCN"
    ACN = "ACN"
    ABCN = "ABCN"


class SwitchState(str, Enum):
    """开关状态"""
    OPEN = "open"
    CLOSED = "closed"
    UNKNOWN = "unknown"


class UnitSymbol(str, Enum):
    """量测单位 (IEC 61970-301)"""
    V = "V"         # 电压 (伏特)
    A = "A"         # 电流 (安培)
    W = "W"         # 有功功率 (瓦特)
    VA = "VA"       # 视在功率 (伏安)
    VAR = "var"     # 无功功率 (乏)
    WH = "Wh"       # 有功电能 (瓦时)
    HZ = "Hz"       # 频率 (赫兹)
    DEG = "deg"     # 角度 (度)
    OHM = "ohm"     # 电阻 (欧姆)
    S = "S"         # 电导 (西门子)
    NONE = "none"   # 无量纲


class EquipmentType(str, Enum):
    """设备类型"""
    BREAKER = "Breaker"
    DISCONNECTOR = "Disconnector"
    AC_LINE_SEGMENT = "ACLineSegment"
    POWER_TRANSFORMER = "PowerTransformer"
    BUSBAR_SECTION = "BusbarSection"
    LOAD = "EnergyConsumer"
    GENERATOR = "GeneratingUnit"
    SHUNT_COMPENSATOR = "ShuntCompensator"
    SERIES_COMPENSATOR = "SeriesCompensator"


# ---------------------------------------------------------------------------
# CIM Base Classes
# ---------------------------------------------------------------------------

class IdentifiedObject(BaseModel):
    """CIM 标识对象基类 (IEC 61970-301 IdentifiedObject)

    所有 CIM 对象的根基类，提供 mRID (Master Resource ID)
    和基本命名属性。
    """
    mRID: str = Field(default_factory=lambda: str(uuid.uuid4()))
    name: str = ""
    description: str = ""
    alias_name: str = ""

    model_config = {"populate_by_name": True}


class PowerSystemResource(IdentifiedObject):
    """电力系统资源 (IEC 61970-301 PowerSystemResource)"""
    location: Optional[str] = None
    asset_id: Optional[str] = None


class Equipment(PowerSystemResource):
    """设备基类 (IEC 61970-301 Equipment)"""
    equipment_type: Optional[EquipmentType] = None
    in_service: bool = True
    normal_in_service: bool = True
    aggregate: bool = False
    equipment_container_mRID: Optional[str] = None


# ---------------------------------------------------------------------------
# Equipment Subclasses
# ---------------------------------------------------------------------------

class Substation(PowerSystemResource):
    """变电站 (IEC 61970-301 Substation)"""
    region: str = ""
    voltage_levels: list[str] = Field(default_factory=list)


class VoltageLevel(PowerSystemResource):
    """电压等级 (IEC 61970-301 VoltageLevel)"""
    base_voltage_kv: float = 0.0
    substation_mRID: Optional[str] = None
    bays: list[str] = Field(default_factory=list)


class Bay(PowerSystemResource):
    """间隔 (IEC 61970-301 Bay)"""
    voltage_level_mRID: Optional[str] = None
    bay_type: str = ""  # feeder, bus_section, transfer


class Switch(Equipment):
    """开关基类"""
    normal_open: bool = False
    open: bool = False
    rated_current_a: float = 0.0
    phase_code: PhaseCode = PhaseCode.ABC

    @property
    def state(self) -> SwitchState:
        if self.open:
            return SwitchState.OPEN
        return SwitchState.CLOSED


class Breaker(Switch):
    """断路器 (IEC 61970-301 Breaker)"""
    equipment_type: Optional[EquipmentType] = EquipmentType.BREAKER
    breaking_capacity_mva: float = 0.0
    in_transit_time_s: float = 0.0


class Disconnector(Switch):
    """隔离开关 (IEC 61970-301 Disconnector)"""
    equipment_type: Optional[EquipmentType] = EquipmentType.DISCONNECTOR


class ACLineSegment(Equipment):
    """交流线路段 (IEC 61970-301 ACLineSegment)"""
    equipment_type: Optional[EquipmentType] = EquipmentType.AC_LINE_SEGMENT
    length_km: float = 0.0
    r_ohm_per_km: float = 0.0
    x_ohm_per_km: float = 0.0
    b_s_per_km: float = 0.0
    rated_voltage_kv: float = 0.0
    rated_current_a: float = 0.0


class PowerTransformer(Equipment):
    """电力变压器 (IEC 61970-301 PowerTransformer)"""
    equipment_type: Optional[EquipmentType] = EquipmentType.POWER_TRANSFORMER
    rated_s_mva: float = 0.0
    high_voltage_kv: float = 0.0
    low_voltage_kv: float = 0.0
    vector_group: str = ""       # Ynd11, Dyn11, etc.
    tap_changer_present: bool = False
    tap_position: int = 0
    tap_min: int = -8
    tap_max: int = 8


# ---------------------------------------------------------------------------
# Measurement Classes
# ---------------------------------------------------------------------------

class Analog(IdentifiedObject):
    """模拟量量测 (遥测) (IEC 61970-301 Analog)"""
    measurement_type: str = ""   # e.g., "LinePower", "BusVoltage"
    unit: UnitSymbol = UnitSymbol.NONE
    positive_flow_in: bool = True
    normal_value: float = 0.0
    max_value: float = 0.0
    min_value: float = 0.0
    terminal_mRID: Optional[str] = None
    equipment_mRID: Optional[str] = None


class Discrete(IdentifiedObject):
    """离散量量测 (遥信) (IEC 61970-301 Discrete)"""
    measurement_type: str = ""   # e.g., "SwitchPosition"
    normal_value: int = 0
    max_value: int = 1
    min_value: int = 0
    terminal_mRID: Optional[str] = None
    equipment_mRID: Optional[str] = None


# ---------------------------------------------------------------------------
# Topology Classes
# ---------------------------------------------------------------------------

class TopologicalNode(IdentifiedObject):
    """拓扑节点 (IEC 61970-301 TopologicalNode)

    表示一组通过闭合开关连接的 ConnectivityNode。
    """
    base_voltage_kv: float = 0.0
    connectivity_nodes: list[str] = Field(default_factory=list)
    voltage_level_mRID: Optional[str] = None


class ConnectivityNode(IdentifiedObject):
    """连接节点 (IEC 61970-301 ConnectivityNode)

    设备端子之间的物理连接点。
    """
    topological_node_mRID: Optional[str] = None
    voltage_level_mRID: Optional[str] = None


# ---------------------------------------------------------------------------
# CIM Document Container
# ---------------------------------------------------------------------------

class CIMDocument(BaseModel):
    """CIM RDF/XML 文档容器

    用于 CIM 模型的导入/导出，包含所有设备和拓扑数据。
    """
    header: dict[str, Any] = Field(default_factory=dict)
    created: datetime = Field(default_factory=datetime.utcnow)
    source: str = ""
    version: str = "CIM17"

    substations: list[Substation] = Field(default_factory=list)
    voltage_levels: list[VoltageLevel] = Field(default_factory=list)
    bays: list[Bay] = Field(default_factory=list)
    breakers: list[Breaker] = Field(default_factory=list)
    disconnectors: list[Disconnector] = Field(default_factory=list)
    ac_line_segments: list[ACLineSegment] = Field(default_factory=list)
    power_transformers: list[PowerTransformer] = Field(default_factory=list)
    analogs: list[Analog] = Field(default_factory=list)
    discretes: list[Discrete] = Field(default_factory=list)
    topological_nodes: list[TopologicalNode] = Field(default_factory=list)
    connectivity_nodes: list[ConnectivityNode] = Field(default_factory=list)

    @property
    def equipment_count(self) -> int:
        return (
            len(self.breakers)
            + len(self.disconnectors)
            + len(self.ac_line_segments)
            + len(self.power_transformers)
        )

    def get_by_mrid(self, mrid: str) -> Optional[IdentifiedObject]:
        """按 mRID 查找任意 CIM 对象"""
        for collection in [
            self.substations,
            self.voltage_levels,
            self.bays,
            self.breakers,
            self.disconnectors,
            self.ac_line_segments,
            self.power_transformers,
            self.analogs,
            self.discretes,
            self.topological_nodes,
            self.connectivity_nodes,
        ]:
            for obj in collection:
                if obj.mRID == mrid:
                    return obj
        return None
