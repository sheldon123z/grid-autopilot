"""量测数据标准模型

定义电力系统量测数据的统一格式:
- 遥测 (Telemetry): 电压、电流、功率等模拟量
- 遥信 (Status): 开关状态等离散量
- 遥脉 (Accumulator): 电能累计量
- PMU: 相量测量单元数据

References:
    - IEC 61970-301: Measurement package
    - IEC 61850: Substation Communication
"""

from __future__ import annotations

from datetime import datetime
from enum import Enum
from typing import Any, Optional

from pydantic import BaseModel, Field


class MeasurementType(str, Enum):
    """量测类型"""
    TELEMETRY = "telemetry"           # 遥测 (模拟量: 电压/电流/功率)
    STATUS = "status"                 # 遥信 (离散量: 开关位置)
    ACCUMULATOR = "accumulator"       # 遥脉 (累计量: 电能)
    PMU = "pmu"                       # 相量量测 (幅值+相角)


class QualityFlag(str, Enum):
    """数据质量标记 (IEC 61850 Quality)"""
    GOOD = "good"                     # 数据有效
    SUSPECT = "suspect"               # 数据可疑
    BAD = "bad"                       # 数据无效
    OVERFLOW = "overflow"             # 量程溢出
    OLD_DATA = "old_data"             # 数据超时
    SUBSTITUTED = "substituted"       # 替代值
    OSCILLATORY = "oscillatory"       # 数据振荡
    TEST = "test"                     # 测试数据


class MeasurementPoint(BaseModel):
    """单个量测点数据"""
    point_id: int
    name: str = ""
    measurement_type: MeasurementType
    value: float
    quality: QualityFlag = QualityFlag.GOOD
    timestamp: datetime = Field(default_factory=datetime.utcnow)
    unit: str = ""
    equipment_mRID: Optional[str] = None
    description: str = ""

    # PMU 扩展字段
    magnitude: Optional[float] = None
    angle_deg: Optional[float] = None
    frequency_hz: Optional[float] = None


class QualitySummary(BaseModel):
    """数据质量统计摘要"""
    total: int = 0
    good: int = 0
    suspect: int = 0
    bad: int = 0
    old_data: int = 0
    other: int = 0

    @property
    def good_ratio(self) -> float:
        if self.total == 0:
            return 0.0
        return self.good / self.total


class MeasurementBatch(BaseModel):
    """批量量测数据

    包含一批量测点数据和质量统计。
    """
    source: str
    timestamp: datetime = Field(default_factory=datetime.utcnow)
    points: list[MeasurementPoint] = Field(default_factory=list)
    quality_summary: QualitySummary = Field(default_factory=QualitySummary)
    metadata: dict[str, Any] = Field(default_factory=dict)

    @property
    def count(self) -> int:
        return len(self.points)

    def compute_quality_summary(self) -> QualitySummary:
        """计算数据质量统计"""
        summary = QualitySummary(total=len(self.points))
        for point in self.points:
            if point.quality == QualityFlag.GOOD:
                summary.good += 1
            elif point.quality == QualityFlag.SUSPECT:
                summary.suspect += 1
            elif point.quality == QualityFlag.BAD:
                summary.bad += 1
            elif point.quality == QualityFlag.OLD_DATA:
                summary.old_data += 1
            else:
                summary.other += 1
        self.quality_summary = summary
        return summary
