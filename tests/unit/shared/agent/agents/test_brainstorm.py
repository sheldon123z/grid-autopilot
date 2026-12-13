"""
Tests for Brainstorm Agent

Tests include:
- Solution generation tool
- Evaluation tool (with weighted scoring)
- Ranking tool
- Refinement tool
- Power flow validation tool
- Comparison table generation
- Agent factory function
- System prompt configuration
"""

import inspect
from unittest.mock import MagicMock

import pytest

from shared.agent.agents.brainstorm import (DEFAULT_SYSTEM_PROMPT,
                                            EVALUATION_WEIGHTS,
                                            create_brainstorm_agent,
                                            evaluate_solution,
                                            generate_comparison_table,
                                            generate_solutions,
                                            get_brainstorm_tools,
                                            rank_solutions, refine_solution,
                                            validate_with_power_flow)


class TestEvaluationWeights:
    """Tests for evaluation weights configuration"""

    def test_weights_sum_to_one(self):
        """Test that weights sum to 1.0"""
        total = sum(EVALUATION_WEIGHTS.values())
        assert abs(total - 1.0) < 0.001

    def test_weights_have_expected_keys(self):
        """Test that all expected weight keys are present"""
        expected_keys = ["safety", "feasibility", "cost", "timeliness"]
        assert set(EVALUATION_WEIGHTS.keys()) == set(expected_keys)

    def test_weights_are_positive(self):
        """Test that all weights are positive"""
        for key, weight in EVALUATION_WEIGHTS.items():
            assert weight > 0, f"Weight for {key} should be positive"

    def test_safety_has_highest_weight(self):
        """Test that safety has highest or equal highest weight"""
        max_weight = max(EVALUATION_WEIGHTS.values())
        assert EVALUATION_WEIGHTS["safety"] == max_weight


class TestGenerateSolutionsTool:
    """Tests for generate_solutions tool"""

    def test_basic_generation(self):
        """Test basic solution generation"""
        result = generate_solutions.invoke(
            {
                "problem": "变压器过负荷处理",
            }
        )

        assert result["phase"] == "divergent"
        assert result["problem"] == "变压器过负荷处理"
        assert result["method"] == "scamper"  # default
        assert isinstance(result["solutions"], list)

    def test_generation_with_scamper(self):
        """Test generation with SCAMPER method"""
        result = generate_solutions.invoke(
            {
                "problem": "降低线路负荷",
                "method": "scamper",
            }
        )

        assert result["method"] == "scamper"

    def test_generation_with_boundary(self):
        """Test generation with boundary exploration method"""
        result = generate_solutions.invoke(
            {
                "problem": "故障恢复方案",
                "method": "boundary",
            }
        )

        assert result["method"] == "boundary"

    def test_generation_with_custom_limits(self):
        """Test generation with custom min/max solutions"""
        result = generate_solutions.invoke(
            {
                "problem": "优化调度方案",
                "min_solutions": 5,
                "max_solutions": 10,
            }
        )

        assert result["phase"] == "divergent"


