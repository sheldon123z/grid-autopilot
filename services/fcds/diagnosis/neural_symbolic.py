"""
神经-符号推理器

结合神经网络的模式识别能力和符号推理的可解释性。
"""

import logging
from datetime import datetime
from enum import Enum
from typing import Any, Dict, List, Optional

from pydantic import BaseModel, Field

logger = logging.getLogger(__name__)


class EvidenceType(str, Enum):
    """证据类型"""

    MEASUREMENT = "measurement"  # 测量数据
    ALARM = "alarm"  # 告警信息
    TOPOLOGY = "topology"  # 拓扑关系
    HISTORICAL = "historical"  # 历史模式
    EXPERT_RULE = "expert_rule"  # 专家规则


class ConfidenceLevel(str, Enum):
    """置信水平"""

    VERY_HIGH = "very_high"  # >= 0.9
    HIGH = "high"  # >= 0.75
    MEDIUM = "medium"  # >= 0.5
    LOW = "low"  # >= 0.3
    VERY_LOW = "very_low"  # < 0.3


class NeuralEvidence(BaseModel):
    """神经网络证据"""

    evidence_type: EvidenceType
    source: str = Field(description="证据来源")
    content: Dict[str, Any] = Field(description="证据内容")
    confidence: float = Field(ge=0.0, le=1.0, description="置信度")
    timestamp: datetime = Field(default_factory=datetime.now)
    neural_features: Optional[Dict[str, float]] = Field(
        None, description="神经网络提取的特征"
    )


class SymbolicRule(BaseModel):
    """符号规则基类"""

    rule_id: str
    rule_name: str
    description: str
    priority: int = Field(default=0, description="优先级")
    conditions: List[str] = Field(default_factory=list, description="前提条件")
    conclusion: str = Field(description="结论")
    confidence_boost: float = Field(
        default=0.1, ge=0.0, le=1.0, description="置信度提升"
    )

    def evaluate(self, evidence: List[NeuralEvidence]) -> bool:
        """评估规则是否满足"""
        raise NotImplementedError

    def get_explanation(self) -> str:
        """获取规则解释"""
        return f"{self.rule_name}: {self.description}"


class ShortCircuitRule(SymbolicRule):
    """短路故障规则"""

    def __init__(self):
        super().__init__(
            rule_id="SC001",
            rule_name="短路故障识别规则",
            description="当检测到过流、电压骤降和保护动作时，判定为短路故障",
            priority=10,
            conditions=["overcurrent", "voltage_sag", "protection_trip"],
            conclusion="short_circuit",
            confidence_boost=0.2
        )

    def evaluate(self, evidence: List[NeuralEvidence]) -> bool:
        """评估规则"""
        evidence_contents = [
            item for ev in evidence for item in ev.content.get("indicators", [])
        ]

        # 检查是否满足所有条件
        matched = sum(1 for cond in self.conditions if cond in evidence_contents)
        return matched >= len(self.conditions) - 1  # 允许缺少一个条件


class GroundFaultRule(SymbolicRule):
    """接地故障规则"""

    def __init__(self):
        super().__init__(
            rule_id="GF001",
            rule_name="接地故障识别规则",
            description="当检测到零序电流和接地保护动作时，判定为接地故障",
            priority=10,
            conditions=["zero_sequence_current", "ground_relay"],
            conclusion="ground_fault",
            confidence_boost=0.25
        )

    def evaluate(self, evidence: List[NeuralEvidence]) -> bool:
        evidence_contents = [
            item for ev in evidence for item in ev.content.get("indicators", [])
        ]
        matched = sum(1 for cond in self.conditions if cond in evidence_contents)
        return matched >= 1  # 至少满足一个条件


class OverloadRule(SymbolicRule):
    """过载规则"""

    def __init__(self):
        super().__init__(
            rule_id="OL001",
            rule_name="过载识别规则",
            description="当电流持续超过额定值但无突变时，判定为过载",
            priority=5,
            conditions=["high_current", "temperature_rise", "no_sudden_change"],
            conclusion="overload",
            confidence_boost=0.15
        )

    def evaluate(self, evidence: List[NeuralEvidence]) -> bool:
        evidence_contents = [
            item for ev in evidence for item in ev.content.get("indicators", [])
        ]
        # 必须有高电流和无突变
        has_high_current = "high_current" in evidence_contents
        no_sudden = "no_sudden_change" in evidence_contents
        return has_high_current and no_sudden


class ReasoningStep(BaseModel):
    """推理步骤"""

    step_number: int
    action: str = Field(description="推理动作")
    input_evidence: List[str] = Field(description="输入证据")
    applied_rules: List[str] = Field(default_factory=list, description="应用的规则")
    output: str = Field(description="输出结果")
    confidence: float = Field(ge=0.0, le=1.0)


class ReasoningChain(BaseModel):
    """推理链"""

    steps: List[ReasoningStep] = Field(default_factory=list)
    final_conclusion: str
    overall_confidence: float = Field(ge=0.0, le=1.0)
    explanation: str


