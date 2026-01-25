"""
FCDS Explanation Service Tests

测试方案解释服务的功能。
"""

import pytest
from datetime import datetime

from .config import ExplanationConfig
from .explainer import DecisionExplainer
from .models import (
    ComparisonRequest,
    ExplanationRequest,
    ExplanationType,
    ReasoningChainRequest,
    RiskAnalysisRequest,
    SeverityLevel,
)
from .reasoning_chain import ReasoningChainBuilder


# ============================================================================
# Test Fixtures
# ============================================================================


@pytest.fixture
def config():
    """测试配置"""
    return ExplanationConfig(
        use_llm_generation=False,
        template_based_fallback=True,
        max_reasoning_steps=20,
        max_risk_factors=10,
    )


@pytest.fixture
def explainer(config):
    """测试解释器"""
    return DecisionExplainer(config=config)


@pytest.fixture
def sample_decision_data():
    """示例决策数据"""
    return {
        "decision_id": "DEC_TEST_001",
        "decision_type": "isolation",
        "confidence_score": 0.85,
        "risk_score": 0.35,
        "steps": [
            {
                "step_number": 1,
                "description": "Open breaker CB_01",
                "actions": [{"type": "open_breaker", "device_id": "CB_01"}],
                "confidence": 0.9,
            },
            {
                "step_number": 2,
                "description": "Verify isolation",
                "actions": [{"type": "verify_state", "device_id": "CB_01"}],
                "confidence": 0.95,
            },
        ],
        "expected_load_restored": 50.0,
        "estimated_total_duration": 120.0,
        "expected_cost": 1000.0,
        "validation_summary": {"total_violations": 0},
    }


# ============================================================================
# Reasoning Chain Builder Tests
# ============================================================================


def test_reasoning_chain_builder_add_step():
    """测试添加推理步骤"""
    builder = ReasoningChainBuilder()

    step_id = builder.add_step(
        description="Test step",
        reasoning="Test reasoning",
        confidence=0.8,
        inputs={"input1": "value1"},
        outputs={"output1": "result1"},
    )

    assert step_id == "step_001"
    assert len(builder.steps) == 1
    assert builder.steps[0].description == "Test step"
    assert builder.steps[0].confidence == 0.8


def test_reasoning_chain_builder_dependencies():
    """测试推理步骤依赖关系"""
    builder = ReasoningChainBuilder()

    step1_id = builder.add_step(
        description="Step 1", reasoning="Reasoning 1", confidence=0.9
    )

    step2_id = builder.add_step(
        description="Step 2",
        reasoning="Reasoning 2",
        confidence=0.8,
        dependencies=[step1_id],
    )

    assert len(builder.steps) == 2
    assert step1_id in builder.steps[1].dependencies


def test_reasoning_chain_builder_to_graph():
    """测试转换为图结构"""
    builder = ReasoningChainBuilder()

    step1_id = builder.add_step(
        description="Step 1", reasoning="Reasoning 1", confidence=0.9
    )

    step2_id = builder.add_step(
        description="Step 2",
        reasoning="Reasoning 2",
        confidence=0.8,
        dependencies=[step1_id],
    )

    graph = builder.to_graph()

    assert len(graph["nodes"]) == 2
    assert len(graph["edges"]) == 1
    assert graph["edges"][0]["source"] == step1_id
    assert graph["edges"][0]["target"] == step2_id


def test_reasoning_chain_builder_validate():
    """测试推理链验证"""
    builder = ReasoningChainBuilder()

    builder.add_step(description="Step 1", reasoning="Reasoning 1", confidence=0.9)

    is_valid, errors = builder.validate_chain()

    assert is_valid
    assert len(errors) == 0


def test_reasoning_chain_builder_invalid_dependency():
    """测试无效依赖"""
    builder = ReasoningChainBuilder()

    builder.add_step(
        description="Step 1",
        reasoning="Reasoning 1",
        confidence=0.9,
        dependencies=["nonexistent_step"],
    )

    is_valid, errors = builder.validate_chain()

    assert not is_valid
    assert len(errors) > 0


# ============================================================================
# Decision Explainer Tests
# ============================================================================


def test_generate_summary(explainer, sample_decision_data):
    """测试生成决策摘要"""
    summary = explainer.generate_summary(sample_decision_data, {})

    assert summary.decision_id == "DEC_TEST_001"
    assert summary.decision_type == "isolation"
    assert summary.confidence == 0.85
    assert summary.risk_level == SeverityLevel.MEDIUM


def test_build_reasoning_chain(explainer, sample_decision_data):
    """测试构建推理链"""
    chain = explainer.build_reasoning_chain(sample_decision_data, {})

    assert len(chain) > 0
    assert chain[0].step_number == 1

    # 检查步骤连续性
    step_numbers = [step.step_number for step in chain]
    assert step_numbers == list(range(1, len(chain) + 1))


def test_analyze_risks(explainer, sample_decision_data):
    """测试风险分析"""
    risks = explainer.analyze_risks(sample_decision_data, {})

    assert len(risks) > 0

    # 检查风险因素结构
    for risk in risks:
        assert risk.factor_id is not None
        assert risk.name is not None
        assert risk.severity in SeverityLevel
        assert 0.0 <= risk.probability <= 1.0


