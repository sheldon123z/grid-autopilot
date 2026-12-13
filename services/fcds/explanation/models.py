"""
FCDS Explanation Service Data Models

定义解释服务的数据模型。
"""

from datetime import datetime
from enum import Enum, StrEnum
from typing import Any, Optional

from pydantic import BaseModel, Field


class ExplanationType(StrEnum):
    """解释类型枚举"""

    SUMMARY = "summary"  # 决策摘要
    REASONING_CHAIN = "reasoning_chain"  # 推理链
    RISK_ANALYSIS = "risk_analysis"  # 风险分析
    COMPARISON = "comparison"  # 方案对比


class SeverityLevel(StrEnum):
    """严重程度级别"""

    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    CRITICAL = "critical"


class ReasoningStep(BaseModel):
    """推理步骤"""

    step_id: str = Field(description="步骤ID")
    step_number: int = Field(description="步骤序号", ge=1)
    description: str = Field(description="步骤描述")
    reasoning: str = Field(description="推理逻辑")
    confidence: float = Field(description="置信度", ge=0.0, le=1.0)
    inputs: dict[str, Any] = Field(default_factory=dict, description="输入数据")
    outputs: dict[str, Any] = Field(default_factory=dict, description="输出结果")
    dependencies: list[str] = Field(default_factory=list, description="依赖的步骤ID")
    timestamp: datetime = Field(default_factory=datetime.now, description="时间戳")


class RiskFactor(BaseModel):
    """风险因素"""

    factor_id: str = Field(description="因素ID")
    name: str = Field(description="因素名称")
    description: str = Field(description="因素描述")
    severity: SeverityLevel = Field(description="严重程度")
    probability: float = Field(description="发生概率", ge=0.0, le=1.0)
    impact: str = Field(description="影响描述")
    mitigation: str = Field(description="缓解措施")
    related_steps: list[str] = Field(default_factory=list, description="相关步骤ID")


class AlternativeOption(BaseModel):
    """备选方案"""

    option_id: str = Field(description="方案ID")
    name: str = Field(description="方案名称")
    description: str = Field(description="方案描述")
    pros: list[str] = Field(default_factory=list, description="优点列表")
    cons: list[str] = Field(default_factory=list, description="缺点列表")
    confidence_score: float = Field(description="置信度评分", ge=0.0, le=1.0)
    risk_score: float = Field(description="风险评分", ge=0.0, le=1.0)
    expected_outcome: dict[str, Any] = Field(default_factory=dict, description="预期结果")
    estimated_duration: float = Field(description="预计执行时间（秒）", ge=0.0)
    estimated_cost: float = Field(description="预计成本", ge=0.0)


class DecisionSummary(BaseModel):
    """决策摘要"""

    decision_id: str = Field(description="决策ID")
    decision_type: str = Field(description="决策类型")
    objective: str = Field(description="决策目标")
    rationale: str = Field(description="决策理由")
    key_factors: list[str] = Field(default_factory=list, description="关键因素")
    confidence: float = Field(description="整体置信度", ge=0.0, le=1.0)
    risk_level: SeverityLevel = Field(description="风险级别")
    expected_impact: str = Field(description="预期影响")
    timestamp: datetime = Field(default_factory=datetime.now, description="时间戳")


class ExplanationRequest(BaseModel):
    """解释请求"""

    decision_id: str = Field(description="决策ID")
    explanation_type: ExplanationType = Field(description="解释类型")
    decision_data: dict[str, Any] = Field(description="决策数据")
    context: dict[str, Any] = Field(default_factory=dict, description="上下文信息")
    detail_level: str = Field(
        default="normal", pattern="^(brief|normal|detailed)$", description="详细程度"
    )
    include_alternatives: bool = Field(default=False, description="是否包含备选方案")
    max_alternatives: int = Field(default=3, ge=1, le=10, description="最大备选方案数")


class ExplanationResponse(BaseModel):
    """解释响应"""

    decision_id: str = Field(description="决策ID")
    explanation_type: ExplanationType = Field(description="解释类型")
    summary: DecisionSummary | None = Field(default=None, description="决策摘要")
    reasoning_chain: list[ReasoningStep] = Field(default_factory=list, description="推理链")
    risk_factors: list[RiskFactor] = Field(default_factory=list, description="风险因素")
    alternatives: list[AlternativeOption] = Field(default_factory=list, description="备选方案")
    visualization_data: dict[str, Any] = Field(default_factory=dict, description="可视化数据")
    natural_language_explanation: str = Field(default="", description="自然语言解释")
    metadata: dict[str, Any] = Field(default_factory=dict, description="元数据")
    timestamp: datetime = Field(default_factory=datetime.now, description="生成时间")


class ReasoningChainRequest(BaseModel):
    """推理链请求"""

    decision_id: str = Field(description="决策ID")
    decision_data: dict[str, Any] = Field(description="决策数据")
    include_visualization: bool = Field(default=True, description="是否包含可视化数据")


class ReasoningChainResponse(BaseModel):
    """推理链响应"""

    decision_id: str = Field(description="决策ID")
    reasoning_chain: list[ReasoningStep] = Field(description="推理链")
    chain_graph: dict[str, Any] = Field(default_factory=dict, description="推理链图结构")
    summary: str = Field(description="推理链摘要")
    timestamp: datetime = Field(default_factory=datetime.now, description="时间戳")


class RiskAnalysisRequest(BaseModel):
    """风险分析请求"""

    decision_id: str = Field(description="决策ID")
    decision_data: dict[str, Any] = Field(description="决策数据")
    risk_threshold: float = Field(default=0.5, ge=0.0, le=1.0, description="风险阈值")


class RiskAnalysisResponse(BaseModel):
    """风险分析响应"""

    decision_id: str = Field(description="决策ID")
    overall_risk_score: float = Field(description="总体风险评分", ge=0.0, le=1.0)
    risk_level: SeverityLevel = Field(description="风险级别")
    risk_factors: list[RiskFactor] = Field(description="风险因素列表")
    mitigation_summary: str = Field(description="缓解措施摘要")
    recommendations: list[str] = Field(default_factory=list, description="建议列表")
    timestamp: datetime = Field(default_factory=datetime.now, description="时间戳")


class ComparisonRequest(BaseModel):
    """方案对比请求"""

    decision_id: str = Field(description="决策ID")
    primary_decision: dict[str, Any] = Field(description="主要决策数据")
    alternative_decisions: list[dict[str, Any]] = Field(
        default_factory=list, description="备选决策数据列表"
    )
    comparison_criteria: list[str] = Field(
        default_factory=lambda: ["confidence", "risk", "duration", "cost"],
        description="对比标准",
    )


class ComparisonResponse(BaseModel):
    """方案对比响应"""

    decision_id: str = Field(description="决策ID")
    primary_option: AlternativeOption = Field(description="主要方案")
    alternatives: list[AlternativeOption] = Field(description="备选方案列表")
    comparison_matrix: dict[str, Any] = Field(description="对比矩阵")
    recommendation: str = Field(description="推荐建议")
    ranking: list[str] = Field(description="方案排名（按option_id）")
    timestamp: datetime = Field(default_factory=datetime.now, description="时间戳")
