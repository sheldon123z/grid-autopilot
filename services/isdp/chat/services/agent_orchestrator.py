# -*- coding: utf-8 -*-
"""
Agent Orchestrator Service.

Coordinates agent execution by:
- Creating and managing supervisor graphs
- Handling streaming and non-streaming invocations
- Managing session state and checkpointing
- Coordinating human interventions

This service sits between the API routes and the agent framework,
providing a clean interface for agent operations.
"""

from __future__ import annotations

import asyncio
import logging
import sys
import time
from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path
from typing import Any, AsyncIterator, Optional
from uuid import uuid4

# Add shared module paths
sys.path.insert(0, str((Path(__file__).parents[5] / "shared").resolve()))

from agent.supervisor.factory import create_grid_supervisor
from agent.supervisor.state import SupervisorPhase
from agent.loop_closure import (
    AgentExecutor,
    AuditLogger,
    CycleDetector,
    StateCheckpointer,
)

logger = logging.getLogger(__name__)


@dataclass
class ExecutionContext:
    """
    Context for an agent execution.

    Contains all state needed to track and manage a running agent.
    """

    session_id: str
    trace_id: str
    user_id: str
    started_at: datetime = field(default_factory=datetime.utcnow)
    cancelled: bool = False
    task: Optional[asyncio.Task] = None
    partial_results: list[dict[str, Any]] = field(default_factory=list)


@dataclass
class AgentResult:
    """Result from an agent execution."""

    success: bool
    session_id: str
    result: Optional[str] = None
    messages: list[dict[str, Any]] = field(default_factory=list)
    tool_calls: list[dict[str, Any]] = field(default_factory=list)
    duration_ms: int = 0
    token_usage: dict[str, int] = field(default_factory=dict)
    error: Optional[str] = None
    was_cancelled: bool = False
    interventions_triggered: int = 0


