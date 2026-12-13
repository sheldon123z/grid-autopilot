"""
Chat Agent Orchestrator

Main LangGraph-based orchestration for the chat-driven agent system.
Implements the flow: route -> plan -> execute -> observe -> format -> deliver

MEMORY MANAGEMENT:
- Execution states are stored in _executions dict with TTL-based expiration
- Completed/failed/cancelled executions are cleaned up after retention period
- Periodic cleanup task removes stale entries to prevent memory leaks
"""

import asyncio
import logging
import sys
from collections.abc import AsyncGenerator, Callable
from datetime import UTC, datetime, timedelta
from pathlib import Path
from typing import Any

from langgraph.checkpoint.memory import MemorySaver
from langgraph.graph import END, StateGraph
from pydantic import BaseModel

logger = logging.getLogger(__name__)

sys.path.insert(0, str(Path(__file__).parent.parent.parent.parent.parent))

from ..executions import (
    ExecutionProgress,
    ExecutionSource,
    ExecutionSummary,
    InMemoryExecutionStore,
)
from .router import RouterAgent
from .state import (
    CardAction,
    CardData,
    ChatAgentState,
    ExecutionPlan,
    ExecutionStatus,
    PlanStep,
    TaskDefinition,
    ToolCall,
    ToolResult,
    create_initial_chat_state,
)


class ExecutionEvent(BaseModel):
    """Event emitted during execution for SSE streaming"""

    event_type: str
    data: dict[str, Any]
    timestamp: str | None = None

    def __init__(self, **data):
        data.setdefault("timestamp", datetime.now().isoformat())
        super().__init__(**data)


class ExecutionEntry(BaseModel):
    """Entry in the in-memory execution tracking dictionary."""

    state: dict[str, Any]
    status: str
    created_at: datetime
    updated_at: datetime
    is_terminal: bool = False


