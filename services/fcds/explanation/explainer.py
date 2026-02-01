"""
FCDS Explanation Service - Decision Explainer

决策解释器，生成各种类型的解释。
"""

import logging
from datetime import datetime
from typing import Any, Optional

from .config import ExplanationConfig
from .models import (AlternativeOption, ComparisonRequest, ComparisonResponse,
                     DecisionSummary, ExplanationRequest, ExplanationResponse,
                     ExplanationType, ReasoningChainRequest,
                     ReasoningChainResponse, ReasoningStep,
                     RiskAnalysisRequest, RiskAnalysisResponse, RiskFactor,
                     SeverityLevel)
from .reasoning_chain import ReasoningChainBuilder

logger = logging.getLogger(__name__)


class DecisionExplainer:
    """决策解释器"""

    def __init__(self, config: ExplanationConfig):
        """
        初始化决策解释器

        Args:
            config: 解释配置
        """
        self.config = config
        logger.info("DecisionExplainer initialized")

    def explain(self, request: ExplanationRequest) -> ExplanationResponse:
        """
        生成解释

        Args:
            request: 解释请求

        Returns:
            解释响应
        """
        logger.info(
            f"Generating {request.explanation_type} explanation for decision {request.decision_id}"
        )

        response = ExplanationResponse(
            decision_id=request.decision_id,
            explanation_type=request.explanation_type,
        )

        if request.explanation_type == ExplanationType.SUMMARY:
            response.summary = self.generate_summary(request.decision_data, request.context)
            response.natural_language_explanation = self._format_summary_as_text(response.summary)

        elif request.explanation_type == ExplanationType.REASONING_CHAIN:
            response.reasoning_chain = self.build_reasoning_chain(
                request.decision_data, request.context
            )
            builder = ReasoningChainBuilder()
            for step in response.reasoning_chain:
                builder.steps.append(step)
                builder.step_map[step.step_id] = step
            response.visualization_data = builder.to_graph()
            response.natural_language_explanation = self._format_reasoning_chain_as_text(
                response.reasoning_chain
            )

        elif request.explanation_type == ExplanationType.RISK_ANALYSIS:
            response.risk_factors = self.analyze_risks(request.decision_data, request.context)
            response.natural_language_explanation = self._format_risks_as_text(
                response.risk_factors
            )

        elif request.explanation_type == ExplanationType.COMPARISON:
            if request.include_alternatives:
                response.alternatives = self.compare_alternatives(
                    request.decision_data,
                    request.context,
                    request.max_alternatives,
                )
                response.natural_language_explanation = self._format_comparison_as_text(
                    response.alternatives
                )

        response.metadata = {
            "detail_level": request.detail_level,
            "generation_timestamp": datetime.now().isoformat(),
            "config": {
                "use_llm": self.config.use_llm_generation,
                "template_fallback": self.config.template_based_fallback,
            },
        }

        logger.info(f"Explanation generated for decision {request.decision_id}")
        return response

    def generate_summary(
        self, decision_data: dict[str, Any], context: dict[str, Any]
    ) -> DecisionSummary:
        """
        生成决策摘要

        Args:
            decision_data: 决策数据
            context: 上下文信息

        Returns:
            决策摘要
        """
        decision_id = decision_data.get("decision_id", "unknown")
        decision_type = decision_data.get("decision_type", "unknown")

        # 提取关键信息
        steps = decision_data.get("steps", [])
        confidence = decision_data.get("confidence_score", 0.0)
        risk_score = decision_data.get("risk_score", 0.0)

        # 确定风险级别
        risk_level = self._determine_risk_level(risk_score)

        # 生成目标和理由
        objective = self._generate_objective(decision_type, decision_data)
        rationale = self._generate_rationale(decision_type, decision_data, context)

        # 提取关键因素
        key_factors = self._extract_key_factors(decision_data, context)

        # 预期影响
        expected_impact = self._generate_expected_impact(decision_data)

        return DecisionSummary(
            decision_id=decision_id,
            decision_type=decision_type,
            objective=objective,
            rationale=rationale,
            key_factors=key_factors,
            confidence=confidence,
            risk_level=risk_level,
            expected_impact=expected_impact,
        )

    def build_reasoning_chain(
        self, decision_data: dict[str, Any], context: dict[str, Any]
    ) -> list[ReasoningStep]:
        """
        构建推理链

        Args:
            decision_data: 决策数据
            context: 上下文信息

        Returns:
            推理步骤列表
        """
        builder = ReasoningChainBuilder()

        steps = decision_data.get("steps", [])
        decision_type = decision_data.get("decision_type", "unknown")

        # 添加初始步骤：问题识别
        builder.add_step(
            description="Identify fault scenario",
            reasoning=f"Fault scenario recognized as {decision_type}",
            confidence=0.95,
            inputs={"fault_scenario": context.get("fault_scenario", {})},
            outputs={"fault_type": decision_type},
        )

        # 为每个决策步骤生成推理步骤
        for idx, step in enumerate(steps):
            step_id = f"step_{idx + 2:03d}"
            prev_step_id = f"step_{idx + 1:03d}"

            description = step.get("description", f"Execute step {idx + 1}")
            actions = step.get("actions", [])

            builder.add_step(
                description=description,
                reasoning=self._generate_step_reasoning(step, context),
                confidence=step.get("confidence", 0.8),
                inputs={"actions": actions, "current_state": step.get("state", {})},
                outputs={"expected_state": step.get("expected_state", {})},
                dependencies=[prev_step_id],
                step_id=step_id,
            )

        # 添加最终步骤：结果评估
        if steps:
            builder.add_step(
                description="Evaluate decision outcome",
                reasoning="Assess overall decision success and impact",
                confidence=decision_data.get("confidence_score", 0.8),
                inputs={
                    "total_steps": len(steps),
                    "risk_score": decision_data.get("risk_score", 0.0),
                },
                outputs={
                    "expected_load_restored": decision_data.get("expected_load_restored", 0.0),
                    "estimated_duration": decision_data.get("estimated_total_duration", 0.0),
                },
                dependencies=[f"step_{len(steps) + 1:03d}"],
            )

        return builder.build()

    def analyze_risks(
        self, decision_data: dict[str, Any], context: dict[str, Any]
    ) -> list[RiskFactor]:
        """
        分析风险因素

        Args:
            decision_data: 决策数据
            context: 上下文信息

        Returns:
            风险因素列表
        """
        risk_factors = []
        factor_counter = 0

        risk_score = decision_data.get("risk_score", 0.0)
        confidence_score = decision_data.get("confidence_score", 1.0)
        steps = decision_data.get("steps", [])

        # 1. 复杂度风险
        if len(steps) > 7:
            factor_counter += 1
            risk_factors.append(
                RiskFactor(
                    factor_id=f"risk_{factor_counter:03d}",
                    name="High Complexity",
                    description=f"Decision involves {len(steps)} steps",
                    severity=SeverityLevel.MEDIUM if len(steps) <= 10 else SeverityLevel.HIGH,
                    probability=min(0.3 + (len(steps) - 7) * 0.05, 0.9),
                    impact="Increased execution time and higher failure probability",
                    mitigation="Implement step-by-step validation and rollback mechanisms",
                    related_steps=[f"step_{i+1:03d}" for i in range(len(steps))],
                )
            )

        # 2. 置信度风险
        if confidence_score < 0.7:
            factor_counter += 1
            severity = (
                SeverityLevel.HIGH
                if confidence_score < 0.5
                else SeverityLevel.MEDIUM if confidence_score < 0.6 else SeverityLevel.LOW
            )
            risk_factors.append(
                RiskFactor(
                    factor_id=f"risk_{factor_counter:03d}",
                    name="Low Confidence",
                    description=f"Decision confidence is {confidence_score:.2f}",
                    severity=severity,
                    probability=1.0 - confidence_score,
                    impact="Uncertain outcome, may require human intervention",
                    mitigation="Require manual review before execution",
                )
            )

        # 3. 整体风险评分
        if risk_score > 0.6:
            factor_counter += 1
            risk_factors.append(
                RiskFactor(
                    factor_id=f"risk_{factor_counter:03d}",
                    name="High Risk Score",
                    description=f"Overall risk score is {risk_score:.2f}",
                    severity=self._determine_risk_level(risk_score),
                    probability=risk_score,
                    impact="Potential for adverse system impact",
                    mitigation="Implement safety checks and prepare contingency plans",
                )
            )

        # 4. 验证违规风险
        validation_summary = decision_data.get("validation_summary", {})
        violations = validation_summary.get("total_violations", 0)
        if violations > 0:
            factor_counter += 1
            risk_factors.append(
                RiskFactor(
                    factor_id=f"risk_{factor_counter:03d}",
                    name="Validation Violations",
                    description=f"Decision has {violations} validation violations",
                    severity=SeverityLevel.HIGH if violations > 3 else SeverityLevel.MEDIUM,
                    probability=0.8,
                    impact="Safety constraints may be violated during execution",
                    mitigation="Resolve violations before execution",
                )
            )

        # 如果没有识别出风险，添加一个低风险因素
        if not risk_factors:
            risk_factors.append(
                RiskFactor(
                    factor_id="risk_001",
                    name="Normal Operation",
                    description="No significant risks identified",
                    severity=SeverityLevel.LOW,
                    probability=0.1,
                    impact="Minimal risk of failure",
                    mitigation="Follow standard operating procedures",
                )
            )

        return risk_factors

    def compare_alternatives(
        self, decision_data: dict[str, Any], context: dict[str, Any], max_alternatives: int = 3
    ) -> list[AlternativeOption]:
        """
        对比备选方案

        Args:
            decision_data: 决策数据
            context: 上下文信息
            max_alternatives: 最大备选方案数

        Returns:
            备选方案列表
        """
        alternatives = []

        # 主要方案
        primary = AlternativeOption(
            option_id="primary",
            name="Primary Decision",
            description=f"Main decision plan with {len(decision_data.get('steps', []))} steps",
            pros=self._extract_pros(decision_data),
            cons=self._extract_cons(decision_data),
            confidence_score=decision_data.get("confidence_score", 0.0),
            risk_score=decision_data.get("risk_score", 0.0),
            expected_outcome={
                "load_restored": decision_data.get("expected_load_restored", 0.0),
                "cost": decision_data.get("expected_cost", 0.0),
            },
            estimated_duration=decision_data.get("estimated_total_duration", 0.0),
            estimated_cost=decision_data.get("expected_cost", 0.0),
        )
        alternatives.append(primary)

        # 生成备选方案（简化示例）
        decision_type = decision_data.get("decision_type", "")

        # 备选方案1：保守方案
        if max_alternatives > 1:
            conservative = AlternativeOption(
                option_id="alternative_conservative",
                name="Conservative Approach",
                description="Lower risk, longer duration approach",
                pros=[
                    "Lower risk of system instability",
                    "More predictable outcome",
                    "Easier to execute manually",
                ],
                cons=[
                    "Longer restoration time",
                    "May leave some loads unserved temporarily",
                ],
                confidence_score=min(primary.confidence_score + 0.1, 1.0),
                risk_score=max(primary.risk_score - 0.2, 0.0),
                expected_outcome={
                    "load_restored": primary.expected_outcome.get("load_restored", 0) * 0.8,
                    "cost": primary.estimated_cost * 0.9,
                },
                estimated_duration=primary.estimated_duration * 1.3,
                estimated_cost=primary.estimated_cost * 0.9,
            )
            alternatives.append(conservative)

        # 备选方案2：激进方案
        if max_alternatives > 2:
            aggressive = AlternativeOption(
                option_id="alternative_aggressive",
                name="Aggressive Approach",
                description="Faster restoration with higher risk",
                pros=[
                    "Faster load restoration",
                    "Minimizes customer impact",
                    "Optimal resource utilization",
                ],
                cons=[
                    "Higher risk of secondary faults",
                    "Requires precise coordination",
                    "Limited rollback options",
                ],
                confidence_score=max(primary.confidence_score - 0.15, 0.0),
                risk_score=min(primary.risk_score + 0.25, 1.0),
                expected_outcome={
                    "load_restored": primary.expected_outcome.get("load_restored", 0) * 1.1,
                    "cost": primary.estimated_cost * 1.1,
                },
                estimated_duration=primary.estimated_duration * 0.7,
                estimated_cost=primary.estimated_cost * 1.1,
            )
            alternatives.append(aggressive)

        return alternatives[: min(len(alternatives), max_alternatives)]

    # Helper methods

    def _determine_risk_level(self, risk_score: float) -> SeverityLevel:
        """确定风险级别"""
        if risk_score >= 0.8:
            return SeverityLevel.CRITICAL
        if risk_score >= 0.6:
            return SeverityLevel.HIGH
        if risk_score >= 0.3:
            return SeverityLevel.MEDIUM
        return SeverityLevel.LOW

    def _generate_objective(self, decision_type: str, decision_data: dict[str, Any]) -> str:
        """生成决策目标"""
        objectives = {
            "isolation": "Isolate faulted equipment to prevent cascading failures",
            "restoration": "Restore power to affected loads as quickly as possible",
            "load_transfer": "Transfer loads to prevent overload and maintain stability",
            "topology_reconfiguration": "Optimize network topology for current conditions",
            "emergency_control": "Execute emergency protective actions to prevent collapse",
        }
        return objectives.get(decision_type, f"Execute {decision_type} operation")

    def _generate_rationale(
        self, decision_type: str, decision_data: dict[str, Any], context: dict[str, Any]
    ) -> str:
        """生成决策理由"""
        steps_count = len(decision_data.get("steps", []))
        confidence = decision_data.get("confidence_score", 0.0)

        rationale = f"Based on fault analysis, a {decision_type} strategy with {steps_count} steps "
        rationale += f"was selected with {confidence:.0%} confidence. "

        fault_scenario = context.get("fault_scenario", {})
        if "severity" in fault_scenario:
            rationale += f"Fault severity is {fault_scenario['severity']}. "

        return rationale

    def _extract_key_factors(
        self, decision_data: dict[str, Any], context: dict[str, Any]
    ) -> list[str]:
        """提取关键因素"""
        factors = []

        if decision_data.get("confidence_score", 0) >= 0.8:
            factors.append("High confidence in decision accuracy")

        if decision_data.get("risk_score", 0) <= 0.3:
            factors.append("Low risk of adverse impact")

        steps_count = len(decision_data.get("steps", []))
        if steps_count <= 5:
            factors.append("Simple execution with few steps")
        elif steps_count > 10:
            factors.append("Complex multi-step operation")

        return factors if factors else ["Standard fault handling procedure"]

    def _generate_expected_impact(self, decision_data: dict[str, Any]) -> str:
        """生成预期影响"""
        load_restored = decision_data.get("expected_load_restored", 0.0)
        duration = decision_data.get("estimated_total_duration", 0.0)

        impact = f"Expected to restore {load_restored:.1f} MW of load "
        impact += f"within {duration:.0f} seconds. "

        risk_score = decision_data.get("risk_score", 0.0)
        if risk_score < 0.3:
            impact += "Minimal system impact expected."
        elif risk_score < 0.6:
            impact += "Moderate system impact expected."
        else:
            impact += "Significant system impact possible."

        return impact

    def _generate_step_reasoning(self, step: dict[str, Any], context: dict[str, Any]) -> str:
        """生成步骤推理"""
        actions = step.get("actions", [])
        reasoning = f"Execute {len(actions)} action(s): "
        reasoning += ", ".join([a.get("type", "unknown") for a in actions[:3]])
        if len(actions) > 3:
            reasoning += f", and {len(actions) - 3} more"
        return reasoning

    def _extract_pros(self, decision_data: dict[str, Any]) -> list[str]:
        """提取优点"""
        pros = []
        if decision_data.get("confidence_score", 0) >= 0.7:
            pros.append("High confidence decision")
        if decision_data.get("risk_score", 0) <= 0.4:
            pros.append("Low risk approach")
        if decision_data.get("expected_load_restored", 0) > 0:
            pros.append("Effective load restoration")
        return pros if pros else ["Standard procedure"]

    def _extract_cons(self, decision_data: dict[str, Any]) -> list[str]:
        """提取缺点"""
        cons = []
        if decision_data.get("risk_score", 0) > 0.6:
            cons.append("Higher risk of complications")
        if len(decision_data.get("steps", [])) > 10:
            cons.append("Complex execution")
        if decision_data.get("confidence_score", 0) < 0.6:
            cons.append("Uncertain outcome")
        return cons if cons else ["Normal operational constraints"]

    def _format_summary_as_text(self, summary: DecisionSummary) -> str:
        """格式化摘要为文本"""
        text = f"Decision Summary for {summary.decision_id}\n\n"
        text += f"Type: {summary.decision_type}\n"
        text += f"Objective: {summary.objective}\n"
        text += f"Rationale: {summary.rationale}\n"
        text += f"Confidence: {summary.confidence:.0%}\n"
        text += f"Risk Level: {summary.risk_level.value}\n"
        text += f"Expected Impact: {summary.expected_impact}\n"
        return text

    def _format_reasoning_chain_as_text(self, chain: list[ReasoningStep]) -> str:
        """格式化推理链为文本"""
        text = "Reasoning Chain:\n\n"
        for step in chain:
            text += f"Step {step.step_number}: {step.description}\n"
            text += f"  Reasoning: {step.reasoning}\n"
            text += f"  Confidence: {step.confidence:.0%}\n\n"
        return text

    def _format_risks_as_text(self, risks: list[RiskFactor]) -> str:
        """格式化风险为文本"""
        text = "Risk Analysis:\n\n"
        for risk in risks:
            text += f"- {risk.name} ({risk.severity.value})\n"
            text += f"  Description: {risk.description}\n"
            text += f"  Impact: {risk.impact}\n"
            text += f"  Mitigation: {risk.mitigation}\n\n"
        return text

    def _format_comparison_as_text(self, alternatives: list[AlternativeOption]) -> str:
        """格式化对比为文本"""
        text = "Alternative Comparison:\n\n"
        for alt in alternatives:
            text += f"{alt.name}:\n"
            text += f"  Confidence: {alt.confidence_score:.0%}, Risk: {alt.risk_score:.0%}\n"
            text += f"  Duration: {alt.estimated_duration:.0f}s, Cost: {alt.estimated_cost:.0f}\n"
            text += f"  Pros: {', '.join(alt.pros)}\n"
            text += f"  Cons: {', '.join(alt.cons)}\n\n"
        return text
