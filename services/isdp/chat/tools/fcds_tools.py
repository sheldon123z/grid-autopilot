"""
FCDS Service Tools

Tool definitions for Fault Collaborative Decision System services.
Includes alarm fusion, situation awareness, fault diagnosis, decision support,
evaluation, explanation, and execution monitoring tools.
"""

import os
from typing import Optional

from .base import (
    BaseTool,
    HttpToolAdapter,
    RiskLevel,
    ToolCategory,
)
from .registry import (
    GridToolRegistry,
    ToolDefinition,
    get_tool_registry,
)

# Per-service endpoints (configurable via environment)
# Each FCDS sub-service runs on a separate port per CLAUDE.md spec.
FCDS_ALARM_FUSION_URL = os.getenv("FCDS_ALARM_FUSION_URL", "http://localhost:8201")
FCDS_SITUATION_URL = os.getenv("FCDS_SITUATION_URL", "http://localhost:8202")
FCDS_DIAGNOSIS_URL = os.getenv("FCDS_DIAGNOSIS_URL", "http://localhost:8203")
FCDS_DECISION_URL = os.getenv("FCDS_DECISION_URL", "http://localhost:8204")
FCDS_EXPLANATION_URL = os.getenv("FCDS_EXPLANATION_URL", "http://localhost:8113")
FCDS_EXECUTION_URL = os.getenv("FCDS_EXECUTION_URL", "http://localhost:8114")


