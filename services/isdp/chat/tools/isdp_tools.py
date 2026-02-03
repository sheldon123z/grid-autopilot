"""
ISDP Service Tools

Tool definitions for Intelligent Scheduling Decision Platform services.
Includes scheduling, risk checking, ticket generation, retrieval,
autopilot, and task graph tools.
"""

import os
from typing import Optional

from .base import (
    BaseTool,
    HttpToolAdapter,
    RiskLevel,
    ToolCategory,
)
from .multi_agent_tool import MultiAgentOrchestrateTool
from .registry import (
    GridToolRegistry,
    ToolDefinition,
    get_tool_registry,
)

# Default service endpoints (configurable via environment)
# Each ISDP service runs on its own port per CLAUDE.md port spec
ISDP_SCHEDULING_URL = os.getenv("ISDP_SCHEDULING_URL", "http://localhost:8103")
ISDP_RISK_CHECK_URL = os.getenv("ISDP_RISK_CHECK_URL", "http://localhost:8104")
ISDP_TICKET_GEN_URL = os.getenv("ISDP_TICKET_GEN_URL", "http://localhost:8105")
ISDP_RETRIEVAL_URL = os.getenv("ISDP_RETRIEVAL_URL", "http://localhost:8102")
ISDP_AUTOPILOT_URL = os.getenv("ISDP_AUTOPILOT_URL", "http://localhost:8111")
ISDP_TASK_GRAPH_URL = os.getenv("ISDP_TASK_GRAPH_URL", "http://localhost:8106")


