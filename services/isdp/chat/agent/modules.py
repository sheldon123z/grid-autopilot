"""
Module Agents

Integration with existing GMCP, ISDP, and FCDS module agents.
Provides module-specific execution logic and tool selection.
"""

import logging
from abc import ABC, abstractmethod
from enum import Enum
from typing import Any, Optional

from .state import (
    ChatAgentState,
    ExecutionPlan,
    ModuleType,
    PlanStep,
    TaskDefinition,
    ToolCall,
)

logger = logging.getLogger(__name__)


# ---------------------------------------------------------------------------
# Tool stub registry - single source of truth for tool implementation status
# ---------------------------------------------------------------------------

class ToolStatus(str, Enum):
    """Implementation status of a tool."""
    IMPLEMENTED = "implemented"  # HTTP adapter registered, backend endpoint exists
    STUB = "stub"               # Name defined but backend not yet integrated


class _ToolEntry:
    __slots__ = ("name", "module", "sub_module", "status")

    def __init__(self, name: str, module: str, sub_module: str, status: ToolStatus):
        self.name = name
        self.module = module
        self.sub_module = sub_module
        self.status = status


class ToolStubRegistry:
    """
    Registry that explicitly tracks which tools are fully implemented
    versus stubs (name-only placeholders).

    Usage::

        registry = ToolStubRegistry.default()
        implemented = registry.implemented_tools("gmcp")
        stubs = registry.stub_tools("gmcp")
    """

    def __init__(self) -> None:
        self._entries: dict[str, _ToolEntry] = {}

    def register(
        self, name: str, module: str, sub_module: str, status: ToolStatus
    ) -> None:
        self._entries[name] = _ToolEntry(name, module, sub_module, status)

    def all_tools(self, module: Optional[str] = None) -> list[str]:
        return [
            e.name for e in self._entries.values()
            if module is None or e.module == module
        ]

    def implemented_tools(self, module: Optional[str] = None) -> list[str]:
        return [
            e.name for e in self._entries.values()
            if e.status == ToolStatus.IMPLEMENTED
            and (module is None or e.module == module)
        ]

    def stub_tools(self, module: Optional[str] = None) -> list[str]:
        return [
            e.name for e in self._entries.values()
            if e.status == ToolStatus.STUB
            and (module is None or e.module == module)
        ]

    def is_implemented(self, name: str) -> bool:
        entry = self._entries.get(name)
        return entry is not None and entry.status == ToolStatus.IMPLEMENTED

    def summary(self) -> dict[str, dict[str, int]]:
        """Return {module: {implemented: N, stub: M}} counts."""
        result: dict[str, dict[str, int]] = {}
        for e in self._entries.values():
            m = result.setdefault(e.module, {"implemented": 0, "stub": 0})
            m[e.status.value] += 1
        return result

    # ------------------------------------------------------------------
    # Factory with the canonical tool list
    # ------------------------------------------------------------------
    _instance: Optional["ToolStubRegistry"] = None

    @classmethod
    def default(cls) -> "ToolStubRegistry":
        if cls._instance is not None:
            return cls._instance
        r = cls()
        _populate_default_entries(r)
        cls._instance = r
        return r


