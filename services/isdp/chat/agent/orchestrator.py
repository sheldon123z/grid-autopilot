"""
Chat Agent Orchestrator

Main LangGraph-based orchestration for the chat-driven agent system.
Implements the flow: route → plan → execute → observe → format → deliver

MEMORY MANAGEMENT:
- Execution states are stored in _executions dict with TTL-based expiration
- Completed/failed/cancelled executions are cleaned up after retention period
- Periodic cleanup task removes stale entries to prevent memory leaks
"""

import asyncio
import logging
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any, AsyncGenerator, Callable, Optional

from langgraph.checkpoint.memory import MemorySaver
from langgraph.graph import END, StateGraph
from pydantic import BaseModel

logger = logging.getLogger(__name__)

# Add project root to path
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

    event_type: str  # "status" | "tool_start" | "tool_end" | "card" | "message" | "error"
    data: dict[str, Any]
    timestamp: str = None

    def __init__(self, **data):
        if "timestamp" not in data or data["timestamp"] is None:
            data["timestamp"] = datetime.now().isoformat()
        super().__init__(**data)


class ExecutionEntry(BaseModel):
    """
    Entry in the in-memory execution tracking dictionary.

    Tracks execution state along with metadata for TTL-based cleanup.
    """

    state: dict[str, Any]
    status: str
    created_at: datetime
    updated_at: datetime
    # Terminal states: completed, failed, cancelled - eligible for cleanup after retention
    is_terminal: bool = False


