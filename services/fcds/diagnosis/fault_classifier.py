"""
故障分类器

基于电气特征和告警信息进行故障类型分类。
"""

import logging
from enum import Enum
from typing import Dict, List, Optional
from pydantic import BaseModel, Field
from datetime import datetime
import random

logger = logging.getLogger(__name__)


class FaultType(str, Enum):
    """故障类型枚举"""

    SHORT_CIRCUIT = "short_circuit"  # 短路故障
    GROUND_FAULT = "ground_fault"  # 接地故障
    OVERLOAD = "overload"  # 过载
    UNDERVOLTAGE = "undervoltage"  # 欠压
    OVERVOLTAGE = "overvoltage"  # 过压
    PHASE_IMBALANCE = "phase_imbalance"  # 三相不平衡
    HARMONIC_DISTORTION = "harmonic_distortion"  # 谐波畸变
    FREQUENCY_DEVIATION = "frequency_deviation"  # 频率偏移
    INSULATION_FAULT = "insulation_fault"  # 绝缘故障
    EQUIPMENT_FAILURE = "equipment_failure"  # 设备故障
    PROTECTION_MISOPERATION = "protection_misoperation"  # 保护误动
    UNKNOWN = "unknown"  # 未知故障


class FaultSeverity(str, Enum):
    """故障严重程度"""

    CRITICAL = "critical"  # 严重故障
    HIGH = "high"  # 高级故障
    MEDIUM = "medium"  # 中级故障
    LOW = "low"  # 低级故障


class ElectricalFeatures(BaseModel):
    """电气特征"""

    voltage_a: Optional[float] = Field(None, description="A相电压（kV）")
    voltage_b: Optional[float] = Field(None, description="B相电压（kV）")
    voltage_c: Optional[float] = Field(None, description="C相电压（kV）")
    current_a: Optional[float] = Field(None, description="A相电流（A）")
    current_b: Optional[float] = Field(None, description="B相电流（A）")
    current_c: Optional[float] = Field(None, description="C相电流（A）")
    frequency: Optional[float] = Field(None, description="频率（Hz）")
    active_power: Optional[float] = Field(None, description="有功功率（MW）")
    reactive_power: Optional[float] = Field(None, description="无功功率（MVar）")
    power_factor: Optional[float] = Field(None, description="功率因数")
    thd: Optional[float] = Field(None, description="总谐波畸变率（%）")


class AlarmInfo(BaseModel):
    """告警信息"""

    alarm_id: str
    device_id: str
    alarm_type: str
    severity: str
    message: str
    timestamp: datetime


class FaultClassification(BaseModel):
    """故障分类结果"""

    fault_type: FaultType
    confidence: float = Field(ge=0.0, le=1.0)
    severity: FaultSeverity
    contributing_factors: List[str] = Field(default_factory=list)
    timestamp: datetime = Field(default_factory=datetime.now)


class FaultClassifier:
    """故障分类器基类"""

    def classify(
        self,
        electrical_features: ElectricalFeatures,
        alarms: List[AlarmInfo],
        historical_context: Optional[Dict] = None
    ) -> List[FaultClassification]:
        """
        对故障进行分类

        Args:
            electrical_features: 电气特征
            alarms: 告警列表
            historical_context: 历史上下文

        Returns:
            故障分类结果列表（按置信度降序排列）
        """
        raise NotImplementedError