class TestEvaluateSolutionTool:
    """Tests for evaluate_solution tool"""

    def test_basic_evaluation(self):
        """Test basic solution evaluation"""
        result = evaluate_solution.invoke(
            {
                "solution_id": "sol-001",
                "solution_description": "方案A: 调整变压器分接头",
                "safety_score": 8.0,
                "feasibility_score": 7.0,
                "cost_score": 6.0,
                "timeliness_score": 9.0,
            }
        )

        assert result["solution_id"] == "sol-001"
        assert "scores" in result
        assert "weighted_score" in result
        assert "weights" in result

    def test_weighted_score_calculation(self):
        """Test that weighted score is calculated correctly"""
        result = evaluate_solution.invoke(
            {
                "solution_id": "sol-002",
                "solution_description": "测试方案",
                "safety_score": 10.0,
                "feasibility_score": 10.0,
                "cost_score": 10.0,
                "timeliness_score": 10.0,
            }
        )

        # All scores 10, so weighted score should be 10
        assert result["weighted_score"] == 10.0

    def test_weighted_score_with_different_scores(self):
        """Test weighted score calculation with different scores"""
        result = evaluate_solution.invoke(
            {
                "solution_id": "sol-003",
                "solution_description": "测试方案",
                "safety_score": 5.0,  # 5 * 0.3 = 1.5
                "feasibility_score": 5.0,  # 5 * 0.3 = 1.5
                "cost_score": 5.0,  # 5 * 0.2 = 1.0
                "timeliness_score": 5.0,  # 5 * 0.2 = 1.0
            }
        )

        # Expected: 1.5 + 1.5 + 1.0 + 1.0 = 5.0
        assert result["weighted_score"] == 5.0

    def test_evaluation_with_notes(self):
        """Test evaluation with notes for each dimension"""
        result = evaluate_solution.invoke(
            {
                "solution_id": "sol-004",
                "solution_description": "带注释的方案",
                "safety_score": 9.0,
                "feasibility_score": 7.0,
                "cost_score": 6.0,
                "timeliness_score": 8.0,
                "safety_notes": "对人员安全影响小",
                "feasibility_notes": "需要额外资源",
                "cost_notes": "成本较高",
                "timeliness_notes": "可快速实施",
            }
        )

        assert result["scores"]["safety"]["notes"] == "对人员安全影响小"
        assert result["scores"]["feasibility"]["notes"] == "需要额外资源"
        assert result["scores"]["cost"]["notes"] == "成本较高"
        assert result["scores"]["timeliness"]["notes"] == "可快速实施"

    def test_score_structure(self):
        """Test that score structure is correct"""
        result = evaluate_solution.invoke(
            {
                "solution_id": "sol-005",
                "solution_description": "结构测试",
                "safety_score": 8.0,
                "feasibility_score": 7.0,
                "cost_score": 6.0,
                "timeliness_score": 5.0,
            }
        )

        scores = result["scores"]
        for dimension in ["safety", "feasibility", "cost", "timeliness"]:
            assert dimension in scores
            assert "score" in scores[dimension]
            assert "notes" in scores[dimension]


class TestRankSolutionsTool:
    """Tests for rank_solutions tool"""

    def test_rank_empty_list(self):
        """Test ranking with empty list"""
        result = rank_solutions.invoke(
            {
                "evaluations": [],
            }
        )

        assert result["phase"] == "convergent"
        assert result["ranked_solutions"] == []
        assert result["recommended"] is None
        assert result["total_evaluated"] == 0

    def test_rank_single_solution(self):
        """Test ranking with single solution"""
        evaluations = [
            {"solution_id": "sol-1", "weighted_score": 7.5},
        ]
        result = rank_solutions.invoke(
            {
                "evaluations": evaluations,
            }
        )

        assert result["total_evaluated"] == 1
        assert result["recommended"]["solution_id"] == "sol-1"

    def test_rank_multiple_solutions(self):
        """Test ranking multiple solutions correctly"""
        evaluations = [
            {"solution_id": "sol-1", "weighted_score": 5.0},
            {"solution_id": "sol-2", "weighted_score": 8.0},
            {"solution_id": "sol-3", "weighted_score": 6.5},
        ]
        result = rank_solutions.invoke(
            {
                "evaluations": evaluations,
            }
        )

        assert result["total_evaluated"] == 3
        # Should be sorted by weighted_score descending
        assert result["ranked_solutions"][0]["solution_id"] == "sol-2"
        assert result["ranked_solutions"][1]["solution_id"] == "sol-3"
        assert result["ranked_solutions"][2]["solution_id"] == "sol-1"
        assert result["recommended"]["solution_id"] == "sol-2"

    def test_rank_preserves_all_data(self):
        """Test that ranking preserves all evaluation data"""
        evaluations = [
            {
                "solution_id": "sol-1",
                "weighted_score": 7.0,
                "extra_field": "preserved",
            },
        ]
        result = rank_solutions.invoke(
            {
                "evaluations": evaluations,
            }
        )

        assert result["ranked_solutions"][0]["extra_field"] == "preserved"