def _populate_default_entries(r: ToolStubRegistry) -> None:
    """Populate registry with all known tools and their implementation status.

    Tools marked IMPLEMENTED have corresponding HttpToolAdapter entries in
    tools/gmcp_tools.py, tools/isdp_tools.py, or tools/fcds_tools.py.
    Tools marked STUB are planned but not yet backed by a real endpoint.
    """
    I = ToolStatus.IMPLEMENTED
    S = ToolStatus.STUB

    # ====== GMCP ======
    # data-ingestion (8001)
    r.register("query_data_sources",    "gmcp", "data-ingestion", I)
    r.register("fetch_realtime_data",   "gmcp", "data-ingestion", I)
    r.register("fetch_historical_data", "gmcp", "data-ingestion", I)
    # time-series (8002)
    r.register("analyze_trend",         "gmcp", "time-series", I)
    r.register("detect_anomaly",        "gmcp", "time-series", I)
    r.register("forecast_value",        "gmcp", "time-series", S)
    # vision (8003)
    r.register("identify_equipment",    "gmcp", "vision", I)
    r.register("detect_defect",         "gmcp", "vision", I)
    r.register("read_meter",            "gmcp", "vision", I)
    r.register("analyze_thermal",       "gmcp", "vision", I)
    # nlp (8004)
    r.register("extract_entities",      "gmcp", "nlp", I)
    r.register("classify_defect",       "gmcp", "nlp", I)
    r.register("summarize_report",      "gmcp", "nlp", I)
    # topology (8005)
    r.register("query_topology",        "gmcp", "topology", I)
    r.register("trace_path",            "gmcp", "topology", I)
    r.register("find_connected",        "gmcp", "topology", I)
    # consistency (8006)
    r.register("check_consistency",     "gmcp", "consistency", I)
    r.register("validate_model",        "gmcp", "consistency", I)
    # knowledge (8007)
    r.register("query_knowledge",       "gmcp", "knowledge", I)
    r.register("search_regulation",     "gmcp", "knowledge", I)
    r.register("find_similar_case",     "gmcp", "knowledge", I)
    # digital-twin (8008)
    r.register("get_twin_state",        "gmcp", "digital-twin", I)
    r.register("simulate_scenario",     "gmcp", "digital-twin", I)
    r.register("predict_state",         "gmcp", "digital-twin", S)

    # ====== ISDP ======
    # scheduling (8103)
    r.register("generate_plan",         "isdp", "scheduling", I)
    r.register("optimize_plan",         "isdp", "scheduling", I)
    r.register("check_constraints",     "isdp", "scheduling", I)
    r.register("resolve_conflicts",     "isdp", "scheduling", S)
    # risk-check (8104)
    r.register("run_power_flow",        "isdp", "risk-check", I)
    r.register("run_contingency",       "isdp", "risk-check", I)
    r.register("assess_risk",           "isdp", "risk-check", I)
    r.register("check_safety",          "isdp", "risk-check", S)
    # ticket-gen (8105)
    r.register("generate_operation_ticket",  "isdp", "ticket-gen", S)
    r.register("generate_work_ticket",       "isdp", "ticket-gen", S)
    r.register("generate_switching_ticket",  "isdp", "ticket-gen", S)
    r.register("validate_ticket",            "isdp", "ticket-gen", S)
    # retrieval (8102)
    r.register("search_documents",      "isdp", "retrieval", I)
    r.register("search_cases",          "isdp", "retrieval", I)
    r.register("search_regulations",    "isdp", "retrieval", I)
    r.register("get_embeddings",        "isdp", "retrieval", S)
    # autopilot (8111)
    r.register("start_cruise",          "isdp", "autopilot", I)
    r.register("pause_cruise",          "isdp", "autopilot", I)
    r.register("get_cruise_status",     "isdp", "autopilot", I)
    r.register("generate_cruise_report", "isdp", "autopilot", S)
    # task-graph (8106)
    r.register("decompose_task",        "isdp", "task-graph", I)
    r.register("schedule_subtasks",     "isdp", "task-graph", I)
    r.register("get_dependencies",      "isdp", "task-graph", I)

    # ====== FCDS ======
    # alarm-fusion (8201)
    r.register("fetch_alarms",          "fcds", "alarm-fusion", I)
    r.register("cluster_alarms",        "fcds", "alarm-fusion", I)
    r.register("correlate_alarms",      "fcds", "alarm-fusion", I)
    r.register("acknowledge_alarm",     "fcds", "alarm-fusion", I)
    # situation (8202)
    r.register("get_overview",          "fcds", "situation", I)
    r.register("fcds_analyze_trend",    "fcds", "situation", I)
    r.register("predict_risk",          "fcds", "situation", I)
    r.register("get_warnings",          "fcds", "situation", I)
    # diagnosis (8203)
    r.register("diagnose_fault",        "fcds", "diagnosis", I)
    r.register("trace_root_cause",      "fcds", "diagnosis", I)
    r.register("assess_impact",         "fcds", "diagnosis", I)
    r.register("get_evidence",          "fcds", "diagnosis", I)
    # decision (8204)
    r.register("generate_plans",        "fcds", "decision", I)
    r.register("compare_plans",         "fcds", "decision", I)
    r.register("select_best_plan",      "fcds", "decision", I)
    r.register("get_procedures",        "fcds", "decision", S)
    # evaluation
    r.register("evaluate_plan",         "fcds", "evaluation", S)
    r.register("simulate_effect",       "fcds", "evaluation", S)
    r.register("assess_safety",         "fcds", "evaluation", S)
    # explanation (8113)
    r.register("explain_plan",          "fcds", "explanation", I)
    r.register("explain_reasoning",     "fcds", "explanation", I)
    r.register("generate_report",       "fcds", "explanation", I)
    # execution (8114)
    r.register("start_execution",       "fcds", "execution", I)
    r.register("monitor_progress",      "fcds", "execution", I)
    r.register("handle_exception",      "fcds", "execution", S)
    r.register("verify_completion",     "fcds", "execution", I)


