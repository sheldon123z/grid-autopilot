"""
Tests for HumanInterventionDecider

Tests include:
- Critical operation detection
- Low confidence detection
- Failure escalation
- User confirmation request
- LLM suggestion handling
- Safety impact assessment
- Decision to InterventionRequest conversion
"""

import pytest
from unittest.mock import MagicMock

from shared.agent.supervisor.intervention import (
    HumanInterventionDecider,
    InterventionDecision,
)
from shared.agent.supervisor.config import HumanInterventionConfig


class TestInterventionDecision:
    """Tests for InterventionDecision dataclass"""

    def test_basic_creation(self):
        """Test basic decision creation"""
        decision = InterventionDecision(
            should_intervene=True,
            reason="Test reason",
            trigger_type="test_type",
        )
        assert decision.should_intervene is True
        assert decision.reason == "Test reason"
        assert decision.trigger_type == "test_type"
        assert decision.urgency == "medium"  # default
        assert decision.options == []
        assert decision.confidence_score is None

    def test_no_intervention_decision(self):
        """Test decision with no intervention needed"""
        decision = InterventionDecision(should_intervene=False)
        assert decision.should_intervene is False
        assert decision.reason == ""
        assert decision.trigger_type == ""

    def test_to_intervention_request(self):
        """Test conversion to InterventionRequest"""
        decision = InterventionDecision(
            should_intervene=True,
            reason="Critical operation detected",
            trigger_type="critical_operation",
            urgency="high",
            options=["批准执行", "取消操作"],
            recommended_option="批准执行",
            confidence_score=0.85,
        )

        request = decision.to_intervention_request(
            context_summary="停电操作需要确认",
            timeout_minutes=5,
        )

        assert request["id"] is not None
        assert request["trigger_reason"] == "critical_operation"
        assert request["urgency"] == "high"
        assert request["options"] == ["批准执行", "取消操作"]
        assert request["recommended_option"] == "批准执行"
        assert request["confidence_score"] == 0.85
        assert request["timeout_minutes"] == 5
        assert request["resolved"] is False