class AgentOrchestrator:
    """
    Orchestrates multi-agent execution.

    Responsibilities:
    1. Graph lifecycle management (create, invoke, stream, cancel)
    2. Session state tracking
    3. Checkpoint management
    4. Audit logging
    5. Human intervention coordination

    Example:
        orchestrator = AgentOrchestrator(repository=repo, llm_client=llm)

        # Non-streaming execution
        result = await orchestrator.run_agent(
            message="分析 220kV 变电站故障",
            session_id="sess-123",
            user_id="user-456",
        )

        # Streaming execution
        async for event in orchestrator.stream_agent(
            message="帮我排查 #1 主变温度异常",
            session_id="sess-123",
            user_id="user-456",
        ):
            print(event)

        # Cancel execution
        await orchestrator.cancel_agent(session_id="sess-123")
    """

    def __init__(
        self,
        repository: Any,
        llm_client: Optional[Any] = None,
        db_pool: Optional[Any] = None,
        timeout_seconds: float = 120.0,
    ):
        """
        Initialize the orchestrator.

        Args:
            repository: AgentRepository for database operations
            llm_client: Optional LLM client (uses default if not provided)
            db_pool: AsyncPG pool for checkpointing
            timeout_seconds: Default timeout for agent execution
        """
        self.repository = repository
        self.llm_client = llm_client
        self.db_pool = db_pool
        self.timeout_seconds = timeout_seconds

        # Execution tracking with lock for thread-safe access
        self._active_executions: dict[str, ExecutionContext] = {}
        self._executions_lock = asyncio.Lock()

        # Loop closure components
        self._executor = AgentExecutor()
        self._cycle_detector = CycleDetector(max_depth=15, max_repeated_calls=5)
        self._audit_logger = AuditLogger(repository=repository, mask_pii=True)
        self._checkpointer = StateCheckpointer(
            repository=repository, db_pool=db_pool
        )

        # Graph cache (reuse compiled graphs for efficiency)
        self._graph_cache: dict[str, Any] = {}

    async def run_agent(
        self,
        message: str,
        session_id: str,
        user_id: str,
        context: Optional[dict[str, Any]] = None,
        timeout: Optional[float] = None,
    ) -> AgentResult:
        """
        Run agent (non-streaming).

        Args:
            message: User message to process
            session_id: Session identifier
            user_id: User identifier
            context: Additional context dict
            timeout: Override default timeout

        Returns:
            AgentResult with execution outcome
        """
        timeout = timeout or self.timeout_seconds
        trace_id = str(uuid4())
        start_time = time.time()

        # Register execution context with lock protection
        exec_ctx = ExecutionContext(
            session_id=session_id,
            trace_id=trace_id,
            user_id=user_id,
        )
        async with self._executions_lock:
            self._active_executions[session_id] = exec_ctx

        try:
            # Ensure session exists
            await self._ensure_session(session_id, user_id)

            # Log start
            audit_entry = await self._audit_logger.log_agent_call(
                session_id=session_id,
                agent_name="supervisor",
                operation="invoke",
                input_data={"message": message, "context": context},
                trace_id=trace_id,
                caller_agent="user",
            )

            # Create supervisor graph
            graph = await self._get_or_create_graph(session_id)

            # Get checkpoint config
            checkpoint_config = await self._checkpointer.get_thread_config(
                session_id, create_if_missing=True
            )

            # Prepare input state
            input_state = {
                "messages": [{"role": "user", "content": message}],
                "session_id": session_id,
                "user_id": user_id,
                "context": context or {},
            }

            # Execute with timeout
            result = await self._executor.execute_with_timeout(
                graph.ainvoke(input_state, config=checkpoint_config),
                timeout=timeout,
                agent_name="supervisor",
                task_id=session_id,
            )

            duration_ms = int((time.time() - start_time) * 1000)

            if result.success:
                final_state = result.result

                # Extract results from final state
                messages = final_state.get("messages", [])
                tool_calls = []

                # Extract tool calls from messages
                for msg in messages:
                    if hasattr(msg, "tool_calls") and msg.tool_calls:
                        tool_calls.extend(msg.tool_calls)

                # Get final output
                final_output = ""
                if messages:
                    last_msg = messages[-1]
                    if hasattr(last_msg, "content"):
                        final_output = last_msg.content
                    elif isinstance(last_msg, dict):
                        final_output = last_msg.get("content", "")

                # Complete audit log
                await self._audit_logger.complete_call(
                    entry_id=audit_entry.id,
                    output_data={"result": final_output[:500]},
                )

                # Update session metrics
                await self.repository.update_agent_session_metrics(
                    session_id=session_id,
                    tokens_input=0,  # TODO: Extract from LLM response
                    tokens_output=0,
                    duration_ms=duration_ms,
                )

                return AgentResult(
                    success=True,
                    session_id=session_id,
                    result=final_output,
                    messages=[self._serialize_message(m) for m in messages],
                    tool_calls=tool_calls,
                    duration_ms=duration_ms,
                    token_usage={"input": 0, "output": 0},
                )
            else:
                # Execution failed
                await self._audit_logger.complete_call(
                    entry_id=audit_entry.id,
                    error=result.error,
                )

                return AgentResult(
                    success=False,
                    session_id=session_id,
                    error=str(result.error),
                    duration_ms=duration_ms,
                    was_cancelled=result.was_cancelled,
                )

        except Exception as e:
            logger.exception(f"Agent execution failed: {e}")
            return AgentResult(
                success=False,
                session_id=session_id,
                error=str(e),
                duration_ms=int((time.time() - start_time) * 1000),
            )

        finally:
            # Cleanup with lock protection
            async with self._executions_lock:
                self._active_executions.pop(session_id, None)

    async def stream_agent(
        self,
        message: str,
        session_id: str,
        user_id: str,
        context: Optional[dict[str, Any]] = None,
    ) -> AsyncIterator[dict[str, Any]]:
        """
        Stream agent execution events.

        Yields events as they occur during agent execution.

        Args:
            message: User message to process
            session_id: Session identifier
            user_id: User identifier
            context: Additional context

        Yields:
            Event dictionaries with type and payload
        """
        trace_id = str(uuid4())

        # Register execution context with lock protection
        exec_ctx = ExecutionContext(
            session_id=session_id,
            trace_id=trace_id,
            user_id=user_id,
        )
        async with self._executions_lock:
            self._active_executions[session_id] = exec_ctx

        try:
            # Ensure session exists
            await self._ensure_session(session_id, user_id)

            yield {
                "type": "progress",
                "payload": {
                    "phase": "initializing",
                    "message": "正在初始化 Agent 系统...",
                },
            }

            # Create supervisor graph
            graph = await self._get_or_create_graph(session_id)

            # Get checkpoint config
            checkpoint_config = await self._checkpointer.get_thread_config(
                session_id, create_if_missing=True
            )

            # Prepare input state
            input_state = {
                "messages": [{"role": "user", "content": message}],
                "session_id": session_id,
                "user_id": user_id,
                "context": context or {},
            }

            yield {
                "type": "progress",
                "payload": {
                    "phase": "analyzing",
                    "message": "正在分析您的请求...",
                },
            }

            # Stream events from graph
            async for event in graph.astream_events(
                input_state,
                config=checkpoint_config,
                version="v2",
            ):
                # Check for cancellation
                if exec_ctx.cancelled:
                    yield {
                        "type": "cancelled",
                        "payload": {"session_id": session_id},
                    }
                    break

                # Transform LangGraph events to our format
                transformed = self._transform_stream_event(event, session_id)
                if transformed:
                    yield transformed

                    # Check for intervention requirement
                    if transformed["type"] == "intervention":
                        # Pause streaming until intervention resolved
                        intervention_response = await self._wait_for_intervention(
                            session_id=session_id,
                            intervention_id=transformed["payload"].get("id"),
                        )
                        if intervention_response:
                            yield {
                                "type": "intervention_resolved",
                                "payload": intervention_response,
                            }

            # Final event
            if not exec_ctx.cancelled:
                yield {
                    "type": "done",
                    "payload": {"session_id": session_id},
                }

        except Exception as e:
            logger.exception(f"Stream error: {e}")
            yield {
                "type": "error",
                "payload": {
                    "message": str(e),
                    "session_id": session_id,
                },
            }

        finally:
            async with self._executions_lock:
                self._active_executions.pop(session_id, None)

    async def cancel_agent(self, session_id: str) -> bool:
        """
        Cancel a running agent execution.

        Args:
            session_id: Session to cancel

        Returns:
            True if cancellation was successful
        """
        async with self._executions_lock:
            exec_ctx = self._active_executions.get(session_id)
        if not exec_ctx:
            return False

        exec_ctx.cancelled = True

        # Cancel via executor if tracked
        await self._executor.cancel_by_id(session_id)

        logger.info(f"Cancelled agent execution: {session_id}")
        return True

    async def get_session_state(
        self,
        session_id: str,
    ) -> Optional[dict[str, Any]]:
        """
        Get current state for a session.

        Args:
            session_id: Session identifier

        Returns:
            Session state dict or None
        """
        session = await self.repository.get_agent_session(session_id)
        if not session:
            return None

        # Get additional state components
        pending_interventions = await self.repository.get_pending_interventions(
            session_id
        )
        todo_lists = await self.repository.get_session_todo_lists(session_id)

        return {
            "session_id": session_id,
            "supervisor_state": session.get("supervisor_state", {}),
            "pending_interventions": pending_interventions,
            "todo_lists": todo_lists,
            "total_tokens_input": session.get("total_tokens_input", 0),
            "total_tokens_output": session.get("total_tokens_output", 0),
            "total_duration_ms": session.get("total_duration_ms", 0),
        }

    async def resolve_intervention(
        self,
        session_id: str,
        intervention_id: str,
        selected_option: str,
        comment: Optional[str] = None,
        user_id: Optional[str] = None,
    ) -> bool:
        """
        Resolve a human intervention and resume execution.

        Args:
            session_id: Session identifier
            intervention_id: Intervention to resolve
            selected_option: User's selected option
            comment: Optional user comment
            user_id: User who resolved

        Returns:
            True if resolution was successful
        """
        result = await self.repository.resolve_intervention(
            intervention_id=intervention_id,
            selected_option=selected_option,
            user_comment=comment,
            responder_user_id=user_id,
        )

        if result:
            # Signal waiting stream to continue with lock protection
            async with self._executions_lock:
                exec_ctx = self._active_executions.get(session_id)
            if exec_ctx:
                # Store resolution for stream to pick up
                exec_ctx.partial_results.append({
                    "type": "intervention_resolved",
                    "intervention_id": intervention_id,
                    "selected_option": selected_option,
                })

        return result is not None

    # ========== Private Methods ==========

    async def _ensure_session(self, session_id: str, user_id: str) -> None:
        """Ensure agent session exists in database."""
        existing = await self.repository.get_agent_session(session_id)
        if not existing:
            await self.repository.create_agent_session(
                session_id=session_id,
                user_id=user_id,
                agent_mode=True,
            )

    async def _get_or_create_graph(self, session_id: str) -> Any:
        """Get cached graph or create new one."""
        # For now, create a new graph each time
        # Future optimization: cache compiled graphs per configuration
        graph = create_grid_supervisor(
            llm=self.llm_client,
            checkpointer=await self._checkpointer.get_saver()
            if self.db_pool
            else None,
        )
        return graph

    def _transform_stream_event(
        self,
        event: dict[str, Any],
        session_id: str,
    ) -> Optional[dict[str, Any]]:
        """Transform LangGraph event to our streaming format."""
        event_type = event.get("event", "")
        data = event.get("data", {})

        # Map LangGraph events to our format
        if event_type == "on_chat_model_stream":
            content = data.get("chunk", {})
            if hasattr(content, "content") and content.content:
                return {
                    "type": "text",
                    "payload": {
                        "content": content.content,
                        "agent": event.get("name", "unknown"),
                    },
                }

        elif event_type == "on_tool_start":
            return {
                "type": "tool_call",
                "payload": {
                    "tool": event.get("name", ""),
                    "input": data.get("input", {}),
                },
            }

        elif event_type == "on_tool_end":
            return {
                "type": "tool_result",
                "payload": {
                    "tool": event.get("name", ""),
                    "output": str(data.get("output", ""))[:500],
                },
            }

        elif event_type == "on_custom_event":
            custom_name = event.get("name", "")
            if custom_name == "intervention_request":
                return {
                    "type": "intervention",
                    "payload": data,
                }
            elif custom_name == "ui_component":
                return {
                    "type": "ui",
                    "payload": data,
                }
            elif custom_name == "progress":
                return {
                    "type": "progress",
                    "payload": data,
                }

        return None

    async def _wait_for_intervention(
        self,
        session_id: str,
        intervention_id: str,
        timeout: float = 300.0,
    ) -> Optional[dict[str, Any]]:
        """
        Wait for intervention resolution.

        Polls for resolution or timeout.
        """
        start_time = time.time()
        poll_interval = 1.0

        while time.time() - start_time < timeout:
            # Check execution context for resolution with lock
            async with self._executions_lock:
                exec_ctx = self._active_executions.get(session_id)
            if exec_ctx:
                # Iterate over a copy to avoid modifying list during iteration
                for result in list(exec_ctx.partial_results):
                    if (
                        result.get("type") == "intervention_resolved"
                        and result.get("intervention_id") == intervention_id
                    ):
                        exec_ctx.partial_results.remove(result)
                        return result

                # Check for cancellation
                if exec_ctx.cancelled:
                    return None

            # Poll database
            intervention = await self.repository.get_intervention(intervention_id)
            if intervention and intervention.get("status") == "resolved":
                return {
                    "intervention_id": intervention_id,
                    "selected_option": intervention.get("response_option"),
                    "comment": intervention.get("response_text"),
                }

            await asyncio.sleep(poll_interval)

        return None

    def _serialize_message(self, msg: Any) -> dict[str, Any]:
        """Serialize a message object to dict."""
        if isinstance(msg, dict):
            return msg
        elif hasattr(msg, "model_dump"):
            return msg.model_dump()
        elif hasattr(msg, "dict"):
            return msg.dict()
        else:
            return {
                "role": getattr(msg, "role", "unknown"),
                "content": getattr(msg, "content", str(msg)),
            }
