"""华云配电自动化系统数据模型

华云系统使用 IEC 61968 CIM for Distribution 作为基础模型，
通过 REST/SOAP 接口提供数据服务。
"""

from __future__ import annotations

from datetime import datetime
from enum import Enum
from typing import Any, Optional

from pydantic import BaseModel, Field


class HuayunDeviceStatus(str, Enum):
    """华云设备运行状态"""
    RUNNING = "running"         # 运行
    STANDBY = "standby"         # 备用
    MAINTENANCE = "maintenance" # 检修
    FAULT = "fault"             # 故障
    RETIRED = "retired"         # 退运


class HuayunAlarmLevel(str, Enum):
    """华云告警等级"""
    LEVEL_1 = "1"  # 一级告警 (事故)
    LEVEL_2 = "2"  # 二级告警 (异常)
    LEVEL_3 = "3"  # 三级告警 (越限)
    LEVEL_4 = "4"  # 四级告警 (提示)


class HuayunCoordinate(BaseModel):
    """华云 GIS 坐标 (CGCS2000)"""
    longitude: float = 0.0
    latitude: float = 0.0
    altitude: float = 0.0
    coordinate_system: str = "CGCS2000"


class HuayunFeederSection(BaseModel):
    """华云馈线分段信息"""
    section_id: str = ""
    feeder_id: str = ""
    feeder_name: str = ""
    start_node: str = ""
    end_node: str = ""
    length_m: float = 0.0
    conductor_type: str = ""
    rated_current_a: float = 0.0
    status: HuayunDeviceStatus = HuayunDeviceStatus.RUNNING
    coordinates: list[HuayunCoordinate] = Field(default_factory=list)


class HuayunSwitchDevice(BaseModel):
    """华云开关设备"""
    device_id: str = ""
    device_name: str = ""
    device_type: str = ""       # 柱上开关、环网柜、分段开关等
    feeder_id: str = ""
    substation_id: str = ""
    is_normally_open: bool = False
    current_state: int = 1      # 0=分, 1=合
    has_fa: bool = False        # 是否具备馈线自动化功能
    fa_mode: str = ""           # 集中式、就地式、智能分布式
    location: Optional[HuayunCoordinate] = None
    metadata: dict[str, Any] = Field(default_factory=dict)


class HuayunTransformerDistrict(BaseModel):
    """华云配变台区"""
    district_id: str = ""
    transformer_name: str = ""
    rated_capacity_kva: float = 0.0
    voltage_level: str = "10/0.4kV"
    user_count: int = 0
    load_rate: float = 0.0           # 负载率 (0-1)
    three_phase_unbalance: float = 0.0  # 三相不平衡度
    location: Optional[HuayunCoordinate] = None


class HuayunAlarm(BaseModel):
    """华云告警记录"""
    alarm_id: str = ""
    alarm_time: datetime = Field(default_factory=datetime.utcnow)
    alarm_level: HuayunAlarmLevel = HuayunAlarmLevel.LEVEL_4
    alarm_type: str = ""
    device_id: str = ""
    device_name: str = ""
    substation_name: str = ""
    feeder_name: str = ""
    description: str = ""
    value: Optional[float] = None
    threshold: Optional[float] = None
    acknowledged: bool = False
    cleared: bool = False
    cleared_time: Optional[datetime] = None


class HuayunOAuth2Token(BaseModel):
    """华云 OAuth2 令牌"""
    access_token: str
    token_type: str = "Bearer"
    expires_in: int = 3600
    refresh_token: str = ""
    scope: str = ""
    obtained_at: datetime = Field(default_factory=datetime.utcnow)

    @property
    def is_expired(self) -> bool:
        elapsed = (datetime.utcnow() - self.obtained_at).total_seconds()
        return elapsed >= (self.expires_in - 60)  # 提前 60 秒刷新