def create_isdp_tools(registry: Optional[GridToolRegistry] = None) -> list[BaseTool]:
    """Create and register all ISDP tools"""
    if registry is None:
        registry = get_tool_registry()

    tools = []

    # ============ Scheduling Tools ============

    # Generate maintenance plan
    generate_maintenance_plan = HttpToolAdapter(
        name="generate_maintenance_plan",
        description="生成检修计划，考虑设备状态、人员资源和电网约束。",
        base_url=ISDP_SCHEDULING_URL,
        endpoint="/api/v1/scheduling/generate",
        method="POST",
        category=ToolCategory.GENERATION,
        risk_level=RiskLevel.MEDIUM,
        timeout_seconds=60,
        parameters_schema={
            "type": "object",
            "properties": {
                "device_ids": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "待检修设备ID列表",
                },
                "time_window": {
                    "type": "object",
                    "properties": {
                        "start": {"type": "string", "format": "date-time"},
                        "end": {"type": "string", "format": "date-time"},
                    },
                    "description": "计划时间窗口",
                },
                "priority": {
                    "type": "string",
                    "enum": ["urgent", "high", "normal", "low"],
                    "description": "优先级",
                },
                "constraints": {
                    "type": "object",
                    "description": "附加约束条件",
                },
            },
            "required": ["device_ids", "time_window"],
        },
    )
    registry.register(
        generate_maintenance_plan,
        ToolDefinition(
            name="generate_maintenance_plan",
            description="生成检修计划",
            module="isdp",
            sub_module="scheduling",
            category=ToolCategory.GENERATION,
            risk_level=RiskLevel.MEDIUM,
            tags=["scheduling", "maintenance", "plan"],
        ),
    )
    tools.append(generate_maintenance_plan)

    # ============ Multi-Agent Orchestration ============

    multi_agent_orchestrate = MultiAgentOrchestrateTool()
    registry.register(
        multi_agent_orchestrate,
        ToolDefinition(
            name="multi_agent_orchestrate",
            description="多智能体协同处理复杂任务",
            module="isdp",
            sub_module="multi-agent",
            category=ToolCategory.ANALYSIS,
            risk_level=RiskLevel.MEDIUM,
            tags=["multi-agent", "collaboration", "planning"],
        ),
    )
    tools.append(multi_agent_orchestrate)

    # Check schedule conflicts
    check_schedule_conflicts = HttpToolAdapter(
        name="check_schedule_conflicts",
        description="检查计划时间冲突和资源冲突。",
        base_url=ISDP_SCHEDULING_URL,
        endpoint="/api/v1/scheduling/conflicts",
        method="POST",
        category=ToolCategory.VALIDATION,
        parameters_schema={
            "type": "object",
            "properties": {
                "plan_id": {
                    "type": "string",
                    "description": "计划ID",
                },
                "time_range": {
                    "type": "object",
                    "properties": {
                        "start": {"type": "string", "format": "date-time"},
                        "end": {"type": "string", "format": "date-time"},
                    },
                },
                "check_types": {
                    "type": "array",
                    "items": {
                        "type": "string",
                        "enum": ["time", "resource", "equipment", "crew"],
                    },
                    "description": "检查类型",
                },
            },
            "required": ["plan_id"],
        },
    )
    registry.register(
        check_schedule_conflicts,
        ToolDefinition(
            name="check_schedule_conflicts",
            description="检查计划冲突",
            module="isdp",
            sub_module="scheduling",
            category=ToolCategory.VALIDATION,
            tags=["scheduling", "conflict", "validation"],
        ),
    )
    tools.append(check_schedule_conflicts)

    # Optimize schedule
    optimize_schedule = HttpToolAdapter(
        name="optimize_schedule",
        description="优化检修计划安排，最小化停电影响。",
        base_url=ISDP_SCHEDULING_URL,
        endpoint="/api/v1/scheduling/optimize",
        method="POST",
        category=ToolCategory.ANALYSIS,
        timeout_seconds=120,
        parameters_schema={
            "type": "object",
            "properties": {
                "plan_id": {
                    "type": "string",
                    "description": "计划ID",
                },
                "optimization_goals": {
                    "type": "array",
                    "items": {
                        "type": "string",
                        "enum": [
                            "minimize_outage",
                            "minimize_cost",
                            "balance_load",
                            "maximize_reliability",
                        ],
                    },
                    "description": "优化目标",
                },
                "constraints": {
                    "type": "object",
                    "description": "优化约束",
                },
            },
            "required": ["plan_id"],
        },
    )
    registry.register(
        optimize_schedule,
        ToolDefinition(
            name="optimize_schedule",
            description="优化检修计划",
            module="isdp",
            sub_module="scheduling",
            category=ToolCategory.ANALYSIS,
            tags=["scheduling", "optimization", "plan"],
        ),
    )
    tools.append(optimize_schedule)

    # Query maintenance plans
    query_maintenance_plans = HttpToolAdapter(
        name="query_maintenance_plans",
        description="查询已有的检修计划。",
        base_url=ISDP_SCHEDULING_URL,
        endpoint="/api/v1/scheduling/plans",
        method="GET",
        category=ToolCategory.DATA_QUERY,
        parameters_schema={
            "type": "object",
            "properties": {
                "status": {
                    "type": "string",
                    "enum": ["draft", "pending", "approved", "executing", "completed", "cancelled"],
                    "description": "计划状态",
                },
                "time_range": {
                    "type": "object",
                    "properties": {
                        "start": {"type": "string", "format": "date-time"},
                        "end": {"type": "string", "format": "date-time"},
                    },
                },
                "device_ids": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "设备ID过滤",
                },
                "limit": {
                    "type": "integer",
                    "minimum": 1,
                    "maximum": 100,
                },
            },
            "required": [],
        },
    )
    registry.register(
        query_maintenance_plans,
        ToolDefinition(
            name="query_maintenance_plans",
            description="查询检修计划",
            module="isdp",
            sub_module="scheduling",
            category=ToolCategory.DATA_QUERY,
            tags=["scheduling", "query", "plan"],
        ),
    )
    tools.append(query_maintenance_plans)

    # ============ Risk Check Tools ============

    # Assess grid risk
    assess_grid_risk = HttpToolAdapter(
        name="assess_grid_risk",
        description="评估电网运行风险，包括N-1校核、稳定性分析等。",
        base_url=ISDP_RISK_CHECK_URL,
        endpoint="/api/v1/risk-check/assess",
        method="POST",
        category=ToolCategory.ANALYSIS,
        risk_level=RiskLevel.LOW,
        timeout_seconds=60,
        parameters_schema={
            "type": "object",
            "properties": {
                "scenario": {
                    "type": "object",
                    "properties": {
                        "outage_devices": {"type": "array", "items": {"type": "string"}},
                        "load_level": {"type": "number"},
                        "generation_profile": {"type": "object"},
                    },
                    "description": "评估场景",
                },
                "check_types": {
                    "type": "array",
                    "items": {
                        "type": "string",
                        "enum": ["n-1", "voltage", "thermal", "stability", "short_circuit"],
                    },
                    "description": "检查类型",
                },
            },
            "required": ["scenario"],
        },
    )
    registry.register(
        assess_grid_risk,
        ToolDefinition(
            name="assess_grid_risk",
            description="评估电网运行风险",
            module="isdp",
            sub_module="risk-check",
            category=ToolCategory.ANALYSIS,
            tags=["risk", "assessment", "security"],
        ),
    )
    tools.append(assess_grid_risk)

    # Run power flow
    run_power_flow = HttpToolAdapter(
        name="run_power_flow",
        description="执行潮流计算，分析电压和功率分布。",
        base_url=ISDP_RISK_CHECK_URL,
        endpoint="/api/v1/risk-check/power-flow",
        method="POST",
        category=ToolCategory.ANALYSIS,
        timeout_seconds=60,
        parameters_schema={
            "type": "object",
            "properties": {
                "scenario_id": {
                    "type": "string",
                    "description": "场景ID",
                },
                "method": {
                    "type": "string",
                    "enum": ["newton_raphson", "fast_decoupled", "dc"],
                    "description": "计算方法",
                },
                "include_contingencies": {
                    "type": "boolean",
                    "description": "是否包含N-1分析",
                },
            },
            "required": [],
        },
    )
    registry.register(
        run_power_flow,
        ToolDefinition(
            name="run_power_flow",
            description="执行潮流计算",
            module="isdp",
            sub_module="risk-check",
            category=ToolCategory.ANALYSIS,
            tags=["power_flow", "calculation", "analysis"],
        ),
    )
    tools.append(run_power_flow)

    # Check thermal limits
    check_thermal_limits = HttpToolAdapter(
        name="check_thermal_limits",
        description="检查线路和变压器的热稳定限制。",
        base_url=ISDP_RISK_CHECK_URL,
        endpoint="/api/v1/risk-check/thermal",
        method="POST",
        category=ToolCategory.VALIDATION,
        parameters_schema={
            "type": "object",
            "properties": {
                "device_ids": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "设备ID列表",
                },
                "load_factor": {
                    "type": "number",
                    "minimum": 0,
                    "maximum": 2,
                    "description": "负载因子",
                },
                "ambient_temperature": {
                    "type": "number",
                    "description": "环境温度(℃)",
                },
            },
            "required": [],
        },
    )
    registry.register(
        check_thermal_limits,
        ToolDefinition(
            name="check_thermal_limits",
            description="检查热稳定限制",
            module="isdp",
            sub_module="risk-check",
            category=ToolCategory.VALIDATION,
            tags=["thermal", "limit", "check"],
        ),
    )
    tools.append(check_thermal_limits)

    # Evaluate safety margin
    evaluate_safety_margin = HttpToolAdapter(
        name="evaluate_safety_margin",
        description="评估安全裕度，计算各项指标的余量。",
        base_url=ISDP_RISK_CHECK_URL,
        endpoint="/api/v1/risk-check/margin",
        method="POST",
        category=ToolCategory.ANALYSIS,
        parameters_schema={
            "type": "object",
            "properties": {
                "metrics": {
                    "type": "array",
                    "items": {
                        "type": "string",
                        "enum": ["voltage", "frequency", "power", "stability"],
                    },
                    "description": "评估指标",
                },
                "region": {
                    "type": "string",
                    "description": "区域",
                },
            },
            "required": [],
        },
    )
    registry.register(
        evaluate_safety_margin,
        ToolDefinition(
            name="evaluate_safety_margin",
            description="评估安全裕度",
            module="isdp",
            sub_module="risk-check",
            category=ToolCategory.ANALYSIS,
            tags=["safety", "margin", "evaluation"],
        ),
    )
    tools.append(evaluate_safety_margin)

    # ============ Ticket Generation Tools ============

    # Generate operation ticket
    generate_operation_ticket = HttpToolAdapter(
        name="generate_operation_ticket",
        description="生成倒闸操作票，包含完整的操作步骤和安全措施。",
        base_url=ISDP_TICKET_GEN_URL,
        endpoint="/api/v1/ticket-gen/operation",
        method="POST",
        category=ToolCategory.GENERATION,
        risk_level=RiskLevel.HIGH,
        requires_confirmation=True,
        timeout_seconds=60,
        parameters_schema={
            "type": "object",
            "properties": {
                "operation_type": {
                    "type": "string",
                    "enum": ["outage", "restoration", "switching", "transfer"],
                    "description": "操作类型",
                },
                "target_devices": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "目标设备列表",
                },
                "purpose": {
                    "type": "string",
                    "description": "操作目的",
                },
                "work_order_id": {
                    "type": "string",
                    "description": "关联工单ID",
                },
            },
            "required": ["operation_type", "target_devices", "purpose"],
        },
    )
    registry.register(
        generate_operation_ticket,
        ToolDefinition(
            name="generate_operation_ticket",
            description="生成倒闸操作票",
            module="isdp",
            sub_module="ticket-gen",
            category=ToolCategory.GENERATION,
            risk_level=RiskLevel.HIGH,
            requires_confirmation=True,
            tags=["ticket", "operation", "switching"],
        ),
    )
    tools.append(generate_operation_ticket)

    # Generate work ticket
    generate_work_ticket = HttpToolAdapter(
        name="generate_work_ticket",
        description="生成工作票，包含安全措施和工作范围。",
        base_url=ISDP_TICKET_GEN_URL,
        endpoint="/api/v1/ticket-gen/work",
        method="POST",
        category=ToolCategory.GENERATION,
        risk_level=RiskLevel.HIGH,
        requires_confirmation=True,
        timeout_seconds=60,
        parameters_schema={
            "type": "object",
            "properties": {
                "work_type": {
                    "type": "string",
                    "enum": ["first_class", "second_class", "emergency"],
                    "description": "工作票类型",
                },
                "work_content": {
                    "type": "string",
                    "description": "工作内容",
                },
                "work_location": {
                    "type": "string",
                    "description": "工作地点",
                },
                "devices": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "涉及设备",
                },
                "crew": {
                    "type": "object",
                    "properties": {
                        "leader": {"type": "string"},
                        "members": {"type": "array", "items": {"type": "string"}},
                    },
                    "description": "工作人员",
                },
                "scheduled_time": {
                    "type": "object",
                    "properties": {
                        "start": {"type": "string", "format": "date-time"},
                        "end": {"type": "string", "format": "date-time"},
                    },
                },
            },
            "required": ["work_type", "work_content", "work_location"],
        },
    )
    registry.register(
        generate_work_ticket,
        ToolDefinition(
            name="generate_work_ticket",
            description="生成工作票",
            module="isdp",
            sub_module="ticket-gen",
            category=ToolCategory.GENERATION,
            risk_level=RiskLevel.HIGH,
            requires_confirmation=True,
            tags=["ticket", "work", "safety"],
        ),
    )
    tools.append(generate_work_ticket)

    # Validate ticket
    validate_ticket = HttpToolAdapter(
        name="validate_ticket",
        description="验证票据的完整性和合规性。",
        base_url=ISDP_TICKET_GEN_URL,
        endpoint="/api/v1/ticket-gen/validate",
        method="POST",
        category=ToolCategory.VALIDATION,
        parameters_schema={
            "type": "object",
            "properties": {
                "ticket_id": {
                    "type": "string",
                    "description": "票据ID",
                },
                "validation_rules": {
                    "type": "array",
                    "items": {
                        "type": "string",
                        "enum": ["completeness", "sequence", "safety", "authorization"],
                    },
                    "description": "验证规则",
                },
            },
            "required": ["ticket_id"],
        },
    )
    registry.register(
        validate_ticket,
        ToolDefinition(
            name="validate_ticket",
            description="验证票据合规性",
            module="isdp",
            sub_module="ticket-gen",
            category=ToolCategory.VALIDATION,
            tags=["ticket", "validation", "compliance"],
        ),
    )
    tools.append(validate_ticket)

    # ============ Retrieval Tools ============

    # Search similar cases
    search_similar_cases = HttpToolAdapter(
        name="search_similar_cases",
        description="搜索相似的历史案例。",
        base_url=ISDP_RETRIEVAL_URL,
        endpoint="/api/v1/retrieval/cases",
        method="POST",
        category=ToolCategory.DATA_QUERY,
        parameters_schema={
            "type": "object",
            "properties": {
                "query": {
                    "type": "string",
                    "description": "搜索查询",
                },
                "case_type": {
                    "type": "string",
                    "enum": ["fault", "maintenance", "operation", "emergency"],
                    "description": "案例类型",
                },
                "filters": {
                    "type": "object",
                    "description": "过滤条件",
                },
                "top_k": {
                    "type": "integer",
                    "minimum": 1,
                    "maximum": 50,
                    "description": "返回数量",
                },
            },
            "required": ["query"],
        },
    )
    registry.register(
        search_similar_cases,
        ToolDefinition(
            name="search_similar_cases",
            description="搜索相似案例",
            module="isdp",
            sub_module="retrieval",
            category=ToolCategory.DATA_QUERY,
            tags=["retrieval", "search", "case"],
        ),
    )
    tools.append(search_similar_cases)

    # Retrieve documents
    retrieve_documents = HttpToolAdapter(
        name="retrieve_documents",
        description="检索相关技术文档和规程。",
        base_url=ISDP_RETRIEVAL_URL,
        endpoint="/api/v1/retrieval/documents",
        method="POST",
        category=ToolCategory.DATA_QUERY,
        parameters_schema={
            "type": "object",
            "properties": {
                "query": {
                    "type": "string",
                    "description": "检索查询",
                },
                "doc_types": {
                    "type": "array",
                    "items": {
                        "type": "string",
                        "enum": ["regulation", "manual", "procedure", "standard"],
                    },
                    "description": "文档类型",
                },
                "top_k": {
                    "type": "integer",
                    "minimum": 1,
                    "maximum": 20,
                },
            },
            "required": ["query"],
        },
    )
    registry.register(
        retrieve_documents,
        ToolDefinition(
            name="retrieve_documents",
            description="检索技术文档",
            module="isdp",
            sub_module="retrieval",
            category=ToolCategory.DATA_QUERY,
            tags=["retrieval", "document", "search"],
        ),
    )
    tools.append(retrieve_documents)

    # ============ Autopilot Tools ============

    # Start autopilot patrol
    start_autopilot_patrol = HttpToolAdapter(
        name="start_autopilot_patrol",
        description="启动自主巡航任务。",
        base_url=ISDP_AUTOPILOT_URL,
        endpoint="/api/v1/autopilot/start",
        method="POST",
        category=ToolCategory.EXECUTION,
        risk_level=RiskLevel.MEDIUM,
        requires_confirmation=True,
        parameters_schema={
            "type": "object",
            "properties": {
                "patrol_type": {
                    "type": "string",
                    "enum": ["routine", "focused", "emergency"],
                    "description": "巡航类型",
                },
                "target_area": {
                    "type": "string",
                    "description": "目标区域",
                },
                "focus_devices": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "重点关注设备",
                },
                "check_items": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "检查项目",
                },
            },
            "required": ["patrol_type"],
        },
    )
    registry.register(
        start_autopilot_patrol,
        ToolDefinition(
            name="start_autopilot_patrol",
            description="启动自主巡航",
            module="isdp",
            sub_module="autopilot",
            category=ToolCategory.EXECUTION,
            risk_level=RiskLevel.MEDIUM,
            requires_confirmation=True,
            tags=["autopilot", "patrol", "execution"],
        ),
    )
    tools.append(start_autopilot_patrol)

    # Get patrol status
    get_patrol_status = HttpToolAdapter(
        name="get_patrol_status",
        description="获取巡航任务状态和进度。",
        base_url=ISDP_AUTOPILOT_URL,
        endpoint="/api/v1/autopilot/status",
        method="GET",
        category=ToolCategory.DATA_QUERY,
        parameters_schema={
            "type": "object",
            "properties": {
                "patrol_id": {
                    "type": "string",
                    "description": "巡航任务ID",
                },
            },
            "required": ["patrol_id"],
        },
    )
    registry.register(
        get_patrol_status,
        ToolDefinition(
            name="get_patrol_status",
            description="获取巡航状态",
            module="isdp",
            sub_module="autopilot",
            category=ToolCategory.DATA_QUERY,
            tags=["autopilot", "status", "query"],
        ),
    )
    tools.append(get_patrol_status)

    # Generate patrol report
    generate_patrol_report = HttpToolAdapter(
        name="generate_patrol_report",
        description="生成巡航报告。",
        base_url=ISDP_AUTOPILOT_URL,
        endpoint="/api/v1/autopilot/report",
        method="POST",
        category=ToolCategory.GENERATION,
        parameters_schema={
            "type": "object",
            "properties": {
                "patrol_id": {
                    "type": "string",
                    "description": "巡航任务ID",
                },
                "report_format": {
                    "type": "string",
                    "enum": ["summary", "detailed", "executive"],
                    "description": "报告格式",
                },
                "include_recommendations": {
                    "type": "boolean",
                    "description": "是否包含建议",
                },
            },
            "required": ["patrol_id"],
        },
    )
    registry.register(
        generate_patrol_report,
        ToolDefinition(
            name="generate_patrol_report",
            description="生成巡航报告",
            module="isdp",
            sub_module="autopilot",
            category=ToolCategory.GENERATION,
            tags=["autopilot", "report", "generation"],
        ),
    )
    tools.append(generate_patrol_report)

    # ============ Task Graph Tools ============

    # Decompose task
    decompose_task = HttpToolAdapter(
        name="decompose_task",
        description="将复杂任务分解为子任务图。",
        base_url=ISDP_TASK_GRAPH_URL,
        endpoint="/api/v1/task-graph/decompose",
        method="POST",
        category=ToolCategory.ANALYSIS,
        parameters_schema={
            "type": "object",
            "properties": {
                "task_description": {
                    "type": "string",
                    "description": "任务描述",
                },
                "context": {
                    "type": "object",
                    "description": "任务上下文",
                },
                "decomposition_depth": {
                    "type": "integer",
                    "minimum": 1,
                    "maximum": 5,
                    "description": "分解深度",
                },
            },
            "required": ["task_description"],
        },
    )
    registry.register(
        decompose_task,
        ToolDefinition(
            name="decompose_task",
            description="分解复杂任务",
            module="isdp",
            sub_module="task-graph",
            category=ToolCategory.ANALYSIS,
            tags=["task", "decomposition", "planning"],
        ),
    )
    tools.append(decompose_task)

    # Analyze task dependencies
    analyze_task_dependencies = HttpToolAdapter(
        name="analyze_task_dependencies",
        description="分析任务之间的依赖关系。",
        base_url=ISDP_TASK_GRAPH_URL,
        endpoint="/api/v1/task-graph/dependencies",
        method="POST",
        category=ToolCategory.ANALYSIS,
        parameters_schema={
            "type": "object",
            "properties": {
                "task_ids": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "任务ID列表",
                },
                "include_implicit": {
                    "type": "boolean",
                    "description": "是否包含隐式依赖",
                },
            },
            "required": ["task_ids"],
        },
    )
    registry.register(
        analyze_task_dependencies,
        ToolDefinition(
            name="analyze_task_dependencies",
            description="分析任务依赖",
            module="isdp",
            sub_module="task-graph",
            category=ToolCategory.ANALYSIS,
            tags=["task", "dependency", "graph"],
        ),
    )
    tools.append(analyze_task_dependencies)

    return tools


def init_isdp_tools() -> int:
    """Initialize all ISDP tools and return count"""
    tools = create_isdp_tools()
    return len(tools)