# ---------------------------------------------------------------------------
# Base module agent
# ---------------------------------------------------------------------------

class BaseModuleAgent(ABC):
    """Base class for module-specific agents"""

    def __init__(
        self,
        llm_client: Optional[Any] = None,
        tool_registry: Optional[Any] = None,
    ):
        self.llm_client = llm_client
        self.tool_registry = tool_registry
        self._prompt_template: Optional[str] = None
        self._stub_registry = ToolStubRegistry.default()

    @property
    @abstractmethod
    def module_type(self) -> ModuleType:
        """Return the module type"""
        pass

    @property
    def available_tools(self) -> list[str]:
        """Return list of all tool names for this module (implemented + stub)."""
        return self._stub_registry.all_tools(self.module_type.value.lower())

    @property
    def implemented_tools(self) -> list[str]:
        """Return only tools that have real backend endpoints."""
        return self._stub_registry.implemented_tools(self.module_type.value.lower())

    @property
    def stub_tools(self) -> list[str]:
        """Return tools that are stubs (not yet integrated)."""
        return self._stub_registry.stub_tools(self.module_type.value.lower())

    @abstractmethod
    async def create_plan(
        self,
        task: TaskDefinition,
        state: ChatAgentState,
    ) -> ExecutionPlan:
        """Create execution plan for the task"""
        pass

    def get_prompt_path(self) -> str:
        """Get path to module prompt"""
        base_dir = Path(__file__).parent.parent.parent.parent.parent
        return str(base_dir / "prompts" / "modules" / self.module_type.value / "system.md")

    def load_prompt(self) -> str:
        """Load module prompt template"""
        if self._prompt_template is None:
            try:
                with open(self.get_prompt_path(), "r", encoding="utf-8") as f:
                    self._prompt_template = f.read()
            except FileNotFoundError:
                self._prompt_template = f"# {self.module_type.value.upper()} Module\n\nHandle {self.module_type.value} related tasks."
        return self._prompt_template


