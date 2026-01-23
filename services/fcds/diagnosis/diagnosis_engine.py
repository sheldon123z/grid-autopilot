"""
故障诊断引擎

协调故障分类、定位和神经-符号推理的核心引擎。
"""

import logging
from datetime import datetime
from enum import Enum
from typing import Dict, List, Optional

from pydantic import BaseModel, Field

try:
    from .fault_classifier import (
        AlarmInfo,
        ElectricalFeatures,
        FaultClassification,
        FaultClassifier,
        FaultSeverity,
        FaultType,
        MockFaultClassifier,
    )
    from .fault_locator import (
        FaultLocation,
        FaultLocator,
        MeasurementData,
        MockFaultLocator,
        TopologyInfo,
    )
    from .neural_symbolic import (
        EvidenceType,
        NeuralEvidence,
        NeuralSymbolicReasoner,
        ReasoningChain,
    )
except ImportError:  # pragma: no cover - fallback for direct module imports
    from fault_classifier import (  # type: ignore
        AlarmInfo,
        ElectricalFeatures,
        FaultClassification,
        FaultClassifier,
        FaultSeverity,
        FaultType,
        MockFaultClassifier,
    )
    from fault_locator import (  # type: ignore
        FaultLocation,
        FaultLocator,
        MeasurementData,
        MockFaultLocator,
        TopologyInfo,
    )
    from neural_symbolic import (  # type: ignore
        EvidenceType,
        NeuralEvidence,
        NeuralSymbolicReasoner,
        ReasoningChain,
    )

logger = logging.getLogger(__name__)


class DiagnosisStatus(str, Enum):
    """诊断状态"""

    PENDING = "pending"  # 待诊断
    IN_PROGRESS = "in_progress"  # 诊断中
    COMPLETED = "completed"  # 已完成
    FAILED = "failed"  # 诊断失败


class DiagnosisRequest(BaseModel):
    """诊断请求"""

    request_id: str = Field(description="请求ID")
    event_id: str = Field(description="事件ID")
    electrical_features: ElectricalFeatures = Field(description="电气特征")
    alarms: List[AlarmInfo] = Field(default_factory=list, description="告警列表")
    measurements: List[MeasurementData] = Field(
        default_factory=list, description="测量数据"
    )
    topology: Dict[str, TopologyInfo] = Field(
        default_factory=dict, description="拓扑信息"
    )
    historical_context: Optional[Dict] = Field(None, description="历史上下文")
    timestamp: datetime = Field(default_factory=datetime.now)


class DiagnosisResult(BaseModel):
    """诊断结果"""

    request_id: str
    event_id: str
    status: DiagnosisStatus

    # 分类结果
    fault_classifications: List[FaultClassification] = Field(default_factory=list)
    primary_fault_type: Optional[FaultType] = None
    fault_severity: Optional[FaultSeverity] = None

    # 定位结果
    fault_locations: List[FaultLocation] = Field(default_factory=list)
    primary_location: Optional[FaultLocation] = None

    # 推理结果
    reasoning_chain: Optional[ReasoningChain] = None
    explanation: str = Field(default="")

    # 置信度
    overall_confidence: float = Field(ge=0.0, le=1.0)

    # 附加信息
    diagnosis_time_ms: float = Field(description="诊断耗时（毫秒）")
    timestamp: datetime = Field(default_factory=datetime.now)

    # 建议措施
    recommended_actions: List[str] = Field(default_factory=list)


class DiagnosisHistory(BaseModel):
    """诊断历史记录"""

    event_id: str
    fault_type: FaultType
    location: str
    confidence: float
    timestamp: datetime
    outcome: str = Field(description="实际结果/验证结果")