class TestRefineSolutionTool:
    """Tests for refine_solution tool"""

    def test_basic_refinement(self):
        """Test basic solution refinement"""
        result = refine_solution.invoke(
            {
                "solution_id": "sol-001",
                "solution_description": "调整变压器分接头",
                "refinement_areas": ["steps", "risks"],
            }
        )

        assert result["phase"] == "refinement"
        assert result["solution_id"] == "sol-001"
        assert "refined_plan" in result

    def test_refinement_has_all_sections(self):
        """Test refinement has all expected sections"""
        result = refine_solution.invoke(
            {
                "solution_id": "sol-002",
                "solution_description": "测试方案",
                "refinement_areas": ["steps", "risks", "timeline", "resources"],
            }
        )

        refined_plan = result["refined_plan"]
        assert "steps" in refined_plan
        assert "risks" in refined_plan
        assert "timeline" in refined_plan
        assert "resources" in refined_plan

    def test_refinement_areas_parameter(self):
        """Test that refinement areas parameter is accepted"""
        result = refine_solution.invoke(
            {
                "solution_id": "sol-003",
                "solution_description": "测试",
                "refinement_areas": ["steps"],
            }
        )

        assert result["phase"] == "refinement"


class TestValidateWithPowerFlowTool:
    """Tests for validate_with_power_flow tool"""

    def test_basic_validation(self):
        """Test basic power flow validation"""
        result = validate_with_power_flow.invoke(
            {
                "solution_description": "调整线路运行方式",
            }
        )

        assert result["status"] == "success"
        assert result["source"] == "pandapower_simulation"
        assert "validation" in result

    def test_validation_results_structure(self):
        """Test validation results have expected structure"""
        result = validate_with_power_flow.invoke(
            {
                "solution_description": "测试方案",
            }
        )

        validation = result["validation"]
        assert "power_flow_valid" in validation
        assert "voltage_within_limits" in validation
        assert "thermal_within_limits" in validation
        assert "stability_margin" in validation

    def test_validation_with_topology_changes(self):
        """Test validation with topology changes"""
        result = validate_with_power_flow.invoke(
            {
                "solution_description": "切换负荷",
                "topology_changes": [
                    {"action": "open", "element": "line_001"},
                    {"action": "close", "element": "line_002"},
                ],
            }
        )

        assert result["status"] == "success"

    def test_validation_has_warnings_field(self):
        """Test validation has warnings field"""
        result = validate_with_power_flow.invoke(
            {
                "solution_description": "测试",
            }
        )

        assert "warnings" in result
        assert isinstance(result["warnings"], list)


class TestGenerateComparisonTableTool:
    """Tests for generate_comparison_table tool"""

    def test_basic_table_generation(self):
        """Test basic comparison table generation"""
        solutions = [
            {"id": "sol-1", "name": "方案A"},
            {"id": "sol-2", "name": "方案B"},
        ]
        criteria = ["safety", "cost", "time"]

        result = generate_comparison_table.invoke(
            {
                "solutions": solutions,
                "criteria": criteria,
            }
        )

        assert result["component"] == "SolutionComparison"
        assert "props" in result

    def test_table_props_structure(self):
        """Test comparison table props structure"""
        solutions = [{"id": "sol-1"}]
        criteria = ["safety"]

        result = generate_comparison_table.invoke(
            {
                "solutions": solutions,
                "criteria": criteria,
            }
        )

        props = result["props"]
        assert "solutions" in props
        assert "criteria" in props
        assert "highlight_best" in props
        assert props["highlight_best"] is True


class TestGetBrainstormTools:
    """Tests for get_brainstorm_tools function"""

    def test_returns_all_tools(self):
        """Test that all expected tools are returned"""
        tools = get_brainstorm_tools()

        assert len(tools) == 6
        tool_names = [t.name for t in tools]
        assert "generate_solutions" in tool_names
        assert "evaluate_solution" in tool_names
        assert "rank_solutions" in tool_names
        assert "refine_solution" in tool_names
        assert "validate_with_power_flow" in tool_names
        assert "generate_comparison_table" in tool_names

    def test_tools_are_callable(self):
        """Test that all tools have invoke method"""
        tools = get_brainstorm_tools()
        for tool in tools:
            assert hasattr(tool, "invoke")


