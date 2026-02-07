"""
Router Agent

Responsible for intent classification and module routing.
Classifies user messages into GMCP, ISDP, or FCDS modules.
"""

import json
import logging
import re
from pathlib import Path
from typing import Any, Optional

from pydantic import BaseModel, Field

from .state import (
    ChatAgentState,
    ExecutionStatus,
    ModuleType,
    RiskLevel,
    TaskDefinition,
    TaskType,
)

logger = logging.getLogger(__name__)

# Module-level singleton
_router_instance: Optional["RouterAgent"] = None


class RoutingResult(BaseModel):
    """Result of intent routing"""

    module: ModuleType
    task_type: TaskType
    sub_module: str
    intent: str
    entities: list[str] = Field(default_factory=list)
    requires_planning: bool = True
    suggested_tools: list[str] = Field(default_factory=list)
    risk_level: RiskLevel = RiskLevel.LOW
    confidence: float = 0.0
    is_quick_action: bool = False
    quick_action_id: Optional[str] = None


# Keyword-based routing rules (fallback when LLM unavailable)
ROUTING_RULES = {
    ModuleType.GMCP: {
        "keywords": [
            "数据",
            "监测",
            "识别",
            "感知",
            "拓扑",
            "图谱",
            "孪生",
            "量测",
            "状态",
            "视觉",
            "图片",
            "图像",
            "缺陷",
            "文本",
            "时序",
            "趋势",
            "预测",
            "异常",
            "校验",
            "一致性",
            "data",
            "monitor",
            "detect",
            "topology",
            "twin",
        ],
        "sub_modules": {
            "data-ingestion": ["数据源", "接入", "采集", "实时数据", "历史数据"],
            "time-series": ["趋势", "时序", "预测", "异常检测", "变化"],
            "vision": ["识别", "图片", "图像", "缺陷", "热像", "红外", "表计"],
            "nlp": ["文本", "报告", "记录", "抽取", "分类"],
            "topology": ["拓扑", "连接", "路径", "网络结构"],
            "consistency": ["校验", "一致性", "核对", "比对"],
            "knowledge": ["规程", "知识", "案例", "规定", "标准"],
            "digital-twin": ["孪生", "仿真", "模拟", "场景", "预演"],
        },
    },
    ModuleType.ISDP: {
        "keywords": [
            "调度",
            "计划",
            "排程",
            "风险",
            "校核",
            "票据",
            "工单",
            "检修",
            "停电",
            "操作票",
            "工作票",
            "巡检",
            "巡航",
            "schedule",
            "plan",
            "risk",
            "ticket",
        ],
        "sub_modules": {
            "scheduling": ["计划", "排程", "安排", "优化", "冲突", "检修"],
            "risk-check": ["风险", "安全", "校核", "潮流", "N-1", "裕度"],
            "ticket-gen": ["操作票", "工作票", "倒闸票", "票据", "审批"],
            "retrieval": ["检索", "查找", "搜索", "案例", "文档"],
            "autopilot": ["巡检", "巡航", "自动", "报告"],
            "task-graph": ["任务", "分解", "依赖", "图谱"],
        },
    },
    ModuleType.FCDS: {
        "keywords": [
            "告警",
            "故障",
            "诊断",
            "处置",
            "恢复",
            "事故",
            "报警",
            "警告",
            "态势",
            "预警",
            "根因",
            "影响",
            "alarm",
            "fault",
            "diagnosis",
            "disposal",
        ],
        "sub_modules": {
            "alarm-fusion": ["告警", "报警", "聚类", "关联", "确认"],
            "situation": ["态势", "概览", "预警", "风险"],
            "diagnosis": ["诊断", "分析", "原因", "根因", "定位"],
            "decision": ["处置", "方案", "建议", "对比", "推荐"],
            "evaluation": ["评估", "效果", "仿真", "安全性"],
            "explanation": ["解释", "为什么", "原理", "报告"],
            "execution": ["执行", "监控", "进度", "完成"],
        },
    },
}