class DiagnosisEngine:
    """故障诊断引擎"""

    def __init__(
        self,
        classifier: Optional[FaultClassifier] = None,
        locator: Optional[FaultLocator] = None,
        reasoner: Optional[NeuralSymbolicReasoner] = None,
        confidence_threshold: float = 0.75
    ):
        self.classifier = classifier or MockFaultClassifier(confidence_threshold)
        self.locator = locator or MockFaultLocator()
        self.reasoner = reasoner or NeuralSymbolicReasoner()
        self.confidence_threshold = confidence_threshold

        # 诊断历史（简单的内存存储，生产环境应使用数据库）
        self.history: List[DiagnosisHistory] = []

        logger.info("Diagnosis engine initialized")

    def diagnose(self, request: DiagnosisRequest) -> DiagnosisResult:
        """
        执行完整的故障诊断流程

        Args:
            request: 诊断请求

        Returns:
            诊断结果
        """
        start_time = datetime.now()

        logger.info(f"Starting diagnosis for event {request.event_id}")

        try:
            # 步骤1: 故障分类
            classifications = self.classifier.classify(
                request.electrical_features,
                request.alarms,
                request.historical_context
            )

            if not classifications:
                return self._create_failed_result(
                    request, "故障分类失败", start_time
                )

            primary_classification = classifications[0]

            logger.info(
                f"Classification: {primary_classification.fault_type.value} "
                f"(confidence: {primary_classification.confidence:.2f})"
            )

            # 步骤2: 故障定位
            alarm_devices = [alarm.device_id for alarm in request.alarms]
            locations = self.locator.locate(
                primary_classification.fault_type.value,
                request.measurements,
                request.topology,
                alarm_devices
            )

            primary_location = locations[0] if locations else None

            if primary_location:
                logger.info(
                    f"Location: {primary_location.device_id} "
                    f"(probability: {primary_location.probability:.2f})"
                )

            # 步骤3: 构建神经证据
            neural_evidence = self._build_neural_evidence(
                request, primary_classification
            )

            # 步骤4: 神经-符号推理
            reasoning_chain = self.reasoner.reason(
                neural_evidence,
                primary_classification.fault_type.value,
                primary_classification.confidence
            )

            # 步骤5: 生成诊断解释
            explanation = self._generate_comprehensive_explanation(
                primary_classification,
                primary_location,
                reasoning_chain
            )

            # 步骤6: 生成建议措施
            recommended_actions = self._generate_recommendations(
                primary_classification,
                primary_location
            )

            # 计算总体置信度
            overall_confidence = reasoning_chain.overall_confidence

            # 计算诊断耗时
            diagnosis_time = (datetime.now() - start_time).total_seconds() * 1000

            # 构建诊断结果
            result = DiagnosisResult(
                request_id=request.request_id,
                event_id=request.event_id,
                status=DiagnosisStatus.COMPLETED,
                fault_classifications=classifications,
                primary_fault_type=primary_classification.fault_type,
                fault_severity=primary_classification.severity,
                fault_locations=locations,
                primary_location=primary_location,
                reasoning_chain=reasoning_chain,
                explanation=explanation,
                overall_confidence=overall_confidence,
                diagnosis_time_ms=diagnosis_time,
                recommended_actions=recommended_actions
            )

            # 记录到历史
            self._add_to_history(result)

            logger.info(
                f"Diagnosis completed for event {request.event_id} "
                f"in {diagnosis_time:.0f}ms"
            )

            return result

        except Exception as e:
            logger.error(f"Diagnosis failed: {str(e)}", exc_info=True)
            return self._create_failed_result(
                request, f"诊断过程异常: {str(e)}", start_time
            )

    def _build_neural_evidence(
        self,
        request: DiagnosisRequest,
        classification: FaultClassification
    ) -> List[NeuralEvidence]:
        """构建神经证据"""

        evidence = []

        # 电气测量证据
        evidence.append(
            NeuralEvidence(
                evidence_type=EvidenceType.MEASUREMENT,
                source="electrical_measurements",
                content={
                    "features": request.electrical_features.model_dump(exclude_none=True),
                    "indicators": classification.contributing_factors
                },
                confidence=0.85
            )
        )

        # 告警证据
        if request.alarms:
            evidence.append(
                NeuralEvidence(
                    evidence_type=EvidenceType.ALARM,
                    source="alarm_system",
                    content={
                        "alarm_count": len(request.alarms),
                        "alarm_types": [a.alarm_type for a in request.alarms],
                        "indicators": classification.contributing_factors
                    },
                    confidence=0.9
                )
            )

        # 拓扑证据
        if request.topology:
            evidence.append(
                NeuralEvidence(
                    evidence_type=EvidenceType.TOPOLOGY,
                    source="topology_analysis",
                    content={
                        "device_count": len(request.topology),
                        "indicators": []
                    },
                    confidence=0.7
                )
            )

        # 历史证据
        if request.historical_context:
            evidence.append(
                NeuralEvidence(
                    evidence_type=EvidenceType.HISTORICAL,
                    source="historical_patterns",
                    content=request.historical_context,
                    confidence=0.75
                )
            )

        return evidence

    def _generate_comprehensive_explanation(
        self,
        classification: FaultClassification,
        location: Optional[FaultLocation],
        reasoning: ReasoningChain
    ) -> str:
        """生成综合诊断解释"""

        parts = [
            "=" * 60,
            "故障诊断报告",
            "=" * 60,
            "",
            f"诊断时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}",
            "",
            "一、故障类型诊断",
            f"故障类型: {classification.fault_type.value}",
            f"严重程度: {classification.severity.value}",
            f"置信度: {classification.confidence:.1%}",
            ""
        ]

        if location:
            parts.extend([
                "二、故障定位",
                f"故障设备: {location.device_name or location.device_id}",
                f"设备类型: {location.device_type or '未知'}",
                f"所属变电站: {location.substation or '未知'}",
                f"电压等级: {location.voltage_level or '未知'}kV",
                f"定位概率: {location.probability:.1%}",
                ""
            ])

        parts.extend([
            "三、推理过程",
            reasoning.explanation,
            "",
            "四、诊断结论",
            reasoning.final_conclusion,
            f"总体置信度: {reasoning.overall_confidence:.1%}",
            ""
        ])

        return "\n".join(parts)

    def _generate_recommendations(
        self,
        classification: FaultClassification,
        location: Optional[FaultLocation]
    ) -> List[str]:
        """生成建议措施"""

        recommendations = []

        # 基于故障类型的建议
        fault_actions = {
            FaultType.SHORT_CIRCUIT: [
                "立即隔离故障区段",
                "检查保护装置动作情况",
                "派遣现场人员进行设备检查",
                "分析故障录波数据"
            ],
            FaultType.GROUND_FAULT: [
                "确认接地点位置",
                "检查接地保护装置",
                "测量绝缘电阻",
                "安排消缺处理"
            ],
            FaultType.OVERLOAD: [
                "调整负荷分配",
                "检查设备温升情况",
                "评估设备容量是否满足需求",
                "制定负荷转移方案"
            ],
            FaultType.UNDERVOLTAGE: [
                "检查电源侧电压",
                "调整无功补偿装置",
                "评估电压质量",
                "必要时进行负荷限制"
            ],
            FaultType.EQUIPMENT_FAILURE: [
                "安排设备巡视",
                "调取设备历史运行数据",
                "评估设备健康状态",
                "制定备用方案"
            ]
        }

        recommendations.extend(
            fault_actions.get(classification.fault_type, [
                "进行详细的现场检查",
                "收集更多诊断数据",
                "咨询专家意见"
            ])
        )

        # 基于严重程度的建议
        if classification.severity == FaultSeverity.CRITICAL:
            recommendations.insert(0, "【紧急】立即启动应急预案")
        elif classification.severity == FaultSeverity.HIGH:
            recommendations.insert(0, "【重要】优先处理，限时完成")

        # 基于置信度的建议
        if classification.confidence < self.confidence_threshold:
            recommendations.append("建议: 诊断置信度较低，需要人工确认")

        return recommendations[:5]  # 返回最多5条建议

    def _create_failed_result(
        self,
        request: DiagnosisRequest,
        error_message: str,
        start_time: datetime
    ) -> DiagnosisResult:
        """创建失败的诊断结果"""

        diagnosis_time = (datetime.now() - start_time).total_seconds() * 1000

        return DiagnosisResult(
            request_id=request.request_id,
            event_id=request.event_id,
            status=DiagnosisStatus.FAILED,
            explanation=f"诊断失败: {error_message}",
            overall_confidence=0.0,
            diagnosis_time_ms=diagnosis_time,
            recommended_actions=["人工介入诊断", "检查输入数据完整性"]
        )

    def _add_to_history(self, result: DiagnosisResult):
        """添加到诊断历史"""

        if result.status == DiagnosisStatus.COMPLETED and result.primary_fault_type:
            history_entry = DiagnosisHistory(
                event_id=result.event_id,
                fault_type=result.primary_fault_type,
                location=result.primary_location.device_id if result.primary_location else "unknown",
                confidence=result.overall_confidence,
                timestamp=result.timestamp,
                outcome="pending_verification"
            )

            self.history.append(history_entry)

            # 保持历史记录在合理范围内
            if len(self.history) > 1000:
                self.history = self.history[-1000:]

    def get_similar_historical_cases(
        self,
        fault_type: FaultType,
        location: Optional[str] = None,
        limit: int = 5
    ) -> List[DiagnosisHistory]:
        """获取相似的历史案例"""

        similar_cases = [
            h for h in self.history
            if h.fault_type == fault_type
        ]

        if location:
            similar_cases = [
                h for h in similar_cases
                if h.location == location
            ]

        # 按时间降序排序
        similar_cases.sort(key=lambda x: x.timestamp, reverse=True)

        return similar_cases[:limit]

    def update_historical_outcome(
        self,
        event_id: str,
        actual_outcome: str
    ):
        """更新历史记录的实际结果"""

        for history in self.history:
            if history.event_id == event_id:
                history.outcome = actual_outcome
                logger.info(f"Updated outcome for event {event_id}: {actual_outcome}")
                break

    def get_statistics(self) -> Dict:
        """获取诊断统计信息"""

        if not self.history:
            return {
                "total_diagnoses": 0,
                "fault_type_distribution": {},
                "average_confidence": 0.0
            }

        fault_type_counts = {}
        total_confidence = 0.0

        for history in self.history:
            fault_type = history.fault_type.value
            fault_type_counts[fault_type] = fault_type_counts.get(fault_type, 0) + 1
            total_confidence += history.confidence

        return {
            "total_diagnoses": len(self.history),
            "fault_type_distribution": fault_type_counts,
            "average_confidence": total_confidence / len(self.history)
        }