class GMCPModuleAgent(BaseModuleAgent):
    """GMCP - Grid Multi-modal Cognition Platform Agent"""

    @property
    def module_type(self) -> ModuleType:
        return ModuleType.GMCP

    async def create_plan(
        self,
        task: TaskDefinition,
        state: ChatAgentState,
    ) -> ExecutionPlan:
        """Create GMCP execution plan"""
        steps = []

        sub_module = task.sub_module

        if sub_module == "data-ingestion":
            steps = [
                PlanStep(
                    step_id="1",
                    phase="DATA_FETCH",
                    title="查询数据源",
                    description="获取数据源状态和可用数据",
                    tools=[ToolCall(name="query_data_sources", params={})],
                ),
                PlanStep(
                    step_id="2",
                    phase="DATA_FETCH",
                    title="获取实时数据",
                    description="根据查询条件获取实时量测数据",
                    tools=[
                        ToolCall(
                            name="fetch_realtime_data",
                            params={
                                "equipment_ids": task.entities,
                            },
                        )
                    ],
                ),
            ]

        elif sub_module == "time-series":
            steps = [
                PlanStep(
                    step_id="1",
                    phase="ANALYSIS",
                    title="趋势分析",
                    description="分析设备参数的变化趋势",
                    tools=[ToolCall(name="analyze_trend", params={})],
                ),
                PlanStep(
                    step_id="2",
                    phase="ANALYSIS",
                    title="异常检测",
                    description="检测数据中的异常点",
                    tools=[ToolCall(name="detect_anomaly", params={})],
                ),
            ]

        elif sub_module == "vision":
            steps = [
                PlanStep(
                    step_id="1",
                    phase="RECOGNITION",
                    title="设备识别",
                    description="识别图像中的电力设备",
                    tools=[ToolCall(name="identify_equipment", params={})],
                ),
                PlanStep(
                    step_id="2",
                    phase="RECOGNITION",
                    title="缺陷检测",
                    description="检测设备缺陷",
                    tools=[ToolCall(name="detect_defect", params={})],
                ),
            ]

        elif sub_module == "topology":
            steps = [
                PlanStep(
                    step_id="1",
                    phase="QUERY",
                    title="拓扑查询",
                    description="查询设备拓扑关系",
                    tools=[
                        ToolCall(
                            name="query_topology",
                            params={
                                "equipment_id": task.entities[0] if task.entities else "",
                            },
                        )
                    ],
                ),
            ]

        elif sub_module == "digital-twin":
            steps = [
                PlanStep(
                    step_id="1",
                    phase="QUERY",
                    title="获取孪生状态",
                    description="获取数字孪生模型状态",
                    tools=[ToolCall(name="get_twin_state", params={})],
                ),
                PlanStep(
                    step_id="2",
                    phase="SIMULATION",
                    title="场景仿真",
                    description="运行场景仿真分析",
                    tools=[ToolCall(name="simulate_scenario", params={})],
                ),
            ]

        else:
            # Default plan
            steps = [
                PlanStep(
                    step_id="1",
                    phase="EXECUTION",
                    title="执行查询",
                    description=task.intent,
                    tools=(
                        [ToolCall(name=tool, params={}) for tool in task.suggested_tools[:2]]
                        if task.suggested_tools
                        else []
                    ),
                ),
            ]

        return ExecutionPlan(steps=steps)