class ChatAgentOrchestrator:
    """
    Main orchestrator for the chat-driven agent system.

    Manages the LangGraph execution flow and provides:
    - State management
    - Tool execution
    - SSE event streaming
    - Execution control (pause/resume/cancel)
    """

    # Memory management constants
    DEFAULT_RETENTION_SECONDS = 3600  # 1 hour retention for completed executions
    DEFAULT_MAX_ENTRIES = 1000  # Maximum entries before forced cleanup
    DEFAULT_CLEANUP_INTERVAL_SECONDS = 300  # Run cleanup every 5 minutes

    def __init__(
        self,
        llm_client: Optional[Any] = None,
        tool_registry: Optional[Any] = None,
        checkpointer: Optional[Any] = None,
        execution_store: Optional[InMemoryExecutionStore] = None,
        retention_seconds: int = DEFAULT_RETENTION_SECONDS,
        max_entries: int = DEFAULT_MAX_ENTRIES,
        cleanup_interval_seconds: int = DEFAULT_CLEANUP_INTERVAL_SECONDS,
    ):
        """
        Initialize the orchestrator.

        Args:
            llm_client: LLM client for agent reasoning
            tool_registry: Registry of available tools
            checkpointer: LangGraph checkpointer for state persistence
            execution_store: Persistent execution store (PostgresExecutionStore)
            retention_seconds: How long to keep completed executions in memory (default: 1 hour)
            max_entries: Maximum entries before forced cleanup (default: 1000)
            cleanup_interval_seconds: Interval between cleanup runs (default: 5 minutes)
        """
        self._llm_client = llm_client
        self._tool_registry = tool_registry
        self._checkpointer = checkpointer or MemorySaver()
        self._graph = None

        # FIX (P0-4): Use ExecutionEntry with TTL tracking instead of plain dict
        self._executions: dict[str, ExecutionEntry] = {}
        self._execution_store = execution_store

        # Memory management configuration
        self._retention_seconds = retention_seconds
        self._max_entries = max_entries
        self._cleanup_interval_seconds = cleanup_interval_seconds
        self._cleanup_task: Optional[asyncio.Task] = None
        self._shutdown = False

        # Event callbacks for SSE streaming
        self._event_callbacks: list[Callable[[ExecutionEvent], None]] = []

    # ========== Lifecycle Methods ==========

    async def start(self) -> None:
        """
        Start the orchestrator and its background tasks.

        Should be called during application startup (e.g., in FastAPI lifespan).
        """
        if self._cleanup_task is None:
            self._shutdown = False
            self._cleanup_task = asyncio.create_task(self._cleanup_loop())
            logger.info(
                f"Orchestrator started: cleanup every {self._cleanup_interval_seconds}s, "
                f"retention {self._retention_seconds}s, max entries {self._max_entries}"
            )

    async def stop(self) -> None:
        """
        Stop the orchestrator and its background tasks.

        Should be called during application shutdown.
        """
        self._shutdown = True
        if self._cleanup_task:
            self._cleanup_task.cancel()
            try:
                await self._cleanup_task
            except asyncio.CancelledError:
                pass
            self._cleanup_task = None
            logger.info("Orchestrator cleanup task stopped")

    # ========== Memory Management Methods ==========

    async def _cleanup_loop(self) -> None:
        """
        Background task that periodically cleans up stale execution entries.

        FIX (P0-4): Prevents memory leak by removing completed executions after retention period.
        """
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
        """
        Remove stale execution entries from memory.

        Returns:
            Number of entries removed
        """
        now = datetime.now(timezone.utc)
        cutoff = now - timedelta(seconds=self._retention_seconds)
        to_remove = []

        for execution_id, entry in self._executions.items():
            # Remove terminal executions older than retention period
            if entry.is_terminal:
                # Handle timezone-aware comparison
                updated_at = entry.updated_at
                if updated_at.tzinfo is None:
                    updated_at = updated_at.replace(tzinfo=timezone.utc)
                if updated_at < cutoff:
                    to_remove.append(execution_id)

        # Force cleanup if we exceed max entries
        if len(self._executions) > self._max_entries:
            # Sort by updated_at and remove oldest terminal entries first
            terminal_entries = [
                (eid, e) for eid, e in self._executions.items()
                if e.is_terminal and eid not in to_remove
            ]
            terminal_entries.sort(key=lambda x: x[1].updated_at)
            excess = len(self._executions) - self._max_entries
            for eid, _ in terminal_entries[:excess]:
                if eid not in to_remove:
                    to_remove.append(eid)

        # Remove entries
        for execution_id in to_remove:
            del self._executions[execution_id]

        return len(to_remove)

    def _mark_execution_terminal(self, execution_id: str, status: str) -> None:
        """
        Mark an execution as terminal (completed/failed/cancelled).

        Terminal executions are eligible for cleanup after retention period.
        """
        if execution_id in self._executions:
            entry = self._executions[execution_id]
            entry.status = status
            entry.is_terminal = status in ("completed", "failed", "cancelled")
            entry.updated_at = datetime.now(timezone.utc)

    def get_memory_stats(self) -> dict[str, Any]:
        """
        Get memory usage statistics for monitoring.

        Returns:
            Dictionary with memory stats
        """
        total = len(self._executions)
        terminal = sum(1 for e in self._executions.values() if e.is_terminal)
        running = total - terminal
        return {
            "total_entries": total,
            "running_entries": running,
            "terminal_entries": terminal,
            "max_entries": self._max_entries,
            "retention_seconds": self._retention_seconds,
        }

    def add_event_callback(self, callback: Callable[[ExecutionEvent], None]):
        """Add callback for execution events"""
        self._event_callbacks.append(callback)

    def _emit_event(self, event: ExecutionEvent):
        """Emit event to all callbacks"""
        for callback in self._event_callbacks:
            try:
                callback(event)
            except Exception:
                pass

    def _store_event(self, execution_id: str, event: ExecutionEvent) -> None:
        """Persist execution event and update progress."""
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
        updated_at = event.timestamp
        progress = None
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
        if progress:
            self._execution_store.update_progress(
                execution_id=execution_id,
                progress=progress,
                status=status,
                updated_at=updated_at,
            )
        elif status:
            self._execution_store.update(
                execution_id=execution_id,
                status=status,
                updated_at=updated_at,
            )

    def _prepare_execution_state(
        self,
        session_id: str,
        user_message: str,
        user_id: str,
        file_ids: Optional[list[str]] = None,
    ) -> tuple[ChatAgentState, str]:
        """Prepare and register a new execution state."""
        state = create_initial_chat_state(session_id, user_id)

        # Build user message - may contain multimodal content
        user_msg: dict[str, Any] = {"role": "user", "content": user_message}
        if file_ids:
            # Mark message for multimodal processing
            user_msg["_file_ids"] = file_ids
            user_msg["_needs_multimodal"] = True

        state["messages"] = [user_msg]

        execution_id = state["execution_id"]
        now = datetime.now(timezone.utc)

        # FIX (P0-4): Use ExecutionEntry with TTL tracking
        self._executions[execution_id] = ExecutionEntry(
            state=state,
            status="running",
            created_at=now,
            updated_at=now,
            is_terminal=False,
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

    async def _run_graph(
        self,
        state: ChatAgentState,
        session_id: str,
        execution_id: str,
        yield_events: bool,
    ) -> AsyncGenerator[ExecutionEvent, None]:
        """Run the graph with optional event streaming."""
        graph = self.build_graph()

        events_queue: list[ExecutionEvent] = []

        def event_collector(event: ExecutionEvent):
            if yield_events:
                events_queue.append(event)
            self._store_event(execution_id, event)

        self.add_event_callback(event_collector)

        try:
            thread_config = {"configurable": {"thread_id": session_id}}
            async for step_output in graph.astream(state, config=thread_config):
                if isinstance(step_output, dict):
                    for node_output in step_output.values():
                        if isinstance(node_output, dict):
                            # FIX (P0-4): Access state via ExecutionEntry attribute
                            self._executions[execution_id].state.update(node_output)

                if yield_events:
                    while events_queue:
                        yield events_queue.pop(0)
                else:
                    events_queue.clear()

            if yield_events:
                while events_queue:
                    yield events_queue.pop(0)

            # FIX (P0-4): Access via ExecutionEntry attributes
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
            # FIX (P0-4): Mark as terminal for cleanup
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
                    event_type="error",
                    data={"error": str(e), "execution_id": execution_id},
                )
        finally:
            self._event_callbacks.remove(event_collector)

    def build_graph(self) -> StateGraph:
        """Build the LangGraph state graph"""
        if self._graph is not None:
            return self._graph

        graph = StateGraph(ChatAgentState)

        # Add nodes
        graph.add_node("route", self._route_node)
        graph.add_node("plan", self._plan_node)
        graph.add_node("execute", self._execute_node)
        graph.add_node("observe", self._observe_node)
        graph.add_node("confirm", self._confirm_node)
        graph.add_node("format", self._format_node)
        graph.add_node("deliver", self._deliver_node)

        # Set entry point
        graph.set_entry_point("route")

        # Add conditional edges from route
        graph.add_conditional_edges(
            "route",
            self._route_decision,
            {
                "plan": "plan",
                "execute": "execute",  # Quick actions
                "deliver": "deliver",  # Clarification needed
            },
        )

        # Plan → Execute
        graph.add_edge("plan", "execute")

        # Execute conditional edges
        graph.add_conditional_edges(
            "execute",
            self._execute_decision,
            {
                "observe": "observe",
                "confirm": "confirm",
                "format": "format",  # Simple execution complete
            },
        )

        # Confirm conditional edges
        graph.add_conditional_edges(
            "confirm",
            self._confirm_decision,
            {
                "execute": "execute",
                "deliver": "deliver",  # Aborted
            },
        )

        # Observe conditional edges
        graph.add_conditional_edges(
            "observe",
            self._observe_decision,
            {
                "execute": "execute",  # Continue to next step
                "plan": "plan",  # Replan needed
                "format": "format",  # All steps complete
            },
        )

        # Format → Deliver
        graph.add_edge("format", "deliver")

        # Deliver → END
        graph.add_edge("deliver", END)

        self._graph = graph.compile(checkpointer=self._checkpointer)
        return self._graph

    # ========== Node Implementations ==========

    async def _route_node(self, state: ChatAgentState) -> dict:
        """Route node - classify intent and determine module"""
        self._emit_event(
            ExecutionEvent(
                event_type="status", data={"status": "routing", "message": "Analyzing intent..."}
            )
        )

        router = RouterAgent(llm_client=self._llm_client)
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

        next_action = "plan" if result.requires_planning else "execute"
        if result.confidence < 0.5:
            next_action = "deliver"  # Need clarification

        self._emit_event(
            ExecutionEvent(
                event_type="status",
                data={
                    "status": "routed",
                    "module": result.module.value,
                    "task_type": result.task_type.value,
                    "next_action": next_action,
                },
            )
        )

        return {
            "task": task,
            "status": ExecutionStatus.ROUTING,
            "next_action": next_action,
            "updated_at": datetime.now().isoformat(),
        }

    async def _plan_node(self, state: ChatAgentState) -> dict:
        """Plan node - generate execution plan"""
        self._emit_event(
            ExecutionEvent(
                event_type="status",
                data={"status": "planning", "message": "Generating execution plan..."},
            )
        )

        task = state.get("task")
        if not task:
            return {
                "errors": ["No task defined for planning"],
                "next_action": "deliver",
            }

        # Generate plan using LLM or template
        plan = await self._generate_plan(task, state)

        self._emit_event(
            ExecutionEvent(
                event_type="status",
                data={
                    "status": "planned",
                    "plan_id": plan.plan_id,
                    "steps": len(plan.steps),
                },
            )
        )

        return {
            "plan": plan,
            "current_step_index": 0,
            "status": ExecutionStatus.PLANNING,
            "next_action": "execute",
            "updated_at": datetime.now().isoformat(),
        }

    async def _execute_node(self, state: ChatAgentState) -> dict:
        """Execute node - run current step's tools"""
        plan = state.get("plan")
        step_index = state.get("current_step_index", 0)

        # Handle case with no plan (quick action)
        if not plan:
            task = state.get("task")
            if task and task.suggested_tools:
                # Execute suggested tools directly
                tool_results = await self._execute_tools(
                    [ToolCall(name=tool, params={}) for tool in task.suggested_tools[:1]]
                )
                return {
                    "tool_results": tool_results,
                    "status": ExecutionStatus.EXECUTING,
                    "next_action": "format",
                    "updated_at": datetime.now().isoformat(),
                }
            return {
                "next_action": "format",
                "updated_at": datetime.now().isoformat(),
            }

        # Get current step
        if step_index >= len(plan.steps):
            return {
                "next_action": "format",
                "updated_at": datetime.now().isoformat(),
            }

        current_step = plan.steps[step_index]

        # Check if confirmation needed
        if current_step.requires_confirmation and not state.get("user_confirmed"):
            return {
                "requires_confirmation": True,
                "status": ExecutionStatus.CONFIRMING,
                "next_action": "confirm",
                "updated_at": datetime.now().isoformat(),
            }

        self._emit_event(
            ExecutionEvent(
                event_type="status",
                data={
                    "status": "executing",
                    "step": step_index + 1,
                    "total_steps": len(plan.steps),
                    "step_title": current_step.title,
                },
            )
        )

        # Execute tools for current step
        tool_results = await self._execute_tools(current_step.tools)

        # Update step status
        all_success = all(r.success for r in tool_results)
        current_step.status = "completed" if all_success else "failed"

        return {
            "tool_results": tool_results,
            "user_confirmed": False,
            "status": ExecutionStatus.EXECUTING,
            "next_action": "observe",
            "updated_at": datetime.now().isoformat(),
        }

    async def _observe_node(self, state: ChatAgentState) -> dict:
        """Observe node - analyze execution results"""
        plan = state.get("plan")
        step_index = state.get("current_step_index", 0)
        tool_results = state.get("tool_results", [])

        if not plan:
            return {
                "next_action": "format",
                "updated_at": datetime.now().isoformat(),
            }

        # Check current step results
        current_step = plan.steps[step_index]
        step_results = tool_results[-len(current_step.tools) :] if current_step.tools else []
        all_success = all(r.success for r in step_results)

        if not all_success:
            # Check retry count
            retry_count = state.get("retry_count", 0)
            max_retries = state.get("max_retries", 3)

            if retry_count < max_retries:
                self._emit_event(
                    ExecutionEvent(
                        event_type="status", data={"status": "retrying", "retry": retry_count + 1}
                    )
                )
                return {
                    "retry_count": retry_count + 1,
                    "next_action": "plan",  # Replan
                    "updated_at": datetime.now().isoformat(),
                }
            else:
                # Max retries exceeded
                errors = [r.error for r in step_results if not r.success and r.error]
                return {
                    "errors": errors,
                    "status": ExecutionStatus.FAILED,
                    "next_action": "format",
                    "updated_at": datetime.now().isoformat(),
                }

        # Check if more steps remain
        if step_index < len(plan.steps) - 1:
            self._emit_event(
                ExecutionEvent(
                    event_type="status",
                    data={
                        "status": "step_complete",
                        "step": step_index + 1,
                        "total_steps": len(plan.steps),
                    },
                )
            )
            return {
                "current_step_index": step_index + 1,
                "next_action": "execute",
                "updated_at": datetime.now().isoformat(),
            }

        # All steps complete
        self._emit_event(ExecutionEvent(event_type="status", data={"status": "execution_complete"}))

        return {
            "status": ExecutionStatus.COMPLETED,
            "next_action": "format",
            "updated_at": datetime.now().isoformat(),
        }

    async def _confirm_node(self, state: ChatAgentState) -> dict:
        """Confirm node - wait for user confirmation"""
        self._emit_event(
            ExecutionEvent(
                event_type="status",
                data={
                    "status": "awaiting_confirmation",
                    "message": "User confirmation required for this operation.",
                },
            )
        )

        # In real implementation, this would pause and wait for user input
        # For now, we'll auto-confirm (can be overridden by state)
        if state.get("user_confirmed"):
            return {
                "requires_confirmation": False,
                "next_action": "execute",
                "updated_at": datetime.now().isoformat(),
            }

        # Return to deliver with confirmation card
        return {
            "next_action": "deliver",
            "updated_at": datetime.now().isoformat(),
        }

    async def _format_node(self, state: ChatAgentState) -> dict:
        """Format node - convert results to UI cards"""
        self._emit_event(
            ExecutionEvent(
                event_type="status",
                data={"status": "formatting", "message": "Formatting results..."},
            )
        )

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
        """Deliver node - generate final response"""
        task = state.get("task")
        cards = state.get("cards", [])
        errors = state.get("errors", [])

        # Generate summary message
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
        """Decide next node after routing"""
        return state.get("next_action", "plan")

    def _execute_decision(self, state: ChatAgentState) -> str:
        """Decide next node after execution"""
        return state.get("next_action", "observe")

    def _confirm_decision(self, state: ChatAgentState) -> str:
        """Decide next node after confirmation"""
        if state.get("user_confirmed"):
            return "execute"
        return "deliver"

    def _observe_decision(self, state: ChatAgentState) -> str:
        """Decide next node after observation"""
        return state.get("next_action", "format")

    # ========== Helper Methods ==========

    async def _generate_plan(
        self,
        task: TaskDefinition,
        state: ChatAgentState,
    ) -> ExecutionPlan:
        """Generate execution plan for task"""
        # Template-based plan generation (can be enhanced with LLM)
        steps = []

        # Default plan template based on task type
        if task.task_type.value == "diagnosis":
            steps = [
                PlanStep(
                    step_id="1",
                    phase="DATA_FETCH",
                    title="获取相关数据",
                    description="收集诊断所需的告警和设备数据",
                    tools=[ToolCall(name="fetch_alarms", params={})],
                ),
                PlanStep(
                    step_id="2",
                    phase="DIAGNOSIS",
                    title="故障诊断",
                    description="分析故障原因和影响范围",
                    tools=[ToolCall(name="diagnose_fault", params={})],
                ),
                PlanStep(
                    step_id="3",
                    phase="RECOMMENDATION",
                    title="生成建议",
                    description="提供处置建议",
                    tools=[ToolCall(name="generate_plans", params={})],
                ),
            ]
        elif task.task_type.value == "ticket":
            steps = [
                PlanStep(
                    step_id="1",
                    phase="DATA_FETCH",
                    title="获取设备信息",
                    description="获取相关设备台账信息",
                    tools=[ToolCall(name="query_topology", params={})],
                ),
                PlanStep(
                    step_id="2",
                    phase="GENERATION",
                    title="生成票据",
                    description="根据设备和操作类型生成票据",
                    tools=[ToolCall(name="generate_operation_ticket", params={})],
                    requires_confirmation=True,
                ),
            ]
        elif task.task_type.value == "report":
            steps = [
                PlanStep(
                    step_id="1",
                    phase="DATA_FETCH",
                    title="收集数据",
                    description="收集报告所需数据",
                    tools=[ToolCall(name="fetch_realtime_data", params={})],
                ),
                PlanStep(
                    step_id="2",
                    phase="ANALYSIS",
                    title="数据分析",
                    description="分析数据趋势和异常",
                    tools=[ToolCall(name="analyze_trend", params={})],
                ),
                PlanStep(
                    step_id="3",
                    phase="GENERATION",
                    title="生成报告",
                    description="汇总生成报告",
                    tools=[],
                ),
            ]
        else:
            # Default query plan
            if task.suggested_tools:
                steps = [
                    PlanStep(
                        step_id="1",
                        phase="EXECUTION",
                        title="执行查询",
                        description=task.intent,
                        tools=[ToolCall(name=tool, params={}) for tool in task.suggested_tools],
                    ),
                ]
            else:
                steps = [
                    PlanStep(
                        step_id="1",
                        phase="EXECUTION",
                        title="处理请求",
                        description=task.intent,
                        tools=[],
                    ),
                ]

        return ExecutionPlan(steps=steps)

    async def _execute_tools(self, tools: list[ToolCall]) -> list[ToolResult]:
        """Execute a list of tool calls"""
        results = []

        for tool in tools:
            self._emit_event(
                ExecutionEvent(
                    event_type="tool_start", data={"tool": tool.name, "params": tool.params}
                )
            )

            start_time = datetime.now()

            try:
                # Execute tool via registry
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
                            error=f"Tool '{tool.name}' not found in registry",
                        )
                else:
                    # Mock execution when no registry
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

    async def _generate_cards(
        self,
        task: Optional[TaskDefinition],
        tool_results: list[ToolResult],
        errors: list[str],
    ) -> list[CardData]:
        """Generate UI cards from results"""
        cards = []

        if errors:
            # Error card
            cards.append(
                CardData(
                    card_type="error",
                    title="执行错误",
                    content={
                        "errors": errors,
                        "suggestions": ["请检查输入参数", "稍后重试"],
                    },
                    actions=[
                        CardAction(label="重试", action="retry"),
                    ],
                )
            )
            return cards

        if not task:
            return cards

        # Generate cards based on task type
        if task.task_type.value == "diagnosis":
            # Find diagnosis result
            diagnosis_data = None
            for r in tool_results:
                if r.tool == "diagnose_fault" and r.success:
                    diagnosis_data = r.data
                    break

            cards.append(
                CardData(
                    card_type="diagnosis",
                    title="故障诊断结果",
                    content={
                        "fault_type": (
                            diagnosis_data.get("fault_type", "未知") if diagnosis_data else "分析中"
                        ),
                        "root_cause": (
                            diagnosis_data.get("root_cause", "") if diagnosis_data else ""
                        ),
                        "confidence": (
                            diagnosis_data.get("confidence", 0.0) if diagnosis_data else 0.0
                        ),
                        "evidence": diagnosis_data.get("evidence", []) if diagnosis_data else [],
                        "affected_equipment": (
                            diagnosis_data.get("affected_equipment", []) if diagnosis_data else []
                        ),
                        "recommendations": (
                            diagnosis_data.get("recommendations", []) if diagnosis_data else []
                        ),
                    },
                    actions=[
                        CardAction(label="生成工单", action="create_ticket"),
                        CardAction(label="执行处置", action="execute_disposal"),
                        CardAction(label="导出报告", action="export_report"),
                    ],
                )
            )

        elif task.task_type.value == "ticket":
            ticket_data = None
            for r in tool_results:
                if "ticket" in r.tool and r.success:
                    ticket_data = r.data
                    break

            cards.append(
                CardData(
                    card_type="ticket_draft",
                    title="操作票草稿",
                    content={
                        "ticket_type": (
                            ticket_data.get("type", "operation") if ticket_data else "operation"
                        ),
                        "ticket_number": ticket_data.get("number", "") if ticket_data else "",
                        "equipment": ticket_data.get("equipment", "") if ticket_data else "",
                        "operations": ticket_data.get("operations", []) if ticket_data else [],
                        "validators": ticket_data.get("validators", []) if ticket_data else [],
                        "warnings": ticket_data.get("warnings", []) if ticket_data else [],
                    },
                    actions=[
                        CardAction(label="提交审批", action="submit_ticket"),
                        CardAction(label="编辑票据", action="edit_ticket"),
                        CardAction(label="下载PDF", action="download_pdf"),
                    ],
                )
            )

        elif task.task_type.value == "query":
            # Data display card
            query_results = []
            for r in tool_results:
                if r.success and r.data:
                    query_results.append(
                        {
                            "source": r.tool,
                            "data": r.data,
                        }
                    )

            cards.append(
                CardData(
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
            )

        else:
            # Generic execution result card
            cards.append(
                CardData(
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
            )

        return cards

    async def _generate_summary(
        self,
        task: Optional[TaskDefinition],
        cards: list[CardData],
    ) -> str:
        """Generate summary message"""
        if not task:
            return "请求已处理。"

        task_type_messages = {
            "query": "查询已完成。",
            "diagnosis": "故障诊断已完成，请查看诊断结果。",
            "action": "操作已执行。",
            "report": "报告已生成。",
            "ticket": "票据已生成，请确认后提交。",
        }

        base_message = task_type_messages.get(task.task_type.value, "请求已处理。")

        if cards:
            base_message += f" 生成了 {len(cards)} 个结果卡片。"

        return base_message

    # ========== Public API ==========

    async def run(
        self,
        session_id: str,
        user_message: str,
        user_id: str = "anonymous",
        config: Optional[dict] = None,
        file_ids: Optional[list[str]] = None,
    ) -> AsyncGenerator[ExecutionEvent, None]:
        """
        Run the agent with streaming events.

        Args:
            session_id: Chat session ID
            user_message: User input message
            user_id: User ID
            config: Optional configuration
            file_ids: Optional list of file IDs for multimodal messages

        Yields:
            ExecutionEvent for each step
        """
        state, execution_id = self._prepare_execution_state(
            session_id=session_id,
            user_message=user_message,
            user_id=user_id,
            file_ids=file_ids,
        )

        yield ExecutionEvent(
            event_type="status",
            data={"status": "started", "execution_id": execution_id},
        )

        async for event in self._run_graph(
            state=state,
            session_id=session_id,
            execution_id=execution_id,
            yield_events=True,
        ):
            yield event

    async def start_background_execution(
        self,
        session_id: str,
        user_message: str,
        user_id: str = "anonymous",
        file_ids: Optional[list[str]] = None,
    ) -> str:
        """Start execution in background without streaming."""
        state, execution_id = self._prepare_execution_state(
            session_id=session_id,
            user_message=user_message,
            user_id=user_id,
            file_ids=file_ids,
        )

        async def runner():
            async for _ in self._run_graph(
                state=state,
                session_id=session_id,
                execution_id=execution_id,
                yield_events=False,
            ):
                pass

        asyncio.create_task(runner())
        return execution_id

    def get_execution_state(self, execution_id: str) -> Optional[dict]:
        """
        Get current state of an execution.

        Returns:
            Dictionary with 'state' and 'status' keys, or None if not found
        """
        entry = self._executions.get(execution_id)
        if entry:
            # Return dict-like structure for backwards compatibility
            return {"state": entry.state, "status": entry.status}
        return None

    async def pause_execution(self, execution_id: str) -> bool:
        """Pause an execution"""
        if execution_id in self._executions:
            entry = self._executions[execution_id]
            entry.status = "paused"
            entry.updated_at = datetime.now(timezone.utc)
            if self._execution_store:
                self._execution_store.update(
                    execution_id=execution_id,
                    status="paused",
                    updated_at=datetime.now().isoformat(),
                )
            return True
        return False

    async def resume_execution(self, execution_id: str) -> bool:
        """Resume a paused execution"""
        if execution_id in self._executions:
            entry = self._executions[execution_id]
            if entry.status == "paused":
                entry.status = "running"
                entry.updated_at = datetime.now(timezone.utc)
                if self._execution_store:
                    self._execution_store.update(
                        execution_id=execution_id,
                        status="running",
                        updated_at=datetime.now().isoformat(),
                    )
                return True
        return False

    async def cancel_execution(self, execution_id: str) -> bool:
        """Cancel an execution"""
        if execution_id in self._executions:
            # FIX (P0-4): Mark as terminal for cleanup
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
        """Confirm or reject a pending confirmation"""
        if execution_id in self._executions:
            entry = self._executions[execution_id]
            entry.state["user_confirmed"] = confirmed
            entry.updated_at = datetime.now(timezone.utc)
            if self._execution_store:
                status = "confirmed" if confirmed else "rejected"
                self._execution_store.append_event(
                    execution_id=execution_id,
                    event_type="confirmation",
                    timestamp=datetime.now().isoformat(),
                    data={"status": status},
                )
            return True
        return False


def create_chat_agent_graph(
    llm_client: Optional[Any] = None,
    tool_registry: Optional[Any] = None,
    execution_store: Optional[InMemoryExecutionStore] = None,
) -> ChatAgentOrchestrator:
    """Factory function to create chat agent orchestrator"""
    return ChatAgentOrchestrator(
        llm_client=llm_client,
        tool_registry=tool_registry,
        execution_store=execution_store,
    )