def create_fcds_tools(registry: Optional[GridToolRegistry] = None) -> list[BaseTool]:
    """Create and register all FCDS tools"""
    if registry is None:
        registry = get_tool_registry()

    tools = []

    # ============ Alarm Fusion Tools ============

    # Fetch active alarms
    fetch_active_alarms = HttpToolAdapter(
        name="fetch_active_alarms",
        description="获取当前活跃告警列表，支持按严重程度、区域等过滤。",
        base_url=FCDS_ALARM_FUSION_URL,
        endpoint="/api/v1/alarm-fusion/active",
        method="GET",
        category=ToolCategory.DATA_QUERY,
        parameters_schema={
            "type": "object",
            "properties": {
                "severity": {
                    "type": "array",
                    "items": {
                        "type": "string",
                        "enum": ["critical", "major", "minor", "warning", "info"],
                    },
                    "description": "告警严重程度过滤",
                },
                "region": {
                    "type": "string",
                    "description": "区域代码",
                },
                "device_type": {
                    "type": "string",
                    "description": "设备类型过滤",
                },
                "time_range": {
                    "type": "object",
                    "properties": {
                        "start": {"type": "string", "format": "date-time"},
                        "end": {"type": "string", "format": "date-time"},
                    },
                },
                "limit": {
                    "type": "integer",
                    "minimum": 1,
                    "maximum": 500,
                },
            },
            "required": [],
        },
    )
    registry.register(
        fetch_active_alarms,
        ToolDefinition(
            name="fetch_active_alarms",
            description="获取活跃告警列表",
            module="fcds",
            sub_module="alarm-fusion",
            category=ToolCategory.DATA_QUERY,
            tags=["alarm", "active", "monitoring"],
        ),
    )
    tools.append(fetch_active_alarms)

    # Cluster alarms
    cluster_alarms = HttpToolAdapter(
        name="cluster_alarms",
        description="对告警进行聚类分析，识别关联告警组。",
        base_url=FCDS_ALARM_FUSION_URL,
        endpoint="/api/v1/alarm-fusion/cluster",
        method="POST",
        category=ToolCategory.ANALYSIS,
        parameters_schema={
            "type": "object",
            "properties": {
                "alarm_ids": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "告警ID列表",
                },
                "clustering_method": {
                    "type": "string",
                    "enum": ["temporal", "topological", "semantic", "hybrid"],
                    "description": "聚类方法",
                },
                "time_window_seconds": {
                    "type": "integer",
                    "minimum": 1,
                    "maximum": 3600,
                    "description": "时间窗口(秒)",
                },
            },
            "required": ["alarm_ids"],
        },
    )
    registry.register(
        cluster_alarms,
        ToolDefinition(
            name="cluster_alarms",
            description="告警聚类分析",
            module="fcds",
            sub_module="alarm-fusion",
            category=ToolCategory.ANALYSIS,
            tags=["alarm", "clustering", "correlation"],
        ),
    )
    tools.append(cluster_alarms)

    # Correlate alarms
    correlate_alarms = HttpToolAdapter(
        name="correlate_alarms",
        description="分析告警之间的因果关系。",
        base_url=FCDS_ALARM_FUSION_URL,
        endpoint="/api/v1/alarm-fusion/correlate",
        method="POST",
        category=ToolCategory.ANALYSIS,
        parameters_schema={
            "type": "object",
            "properties": {
                "alarm_ids": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "告警ID列表",
                },
                "analysis_depth": {
                    "type": "string",
                    "enum": ["shallow", "deep"],
                    "description": "分析深度",
                },
            },
            "required": ["alarm_ids"],
        },
    )
    registry.register(
        correlate_alarms,
        ToolDefinition(
            name="correlate_alarms",
            description="告警关联分析",
            module="fcds",
            sub_module="alarm-fusion",
            category=ToolCategory.ANALYSIS,
            tags=["alarm", "correlation", "causality"],
        ),
    )
    tools.append(correlate_alarms)

    # Acknowledge alarm
    acknowledge_alarm = HttpToolAdapter(
        name="acknowledge_alarm",
        description="确认告警，标记为已处理。",
        base_url=FCDS_ALARM_FUSION_URL,
        endpoint="/api/v1/alarm-fusion/acknowledge",
        method="POST",
        category=ToolCategory.DATA_MUTATION,
        risk_level=RiskLevel.LOW,
        parameters_schema={
            "type": "object",
            "properties": {
                "alarm_ids": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "告警ID列表",
                },
                "note": {
                    "type": "string",
                    "description": "处理备注",
                },
            },
            "required": ["alarm_ids"],
        },
    )
    registry.register(
        acknowledge_alarm,
        ToolDefinition(
            name="acknowledge_alarm",
            description="确认告警",
            module="fcds",
            sub_module="alarm-fusion",
            category=ToolCategory.DATA_MUTATION,
            tags=["alarm", "acknowledge", "action"],
        ),
    )
    tools.append(acknowledge_alarm)

    # ============ Situation Awareness Tools ============

    # Get grid situation
    get_grid_situation = HttpToolAdapter(
        name="get_grid_situation",
        description="获取电网运行态势概览。",
        base_url=FCDS_SITUATION_URL,
        endpoint="/api/v1/situation/overview",
        method="GET",
        category=ToolCategory.DATA_QUERY,
        parameters_schema={
            "type": "object",
            "properties": {
                "region": {
                    "type": "string",
                    "description": "区域代码",
                },
                "include_forecast": {
                    "type": "boolean",
                    "description": "是否包含预测",
                },
            },
            "required": [],
        },
    )
    registry.register(
        get_grid_situation,
        ToolDefinition(
            name="get_grid_situation",
            description="获取电网态势概览",
            module="fcds",
            sub_module="situation",
            category=ToolCategory.DATA_QUERY,
            tags=["situation", "overview", "monitoring"],
        ),
    )
    tools.append(get_grid_situation)

    # Assess risk level
    assess_risk_level = HttpToolAdapter(
        name="assess_risk_level",
        description="评估当前电网运行风险等级。",
        base_url=FCDS_SITUATION_URL,
        endpoint="/api/v1/situation/risk-level",
        method="GET",
        category=ToolCategory.ANALYSIS,
        parameters_schema={
            "type": "object",
            "properties": {
                "region": {
                    "type": "string",
                    "description": "区域代码",
                },
                "factors": {
                    "type": "array",
                    "items": {
                        "type": "string",
                        "enum": ["weather", "load", "equipment", "cyber"],
                    },
                    "description": "考虑的风险因素",
                },
            },
            "required": [],
        },
    )
    registry.register(
        assess_risk_level,
        ToolDefinition(
            name="assess_risk_level",
            description="评估风险等级",
            module="fcds",
            sub_module="situation",
            category=ToolCategory.ANALYSIS,
            tags=["situation", "risk", "assessment"],
        ),
    )
    tools.append(assess_risk_level)

    # Predict situation
    predict_situation = HttpToolAdapter(
        name="predict_situation",
        description="预测未来时间段的电网态势。",
        base_url=FCDS_SITUATION_URL,
        endpoint="/api/v1/situation/predict",
        method="POST",
        category=ToolCategory.ANALYSIS,
        timeout_seconds=60,
        parameters_schema={
            "type": "object",
            "properties": {
                "horizon": {
                    "type": "string",
                    "enum": ["1h", "4h", "8h", "24h"],
                    "description": "预测时间范围",
                },
                "scenarios": {
                    "type": "array",
                    "items": {"type": "object"},
                    "description": "预测场景",
                },
            },
            "required": ["horizon"],
        },
    )
    registry.register(
        predict_situation,
        ToolDefinition(
            name="predict_situation",
            description="预测电网态势",
            module="fcds",
            sub_module="situation",
            category=ToolCategory.ANALYSIS,
            tags=["situation", "prediction", "forecast"],
        ),
    )
    tools.append(predict_situation)

    # ============ Diagnosis Tools ============

    # Diagnose fault
    diagnose_fault = HttpToolAdapter(
        name="diagnose_fault",
        description="诊断故障类型和位置。",
        base_url=FCDS_DIAGNOSIS_URL,
        endpoint="/api/v1/diagnosis/analyze",
        method="POST",
        category=ToolCategory.ANALYSIS,
        timeout_seconds=60,
        parameters_schema={
            "type": "object",
            "properties": {
                "alarm_cluster_id": {
                    "type": "string",
                    "description": "告警聚类ID",
                },
                "symptom_description": {
                    "type": "string",
                    "description": "故障现象描述",
                },
                "suspected_devices": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "疑似故障设备",
                },
                "include_evidence": {
                    "type": "boolean",
                    "description": "是否包含诊断依据",
                },
            },
            "required": ["alarm_cluster_id"],
        },
    )
    registry.register(
        diagnose_fault,
        ToolDefinition(
            name="diagnose_fault",
            description="诊断故障",
            module="fcds",
            sub_module="diagnosis",
            category=ToolCategory.ANALYSIS,
            tags=["diagnosis", "fault", "analysis"],
        ),
    )
    tools.append(diagnose_fault)

    # Trace root cause
    trace_root_cause = HttpToolAdapter(
        name="trace_root_cause",
        description="追踪故障根因。",
        base_url=FCDS_DIAGNOSIS_URL,
        endpoint="/api/v1/diagnosis/root-cause",
        method="POST",
        category=ToolCategory.ANALYSIS,
        timeout_seconds=90,
        parameters_schema={
            "type": "object",
            "properties": {
                "fault_id": {
                    "type": "string",
                    "description": "故障ID",
                },
                "analysis_method": {
                    "type": "string",
                    "enum": ["rule_based", "ml_based", "hybrid"],
                    "description": "分析方法",
                },
                "trace_depth": {
                    "type": "integer",
                    "minimum": 1,
                    "maximum": 10,
                    "description": "追溯深度",
                },
            },
            "required": ["fault_id"],
        },
    )
    registry.register(
        trace_root_cause,
        ToolDefinition(
            name="trace_root_cause",
            description="追踪故障根因",
            module="fcds",
            sub_module="diagnosis",
            category=ToolCategory.ANALYSIS,
            tags=["diagnosis", "root_cause", "trace"],
        ),
    )
    tools.append(trace_root_cause)

    # Analyze fault impact
    analyze_fault_impact = HttpToolAdapter(
        name="analyze_fault_impact",
        description="分析故障影响范围和程度。",
        base_url=FCDS_DIAGNOSIS_URL,
        endpoint="/api/v1/diagnosis/impact",
        method="POST",
        category=ToolCategory.ANALYSIS,
        parameters_schema={
            "type": "object",
            "properties": {
                "fault_id": {
                    "type": "string",
                    "description": "故障ID",
                },
                "impact_types": {
                    "type": "array",
                    "items": {
                        "type": "string",
                        "enum": ["load_loss", "equipment", "stability", "economic"],
                    },
                    "description": "影响类型",
                },
            },
            "required": ["fault_id"],
        },
    )
    registry.register(
        analyze_fault_impact,
        ToolDefinition(
            name="analyze_fault_impact",
            description="分析故障影响",
            module="fcds",
            sub_module="diagnosis",
            category=ToolCategory.ANALYSIS,
            tags=["diagnosis", "impact", "analysis"],
        ),
    )
    tools.append(analyze_fault_impact)

    # ============ Decision Tools ============

    # Generate disposal plans
    generate_disposal_plans = HttpToolAdapter(
        name="generate_disposal_plans",
        description="生成故障处置方案。",
        base_url=FCDS_DECISION_URL,
        endpoint="/api/v1/decision/generate",
        method="POST",
        category=ToolCategory.GENERATION,
        risk_level=RiskLevel.HIGH,
        timeout_seconds=90,
        parameters_schema={
            "type": "object",
            "properties": {
                "fault_id": {
                    "type": "string",
                    "description": "故障ID",
                },
                "objectives": {
                    "type": "array",
                    "items": {
                        "type": "string",
                        "enum": [
                            "minimize_outage",
                            "maximize_safety",
                            "minimize_cost",
                            "fast_recovery",
                        ],
                    },
                    "description": "优化目标",
                },
                "constraints": {
                    "type": "object",
                    "description": "约束条件",
                },
                "num_plans": {
                    "type": "integer",
                    "minimum": 1,
                    "maximum": 5,
                    "description": "生成方案数量",
                },
            },
            "required": ["fault_id"],
        },
    )
    registry.register(
        generate_disposal_plans,
        ToolDefinition(
            name="generate_disposal_plans",
            description="生成处置方案",
            module="fcds",
            sub_module="decision",
            category=ToolCategory.GENERATION,
            risk_level=RiskLevel.HIGH,
            tags=["decision", "plan", "generation"],
        ),
    )
    tools.append(generate_disposal_plans)

    # Compare plans
    compare_plans = HttpToolAdapter(
        name="compare_plans",
        description="比较多个处置方案的优劣。",
        base_url=FCDS_DECISION_URL,
        endpoint="/api/v1/decision/compare",
        method="POST",
        category=ToolCategory.ANALYSIS,
        parameters_schema={
            "type": "object",
            "properties": {
                "plan_ids": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "方案ID列表",
                },
                "comparison_criteria": {
                    "type": "array",
                    "items": {
                        "type": "string",
                        "enum": ["safety", "speed", "cost", "reliability", "complexity"],
                    },
                    "description": "比较标准",
                },
            },
            "required": ["plan_ids"],
        },
    )
    registry.register(
        compare_plans,
        ToolDefinition(
            name="compare_plans",
            description="比较处置方案",
            module="fcds",
            sub_module="decision",
            category=ToolCategory.ANALYSIS,
            tags=["decision", "comparison", "analysis"],
        ),
    )
    tools.append(compare_plans)

    # Recommend plan
    recommend_plan = HttpToolAdapter(
        name="recommend_plan",
        description="推荐最优处置方案。",
        base_url=FCDS_DECISION_URL,
        endpoint="/api/v1/decision/recommend",
        method="POST",
        category=ToolCategory.ANALYSIS,
        parameters_schema={
            "type": "object",
            "properties": {
                "fault_id": {
                    "type": "string",
                    "description": "故障ID",
                },
                "priority": {
                    "type": "string",
                    "enum": ["safety_first", "speed_first", "balanced"],
                    "description": "优先策略",
                },
            },
            "required": ["fault_id"],
        },
    )
    registry.register(
        recommend_plan,
        ToolDefinition(
            name="recommend_plan",
            description="推荐处置方案",
            module="fcds",
            sub_module="decision",
            category=ToolCategory.ANALYSIS,
            tags=["decision", "recommendation", "optimization"],
        ),
    )
    tools.append(recommend_plan)

    # ============ Evaluation Tools ============

    # Evaluate plan safety
    evaluate_plan_safety = HttpToolAdapter(
        name="evaluate_plan_safety",
        description="评估处置方案的安全性。",
        base_url=FCDS_SITUATION_URL,
        endpoint="/api/v1/evaluation/safety",
        method="POST",
        category=ToolCategory.VALIDATION,
        timeout_seconds=60,
        parameters_schema={
            "type": "object",
            "properties": {
                "plan_id": {
                    "type": "string",
                    "description": "方案ID",
                },
                "evaluation_aspects": {
                    "type": "array",
                    "items": {
                        "type": "string",
                        "enum": ["personnel", "equipment", "system", "environment"],
                    },
                    "description": "评估方面",
                },
            },
            "required": ["plan_id"],
        },
    )
    registry.register(
        evaluate_plan_safety,
        ToolDefinition(
            name="evaluate_plan_safety",
            description="评估方案安全性",
            module="fcds",
            sub_module="evaluation",
            category=ToolCategory.VALIDATION,
            tags=["evaluation", "safety", "validation"],
        ),
    )
    tools.append(evaluate_plan_safety)

    # Simulate plan execution
    simulate_plan_execution = HttpToolAdapter(
        name="simulate_plan_execution",
        description="仿真模拟方案执行效果。",
        base_url=FCDS_SITUATION_URL,
        endpoint="/api/v1/evaluation/simulate",
        method="POST",
        category=ToolCategory.ANALYSIS,
        timeout_seconds=120,
        parameters_schema={
            "type": "object",
            "properties": {
                "plan_id": {
                    "type": "string",
                    "description": "方案ID",
                },
                "simulation_duration_seconds": {
                    "type": "integer",
                    "minimum": 1,
                    "maximum": 3600,
                    "description": "仿真时长",
                },
                "include_contingencies": {
                    "type": "boolean",
                    "description": "是否包含意外情况",
                },
            },
            "required": ["plan_id"],
        },
    )
    registry.register(
        simulate_plan_execution,
        ToolDefinition(
            name="simulate_plan_execution",
            description="仿真方案执行",
            module="fcds",
            sub_module="evaluation",
            category=ToolCategory.ANALYSIS,
            tags=["evaluation", "simulation", "forecast"],
        ),
    )
    tools.append(simulate_plan_execution)

    # ============ Explanation Tools ============

    # Explain diagnosis
    explain_diagnosis = HttpToolAdapter(
        name="explain_diagnosis",
        description="解释故障诊断结论和推理过程。",
        base_url=FCDS_EXPLANATION_URL,
        endpoint="/api/v1/explanation/diagnosis",
        method="POST",
        category=ToolCategory.GENERATION,
        parameters_schema={
            "type": "object",
            "properties": {
                "diagnosis_id": {
                    "type": "string",
                    "description": "诊断ID",
                },
                "explanation_style": {
                    "type": "string",
                    "enum": ["technical", "simplified", "detailed"],
                    "description": "解释风格",
                },
                "include_evidence": {
                    "type": "boolean",
                    "description": "是否包含证据",
                },
            },
            "required": ["diagnosis_id"],
        },
    )
    registry.register(
        explain_diagnosis,
        ToolDefinition(
            name="explain_diagnosis",
            description="解释诊断结论",
            module="fcds",
            sub_module="explanation",
            category=ToolCategory.GENERATION,
            tags=["explanation", "diagnosis", "reasoning"],
        ),
    )
    tools.append(explain_diagnosis)

    # Explain plan rationale
    explain_plan_rationale = HttpToolAdapter(
        name="explain_plan_rationale",
        description="解释处置方案的设计依据。",
        base_url=FCDS_EXPLANATION_URL,
        endpoint="/api/v1/explanation/plan",
        method="POST",
        category=ToolCategory.GENERATION,
        parameters_schema={
            "type": "object",
            "properties": {
                "plan_id": {
                    "type": "string",
                    "description": "方案ID",
                },
                "focus_aspects": {
                    "type": "array",
                    "items": {
                        "type": "string",
                        "enum": ["safety", "sequence", "alternatives", "risks"],
                    },
                    "description": "关注方面",
                },
            },
            "required": ["plan_id"],
        },
    )
    registry.register(
        explain_plan_rationale,
        ToolDefinition(
            name="explain_plan_rationale",
            description="解释方案依据",
            module="fcds",
            sub_module="explanation",
            category=ToolCategory.GENERATION,
            tags=["explanation", "plan", "rationale"],
        ),
    )
    tools.append(explain_plan_rationale)

    # Generate incident report
    generate_incident_report = HttpToolAdapter(
        name="generate_incident_report",
        description="生成事故/故障报告。",
        base_url=FCDS_EXPLANATION_URL,
        endpoint="/api/v1/explanation/report",
        method="POST",
        category=ToolCategory.GENERATION,
        parameters_schema={
            "type": "object",
            "properties": {
                "incident_id": {
                    "type": "string",
                    "description": "事故/故障ID",
                },
                "report_type": {
                    "type": "string",
                    "enum": ["preliminary", "detailed", "executive"],
                    "description": "报告类型",
                },
                "include_recommendations": {
                    "type": "boolean",
                    "description": "是否包含改进建议",
                },
            },
            "required": ["incident_id"],
        },
    )
    registry.register(
        generate_incident_report,
        ToolDefinition(
            name="generate_incident_report",
            description="生成事故报告",
            module="fcds",
            sub_module="explanation",
            category=ToolCategory.GENERATION,
            tags=["explanation", "report", "documentation"],
        ),
    )
    tools.append(generate_incident_report)

    # ============ Execution Tools ============

    # Execute plan step
    execute_plan_step = HttpToolAdapter(
        name="execute_plan_step",
        description="执行处置方案的单个步骤。",
        base_url=FCDS_EXECUTION_URL,
        endpoint="/api/v1/execution/step",
        method="POST",
        category=ToolCategory.EXECUTION,
        risk_level=RiskLevel.CRITICAL,
        requires_confirmation=True,
        timeout_seconds=60,
        parameters_schema={
            "type": "object",
            "properties": {
                "plan_id": {
                    "type": "string",
                    "description": "方案ID",
                },
                "step_id": {
                    "type": "string",
                    "description": "步骤ID",
                },
                "execution_mode": {
                    "type": "string",
                    "enum": ["auto", "supervised", "manual"],
                    "description": "执行模式",
                },
            },
            "required": ["plan_id", "step_id"],
        },
    )
    registry.register(
        execute_plan_step,
        ToolDefinition(
            name="execute_plan_step",
            description="执行方案步骤",
            module="fcds",
            sub_module="execution",
            category=ToolCategory.EXECUTION,
            risk_level=RiskLevel.CRITICAL,
            requires_confirmation=True,
            tags=["execution", "step", "action"],
        ),
    )
    tools.append(execute_plan_step)

    # Monitor execution progress
    monitor_execution_progress = HttpToolAdapter(
        name="monitor_execution_progress",
        description="监控方案执行进度。",
        base_url=FCDS_EXECUTION_URL,
        endpoint="/api/v1/execution/progress",
        method="GET",
        category=ToolCategory.DATA_QUERY,
        parameters_schema={
            "type": "object",
            "properties": {
                "execution_id": {
                    "type": "string",
                    "description": "执行ID",
                },
            },
            "required": ["execution_id"],
        },
    )
    registry.register(
        monitor_execution_progress,
        ToolDefinition(
            name="monitor_execution_progress",
            description="监控执行进度",
            module="fcds",
            sub_module="execution",
            category=ToolCategory.DATA_QUERY,
            tags=["execution", "monitoring", "progress"],
        ),
    )
    tools.append(monitor_execution_progress)

    # Pause execution
    pause_execution = HttpToolAdapter(
        name="pause_plan_execution",
        description="暂停方案执行。",
        base_url=FCDS_EXECUTION_URL,
        endpoint="/api/v1/execution/pause",
        method="POST",
        category=ToolCategory.EXECUTION,
        risk_level=RiskLevel.MEDIUM,
        parameters_schema={
            "type": "object",
            "properties": {
                "execution_id": {
                    "type": "string",
                    "description": "执行ID",
                },
                "reason": {
                    "type": "string",
                    "description": "暂停原因",
                },
            },
            "required": ["execution_id"],
        },
    )
    registry.register(
        pause_execution,
        ToolDefinition(
            name="pause_plan_execution",
            description="暂停方案执行",
            module="fcds",
            sub_module="execution",
            category=ToolCategory.EXECUTION,
            risk_level=RiskLevel.MEDIUM,
            tags=["execution", "control", "pause"],
        ),
    )
    tools.append(pause_execution)

    # Rollback execution
    rollback_execution = HttpToolAdapter(
        name="rollback_execution",
        description="回滚已执行的操作。",
        base_url=FCDS_EXECUTION_URL,
        endpoint="/api/v1/execution/rollback",
        method="POST",
        category=ToolCategory.EXECUTION,
        risk_level=RiskLevel.CRITICAL,
        requires_confirmation=True,
        timeout_seconds=120,
        parameters_schema={
            "type": "object",
            "properties": {
                "execution_id": {
                    "type": "string",
                    "description": "执行ID",
                },
                "rollback_to_step": {
                    "type": "string",
                    "description": "回滚到指定步骤",
                },
            },
            "required": ["execution_id"],
        },
    )
    registry.register(
        rollback_execution,
        ToolDefinition(
            name="rollback_execution",
            description="回滚执行操作",
            module="fcds",
            sub_module="execution",
            category=ToolCategory.EXECUTION,
            risk_level=RiskLevel.CRITICAL,
            requires_confirmation=True,
            tags=["execution", "rollback", "recovery"],
        ),
    )
    tools.append(rollback_execution)

    return tools


def init_fcds_tools() -> int:
    """Initialize all FCDS tools and return count"""
    tools = create_fcds_tools()
    return len(tools)