class NeuralSymbolicReasoner:
    """神经-符号推理器"""

    def __init__(
        self,
        neural_weight: float = 0.6,
        symbolic_weight: float = 0.4
    ):
        self.neural_weight = neural_weight
        self.symbolic_weight = symbolic_weight
        self.rules: List[SymbolicRule] = []
        self._initialize_rules()

    def _initialize_rules(self):
        """初始化符号规则库"""
        self.rules = [
            ShortCircuitRule(),
            GroundFaultRule(),
            OverloadRule()
        ]
        logger.info(f"Initialized {len(self.rules)} symbolic rules")

    def reason(
        self,
        neural_evidence: List[NeuralEvidence],
        fault_type: str,
        neural_confidence: float
    ) -> ReasoningChain:
        """
        执行神经-符号推理

        Args:
            neural_evidence: 神经网络提供的证据
            fault_type: 神经网络预测的故障类型
            neural_confidence: 神经网络的置信度

        Returns:
            推理链
        """
        logger.info(
            f"Starting neural-symbolic reasoning for {fault_type} "
            f"(neural confidence: {neural_confidence:.2f})"
        )

        reasoning_steps = []

        # 步骤1: 神经网络初步判断
        reasoning_steps.append(
            ReasoningStep(
                step_number=1,
                action="神经网络模式识别",
                input_evidence=[ev.source for ev in neural_evidence],
                output=f"初步判定为{fault_type}",
                confidence=neural_confidence
            )
        )

        # 步骤2: 符号规则验证
        applicable_rules = self._find_applicable_rules(neural_evidence, fault_type)
        reasoning_steps.append(
            ReasoningStep(
                step_number=2,
                action="符号规则匹配",
                input_evidence=[ev.source for ev in neural_evidence],
                applied_rules=[rule.rule_id for rule in applicable_rules],
                output=f"匹配到{len(applicable_rules)}条规则",
                confidence=1.0 if applicable_rules else 0.5
            )
        )

        # 步骤3: 置信度融合
        symbolic_confidence = self._calculate_symbolic_confidence(applicable_rules)
        fused_confidence = (
            self.neural_weight * neural_confidence +
            self.symbolic_weight * symbolic_confidence
        )

        reasoning_steps.append(
            ReasoningStep(
                step_number=3,
                action="神经-符号融合",
                input_evidence=["neural_output", "symbolic_rules"],
                output=f"融合置信度: {fused_confidence:.2f}",
                confidence=fused_confidence
            )
        )

        # 步骤4: 生成解释
        explanation = self._generate_explanation(
            fault_type, neural_evidence, applicable_rules, fused_confidence
        )

        reasoning_steps.append(
            ReasoningStep(
                step_number=4,
                action="生成可解释性说明",
                input_evidence=["reasoning_chain"],
                output="诊断解释已生成",
                confidence=fused_confidence
            )
        )

        # 构建推理链
        chain = ReasoningChain(
            steps=reasoning_steps,
            final_conclusion=fault_type,
            overall_confidence=fused_confidence,
            explanation=explanation
        )

        logger.info(
            f"Reasoning complete: {fault_type} "
            f"(fused confidence: {fused_confidence:.2f})"
        )

        return chain

    def _find_applicable_rules(
        self,
        evidence: List[NeuralEvidence],
        fault_type: str
    ) -> List[SymbolicRule]:
        """查找适用的符号规则"""
        applicable = []

        for rule in self.rules:
            # 检查规则结论是否匹配故障类型
            if rule.conclusion == fault_type:
                # 评估规则前提条件
                if rule.evaluate(evidence):
                    applicable.append(rule)

        # 按优先级排序
        applicable.sort(key=lambda x: x.priority, reverse=True)
        return applicable

    def _calculate_symbolic_confidence(
        self, rules: List[SymbolicRule]
    ) -> float:
        """计算符号推理置信度"""
        if not rules:
            return 0.5  # 无规则支持时的基础置信度

        # 综合考虑所有匹配规则的置信度提升
        base_confidence = 0.5
        for rule in rules:
            base_confidence += rule.confidence_boost
            base_confidence = min(base_confidence, 1.0)

        return base_confidence

    def _generate_explanation(
        self,
        fault_type: str,
        evidence: List[NeuralEvidence],
        rules: List[SymbolicRule],
        confidence: float
    ) -> str:
        """生成诊断解释"""

        # 置信水平
        if confidence >= 0.9:
            conf_level = "非常确信"
        elif confidence >= 0.75:
            conf_level = "较为确信"
        elif confidence >= 0.5:
            conf_level = "基本判定"
        else:
            conf_level = "初步推测"

        explanation_parts = [
            f"诊断结论: {conf_level}故障类型为{fault_type}（置信度: {confidence:.1%}）",
            "",
            "诊断依据:"
        ]

        # 添加神经网络证据
        explanation_parts.append("1. 神经网络模式识别:")
        for i, ev in enumerate(evidence[:3], 1):  # 最多显示3条
            indicators = ev.content.get("indicators", [])
            if indicators:
                explanation_parts.append(
                    f"   - {ev.source}: 检测到{', '.join(indicators[:3])}"
                )

        # 添加符号规则
        if rules:
            explanation_parts.append("")
            explanation_parts.append("2. 符号规则验证:")
            for rule in rules[:3]:  # 最多显示3条
                explanation_parts.append(f"   - {rule.get_explanation()}")

        # 添加置信度分析
        explanation_parts.append("")
        explanation_parts.append("3. 置信度分析:")
        explanation_parts.append(
            f"   - 神经网络贡献: {self.neural_weight * 100:.0f}%"
        )
        explanation_parts.append(
            f"   - 符号规则贡献: {self.symbolic_weight * 100:.0f}%"
        )

        return "\n".join(explanation_parts)

    def add_rule(self, rule: SymbolicRule):
        """添加新规则"""
        self.rules.append(rule)
        self.rules.sort(key=lambda x: x.priority, reverse=True)
        logger.info(f"Added rule: {rule.rule_id}")

    def get_confidence_level(self, confidence: float) -> ConfidenceLevel:
        """获取置信水平"""
        if confidence >= 0.9:
            return ConfidenceLevel.VERY_HIGH
        elif confidence >= 0.75:
            return ConfidenceLevel.HIGH
        elif confidence >= 0.5:
            return ConfidenceLevel.MEDIUM
        elif confidence >= 0.3:
            return ConfidenceLevel.LOW
        else:
            return ConfidenceLevel.VERY_LOW