def test_analyze_risks_high_complexity(explainer):
    """测试高复杂度风险分析"""
    # 创建一个包含多个步骤的决策
    decision_data = {
        "decision_id": "DEC_COMPLEX",
        "decision_type": "restoration",
        "confidence_score": 0.75,
        "risk_score": 0.5,
        "steps": [{"step_number": i} for i in range(1, 12)],  # 11个步骤
    }

    risks = explainer.analyze_risks(decision_data, {})

    # 应该包含复杂度风险
    complexity_risks = [r for r in risks if "Complex" in r.name]
    assert len(complexity_risks) > 0


def test_analyze_risks_low_confidence(explainer):
    """测试低置信度风险分析"""
    decision_data = {
        "decision_id": "DEC_LOW_CONF",
        "decision_type": "isolation",
        "confidence_score": 0.55,
        "risk_score": 0.3,
        "steps": [],
    }

    risks = explainer.analyze_risks(decision_data, {})

    # 应该包含低置信度风险
    confidence_risks = [r for r in risks if "Confidence" in r.name]
    assert len(confidence_risks) > 0


def test_compare_alternatives(explainer, sample_decision_data):
    """测试方案对比"""
    alternatives = explainer.compare_alternatives(sample_decision_data, {}, max_alternatives=3)

    assert len(alternatives) <= 3
    assert alternatives[0].option_id == "primary"

    # 检查备选方案
    for alt in alternatives:
        assert 0.0 <= alt.confidence_score <= 1.0
        assert 0.0 <= alt.risk_score <= 1.0
        assert alt.estimated_duration >= 0.0


def test_explain_summary(explainer, sample_decision_data):
    """测试生成摘要解释"""
    request = ExplanationRequest(
        decision_id="DEC_TEST_001",
        explanation_type=ExplanationType.SUMMARY,
        decision_data=sample_decision_data,
        detail_level="normal",
    )

    response = explainer.explain(request)

    assert response.decision_id == "DEC_TEST_001"
    assert response.explanation_type == ExplanationType.SUMMARY
    assert response.summary is not None
    assert len(response.natural_language_explanation) > 0


def test_explain_reasoning_chain(explainer, sample_decision_data):
    """测试生成推理链解释"""
    request = ExplanationRequest(
        decision_id="DEC_TEST_001",
        explanation_type=ExplanationType.REASONING_CHAIN,
        decision_data=sample_decision_data,
        detail_level="normal",
    )

    response = explainer.explain(request)

    assert response.decision_id == "DEC_TEST_001"
    assert response.explanation_type == ExplanationType.REASONING_CHAIN
    assert len(response.reasoning_chain) > 0
    assert "nodes" in response.visualization_data
    assert "edges" in response.visualization_data


def test_explain_risk_analysis(explainer, sample_decision_data):
    """测试生成风险分析解释"""
    request = ExplanationRequest(
        decision_id="DEC_TEST_001",
        explanation_type=ExplanationType.RISK_ANALYSIS,
        decision_data=sample_decision_data,
        detail_level="normal",
    )

    response = explainer.explain(request)

    assert response.decision_id == "DEC_TEST_001"
    assert response.explanation_type == ExplanationType.RISK_ANALYSIS
    assert len(response.risk_factors) > 0


def test_explain_comparison(explainer, sample_decision_data):
    """测试生成方案对比解释"""
    request = ExplanationRequest(
        decision_id="DEC_TEST_001",
        explanation_type=ExplanationType.COMPARISON,
        decision_data=sample_decision_data,
        detail_level="normal",
        include_alternatives=True,
        max_alternatives=3,
    )

    response = explainer.explain(request)

    assert response.decision_id == "DEC_TEST_001"
    assert response.explanation_type == ExplanationType.COMPARISON
    assert len(response.alternatives) > 0


# ============================================================================
# Helper Method Tests
# ============================================================================


def test_determine_risk_level(explainer):
    """测试风险级别判断"""
    assert explainer._determine_risk_level(0.9) == SeverityLevel.CRITICAL
    assert explainer._determine_risk_level(0.7) == SeverityLevel.HIGH
    assert explainer._determine_risk_level(0.5) == SeverityLevel.MEDIUM
    assert explainer._determine_risk_level(0.2) == SeverityLevel.LOW


def test_generate_objective(explainer):
    """测试生成决策目标"""
    objective = explainer._generate_objective("isolation", {})
    assert "Isolate" in objective

    objective = explainer._generate_objective("restoration", {})
    assert "Restore" in objective


def test_extract_key_factors(explainer):
    """测试提取关键因素"""
    decision_data = {
        "confidence_score": 0.85,
        "risk_score": 0.25,
        "steps": [{"step": 1}] * 3,
    }

    factors = explainer._extract_key_factors(decision_data, {})

    assert len(factors) > 0
    assert any("confidence" in f.lower() for f in factors)


# ============================================================================
# Integration Tests
# ============================================================================


def test_full_explanation_workflow(explainer, sample_decision_data):
    """测试完整解释工作流"""
    # 1. 生成摘要
    summary = explainer.generate_summary(sample_decision_data, {})
    assert summary is not None

    # 2. 构建推理链
    chain = explainer.build_reasoning_chain(sample_decision_data, {})
    assert len(chain) > 0

    # 3. 分析风险
    risks = explainer.analyze_risks(sample_decision_data, {})
    assert len(risks) > 0

    # 4. 对比方案
    alternatives = explainer.compare_alternatives(sample_decision_data, {})
    assert len(alternatives) > 0


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
