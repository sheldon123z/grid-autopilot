"""事件/告警标准数据模型

提供跨系统统一的告警和事件交换格式，
用于 D5000 SOE、华云告警等外部数据源的标准化接入。
"""

from __future__ import annotations

import uuid
from datetime import datetime
from enum import Enum
from typing import Any, Optional

from pydantic import BaseModel, Field


class EventSeverity(str, Enum):
    """事件严重程度"""
    INFO = "info"
    WARNING = "warning"
    ALARM = "alarm"
    CRITICAL = "critical"


class EventCategory(str, Enum):
    """事件分类"""
    PROTECTION = "protection"       # 保护动作
    SWITCHING = "switching"         # 开关变位
    COMMUNICATION = "communication" # 通信异常
    MEASUREMENT = "measurement"     # 量测越限
    EQUIPMENT = "equipment"         # 设备故障
    SYSTEM = "system"               # 系统事件


class AlarmExchange(BaseModel):
    """标准告警交换格式

    统一来自不同外部系统的告警数据格式，
    供 FCDS alarm_fusion 服务消费。
    """
    alarm_id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    source_system: str = ""          # 来源系统 (d5000, huayun, etc.)
    source_alarm_id: str = ""        # 原始系统告警 ID
    timestamp: datetime = Field(default_factory=datetime.utcnow)
    severity: EventSeverity = EventSeverity.WARNING
    category: EventCategory = EventCategory.SYSTEM
    title: str = ""
    description: str = ""

    # 设备关联
    equipment_mRID: Optional[str] = None
    equipment_name: str = ""
    substation_name: str = ""
    voltage_level_kv: float = 0.0

    # 量测关联
    measurement_value: Optional[float] = None
    measurement_unit: str = ""
    threshold_value: Optional[float] = None

    # 状态
    acknowledged: bool = False
    acknowledged_by: Optional[str] = None
    acknowledged_at: Optional[datetime] = None
    cleared: bool = False
    cleared_at: Optional[datetime] = None

    # 扩展
    metadata: dict[str, Any] = Field(default_factory=dict)
    tags: list[str] = Field(default_factory=list)

    @property
    def is_active(self) -> bool:
        return not self.cleared

    @property
    def duration_seconds(self) -> Optional[float]:
        if self.cleared_at:
            return (self.cleared_at - self.timestamp).total_seconds()
        return None