class TestCreateBrainstormAgent:
    """Tests for create_brainstorm_agent factory function"""

    def test_factory_signature(self):
        """Test factory function signature"""
        sig = inspect.signature(create_brainstorm_agent)
        params = list(sig.parameters.keys())

        assert "llm" in params
        assert "system_prompt" in params
        assert "additional_tools" in params

    def test_factory_default_values(self):
        """Test factory function default values"""
        sig = inspect.signature(create_brainstorm_agent)

        assert sig.parameters["system_prompt"].default is None
        assert sig.parameters["additional_tools"].default is None

    def test_default_prompt_is_defined(self):
        """Test that default system prompt is defined"""
        assert DEFAULT_SYSTEM_PROMPT is not None
        assert len(DEFAULT_SYSTEM_PROMPT) > 100

    @pytest.mark.skipif(
        True,  # Skip in unit tests - requires full langgraph installation
        reason="Integration test - requires langgraph create_react_agent",
    )
    def test_create_agent_returns_graph(self):
        """Test that create_brainstorm_agent returns a compiled graph"""
        mock_llm = MagicMock()
        mock_llm.bind_tools = MagicMock(return_value=mock_llm)

        agent = create_brainstorm_agent(mock_llm)

        assert agent is not None


class TestSystemPrompt:
    """Tests for system prompt content"""

    def test_prompt_contains_four_phases(self):
        """Test that prompt describes all four phases"""
        assert "发散阶段" in DEFAULT_SYSTEM_PROMPT
        assert "评估阶段" in DEFAULT_SYSTEM_PROMPT
        assert "收敛阶段" in DEFAULT_SYSTEM_PROMPT
        assert "精炼阶段" in DEFAULT_SYSTEM_PROMPT

    def test_prompt_contains_scamper(self):
        """Test that prompt mentions SCAMPER method"""
        assert "SCAMPER" in DEFAULT_SYSTEM_PROMPT

    def test_prompt_contains_evaluation_criteria(self):
        """Test that prompt describes evaluation criteria"""
        assert "安全性" in DEFAULT_SYSTEM_PROMPT
        assert "可行性" in DEFAULT_SYSTEM_PROMPT
        assert "成本" in DEFAULT_SYSTEM_PROMPT
        assert "时效性" in DEFAULT_SYSTEM_PROMPT

    def test_prompt_contains_weights(self):
        """Test that prompt mentions evaluation weights"""
        assert "0.3" in DEFAULT_SYSTEM_PROMPT
        assert "0.2" in DEFAULT_SYSTEM_PROMPT

    def test_prompt_contains_cautions(self):
        """Test that prompt contains cautions"""
        assert "人工确认" in DEFAULT_SYSTEM_PROMPT
        assert "关键操作" in DEFAULT_SYSTEM_PROMPT

    def test_prompt_contains_output_format(self):
        """Test that prompt mentions output format"""
        assert "结构化" in DEFAULT_SYSTEM_PROMPT
        assert "对比表" in DEFAULT_SYSTEM_PROMPT


class TestToolDescriptions:
    """Tests for tool descriptions"""

    def test_generate_solutions_description(self):
        """Test generate_solutions has proper description"""
        assert generate_solutions.description is not None
        assert "发散" in generate_solutions.description
        assert "方案" in generate_solutions.description

    def test_evaluate_solution_description(self):
        """Test evaluate_solution has proper description"""
        assert evaluate_solution.description is not None
        assert "评估" in evaluate_solution.description
        assert "评分" in evaluate_solution.description

    def test_rank_solutions_description(self):
        """Test rank_solutions has proper description"""
        assert rank_solutions.description is not None
        assert "排序" in rank_solutions.description

    def test_refine_solution_description(self):
        """Test refine_solution has proper description"""
        assert refine_solution.description is not None
        assert "精炼" in refine_solution.description

    def test_validate_with_power_flow_description(self):
        """Test validate_with_power_flow has proper description"""
        assert validate_with_power_flow.description is not None
        assert "潮流" in validate_with_power_flow.description

    def test_generate_comparison_table_description(self):
        """Test generate_comparison_table has proper description"""
        assert generate_comparison_table.description is not None
        assert "对比表" in generate_comparison_table.description