# Task type classification rules
TASK_TYPE_RULES = {
    TaskType.QUERY: ["查看", "查询", "获取", "显示", "列出", "搜索", "what", "how many"],
    TaskType.DIAGNOSIS: ["诊断", "分析", "原因", "检测", "识别", "为什么", "why"],
    TaskType.TICKET: ["票据", "工单", "操作票", "工作票", "ticket"],
    TaskType.REPORT: ["报告", "总结", "统计", "汇总", "生成报告", "report", "summary"],
    TaskType.ACTION: [
        "执行",
        "启动",
        "停止",
        "操作",
        "修改",
        "确认",
        "计划",
        "排程",
        "安排",
        "生成",
        "do",
        "start",
        "stop",
    ],
}

# Risk level indicators
RISK_INDICATORS = {
    RiskLevel.CRITICAL: ["紧急", "危险", "严重故障", "断路器", "主变", "emergency", "critical"],
    RiskLevel.HIGH: ["高风险", "停电", "倒闸", "负荷转移", "high risk"],
    RiskLevel.MEDIUM: ["检修", "维护", "调整", "medium risk"],
    RiskLevel.LOW: [],  # Default
}


class RouterAgent:
    """
    Router Agent for intent classification and module routing.

    Supports both LLM-based routing (primary) and rule-based routing (fallback).
    """

    def __init__(
        self,
        llm_client: Optional[Any] = None,
        prompt_path: Optional[str] = None,
    ):
        """
        Initialize RouterAgent.

        Args:
            llm_client: LLM client for intent classification
            prompt_path: Path to router prompt template
        """
        self._llm_client = llm_client
        self._prompt_path = prompt_path or self._get_default_prompt_path()
        self._prompt_template: Optional[str] = None

    @classmethod
    def configure(
        cls,
        llm_client: Optional[Any] = None,
        prompt_path: Optional[str] = None,
    ) -> "RouterAgent":
        """Configure and return the module-level singleton.

        Subsequent calls with different arguments replace the instance.
        Safe to call multiple times; only the first call (or a call with
        new arguments) creates a new object.
        """
        global _router_instance
        _router_instance = cls(llm_client=llm_client, prompt_path=prompt_path)
        logger.info(
            "RouterAgent singleton configured (llm=%s)",
            "enabled" if llm_client else "disabled",
        )
        return _router_instance

    @classmethod
    def get_instance(cls) -> "RouterAgent":
        """Return the singleton, creating a bare instance if not configured."""
        global _router_instance
        if _router_instance is None:
            logger.warning(
                "RouterAgent.get_instance() called before configure(); "
                "falling back to rule-based routing only"
            )
            _router_instance = cls()
        return _router_instance

    def _get_default_prompt_path(self) -> str:
        """Get default prompt path"""
        base_dir = Path(__file__).parent.parent.parent.parent.parent
        return str(base_dir / "prompts" / "router" / "intent_router.md")

    def _load_prompt(self) -> str:
        """Load router prompt template"""
        if self._prompt_template is None:
            try:
                with open(self._prompt_path, "r", encoding="utf-8") as f:
                    self._prompt_template = f.read()
            except FileNotFoundError:
                self._prompt_template = self._get_fallback_prompt()
        return self._prompt_template

    def _get_fallback_prompt(self) -> str:
        """Fallback prompt when file not found"""
        return """# Intent Router

Analyze the user message and classify it.

## Output Format (JSON)
```json
{
  "module": "GMCP|ISDP|FCDS",
  "task_type": "query|diagnosis|action|report|ticket",
  "sub_module": "specific service name",
  "intent": "user intent description",
  "entities": ["extracted entities"],
  "requires_planning": true|false,
  "suggested_tools": ["recommended tools"],
  "risk_level": "low|medium|high|critical"
}
```

## User Message
{user_message}

## Context
{context}
"""

    async def route(
        self,
        state: ChatAgentState,
    ) -> RoutingResult:
        """
        Route user message to appropriate module.

        Args:
            state: Current agent state

        Returns:
            RoutingResult with module, task type, and other metadata
        """
        # Extract user message from state
        messages = state.get("messages", [])
        if not messages:
            return self._default_result("No message provided")

        user_message = self._extract_last_user_message(messages)
        if not user_message:
            return self._default_result("No user message found")

        # Try LLM-based routing first
        if self._llm_client:
            try:
                result = await self._llm_route(user_message, state)
                if result.confidence > 0.7:
                    return result
            except Exception:
                # Fall back to rule-based routing
                pass

        # Rule-based routing fallback
        return self._rule_based_route(user_message)

    def _extract_last_user_message(self, messages: list) -> Optional[str]:
        """Extract last user message from message list.

        Handles both simple text messages and multimodal messages.
        For multimodal messages, extracts only the text content for routing.
        """
        for msg in reversed(messages):
            if hasattr(msg, "type") and msg.type == "human":
                return msg.content
            if isinstance(msg, dict) and msg.get("role") == "user":
                content = msg.get("content", "")
                # Handle multimodal messages (list of content parts)
                if isinstance(content, list):
                    # Extract text from multimodal content
                    text_parts = []
                    for part in content:
                        if isinstance(part, dict) and part.get("type") == "text":
                            text_parts.append(part.get("text", ""))
                    return " ".join(text_parts) if text_parts else ""
                return content
        return None

    async def _llm_route(
        self,
        user_message: str,
        state: ChatAgentState,
    ) -> RoutingResult:
        """Route using LLM"""
        prompt = self._load_prompt()

        # Build context from state
        context = self._build_context(state)

        # Format prompt
        formatted_prompt = prompt.replace("{user_message}", user_message)
        formatted_prompt = formatted_prompt.replace("{context}", context)

        # Call LLM
        response = await self._llm_client.chat_completion(
            [
                {
                    "role": "system",
                    "content": "You are an intent router for a power grid dispatch system.",
                },
                {"role": "user", "content": formatted_prompt},
            ]
        )

        # Parse response
        content = response.get("choices", [{}])[0].get("message", {}).get("content", "")
        return self._parse_llm_response(content, user_message)

    def _build_context(self, state: ChatAgentState) -> str:
        """Build context string from state"""
        context_parts = []

        if state.get("session_id"):
            context_parts.append(f"Session: {state['session_id']}")

        # Add recent tool results if any
        tool_results = state.get("tool_results", [])
        if tool_results:
            recent = tool_results[-3:]
            context_parts.append(f"Recent tools: {[r.tool for r in recent]}")

        # Add current cards if any
        cards = state.get("cards", [])
        if cards:
            context_parts.append(f"Active cards: {[c.card_type for c in cards]}")

        return "\n".join(context_parts) if context_parts else "No prior context"

    def _parse_llm_response(self, content: str, user_message: str) -> RoutingResult:
        """Parse LLM response into RoutingResult"""
        try:
            # Extract JSON from response
            json_match = re.search(r"\{[^{}]*\}", content, re.DOTALL)
            if json_match:
                data = json.loads(json_match.group())
                return RoutingResult(
                    module=ModuleType(data.get("module", "isdp").lower()),
                    task_type=TaskType(data.get("task_type", "query").lower()),
                    sub_module=data.get("sub_module", ""),
                    intent=data.get("intent", user_message),
                    entities=data.get("entities", []),
                    requires_planning=data.get("requires_planning", True),
                    suggested_tools=data.get("suggested_tools", []),
                    risk_level=RiskLevel(data.get("risk_level", "low").lower()),
                    confidence=0.9,
                )
        except (json.JSONDecodeError, ValueError):
            pass

        # Fall back to rule-based
        return self._rule_based_route(user_message)

    def _rule_based_route(self, user_message: str) -> RoutingResult:
        """Rule-based routing fallback"""
        message_lower = user_message.lower()

        # Detect module
        module = self._detect_module(message_lower)
        sub_module = self._detect_sub_module(module, message_lower)
        task_type = self._detect_task_type(message_lower)
        risk_level = self._detect_risk_level(message_lower)

        # Simple queries don't need planning
        requires_planning = task_type not in [TaskType.QUERY]
        suggested_tools = self._suggest_tools(module, sub_module, task_type)

        multi_agent_keywords = ["multi-agent", "multi agent", "multiagent", "多智能体", "协同"]
        if any(keyword in user_message for keyword in multi_agent_keywords):
            if "multi_agent_orchestrate" not in suggested_tools:
                suggested_tools.append("multi_agent_orchestrate")
            requires_planning = True

        return RoutingResult(
            module=module,
            task_type=task_type,
            sub_module=sub_module,
            intent=user_message,
            entities=self._extract_entities(user_message),
            requires_planning=requires_planning,
            suggested_tools=suggested_tools,
            risk_level=risk_level,
            confidence=0.6,
        )

    def _detect_module(self, message: str) -> ModuleType:
        """Detect target module from message"""
        scores = {module: 0 for module in ModuleType}

        for module, config in ROUTING_RULES.items():
            for keyword in config["keywords"]:
                if keyword in message:
                    scores[module] += 1

        # Return module with highest score, default to ISDP
        max_module = max(scores, key=scores.get)
        return max_module if scores[max_module] > 0 else ModuleType.ISDP

    def _detect_sub_module(self, module: ModuleType, message: str) -> str:
        """Detect sub-module within module"""
        sub_modules = ROUTING_RULES.get(module, {}).get("sub_modules", {})

        for sub_module, keywords in sub_modules.items():
            for keyword in keywords:
                if keyword in message:
                    return sub_module

        # Default sub-modules
        defaults = {
            ModuleType.GMCP: "data-ingestion",
            ModuleType.ISDP: "scheduling",
            ModuleType.FCDS: "diagnosis",
        }
        return defaults.get(module, "")

    def _detect_task_type(self, message: str) -> TaskType:
        """Detect task type from message"""
        for task_type, keywords in TASK_TYPE_RULES.items():
            for keyword in keywords:
                if keyword in message:
                    return task_type
        return TaskType.QUERY

    def _detect_risk_level(self, message: str) -> RiskLevel:
        """Detect risk level from message"""
        for risk_level, indicators in RISK_INDICATORS.items():
            for indicator in indicators:
                if indicator in message:
                    return risk_level
        return RiskLevel.LOW

    def _extract_entities(self, message: str) -> list[str]:
        """Extract entities from message (simplified)"""
        entities = []

        # Extract quoted strings
        quoted = re.findall(r'["\']([^"\']+)["\']', message)
        entities.extend(quoted)

        # Extract potential equipment IDs (alphanumeric patterns)
        equipment_patterns = re.findall(r"\b[A-Z]{2,}\d+[A-Z]*\d*\b", message)
        entities.extend(equipment_patterns)

        return list(set(entities))

    def _suggest_tools(
        self,
        module: ModuleType,
        sub_module: str,
        task_type: TaskType,
    ) -> list[str]:
        """Suggest tools based on routing result"""
        tool_mapping = {
            (ModuleType.GMCP, "data-ingestion"): ["fetch_realtime_data", "query_data_sources"],
            (ModuleType.GMCP, "time-series"): ["analyze_trend", "detect_anomaly"],
            (ModuleType.GMCP, "vision"): ["identify_equipment", "detect_defect"],
            (ModuleType.GMCP, "topology"): ["query_topology", "trace_path"],
            (ModuleType.ISDP, "scheduling"): ["generate_plan", "check_constraints"],
            (ModuleType.ISDP, "risk-check"): ["assess_risk", "run_power_flow"],
            (ModuleType.ISDP, "ticket-gen"): ["generate_operation_ticket", "validate_ticket"],
            (ModuleType.FCDS, "alarm-fusion"): ["fetch_alarms", "cluster_alarms"],
            (ModuleType.FCDS, "diagnosis"): ["diagnose_fault", "trace_root_cause"],
            (ModuleType.FCDS, "decision"): ["generate_plans", "compare_plans"],
        }

        return tool_mapping.get((module, sub_module), [])

    def _default_result(self, intent: str) -> RoutingResult:
        """Return default routing result"""
        return RoutingResult(
            module=ModuleType.ISDP,
            task_type=TaskType.QUERY,
            sub_module="scheduling",
            intent=intent,
            confidence=0.0,
        )


async def route_node(state: ChatAgentState) -> dict:
    """
    LangGraph route node.

    Classifies user intent and routes to appropriate module.
    Uses the module-level singleton (see :meth:`RouterAgent.configure`).
    """
    router = RouterAgent.get_instance()
    result = await router.route(state)

    # Convert to TaskDefinition
    task = TaskDefinition(
        module=result.module,
        task_type=result.task_type,
        sub_module=result.sub_module,
        intent=result.intent,
        entities=result.entities,
        requires_planning=result.requires_planning,
        suggested_tools=result.suggested_tools,
        risk_level=result.risk_level,
    )

    # Determine next action
    if result.is_quick_action:
        next_action = "execute"  # Skip planning for quick actions
    elif result.requires_planning:
        next_action = "plan"
    else:
        next_action = "execute"

    return {
        "task": task,
        "status": ExecutionStatus.ROUTING,
        "next_action": next_action,
    }