class TestHumanInterventionDecider:
    """Tests for HumanInterventionDecider"""

    @pytest.fixture
    def default_decider(self):
        """Default decider with standard config"""
        return HumanInterventionDecider()

    @pytest.fixture
    def custom_config_decider(self):
        """Decider with custom configuration"""
        config = HumanInterventionConfig(
            confidence_threshold=0.8,
            max_failures=3,
            critical_keywords=["危险", "紧急"],
            confirmation_keywords=["请确认", "需要审批"],
        )
        return HumanInterventionDecider(config=config)

    # ==========================================
    # Critical Operation Detection Tests
    # ==========================================

    def test_critical_operation_detected(self, default_decider):
        """Test detection of critical operations"""
        decision = default_decider.should_involve_human(
            task_text="需要执行停电操作以进行设备检修"
        )
        assert decision.should_intervene is True
        assert decision.trigger_type == "critical_operation"
        assert decision.urgency == "high"
        assert "停电" in decision.reason

    def test_multiple_critical_keywords(self, default_decider):
        """Test detection of multiple critical keywords"""
        decision = default_decider.should_involve_human(
            task_text="执行倒闸操作后，进行跳闸测试"
        )
        assert decision.should_intervene is True
        assert decision.trigger_type == "critical_operation"

    def test_no_critical_operation(self, default_decider):
        """Test normal operation without critical keywords"""
        decision = default_decider.should_involve_human(
            task_text="查询设备运行状态"
        )
        assert decision.should_intervene is False

    def test_empty_task_text(self, default_decider):
        """Test with empty task text"""
        decision = default_decider.should_involve_human(task_text="")
        assert decision.should_intervene is False

    def test_custom_critical_keywords(self, custom_config_decider):
        """Test custom critical keywords"""
        decision = custom_config_decider.should_involve_human(
            task_text="这是一个危险的操作"
        )
        assert decision.should_intervene is True
        assert decision.trigger_type == "critical_operation"

    # ==========================================
    # Low Confidence Detection Tests
    # ==========================================

    def test_low_confidence_detected(self, default_decider):
        """Test detection of low confidence score"""
        decision = default_decider.should_involve_human(confidence_score=0.5)
        assert decision.should_intervene is True
        assert decision.trigger_type == "low_confidence"
        assert decision.urgency == "medium"
        assert "0.50" in decision.reason

    def test_confidence_at_threshold(self, default_decider):
        """Test confidence exactly at threshold"""
        # Default threshold is 0.7
        decision = default_decider.should_involve_human(confidence_score=0.7)
        assert decision.should_intervene is False

    def test_confidence_above_threshold(self, default_decider):
        """Test confidence above threshold"""
        decision = default_decider.should_involve_human(confidence_score=0.9)
        assert decision.should_intervene is False

    def test_no_confidence_score(self, default_decider):
        """Test when no confidence score provided"""
        decision = default_decider.should_involve_human(confidence_score=None)
        assert decision.should_intervene is False

    def test_custom_confidence_threshold(self, custom_config_decider):
        """Test custom confidence threshold (0.8)"""
        # Score below custom threshold
        decision = custom_config_decider.should_involve_human(confidence_score=0.75)
        assert decision.should_intervene is True
        assert decision.trigger_type == "low_confidence"

    # ==========================================
    # Failure Escalation Tests
    # ==========================================

    def test_failure_escalation(self, default_decider):
        """Test failure count exceeding threshold"""
        # Default max_failures is 2
        decision = default_decider.should_involve_human(failure_count=3)
        assert decision.should_intervene is True
        assert decision.trigger_type == "failure_escalation"
        assert "3 次" in decision.reason

    def test_failure_at_threshold(self, default_decider):
        """Test failure count at threshold"""
        decision = default_decider.should_involve_human(failure_count=2)
        assert decision.should_intervene is False

    def test_no_failures(self, default_decider):
        """Test with no failures"""
        decision = default_decider.should_involve_human(failure_count=0)
        assert decision.should_intervene is False

    def test_custom_failure_threshold(self, custom_config_decider):
        """Test custom max_failures threshold (3)"""
        # At threshold - no intervention
        decision = custom_config_decider.should_involve_human(failure_count=3)
        assert decision.should_intervene is False

        # Above threshold - intervene
        decision = custom_config_decider.should_involve_human(failure_count=4)
        assert decision.should_intervene is True

    # ==========================================
    # User Confirmation Request Tests
    # ==========================================

    def test_user_confirmation_request(self, default_decider):
        """Test user explicit confirmation request"""
        # Uses default confirmation keywords: ["请确认", "需要审批", "帮我检查"]
        decision = default_decider.should_involve_human(
            user_message="请确认一下这个方案"
        )
        assert decision.should_intervene is True
        assert decision.trigger_type == "user_request"
        assert decision.urgency == "low"

    def test_user_approval_request(self, default_decider):
        """Test user approval request"""
        # Uses default confirmation keywords: ["请确认", "需要审批", "帮我检查"]
        decision = default_decider.should_involve_human(
            user_message="这个方案需要审批"
        )
        assert decision.should_intervene is True
        assert decision.trigger_type == "user_request"

    def test_no_confirmation_in_message(self, default_decider):
        """Test normal user message without confirmation request"""
        decision = default_decider.should_involve_human(
            user_message="帮我分析一下故障原因"
        )
        assert decision.should_intervene is False

    def test_custom_confirmation_keywords(self, custom_config_decider):
        """Test custom confirmation keywords"""
        decision = custom_config_decider.should_involve_human(
            user_message="请确认这个方案"
        )
        assert decision.should_intervene is True
        assert decision.trigger_type == "user_request"

    # ==========================================
    # LLM Suggestion Tests
    # ==========================================

    def test_llm_suggestion_intervention(self, default_decider):
        """Test LLM suggesting human intervention"""
        metadata = {
            "llm_suggests_human": True,
            "intervention_reason": "建议人工确认故障定位",
            "urgency": "high",
            "options": ["确认定位", "重新分析"],
        }
        decision = default_decider.should_involve_human(agent_metadata=metadata)
        assert decision.should_intervene is True
        assert decision.trigger_type == "llm_suggestion"
        assert decision.urgency == "high"
        assert decision.options == ["确认定位", "重新分析"]

    def test_llm_no_suggestion(self, default_decider):
        """Test LLM not suggesting intervention"""
        metadata = {"llm_suggests_human": False}
        decision = default_decider.should_involve_human(agent_metadata=metadata)
        assert decision.should_intervene is False

    def test_llm_suggestion_default_urgency(self, default_decider):
        """Test LLM suggestion with default urgency"""
        metadata = {"llm_suggests_human": True}
        decision = default_decider.should_involve_human(agent_metadata=metadata)
        assert decision.should_intervene is True
        assert decision.urgency == "medium"  # default

    def test_empty_metadata(self, default_decider):
        """Test with empty metadata"""
        decision = default_decider.should_involve_human(agent_metadata={})
        assert decision.should_intervene is False

    def test_none_metadata(self, default_decider):
        """Test with None metadata"""
        decision = default_decider.should_involve_human(agent_metadata=None)
        assert decision.should_intervene is False

    # ==========================================
    # Safety Impact Tests
    # ==========================================

    def test_high_user_impact(self, default_decider):
        """Test high affected user count"""
        decision = default_decider.should_involve_human(affected_users=5000)
        assert decision.should_intervene is True
        assert decision.trigger_type == "safety_impact"
        assert decision.urgency == "high"
        assert "5000" in decision.reason

    def test_high_cost_impact(self, default_decider):
        """Test high cost operation"""
        decision = default_decider.should_involve_human(cost_cny=50000)
        assert decision.should_intervene is True
        assert decision.trigger_type == "safety_impact"
        assert "50000" in decision.reason

    def test_combined_safety_impact(self, default_decider):
        """Test combined high impact"""
        decision = default_decider.should_involve_human(
            affected_users=2000, cost_cny=20000
        )
        assert decision.should_intervene is True
        assert decision.trigger_type == "safety_impact"

    def test_low_safety_impact(self, default_decider):
        """Test low impact operation"""
        decision = default_decider.should_involve_human(
            affected_users=100, cost_cny=1000
        )
        assert decision.should_intervene is False

    # ==========================================
    # Priority Tests
    # ==========================================

    def test_llm_suggestion_priority(self, default_decider):
        """Test LLM suggestion has highest priority"""
        # Both LLM suggestion and critical operation present
        decision = default_decider.should_involve_human(
            task_text="执行停电操作",  # critical operation
            agent_metadata={"llm_suggests_human": True},  # LLM suggestion
        )
        # LLM suggestion should be checked first
        assert decision.trigger_type == "llm_suggestion"

    def test_critical_over_low_confidence(self, default_decider):
        """Test critical operation priority over low confidence"""
        decision = default_decider.should_involve_human(
            task_text="执行跳闸操作",
            confidence_score=0.5,
        )
        assert decision.trigger_type == "critical_operation"

    def test_safety_over_low_confidence(self, default_decider):
        """Test safety impact priority over low confidence"""
        decision = default_decider.should_involve_human(
            affected_users=5000,
            confidence_score=0.5,
        )
        assert decision.trigger_type == "safety_impact"

    # ==========================================
    # Options and Recommendations Tests
    # ==========================================

    def test_critical_operation_options(self, default_decider):
        """Test options for critical operation"""
        decision = default_decider.should_involve_human(
            task_text="执行停电操作"
        )
        assert "批准执行" in decision.options
        assert "取消操作" in decision.options
        assert decision.recommended_option == "批准执行"

    def test_failure_escalation_options(self, default_decider):
        """Test options for failure escalation"""
        decision = default_decider.should_involve_human(failure_count=5)
        assert "修改参数重试" in decision.options
        assert "人工执行" in decision.options
        assert "终止流程" in decision.options

    def test_low_confidence_options(self, default_decider):
        """Test options for low confidence"""
        decision = default_decider.should_involve_human(confidence_score=0.3)
        assert "确认结果" in decision.options
        assert "提供补充信息" in decision.options
        assert "人工处理" in decision.options


class TestConfigIntegration:
    """Tests for config integration"""

    def test_default_config(self):
        """Test decider with default config"""
        decider = HumanInterventionDecider()
        assert decider.config.confidence_threshold == 0.7
        assert decider.config.max_failures == 2

    def test_custom_config(self):
        """Test decider with custom config"""
        config = HumanInterventionConfig(
            confidence_threshold=0.9,
            max_failures=5,
        )
        decider = HumanInterventionDecider(config=config)
        assert decider.config.confidence_threshold == 0.9
        assert decider.config.max_failures == 5

    def test_empty_critical_keywords(self):
        """Test with empty critical keywords"""
        config = HumanInterventionConfig(critical_keywords=[])
        decider = HumanInterventionDecider(config=config)

        decision = decider.should_involve_human(task_text="停电操作")
        # Without critical keywords, this should not trigger
        assert decision.trigger_type != "critical_operation"