class MockFaultClassifier(FaultClassifier):
    """模拟故障分类器"""

    def __init__(self, confidence_threshold: float = 0.75):
        self.confidence_threshold = confidence_threshold
        self._initialize_rules()

    def _initialize_rules(self):
        """初始化诊断规则"""
        self.rules = {
            "short_circuit": {
                "indicators": ["overcurrent", "voltage_sag", "protection_trip"],
                "severity": FaultSeverity.CRITICAL
            },
            "ground_fault": {
                "indicators": ["zero_sequence_current", "ground_relay", "insulation_drop"],
                "severity": FaultSeverity.HIGH
            },
            "overload": {
                "indicators": ["high_current", "temperature_rise", "no_sudden_change"],
                "severity": FaultSeverity.MEDIUM
            },
            "undervoltage": {
                "indicators": ["voltage_drop", "low_voltage_alarm", "power_quality"],
                "severity": FaultSeverity.MEDIUM
            },
            "overvoltage": {
                "indicators": ["voltage_spike", "surge_protection", "lightning"],
                "severity": FaultSeverity.HIGH
            }
        }

    def classify(
        self,
        electrical_features: ElectricalFeatures,
        alarms: List[AlarmInfo],
        historical_context: Optional[Dict] = None
    ) -> List[FaultClassification]:
        """分类故障"""

        logger.info(f"Classifying fault with {len(alarms)} alarms")

        classifications = []

        # 分析电气特征
        feature_indicators = self._analyze_electrical_features(electrical_features)

        # 分析告警模式
        alarm_indicators = self._analyze_alarms(alarms)

        # 结合所有指标
        all_indicators = feature_indicators + alarm_indicators

        # 匹配故障类型
        for fault_key, rule in self.rules.items():
            matched_indicators = [
                ind for ind in all_indicators if ind in rule["indicators"]
            ]

            if matched_indicators:
                # 计算置信度
                confidence = len(matched_indicators) / len(rule["indicators"])
                confidence = min(confidence * 1.2, 1.0)  # 允许超过100%的匹配

                if confidence >= self.confidence_threshold * 0.5:  # 降低阈值以包含更多候选
                    classifications.append(
                        FaultClassification(
                            fault_type=FaultType(fault_key),
                            confidence=confidence,
                            severity=rule["severity"],
                            contributing_factors=matched_indicators
                        )
                    )

        # 如果没有明确分类，返回未知类型
        if not classifications:
            classifications.append(
                FaultClassification(
                    fault_type=FaultType.UNKNOWN,
                    confidence=0.5,
                    severity=FaultSeverity.MEDIUM,
                    contributing_factors=["insufficient_evidence"]
                )
            )

        # 按置信度降序排序
        classifications.sort(key=lambda x: x.confidence, reverse=True)

        logger.info(
            f"Classification complete: {classifications[0].fault_type.value} "
            f"(confidence: {classifications[0].confidence:.2f})"
        )

        return classifications

    def _analyze_electrical_features(
        self, features: ElectricalFeatures
    ) -> List[str]:
        """分析电气特征"""
        indicators = []

        # 电压分析
        voltages = [features.voltage_a, features.voltage_b, features.voltage_c]
        voltages = [v for v in voltages if v is not None]

        if voltages:
            avg_voltage = sum(voltages) / len(voltages)
            if avg_voltage < 0.85 * 110:  # 假设额定电压110kV
                indicators.append("voltage_drop")
                indicators.append("low_voltage_alarm")
            elif avg_voltage > 1.1 * 110:
                indicators.append("voltage_spike")

            # 检查电压不平衡
            if len(voltages) == 3:
                max_dev = max(abs(v - avg_voltage) for v in voltages)
                if max_dev > 0.05 * avg_voltage:
                    indicators.append("voltage_imbalance")

        # 电流分析
        currents = [features.current_a, features.current_b, features.current_c]
        currents = [c for c in currents if c is not None]

        if currents:
            max_current = max(currents)
            if max_current > 1000:  # 假设阈值
                indicators.append("high_current")
                indicators.append("overcurrent")

            # 检查电流不平衡
            avg_current = sum(currents) / len(currents)
            if len(currents) == 3:
                max_dev = max(abs(c - avg_current) for c in currents)
                if max_dev > 0.15 * avg_current:
                    indicators.append("current_imbalance")

        # 频率分析
        if features.frequency is not None:
            if abs(features.frequency - 50.0) > 0.5:  # 偏差超过0.5Hz
                indicators.append("frequency_deviation")

        # THD分析
        if features.thd is not None and features.thd > 5.0:
            indicators.append("harmonic_distortion")

        # 功率因数分析
        if features.power_factor is not None and features.power_factor < 0.85:
            indicators.append("poor_power_factor")

        return indicators

    def _analyze_alarms(self, alarms: List[AlarmInfo]) -> List[str]:
        """分析告警模式"""
        indicators = []

        alarm_types = [alarm.alarm_type.lower() for alarm in alarms]

        # 保护动作告警
        if any("trip" in t or "protection" in t for t in alarm_types):
            indicators.append("protection_trip")

        # 过流告警
        if any("overcurrent" in t or "current" in t for t in alarm_types):
            indicators.append("overcurrent")

        # 接地告警
        if any("ground" in t or "earth" in t for t in alarm_types):
            indicators.append("ground_relay")
            indicators.append("zero_sequence_current")

        # 温度告警
        if any("temperature" in t or "thermal" in t for t in alarm_types):
            indicators.append("temperature_rise")

        # 电压告警
        if any("voltage" in t for t in alarm_types):
            if any("low" in t or "under" in t for t in alarm_types):
                indicators.append("voltage_sag")
            if any("high" in t or "over" in t for t in alarm_types):
                indicators.append("surge_protection")

        # 绝缘告警
        if any("insulation" in t or "insulator" in t for t in alarm_types):
            indicators.append("insulation_drop")

        # 检查告警数量
        if len(alarms) == 0:
            indicators.append("no_sudden_change")
        elif len(alarms) >= 5:
            indicators.append("multiple_alarms")
            indicators.append("cascading_fault")

        return indicators

    def get_confidence_scores(
        self,
        electrical_features: ElectricalFeatures,
        alarms: List[AlarmInfo]
    ) -> Dict[FaultType, float]:
        """获取所有故障类型的置信度评分"""

        classifications = self.classify(electrical_features, alarms)

        scores = {ft: 0.0 for ft in FaultType}
        for cls in classifications:
            scores[cls.fault_type] = cls.confidence

        return scores
