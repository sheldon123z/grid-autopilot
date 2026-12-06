"""华云数据转换器

将华云配电自动化系统数据与内部标准模型互转。
"""

from __future__ import annotations

import logging

from ...exchange.cim import (ACLineSegment, Breaker, Disconnector,
                             PowerTransformer, Substation)
from ...exchange.event import AlarmExchange, EventCategory, EventSeverity
from ...exchange.measurement import (MeasurementPoint, MeasurementType,
                                     QualityFlag)
from .models import (HuayunAlarm, HuayunAlarmLevel, HuayunFeederSection,
                     HuayunSwitchDevice, HuayunTransformerDistrict)

logger = logging.getLogger(__name__)

# 华云告警等级 → 标准严重程度
_ALARM_LEVEL_MAP: dict[HuayunAlarmLevel, EventSeverity] = {
    HuayunAlarmLevel.LEVEL_1: EventSeverity.CRITICAL,
    HuayunAlarmLevel.LEVEL_2: EventSeverity.ALARM,
    HuayunAlarmLevel.LEVEL_3: EventSeverity.WARNING,
    HuayunAlarmLevel.LEVEL_4: EventSeverity.INFO,
}


def huayun_alarm_to_exchange(alarm: HuayunAlarm) -> AlarmExchange:
    """将华云告警转换为标准告警格式"""
    return AlarmExchange(
        source_system="huayun",
        source_alarm_id=alarm.alarm_id,
        timestamp=alarm.alarm_time,
        severity=_ALARM_LEVEL_MAP.get(alarm.alarm_level, EventSeverity.WARNING),
        category=EventCategory.EQUIPMENT,
        title=f"{alarm.substation_name} {alarm.device_name} {alarm.alarm_type}",
        description=alarm.description,
        equipment_name=alarm.device_name,
        substation_name=alarm.substation_name,
        measurement_value=alarm.value,
        threshold_value=alarm.threshold,
        acknowledged=alarm.acknowledged,
        cleared=alarm.cleared,
        cleared_at=alarm.cleared_time,
        metadata={
            "alarm_level": alarm.alarm_level.value,
            "feeder_name": alarm.feeder_name,
            "device_id": alarm.device_id,
        },
    )


def huayun_switch_to_breaker(device: HuayunSwitchDevice) -> Breaker:
    """将华云开关设备转换为 CIM Breaker"""
    return Breaker(
        mRID=device.device_id,
        name=device.device_name,
        normal_open=device.is_normally_open,
        open=(device.current_state == 0),
        description=f"华云 {device.device_type}",
    )


def huayun_feeder_to_acline(section: HuayunFeederSection) -> ACLineSegment:
    """将华云馈线分段转换为 CIM ACLineSegment"""
    return ACLineSegment(
        mRID=section.section_id,
        name=section.feeder_name,
        length_km=section.length_m / 1000.0,
        rated_current_a=section.rated_current_a,
        description=f"馈线 {section.feeder_id} 分段",
    )


def huayun_district_to_transformer(
    district: HuayunTransformerDistrict,
) -> PowerTransformer:
    """将华云配变台区转换为 CIM PowerTransformer"""
    return PowerTransformer(
        mRID=district.district_id,
        name=district.transformer_name,
        rated_s_mva=district.rated_capacity_kva / 1000.0,
        description=f"台区 用户数={district.user_count}",
    )