class ISDPModuleAgent(BaseModuleAgent):
    """ISDP - Intelligent Scheduling Decision Platform Agent"""

    @property
    def module_type(self) -> ModuleType:
        return ModuleType.ISDP

    async def create_plan(
        self,
        task: TaskDefinition,
        state: ChatAgentState,
    ) -> ExecutionPlan:
        """Create ISDP execution plan"""
        steps = []

        sub_module = task.sub_module

        if sub_module == "scheduling":
            steps = [
                PlanStep(
                    step_id="1",
                    phase="PLANNING",
                    title="生成调度计划",
                    description="根据约束条件生成初步计划",
                    tools=[ToolCall(name="generate_plan", params={})],
                ),
                PlanStep(
                    step_id="2",
                    phase="VALIDATION",
                    title="约束检查",
                    description="检查计划是否满足所有约束",
                    tools=[ToolCall(name="check_constraints", params={})],
                ),
                PlanStep(
                    step_id="3",
                    phase="OPTIMIZATION",
                    title="计划优化",
                    description="优化调度计划",
                    tools=[ToolCall(name="optimize_plan", params={})],
                ),
            ]

        elif sub_module == "risk-check":
            steps = [
                PlanStep(
                    step_id="1",
                    phase="CALCULATION",
                    title="潮流计算",
                    description="执行电力潮流计算",
                    tools=[ToolCall(name="run_power_flow", params={})],
                ),
                PlanStep(
                    step_id="2",
                    phase="ANALYSIS",
                    title="N-1分析",
                    description="执行N-1安全分析",
                    tools=[ToolCall(name="run_contingency", params={})],
                ),
                PlanStep(
                    step_id="3",
                    phase="ASSESSMENT",
                    title="风险评估",
                    description="综合评估操作风险",
                    tools=[ToolCall(name="assess_risk", params={})],
                ),
            ]

        elif sub_module == "ticket-gen":
            steps = [
                PlanStep(
                    step_id="1",
                    phase="DATA_FETCH",
                    title="获取设备信息",
                    description="查询相关设备台账",
                    tools=[],
                ),
                PlanStep(
                    step_id="2",
                    phase="RETRIEVAL",
                    title="检索规程",
                    description="检索相关操作规程",
                    tools=[ToolCall(name="search_regulations", params={})],
                ),
                PlanStep(
                    step_id="3",
                    phase="GENERATION",
                    title="生成票据",
                    description="生成操作票",
                    tools=[ToolCall(name="generate_operation_ticket", params={})],
                    requires_confirmation=True,
                ),
                PlanStep(
                    step_id="4",
                    phase="VALIDATION",
                    title="票据校验",
                    description="校验票据内容",
                    tools=[ToolCall(name="validate_ticket", params={})],
                ),
            ]

        elif sub_module == "autopilot":
            steps = [
                PlanStep(
                    step_id="1",
                    phase="STATUS",
                    title="查询巡检状态",
                    description="获取当前巡检任务状态",
                    tools=[ToolCall(name="get_cruise_status", params={})],
                ),
            ]
            if "启动" in task.intent or "开始" in task.intent:
                steps.append(
                    PlanStep(
                        step_id="2",
                        phase="EXECUTION",
                        title="启动巡检",
                        description="启动自主巡检任务",
                        tools=[ToolCall(name="start_cruise", params={})],
                        requires_confirmation=True,
                    )
                )
            elif "报告" in task.intent:
                steps.append(
                    PlanStep(
                        step_id="2",
                        phase="GENERATION",
                        title="生成报告",
                        description="生成巡检报告",
                        tools=[ToolCall(name="generate_cruise_report", params={})],
                    )
                )

        else:
            # Default plan
            steps = [
                PlanStep(
                    step_id="1",
                    phase="EXECUTION",
                    title="执行请求",
                    description=task.intent,
                    tools=(
                        [ToolCall(name=tool, params={}) for tool in task.suggested_tools[:2]]
                        if task.suggested_tools
                        else []
                    ),
                ),
            ]

        return ExecutionPlan(steps=steps)


