"""
Quick Actions

Predefined actions that can be triggered from the frontend UI.
Quick actions provide shortcuts for common operations.
"""

from dataclasses import dataclass, field
from enum import Enum
from typing import Optional


class QuickActionCategory(str, Enum):
    """Quick action categories"""

    QUERY = "query"
    DIAGNOSIS = "diagnosis"
    OPERATION = "operation"
    REPORT = "report"
    MONITORING = "monitoring"


@dataclass
class QuickAction:
    """A quick action definition"""

    id: str
    label: str
    description: str
    category: QuickActionCategory
    icon: str = ""  # Icon identifier for UI
    message_template: str = ""  # Template to generate user message
    params_schema: dict = field(default_factory=dict)  # Parameters the action accepts
    requires_params: bool = False
    module_hint: Optional[str] = None  # Suggested module (gmcp/isdp/fcds)
    tags: list[str] = field(default_factory=list)

    def generate_message(self, params: Optional[dict] = None) -> str:
        """Generate user message from template and params"""
        if not self.message_template:
            return self.label

        message = self.message_template
        if params:
            for key, value in params.items():
                placeholder = "{" + key + "}"
                if placeholder in message:
                    message = message.replace(placeholder, str(value))

        return message


class QuickActionRegistry:
    """Registry for quick actions"""

    _instance: Optional["QuickActionRegistry"] = None

    def __new__(cls):
        if cls._instance is None:
            cls._instance = super().__new__(cls)
            cls._instance._initialized = False
        return cls._instance

    def __init__(self):
        if self._initialized:
            return
        self._actions: dict[str, QuickAction] = {}
        self._initialized = True
        self._register_default_actions()

    def _register_default_actions(self) -> None:
        """Register default quick actions"""

        # ===== Query Actions =====
        self.register(
            QuickAction(
                id="query_realtime_data",
                label="查询实时数据",
                description="查询设备的实时量测数据",
                category=QuickActionCategory.QUERY,
                icon="activity",
                message_template="请查询{device_id}的实时数据",
                params_schema={
                    "type": "object",
                    "properties": {
                        "device_id": {"type": "string", "description": "设备ID"},
                    },
                    "required": ["device_id"],
                },
                requires_params=True,
                module_hint="gmcp",
                tags=["realtime", "data", "query"],
            )
        )

        self.register(
            QuickAction(
                id="query_topology",
                label="查询拓扑结构",
                description="查询电网拓扑连接关系",
                category=QuickActionCategory.QUERY,
                icon="share-2",
                message_template="请显示{region}区域的电网拓扑结构",
                params_schema={
                    "type": "object",
                    "properties": {
                        "region": {"type": "string", "description": "区域代码"},
                    },
                    "required": ["region"],
                },
                requires_params=True,
                module_hint="gmcp",
                tags=["topology", "network", "query"],
            )
        )

        self.register(
            QuickAction(
                id="view_grid_situation",
                label="查看电网态势",
                description="获取当前电网运行态势概览",
                category=QuickActionCategory.QUERY,
                icon="monitor",
                message_template="请显示当前电网运行态势",
                requires_params=False,
                module_hint="fcds",
                tags=["situation", "overview", "monitoring"],
            )
        )

        self.register(
            QuickAction(
                id="view_active_alarms",
                label="查看活跃告警",
                description="获取当前所有活跃告警",
                category=QuickActionCategory.QUERY,
                icon="alert-triangle",
                message_template="请显示当前所有活跃告警",
                requires_params=False,
                module_hint="fcds",
                tags=["alarm", "active", "monitoring"],
            )
        )

        self.register(
            QuickAction(
                id="query_maintenance_plans",
                label="查询检修计划",
                description="查询今日或本周的检修计划",
                category=QuickActionCategory.QUERY,
                icon="calendar",
                message_template="请显示{time_range}的检修计划",
                params_schema={
                    "type": "object",
                    "properties": {
                        "time_range": {
                            "type": "string",
                            "enum": ["今日", "本周", "本月"],
                            "description": "时间范围",
                        },
                    },
                    "required": ["time_range"],
                },
                requires_params=True,
                module_hint="isdp",
                tags=["maintenance", "plan", "schedule"],
            )
        )

        # ===== Diagnosis Actions =====
        self.register(
            QuickAction(
                id="diagnose_alarm",
                label="诊断告警",
                description="对告警进行故障诊断分析",
                category=QuickActionCategory.DIAGNOSIS,
                icon="search",
                message_template="请诊断告警{alarm_id}的故障原因",
                params_schema={
                    "type": "object",
                    "properties": {
                        "alarm_id": {"type": "string", "description": "告警ID"},
                    },
                    "required": ["alarm_id"],
                },
                requires_params=True,
                module_hint="fcds",
                tags=["diagnosis", "alarm", "fault"],
            )
        )

        self.register(
            QuickAction(
                id="analyze_anomaly",
                label="分析异常",
                description="分析设备数据异常",
                category=QuickActionCategory.DIAGNOSIS,
                icon="trending-up",
                message_template="请分析{device_id}设备的数据异常",
                params_schema={
                    "type": "object",
                    "properties": {
                        "device_id": {"type": "string", "description": "设备ID"},
                    },
                    "required": ["device_id"],
                },
                requires_params=True,
                module_hint="gmcp",
                tags=["anomaly", "analysis", "timeseries"],
            )
        )

        self.register(
            QuickAction(
                id="trace_root_cause",
                label="追踪根因",
                description="追踪故障的根本原因",
                category=QuickActionCategory.DIAGNOSIS,
                icon="git-branch",
                message_template="请追踪故障{fault_id}的根本原因",
                params_schema={
                    "type": "object",
                    "properties": {
                        "fault_id": {"type": "string", "description": "故障ID"},
                    },
                    "required": ["fault_id"],
                },
                requires_params=True,
                module_hint="fcds",
                tags=["root_cause", "trace", "diagnosis"],
            )
        )

        self.register(
            QuickAction(
                id="assess_risk",
                label="评估风险",
                description="评估当前电网运行风险",
                category=QuickActionCategory.DIAGNOSIS,
                icon="shield",
                message_template="请评估当前电网运行风险",
                requires_params=False,
                module_hint="isdp",
                tags=["risk", "assessment", "security"],
            )
        )

        # ===== Operation Actions =====
        self.register(
            QuickAction(
                id="generate_operation_ticket",
                label="生成操作票",
                description="生成倒闸操作票",
                category=QuickActionCategory.OPERATION,
                icon="file-text",
                message_template="请为{target_devices}生成{operation_type}操作票",
                params_schema={
                    "type": "object",
                    "properties": {
                        "operation_type": {
                            "type": "string",
                            "enum": ["停电", "送电", "倒闸", "转供"],
                            "description": "操作类型",
                        },
                        "target_devices": {"type": "string", "description": "目标设备"},
                    },
                    "required": ["operation_type", "target_devices"],
                },
                requires_params=True,
                module_hint="isdp",
                tags=["ticket", "operation", "switching"],
            )
        )

        self.register(
            QuickAction(
                id="generate_work_ticket",
                label="生成工作票",
                description="生成检修工作票",
                category=QuickActionCategory.OPERATION,
                icon="clipboard",
                message_template="请为{work_location}的{work_content}生成工作票",
                params_schema={
                    "type": "object",
                    "properties": {
                        "work_location": {"type": "string", "description": "工作地点"},
                        "work_content": {"type": "string", "description": "工作内容"},
                    },
                    "required": ["work_location", "work_content"],
                },
                requires_params=True,
                module_hint="isdp",
                tags=["ticket", "work", "maintenance"],
            )
        )

        self.register(
            QuickAction(
                id="generate_disposal_plan",
                label="生成处置方案",
                description="为故障生成处置方案",
                category=QuickActionCategory.OPERATION,
                icon="git-merge",
                message_template="请为故障{fault_id}生成处置方案",
                params_schema={
                    "type": "object",
                    "properties": {
                        "fault_id": {"type": "string", "description": "故障ID"},
                    },
                    "required": ["fault_id"],
                },
                requires_params=True,
                module_hint="fcds",
                tags=["disposal", "plan", "fault"],
            )
        )

        self.register(
            QuickAction(
                id="start_autopilot",
                label="启动自主巡航",
                description="启动自主巡航任务",
                category=QuickActionCategory.OPERATION,
                icon="navigation",
                message_template="请启动{patrol_type}自主巡航任务",
                params_schema={
                    "type": "object",
                    "properties": {
                        "patrol_type": {
                            "type": "string",
                            "enum": ["例行", "重点", "紧急"],
                            "description": "巡航类型",
                        },
                    },
                    "required": ["patrol_type"],
                },
                requires_params=True,
                module_hint="isdp",
                tags=["autopilot", "patrol", "execution"],
            )
        )

        # ===== Report Actions =====
        self.register(
            QuickAction(
                id="generate_patrol_report",
                label="生成巡航报告",
                description="生成自主巡航报告",
                category=QuickActionCategory.REPORT,
                icon="file-text",
                message_template="请生成巡航任务{patrol_id}的报告",
                params_schema={
                    "type": "object",
                    "properties": {
                        "patrol_id": {"type": "string", "description": "巡航任务ID"},
                    },
                    "required": ["patrol_id"],
                },
                requires_params=True,
                module_hint="isdp",
                tags=["report", "patrol", "autopilot"],
            )
        )

        self.register(
            QuickAction(
                id="generate_incident_report",
                label="生成事故报告",
                description="生成事故/故障分析报告",
                category=QuickActionCategory.REPORT,
                icon="file-text",
                message_template="请生成事故{incident_id}的分析报告",
                params_schema={
                    "type": "object",
                    "properties": {
                        "incident_id": {"type": "string", "description": "事故/故障ID"},
                    },
                    "required": ["incident_id"],
                },
                requires_params=True,
                module_hint="fcds",
                tags=["report", "incident", "analysis"],
            )
        )

        self.register(
            QuickAction(
                id="explain_diagnosis",
                label="解释诊断结论",
                description="解释故障诊断的结论和推理过程",
                category=QuickActionCategory.REPORT,
                icon="info",
                message_template="请解释诊断{diagnosis_id}的结论",
                params_schema={
                    "type": "object",
                    "properties": {
                        "diagnosis_id": {"type": "string", "description": "诊断ID"},
                    },
                    "required": ["diagnosis_id"],
                },
                requires_params=True,
                module_hint="fcds",
                tags=["explanation", "diagnosis", "reasoning"],
            )
        )

        # ===== Monitoring Actions =====
        self.register(
            QuickAction(
                id="monitor_execution",
                label="监控执行进度",
                description="监控方案执行进度",
                category=QuickActionCategory.MONITORING,
                icon="activity",
                message_template="请显示执行{execution_id}的进度",
                params_schema={
                    "type": "object",
                    "properties": {
                        "execution_id": {"type": "string", "description": "执行ID"},
                    },
                    "required": ["execution_id"],
                },
                requires_params=True,
                module_hint="fcds",
                tags=["monitoring", "execution", "progress"],
            )
        )

        self.register(
            QuickAction(
                id="check_device_status",
                label="检查设备状态",
                description="检查设备的当前运行状态",
                category=QuickActionCategory.MONITORING,
                icon="cpu",
                message_template="请检查{device_id}设备的运行状态",
                params_schema={
                    "type": "object",
                    "properties": {
                        "device_id": {"type": "string", "description": "设备ID"},
                    },
                    "required": ["device_id"],
                },
                requires_params=True,
                module_hint="gmcp",
                tags=["status", "device", "monitoring"],
            )
        )

    def register(self, action: QuickAction) -> None:
        """Register a quick action"""
        self._actions[action.id] = action

    def get(self, action_id: str) -> Optional[QuickAction]:
        """Get a quick action by ID"""
        return self._actions.get(action_id)

    def get_by_category(self, category: QuickActionCategory) -> list[QuickAction]:
        """Get all actions in a category"""
        return [a for a in self._actions.values() if a.category == category]

    def get_by_tags(self, tags: list[str]) -> list[QuickAction]:
        """Get actions that have any of the specified tags"""
        tag_set = set(tags)
        return [a for a in self._actions.values() if tag_set & set(a.tags)]

    def list_all(self) -> list[QuickAction]:
        """List all registered quick actions"""
        return list(self._actions.values())

    def to_frontend_format(self) -> list[dict]:
        """Convert all actions to frontend-friendly format"""
        result = []
        for action in self._actions.values():
            result.append(
                {
                    "id": action.id,
                    "label": action.label,
                    "description": action.description,
                    "category": action.category.value,
                    "icon": action.icon,
                    "requiresParams": action.requires_params,
                    "paramsSchema": action.params_schema if action.requires_params else None,
                    "tags": action.tags,
                }
            )
        return result


def get_quick_action_registry() -> QuickActionRegistry:
    """Get the singleton quick action registry instance"""
    return QuickActionRegistry()