class ChatAgentOrchestrator:
    """Main orchestrator for the chat-driven agent system."""

    DEFAULT_RETENTION_SECONDS = 3600
    DEFAULT_MAX_ENTRIES = 1000
    DEFAULT_CLEANUP_INTERVAL_SECONDS = 300
    DEFAULT_EXECUTION_TIMEOUT_SECONDS = 1800  # 30 minutes default timeout

    def __init__(
        self,
        llm_client: Any | None = None,
        tool_registry: Any | None = None,
        checkpointer: Any | None = None,
        execution_store: InMemoryExecutionStore | None = None,
        retention_seconds: int = DEFAULT_RETENTION_SECONDS,
        max_entries: int = DEFAULT_MAX_ENTRIES,
        cleanup_interval_seconds: int = DEFAULT_CLEANUP_INTERVAL_SECONDS,
        execution_timeout_seconds: int = DEFAULT_EXECUTION_TIMEOUT_SECONDS,
    ):
        self._llm_client = llm_client
        self._tool_registry = tool_registry
        self._checkpointer = checkpointer or MemorySaver()
        self._graph = None
        self._executions: dict[str, ExecutionEntry] = {}
        self._execution_store = execution_store
        self._retention_seconds = retention_seconds
        self._max_entries = max_entries
        self._cleanup_interval_seconds = cleanup_interval_seconds
        self._execution_timeout_seconds = execution_timeout_seconds
        self._cleanup_task: asyncio.Task | None = None
        self._background_tasks: dict[str, asyncio.Task] = {}  # Track background execution tasks
        self._shutdown = False
        self._event_callbacks: list[Callable[[ExecutionEvent], None]] = []

    # ========== Lifecycle Methods ==========

    async def start(self) -> None:
        """Start the orchestrator and its background tasks."""
        if self._cleanup_task is None:
            self._shutdown = False
            self._cleanup_task = asyncio.create_task(self._cleanup_loop())
            logger.info(
                f"Orchestrator started: cleanup every {self._cleanup_interval_seconds}s, "
                f"retention {self._retention_seconds}s, max entries {self._max_entries}"
            )

    async def stop(self) -> None:
        """Stop the orchestrator and its background tasks."""
        self._shutdown = True

        # Cancel all background execution tasks
        if self._background_tasks:
            logger.info(f"Cancelling {len(self._background_tasks)} background execution tasks")
            for execution_id, task in list(self._background_tasks.items()):
                if not task.done():
                    task.cancel()
                    try:
                        await task
                    except asyncio.CancelledError:
                        pass
                    self._mark_execution_terminal(execution_id, "cancelled")
            self._background_tasks.clear()

        if self._cleanup_task:
            self._cleanup_task.cancel()
            try:
                await self._cleanup_task
            except asyncio.CancelledError:
                pass
            self._cleanup_task = None
            logger.info("Orchestrator cleanup task stopped")

        # Close all tool HTTP clients to release connection pools
        if self._tool_registry and hasattr(self._tool_registry, "close_all"):
            try:
                await self._tool_registry.close_all()
            except Exception as e:
                logger.warning(f"Error closing tool registry: {e}")

    # ========== Memory Management ==========

    async def _cleanup_loop(self) -> None:
        """Background task that periodically cleans up stale execution entries."""
        while not self._shutdown:
            try:
                await asyncio.sleep(self._cleanup_interval_seconds)
                if self._shutdown:
                    break
                cleaned = self._cleanup_stale_executions()
                if cleaned > 0:
                    logger.info(f"Cleaned up {cleaned} stale execution entries")
            except asyncio.CancelledError:
                break
            except Exception as e:
                logger.error(f"Error in cleanup loop: {e}")

    def _cleanup_stale_executions(self) -> int:
        """Remove stale execution entries from memory.

        Note: Uses list(dict.items()) to take a snapshot and avoid
        'dictionary changed size during iteration' errors.
        """
        now = datetime.now(UTC)
        cutoff = now - timedelta(seconds=self._retention_seconds)
        to_remove = []

        # Take snapshot to avoid dict mutation during iteration
        executions_snapshot = list(self._executions.items())

        for execution_id, entry in executions_snapshot:
            if entry.is_terminal:
                updated_at = (
                    entry.updated_at.replace(tzinfo=UTC)
                    if entry.updated_at.tzinfo is None
                    else entry.updated_at
                )
                if updated_at < cutoff:
                    to_remove.append(execution_id)

        if len(self._executions) > self._max_entries:
            # Re-snapshot for sorting since dict may have changed
            terminal_entries = sorted(
                [
                    (eid, e)
                    for eid, e in list(self._executions.items())
                    if e.is_terminal and eid not in to_remove
                ],
                key=lambda x: x[1].updated_at,
            )
            excess = len(self._executions) - self._max_entries
            to_remove.extend(eid for eid, _ in terminal_entries[:excess] if eid not in to_remove)

        # Safe removal with existence check
        removed_count = 0
        for execution_id in to_remove:
            if execution_id in self._executions:
                del self._executions[execution_id]
                removed_count += 1

        return removed_count

    def _mark_execution_terminal(self, execution_id: str, status: str) -> None:
        """Mark an execution as terminal (completed/failed/cancelled)."""
        if execution_id in self._executions:
            entry = self._executions[execution_id]
            entry.status = status
            entry.is_terminal = status in ("completed", "failed", "cancelled")
            entry.updated_at = datetime.now(UTC)

    def get_memory_stats(self) -> dict[str, Any]:
        """Get memory usage statistics for monitoring."""
        total = len(self._executions)
        terminal = sum(1 for e in self._executions.values() if e.is_terminal)
        return {
            "total_entries": total,
            "running_entries": total - terminal,
            "terminal_entries": terminal,
            "max_entries": self._max_entries,
            "retention_seconds": self._retention_seconds,
        }

    # ========== Event Handling ==========

    def add_event_callback(self, callback: Callable[[ExecutionEvent], None]) -> None:
        self._event_callbacks.append(callback)

    def _emit_event(self, event: ExecutionEvent) -> None:
        for callback in list(self._event_callbacks):
            try:
                callback(event)
            except Exception as e:
                logger.error(f"Event callback failed: {type(e).__name__}: {e}")

    def _emit_status(self, status: str, **extra: Any) -> None:
        self._emit_event(ExecutionEvent(event_type="status", data={"status": status, **extra}))

    def _store_event(self, execution_id: str, event: ExecutionEvent) -> None:
        if not self._execution_store:
            return

        self._execution_store.append_event(
            execution_id=execution_id,
            event_type=event.event_type,
            timestamp=event.timestamp,
            data=event.data,
        )

        if event.event_type != "status":
            return

        status = event.data.get("status")
        if "step" in event.data and "total_steps" in event.data:
            total_steps = max(int(event.data.get("total_steps", 0)), 1)
            current_step = int(event.data.get("step", 0))
            percentage = min(max((current_step / total_steps) * 100.0, 0.0), 100.0)
            progress = ExecutionProgress(
                percentage=percentage,
                current_step=current_step,
                total_steps=total_steps,
                step_title=event.data.get("step_title"),
            )
            self._execution_store.update_progress(
                execution_id=execution_id,
                progress=progress,
                status=status,
                updated_at=event.timestamp,
            )
        elif status:
            self._execution_store.update(
                execution_id=execution_id, status=status, updated_at=event.timestamp
            )

    # ========== Execution Setup ==========

    def _prepare_execution_state(
        self,
        session_id: str,
        user_message: str,
        user_id: str,
        file_ids: list[str] | None = None,
    ) -> tuple[ChatAgentState, str]:
        state = create_initial_chat_state(session_id, user_id)
        user_msg: dict[str, Any] = {"role": "user", "content": user_message}
        if file_ids:
            user_msg.update({"_file_ids": file_ids, "_needs_multimodal": True})
        state["messages"] = [user_msg]

        execution_id = state["execution_id"]
        now = datetime.now(UTC)

        self._executions[execution_id] = ExecutionEntry(
            state=state, status="running", created_at=now, updated_at=now, is_terminal=False
        )

        if self._execution_store:
            summary = ExecutionSummary(
                execution_id=execution_id,
                session_id=session_id,
                user_id=user_id,
                source=ExecutionSource.CHAT_AGENT,
                source_ref=session_id,
                title=user_message[:80] if user_message else "Chat Execution",
                status="running",
                created_at=state["created_at"],
                updated_at=state["updated_at"],
            )
            self._execution_store.create(summary)
            self._execution_store.append_event(
                execution_id=execution_id,
                event_type="status",
                timestamp=state["created_at"],
                data={"status": "started", "execution_id": execution_id},
            )

        return state, execution_id

    # ========== Graph Execution ==========

    async def _run_graph(
        self,
        state: ChatAgentState,
        session_id: str,
        execution_id: str,
        yield_events: bool,
    ) -> AsyncGenerator[ExecutionEvent, None]:
        graph = self.build_graph()
        events_queue: list[ExecutionEvent] = []

        def event_collector(event: ExecutionEvent):
            if yield_events:
                events_queue.append(event)
            self._store_event(execution_id, event)

        self.add_event_callback(event_collector)

        try:
            thread_config = {"configurable": {"thread_id": session_id}}
            _LIST_FIELDS = {"cards", "errors", "tool_results", "messages"}

            async for step_output in graph.astream(state, config=thread_config):
                if isinstance(step_output, dict):
                    for node_output in step_output.values():
                        if isinstance(node_output, dict):
                            tracked = self._executions[execution_id].state
                            for k, v in node_output.items():
                                if k in _LIST_FIELDS and isinstance(v, list):
                                    tracked.setdefault(k, []).extend(v)
                                else:
                                    tracked[k] = v

                if yield_events:
                    while events_queue:
                        yield events_queue.pop(0)
                else:
                    events_queue.clear()

            if yield_events:
                while events_queue:
                    yield events_queue.pop(0)

            final_state = self._executions[execution_id].state
            self._mark_execution_terminal(execution_id, "completed")

            if self._execution_store:
                status_value = final_state.get("status", "completed")
                if hasattr(status_value, "value"):
                    status_value = status_value.value
                self._execution_store.update_result(
                    execution_id=execution_id,
                    cards=[c.model_dump() for c in final_state.get("cards", [])],
                    errors=final_state.get("errors", []),
                    final_response=final_state.get("final_response"),
                )
                self._execution_store.update(
                    execution_id=execution_id,
                    status=status_value,
                    updated_at=final_state.get("updated_at", datetime.now().isoformat()),
                )

            if yield_events:
                yield ExecutionEvent(
                    event_type="status",
                    data={
                        "status": "completed",
                        "execution_id": execution_id,
                        "final_response": final_state.get("final_response"),
                    },
                )

        except Exception as e:
            self._mark_execution_terminal(execution_id, "failed")
            if self._execution_store:
                self._execution_store.update(
                    execution_id=execution_id,
                    status="failed",
                    updated_at=datetime.now().isoformat(),
                )
                self._execution_store.append_event(
                    execution_id=execution_id,
                    event_type="error",
                    timestamp=datetime.now().isoformat(),
                    data={"error": str(e)},
                )
            if yield_events:
                yield ExecutionEvent(
                    event_type="error", data={"error": str(e), "execution_id": execution_id}
                )
        finally:
            try:
                self._event_callbacks.remove(event_collector)
            except ValueError:
                pass

    def build_graph(self) -> StateGraph:
        """Build the LangGraph state graph"""
        if self._graph is not None:
            return self._graph

        graph = StateGraph(ChatAgentState)

        graph.add_node("route", self._route_node)
        graph.add_node("plan", self._plan_node)
        graph.add_node("execute", self._execute_node)
        graph.add_node("observe", self._observe_node)
        graph.add_node("confirm", self._confirm_node)
        graph.add_node("format", self._format_node)
        graph.add_node("deliver", self._deliver_node)

        graph.set_entry_point("route")
        graph.add_conditional_edges(
            "route",
            self._route_decision,
            {"plan": "plan", "execute": "execute", "deliver": "deliver"},
        )
        graph.add_edge("plan", "execute")
        graph.add_conditional_edges(
            "execute",
            self._execute_decision,
            {"observe": "observe", "confirm": "confirm", "format": "format"},
        )
        graph.add_conditional_edges(
            "confirm", self._confirm_decision, {"execute": "execute", "deliver": "deliver"}
        )
        graph.add_conditional_edges(
            "observe",
            self._observe_decision,
            {"execute": "execute", "plan": "plan", "format": "format"},
        )
        graph.add_edge("format", "deliver")
        graph.add_edge("deliver", END)

        self._graph = graph.compile(checkpointer=self._checkpointer)
        return self._graph

    # ========== Node Implementations ==========

    async def _route_node(self, state: ChatAgentState) -> dict:
        self._emit_status("routing", message="Analyzing intent...")

        router = RouterAgent.get_instance()
        result = await router.route(state)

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

        next_action = (
            "deliver"
            if result.confidence < 0.5
            else ("plan" if result.requires_planning else "execute")
        )

        self._emit_status(
            "routed",
            module=result.module.value,
            task_type=result.task_type.value,
            next_action=next_action,
        )

        return {
            "task": task,
            "status": ExecutionStatus.ROUTING,
            "next_action": next_action,
            "updated_at": datetime.now().isoformat(),
        }

    async def _plan_node(self, state: ChatAgentState) -> dict:
        self._emit_status("planning", message="Generating execution plan...")

        task = state.get("task")
        if not task:
            return {"errors": ["No task defined for planning"], "next_action": "deliver"}

        plan = await self._generate_plan(task, state)
        self._emit_status("planned", plan_id=plan.plan_id, steps=len(plan.steps))

        return {
            "plan": plan,
            "current_step_index": 0,
            "status": ExecutionStatus.PLANNING,
            "next_action": "execute",
            "updated_at": datetime.now().isoformat(),
        }

    async def _execute_node(self, state: ChatAgentState) -> dict:
        plan = state.get("plan")
        step_index = state.get("current_step_index", 0)

        if not plan:
            task = state.get("task")
            if task and task.suggested_tools:
                tool_results = await self._execute_tools(
                    [ToolCall(name=tool, params={}) for tool in task.suggested_tools[:1]]
                )
                return {
                    "tool_results": tool_results,
                    "status": ExecutionStatus.EXECUTING,
                    "next_action": "format",
                    "updated_at": datetime.now().isoformat(),
                }
            return {"next_action": "format", "updated_at": datetime.now().isoformat()}

        if step_index >= len(plan.steps):
            return {"next_action": "format", "updated_at": datetime.now().isoformat()}

        current_step = plan.steps[step_index]

        if current_step.requires_confirmation and not state.get("user_confirmed"):
            return {
                "requires_confirmation": True,
                "status": ExecutionStatus.CONFIRMING,
                "next_action": "confirm",
                "updated_at": datetime.now().isoformat(),
            }

        self._emit_status(
            "executing",
            step=step_index + 1,
            total_steps=len(plan.steps),
            step_title=current_step.title,
        )

        tool_results = await self._execute_tools(current_step.tools)
        current_step.status = "completed" if all(r.success for r in tool_results) else "failed"

        return {
            "tool_results": tool_results,
            "user_confirmed": False,
            "status": ExecutionStatus.EXECUTING,
            "next_action": "observe",
            "updated_at": datetime.now().isoformat(),
        }

    async def _observe_node(self, state: ChatAgentState) -> dict:
        plan = state.get("plan")
        step_index = state.get("current_step_index", 0)
        tool_results = state.get("tool_results", [])

        if not plan:
            return {"next_action": "format", "updated_at": datetime.now().isoformat()}

        current_step = plan.steps[step_index]
        step_results = tool_results[-len(current_step.tools) :] if current_step.tools else []
        all_success = all(r.success for r in step_results)

        if not all_success:
            retry_count = state.get("retry_count", 0)
            max_retries = state.get("max_retries", 3)

            if retry_count < max_retries:
                self._emit_status("retrying", retry=retry_count + 1)
                return {
                    "retry_count": retry_count + 1,
                    "next_action": "plan",
                    "updated_at": datetime.now().isoformat(),
                }

            errors = [r.error for r in step_results if not r.success and r.error]
            return {
                "errors": errors,
                "status": ExecutionStatus.FAILED,
                "next_action": "format",
                "updated_at": datetime.now().isoformat(),
            }

        if step_index < len(plan.steps) - 1:
            self._emit_status("step_complete", step=step_index + 1, total_steps=len(plan.steps))
            return {
                "current_step_index": step_index + 1,
                "next_action": "execute",
                "updated_at": datetime.now().isoformat(),
            }

        self._emit_status("execution_complete")
        return {
            "status": ExecutionStatus.COMPLETED,
            "next_action": "format",
            "updated_at": datetime.now().isoformat(),
        }

    async def _confirm_node(self, state: ChatAgentState) -> dict:
        self._emit_status(
            "awaiting_confirmation", message="User confirmation required for this operation."
        )

        if state.get("user_confirmed"):
            return {
                "requires_confirmation": False,
                "next_action": "execute",
                "updated_at": datetime.now().isoformat(),
            }
        return {"next_action": "deliver", "updated_at": datetime.now().isoformat()}

    async def _format_node(self, state: ChatAgentState) -> dict:
        self._emit_status("formatting", message="Formatting results...")

        task = state.get("task")
        tool_results = state.get("tool_results", [])
        errors = state.get("errors", [])

        cards = await self._generate_cards(task, tool_results, errors)

        for card in cards:
            self._emit_event(ExecutionEvent(event_type="card", data=card.model_dump()))

        return {
            "cards": cards,
            "status": ExecutionStatus.FORMATTING,
            "next_action": "deliver",
            "updated_at": datetime.now().isoformat(),
        }

    async def _deliver_node(self, state: ChatAgentState) -> dict:
        task = state.get("task")
        cards = state.get("cards", [])
        errors = state.get("errors", [])

        if errors:
            summary = f"执行过程中遇到问题: {'; '.join(errors[:3])}"
            status = ExecutionStatus.FAILED
        else:
            summary = await self._generate_summary(task, cards)
            status = ExecutionStatus.COMPLETED

        self._emit_event(ExecutionEvent(event_type="message", data={"content": summary}))

        return {
            "final_response": summary,
            "status": status,
            "updated_at": datetime.now().isoformat(),
        }

    # ========== Decision Functions ==========

    def _route_decision(self, state: ChatAgentState) -> str:
        return state.get("next_action", "plan")

    def _execute_decision(self, state: ChatAgentState) -> str:
        return state.get("next_action", "observe")

    def _confirm_decision(self, state: ChatAgentState) -> str:
        return "execute" if state.get("user_confirmed") else "deliver"

    def _observe_decision(self, state: ChatAgentState) -> str:
        return state.get("next_action", "format")

    # ========== Plan Generation ==========

    async def _generate_plan(self, task: TaskDefinition, state: ChatAgentState) -> ExecutionPlan:
        task_type = task.task_type.value

        plan_templates = {
            "diagnosis": [
                ("DATA_FETCH", "获取相关数据", "收集诊断所需的告警和设备数据", ["fetch_alarms"]),
                ("DIAGNOSIS", "故障诊断", "分析故障原因和影响范围", ["diagnose_fault"]),
                ("RECOMMENDATION", "生成建议", "提供处置建议", ["generate_plans"]),
            ],
            "ticket": [
                ("DATA_FETCH", "获取设备信息", "获取相关设备台账信息", ["query_topology"], False),
                (
                    "GENERATION",
                    "生成票据",
                    "根据设备和操作类型生成票据",
                    ["generate_operation_ticket"],
                    True,
                ),
            ],
            "report": [
                ("DATA_FETCH", "收集数据", "收集报告所需数据", ["fetch_realtime_data"]),
                ("ANALYSIS", "数据分析", "分析数据趋势和异常", ["analyze_trend"]),
                ("GENERATION", "生成报告", "汇总生成报告", []),
            ],
        }

        template = plan_templates.get(task_type)
        if template:
            steps = []
            for i, item in enumerate(template):
                phase, title, desc, tools = item[:4]
                requires_confirmation = item[4] if len(item) > 4 else False
                steps.append(
                    PlanStep(
                        step_id=str(i + 1),
                        phase=phase,
                        title=title,
                        description=desc,
                        tools=[ToolCall(name=t, params={}) for t in tools],
                        requires_confirmation=requires_confirmation,
                    )
                )
        elif task.suggested_tools:
            steps = [
                PlanStep(
                    step_id="1",
                    phase="EXECUTION",
                    title="执行查询",
                    description=task.intent,
                    tools=[ToolCall(name=tool, params={}) for tool in task.suggested_tools],
                )
            ]
        else:
            steps = [
                PlanStep(
                    step_id="1",
                    phase="EXECUTION",
                    title="处理请求",
                    description=task.intent,
                    tools=[],
                )
            ]

        return ExecutionPlan(steps=steps)

    # ========== Tool Execution ==========

    async def _execute_tools(self, tools: list[ToolCall]) -> list[ToolResult]:
        results = []

        for tool in tools:
            self._emit_event(
                ExecutionEvent(
                    event_type="tool_start", data={"tool": tool.name, "params": tool.params}
                )
            )
            start_time = datetime.now()

            try:
                if self._tool_registry:
                    tool_fn = self._tool_registry.get(tool.name)
                    if tool_fn:
                        result_data = await tool_fn(**tool.params)
                        result = ToolResult(
                            tool_call_id=tool.id,
                            tool=tool.name,
                            success=True,
                            data=result_data,
                            duration_ms=int((datetime.now() - start_time).total_seconds() * 1000),
                        )
                    else:
                        result = ToolResult(
                            tool_call_id=tool.id,
                            tool=tool.name,
                            success=False,
                            error=f"Tool '{tool.name}' not found",
                        )
                else:
                    result = ToolResult(
                        tool_call_id=tool.id,
                        tool=tool.name,
                        success=True,
                        data={"status": "mock_success", "tool": tool.name},
                        duration_ms=int((datetime.now() - start_time).total_seconds() * 1000),
                    )
            except Exception as e:
                result = ToolResult(
                    tool_call_id=tool.id,
                    tool=tool.name,
                    success=False,
                    error=str(e),
                    duration_ms=int((datetime.now() - start_time).total_seconds() * 1000),
                )

            results.append(result)
            self._emit_event(
                ExecutionEvent(
                    event_type="tool_end",
                    data={
                        "tool": tool.name,
                        "success": result.success,
                        "duration_ms": result.duration_ms,
                    },
                )
            )

        return results

    # ========== Card Generation ==========

    async def _generate_cards(
        self,
        task: TaskDefinition | None,
        tool_results: list[ToolResult],
        errors: list[str],
    ) -> list[CardData]:
        if errors:
            return [
                CardData(
                    card_type="error",
                    title="执行错误",
                    content={"errors": errors, "suggestions": ["请检查输入参数", "稍后重试"]},
                    actions=[CardAction(label="重试", action="retry")],
                )
            ]

        if not task:
            return []

        task_type = task.task_type.value
        card_configs = {
            "diagnosis": self._make_diagnosis_card,
            "ticket": self._make_ticket_card,
            "query": self._make_query_card,
        }

        generator = card_configs.get(task_type, self._make_execution_log_card)
        return [generator(tool_results)]

    def _find_tool_result(self, tool_results: list[ToolResult], tool_name: str) -> dict | None:
        for r in tool_results:
            if r.tool == tool_name and r.success:
                return r.data
        return None

    def _make_diagnosis_card(self, tool_results: list[ToolResult]) -> CardData:
        data = self._find_tool_result(tool_results, "diagnose_fault") or {}
        return CardData(
            card_type="diagnosis",
            title="故障诊断结果",
            content={
                "fault_type": data.get("fault_type", "未知" if not data else "分析中"),
                "root_cause": data.get("root_cause", ""),
                "confidence": data.get("confidence", 0.0),
                "evidence": data.get("evidence", []),
                "affected_equipment": data.get("affected_equipment", []),
                "recommendations": data.get("recommendations", []),
            },
            actions=[
                CardAction(label="生成工单", action="create_ticket"),
                CardAction(label="执行处置", action="execute_disposal"),
                CardAction(label="导出报告", action="export_report"),
            ],
        )

    def _make_ticket_card(self, tool_results: list[ToolResult]) -> CardData:
        data = next((r.data for r in tool_results if "ticket" in r.tool and r.success), None) or {}
        return CardData(
            card_type="ticket_draft",
            title="操作票草稿",
            content={
                "ticket_type": data.get("type", "operation"),
                "ticket_number": data.get("number", ""),
                "equipment": data.get("equipment", ""),
                "operations": data.get("operations", []),
                "validators": data.get("validators", []),
                "warnings": data.get("warnings", []),
            },
            actions=[
                CardAction(label="提交审批", action="submit_ticket"),
                CardAction(label="编辑票据", action="edit_ticket"),
                CardAction(label="下载PDF", action="download_pdf"),
            ],
        )

    def _make_query_card(self, tool_results: list[ToolResult]) -> CardData:
        query_results = [
            {"source": r.tool, "data": r.data} for r in tool_results if r.success and r.data
        ]
        return CardData(
            card_type="data_display",
            title="查询结果",
            content={
                "data_type": "table",
                "results": query_results,
                "timestamp": datetime.now().isoformat(),
            },
            actions=[
                CardAction(label="刷新", action="refresh"),
                CardAction(label="导出", action="export"),
            ],
        )

    def _make_execution_log_card(self, tool_results: list[ToolResult]) -> CardData:
        return CardData(
            card_type="execution_log",
            title="执行结果",
            content={
                "current_step": "已完成",
                "progress": 1.0,
                "logs": [
                    {
                        "timestamp": r.timestamp,
                        "level": "info" if r.success else "error",
                        "tool": r.tool,
                        "message": "执行成功" if r.success else r.error,
                    }
                    for r in tool_results
                ],
            },
            actions=[],
        )

    async def _generate_summary(self, task: TaskDefinition | None, cards: list[CardData]) -> str:
        if not task:
            return "请求已处理。"

        messages = {
            "query": "查询已完成。",
            "diagnosis": "故障诊断已完成，请查看诊断结果。",
            "action": "操作已执行。",
            "report": "报告已生成。",
            "ticket": "票据已生成，请确认后提交。",
        }

        base_message = messages.get(task.task_type.value, "请求已处理。")
        if cards:
            base_message += f" 生成了 {len(cards)} 个结果卡片。"
        return base_message

    # ========== Public API ==========

    async def run(
        self,
        session_id: str,
        user_message: str,
        user_id: str = "anonymous",
        config: dict | None = None,
        file_ids: list[str] | None = None,
        timeout_seconds: int | None = None,
    ) -> AsyncGenerator[ExecutionEvent, None]:
        """Run the agent with streaming events."""
        state, execution_id = self._prepare_execution_state(
            session_id, user_message, user_id, file_ids
        )
        timeout = timeout_seconds or self._execution_timeout_seconds

        yield ExecutionEvent(
            event_type="status", data={"status": "started", "execution_id": execution_id}
        )

        try:
            async with asyncio.timeout(timeout):
                async for event in self._run_graph(
                    state, session_id, execution_id, yield_events=True
                ):
                    yield event
        except TimeoutError:
            logger.error(f"Streaming execution {execution_id} timed out after {timeout}s")
            self._mark_execution_terminal(execution_id, "failed")
            yield ExecutionEvent(
                event_type="error", data={"error": f"Execution timed out after {timeout} seconds"}
            )

    async def start_background_execution(
        self,
        session_id: str,
        user_message: str,
        user_id: str = "anonymous",
        file_ids: list[str] | None = None,
        timeout_seconds: int | None = None,
    ) -> str:
        """Start execution in background without streaming.

        Args:
            session_id: Session identifier
            user_message: User's input message
            user_id: User identifier
            file_ids: Optional file attachments
            timeout_seconds: Execution timeout (defaults to _execution_timeout_seconds)

        Returns:
            execution_id for tracking the background task
        """
        state, execution_id = self._prepare_execution_state(
            session_id, user_message, user_id, file_ids
        )
        timeout = timeout_seconds or self._execution_timeout_seconds

        async def runner():
            try:
                async with asyncio.timeout(timeout):
                    async for _ in self._run_graph(
                        state, session_id, execution_id, yield_events=False
                    ):
                        pass
            except TimeoutError:
                logger.error(f"Background execution {execution_id} timed out after {timeout}s")
                self._mark_execution_terminal(execution_id, "failed")
                if self._execution_store:
                    self._execution_store.append_event(
                        execution_id,
                        "error",
                        data={"error": f"Execution timed out after {timeout} seconds"},
                    )
            except asyncio.CancelledError:
                logger.info(f"Background execution {execution_id} was cancelled")
                self._mark_execution_terminal(execution_id, "cancelled")
                raise  # Re-raise to signal cancellation
            except Exception as e:
                logger.error(f"Background execution {execution_id} failed: {e}")
                self._mark_execution_terminal(execution_id, "failed")
                if self._execution_store:
                    self._execution_store.append_event(
                        execution_id, "error", data={"error": str(e)}
                    )

        def _on_task_done(t: asyncio.Task) -> None:
            # Clean up task reference when done
            self._background_tasks.pop(execution_id, None)
            if not t.cancelled() and t.exception():
                logger.error(f"Background task {execution_id} error: {t.exception()}")

        task = asyncio.create_task(runner())
        task.add_done_callback(_on_task_done)
        # Store task reference to prevent GC and enable cancellation
        self._background_tasks[execution_id] = task
        return execution_id

    def get_execution_state(self, execution_id: str) -> dict | None:
        """Get current state of an execution."""
        entry = self._executions.get(execution_id)
        return {"state": entry.state, "status": entry.status} if entry else None

    async def pause_execution(self, execution_id: str) -> bool:
        if execution_id in self._executions:
            entry = self._executions[execution_id]
            entry.status = "paused"
            entry.updated_at = datetime.now(UTC)
            if self._execution_store:
                self._execution_store.update(
                    execution_id=execution_id,
                    status="paused",
                    updated_at=datetime.now().isoformat(),
                )
            return True
        return False

    async def resume_execution(self, execution_id: str) -> bool:
        if execution_id in self._executions:
            entry = self._executions[execution_id]
            if entry.status == "paused":
                entry.status = "running"
                entry.updated_at = datetime.now(UTC)
                if self._execution_store:
                    self._execution_store.update(
                        execution_id=execution_id,
                        status="running",
                        updated_at=datetime.now().isoformat(),
                    )
                return True
        return False

    async def cancel_execution(self, execution_id: str) -> bool:
        if execution_id in self._executions:
            # Actually cancel the running task if it exists
            task = self._background_tasks.get(execution_id)
            if task and not task.done():
                task.cancel()
                try:
                    await task
                except asyncio.CancelledError:
                    pass
                # Task cleanup is handled by done callback
            self._mark_execution_terminal(execution_id, "cancelled")
            if self._execution_store:
                self._execution_store.update(
                    execution_id=execution_id,
                    status="cancelled",
                    updated_at=datetime.now().isoformat(),
                )
            return True
        return False

    async def confirm_execution(self, execution_id: str, confirmed: bool = True) -> bool:
        if execution_id in self._executions:
            entry = self._executions[execution_id]
            entry.state["user_confirmed"] = confirmed
            entry.updated_at = datetime.now(UTC)
            if self._execution_store:
                self._execution_store.append_event(
                    execution_id=execution_id,
                    event_type="confirmation",
                    timestamp=datetime.now().isoformat(),
                    data={"status": "confirmed" if confirmed else "rejected"},
                )
            return True
        return False


def create_chat_agent_graph(
    llm_client: Any | None = None,
    tool_registry: Any | None = None,
    execution_store: InMemoryExecutionStore | None = None,
) -> ChatAgentOrchestrator:
    """Factory function to create chat agent orchestrator.

    Also configures the :class:`RouterAgent` singleton so that both
    the orchestrator's internal route node and the standalone
    :func:`route_node` use the same LLM-enabled instance.
    """
    if llm_client is not None:
        RouterAgent.configure(llm_client=llm_client)
    return ChatAgentOrchestrator(
        llm_client=llm_client, tool_registry=tool_registry, execution_store=execution_store
    )