class FCDSModuleAgent(BaseModuleAgent):
    """FCDS - Fault Collaborative Decision System Agent"""

    @property
    def module_type(self) -> ModuleType:
        return ModuleType.FCDS

    async def create_plan(
        self,
        task: TaskDefinition,
        state: ChatAgentState,
    ) -> ExecutionPlan:
        """Create FCDS execution plan"""
        steps = []

        sub_module = task.sub_module

        if sub_module == "alarm-fusion":
            steps = [
                PlanStep(
                    step_id="1",
                    phase="DATA_FETCH",
                    title="获取告警列表",
                    description="获取当前活动告警",
                    tools=[ToolCall(name="fetch_alarms", params={"status": "active"})],
                ),
                PlanStep(
                    step_id="2",
                    phase="ANALYSIS",
                    title="告警聚类",
                    description="对告警进行聚类分析",
                    tools=[ToolCall(name="cluster_alarms", params={})],
                ),
                PlanStep(
                    step_id="3",
                    phase="ANALYSIS",
                    title="告警关联",
                    description="分析告警之间的关联关系",
                    tools=[ToolCall(name="correlate_alarms", params={})],
                ),
            ]

        elif sub_module == "diagnosis":
            steps = [
                PlanStep(
                    step_id="1",
                    phase="DATA_FETCH",
                    title="获取告警数据",
                    description="获取诊断所需的告警数据",
                    tools=[ToolCall(name="fetch_alarms", params={})],
                ),
                PlanStep(
                    step_id="2",
                    phase="DIAGNOSIS",
                    title="故障诊断",
                    description="执行故障诊断分析",
                    tools=[ToolCall(name="diagnose_fault", params={})],
                ),
                PlanStep(
                    step_id="3",
                    phase="DIAGNOSIS",
                    title="根因追溯",
                    description="追溯故障根本原因",
                    tools=[ToolCall(name="trace_root_cause", params={})],
                ),
                PlanStep(
                    step_id="4",
                    phase="ASSESSMENT",
                    title="影响评估",
                    description="评估故障影响范围",
                    tools=[ToolCall(name="assess_impact", params={})],
                ),
            ]

        elif sub_module == "decision":
            steps = [
                PlanStep(
                    step_id="1",
                    phase="GENERATION",
                    title="生成处置方案",
                    description="生成候选处置方案",
                    tools=[ToolCall(name="generate_plans", params={})],
                ),
                PlanStep(
                    step_id="2",
                    phase="EVALUATION",
                    title="方案对比",
                    description="对比各候选方案",
                    tools=[ToolCall(name="compare_plans", params={})],
                ),
                PlanStep(
                    step_id="3",
                    phase="SELECTION",
                    title="选择最优方案",
                    description="选择最优处置方案",
                    tools=[ToolCall(name="select_best_plan", params={})],
                    requires_confirmation=True,
                ),
            ]

        elif sub_module == "situation":
            steps = [
                PlanStep(
                    step_id="1",
                    phase="QUERY",
                    title="获取态势概览",
                    description="获取当前电网运行态势",
                    tools=[ToolCall(name="get_overview", params={})],
                ),
                PlanStep(
                    step_id="2",
                    phase="ANALYSIS",
                    title="获取预警信息",
                    description="获取风险预警信息",
                    tools=[ToolCall(name="get_warnings", params={})],
                ),
            ]

        elif sub_module == "execution":
            steps = [
                PlanStep(
                    step_id="1",
                    phase="EXECUTION",
                    title="启动执行",
                    description="启动处置方案执行",
                    tools=[ToolCall(name="start_execution", params={})],
                    requires_confirmation=True,
                ),
                PlanStep(
                    step_id="2",
                    phase="MONITORING",
                    title="监控进度",
                    description="监控执行进度",
                    tools=[ToolCall(name="monitor_progress", params={})],
                ),
            ]

        else:
            # Default diagnosis flow
            steps = [
                PlanStep(
                    step_id="1",
                    phase="DATA_FETCH",
                    title="获取数据",
                    description="获取相关告警和设备数据",
                    tools=[ToolCall(name="fetch_alarms", params={})],
                ),
                PlanStep(
                    step_id="2",
                    phase="DIAGNOSIS",
                    title="诊断分析",
                    description="执行故障诊断",
                    tools=[ToolCall(name="diagnose_fault", params={})],
                ),
            ]

        return ExecutionPlan(steps=steps)


def get_module_agent(
    module_type: ModuleType,
    llm_client: Optional[Any] = None,
    tool_registry: Optional[Any] = None,
) -> BaseModuleAgent:
    """Factory function to get module-specific agent"""
    agents = {
        ModuleType.GMCP: GMCPModuleAgent,
        ModuleType.ISDP: ISDPModuleAgent,
        ModuleType.FCDS: FCDSModuleAgent,
    }

    agent_class = agents.get(module_type, ISDPModuleAgent)
    return agent_class(llm_client=llm_client, tool_registry=tool_registry)
