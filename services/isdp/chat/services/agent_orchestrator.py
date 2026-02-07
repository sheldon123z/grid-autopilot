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
import json
import logging
import sys
import time
from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path
from typing import Any, AsyncIterator, Optional
from uuid import uuid4

# Ensure shared/ is on sys.path (normally set by main.py at startup).
_shared_dir = str((Path(__file__).parents[4] / "shared").resolve())
if _shared_dir not in sys.path:
    sys.path.insert(0, _shared_dir)

from agent.supervisor.factory import create_grid_supervisor
from agent.supervisor.state import SupervisorPhase
from agent.loop_closure import (
    AgentExecutor,
    AuditLogger,
    CycleDetector,
    StateCheckpointer,
)

logger = logging.getLogger(__name__)


# ---------------------------------------------------------------------------
# Lightweight cancellation token  (replaces heavy ExecutionContext dict)
# ---------------------------------------------------------------------------

class _CancellationToken:
    """Lightweight per-session cancellation signal."""

    __slots__ = ("_event",)

    def __init__(self) -> None:
        self._event = asyncio.Event()

    def cancel(self) -> None:
        self._event.set()

    @property
    def cancelled(self) -> bool:
        return self._event.is_set()

    async def wait(self, timeout: float | None = None) -> bool:
        """Wait until cancelled.  Returns True if cancelled, False on timeout."""
        try:
            await asyncio.wait_for(self._event.wait(), timeout=timeout)
            return True
        except asyncio.TimeoutError:
            return False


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

        # Lightweight cancellation tokens (session_id -> token)
        self._cancel_tokens: dict[str, _CancellationToken] = {}
        self._tokens_lock = asyncio.Lock()

        # Intervention resolution via asyncio.Event per intervention_id
        self._intervention_events: dict[str, asyncio.Event] = {}
        self._intervention_results: dict[str, dict[str, Any]] = {}

        # LISTEN task for intervention notifications
        self._listen_task: Optional[asyncio.Task] = None
        self._listen_conn = None

        # Loop closure components
        self._executor = AgentExecutor()
        self._cycle_detector = CycleDetector(max_depth=15, max_repeated_calls=5)
        self._audit_logger = AuditLogger(repository=repository, mask_pii=True)
        self._checkpointer = StateCheckpointer(
            repository=repository, db_pool=db_pool
        )

        # Graph cache (reuse compiled graphs for efficiency)
        self._graph_cache: dict[str, Any] = {}

    # ------------------------------------------------------------------
    # Lifecycle
    # ------------------------------------------------------------------

    async def start(self) -> None:
        """Start the LISTEN loop for intervention notifications."""
        if self.db_pool is not None and self._listen_task is None:
            self._listen_task = asyncio.create_task(
                self._intervention_listener(), name="intervention-listener"
            )
            logger.info("Intervention LISTEN/NOTIFY listener started")

    async def stop(self) -> None:
        """Stop the LISTEN loop."""
        if self._listen_task is not None:
            self._listen_task.cancel()
            try:
                await self._listen_task
            except asyncio.CancelledError:
                pass
            self._listen_task = None
        if self._listen_conn is not None:
            try:
                await self.db_pool.release(self._listen_conn)
            except Exception:
                pass
            self._listen_conn = None
        logger.info("Intervention listener stopped")

    # ------------------------------------------------------------------
    # Public API
    # ------------------------------------------------------------------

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

        token = await self._register_token(session_id)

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
            await self._unregister_token(session_id)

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
        token = await self._register_token(session_id)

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
                if token.cancelled:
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
                        intervention_id = transformed["payload"].get("id")
                        intervention_response = await self._wait_for_intervention(
                            intervention_id=intervention_id,
                            cancel_token=token,
                        )
                        if intervention_response:
                            yield {
                                "type": "intervention_resolved",
                                "payload": intervention_response,
                            }

            # Final event
            if not token.cancelled:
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
            await self._unregister_token(session_id)

    async def cancel_agent(self, session_id: str) -> bool:
        """
        Cancel a running agent execution.

        Args:
            session_id: Session to cancel

        Returns:
            True if cancellation was successful
        """
        async with self._tokens_lock:
            token = self._cancel_tokens.get(session_id)
        if not token:
            return False

        token.cancel()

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
            # Wake up any coroutine waiting on this intervention
            self._deliver_intervention_result(intervention_id, {
                "intervention_id": intervention_id,
                "selected_option": selected_option,
                "comment": comment,
            })

        return result is not None

    # ========== Private Methods ==========

    async def _register_token(self, session_id: str) -> _CancellationToken:
        token = _CancellationToken()
        async with self._tokens_lock:
            self._cancel_tokens[session_id] = token
        return token

    async def _unregister_token(self, session_id: str) -> None:
        async with self._tokens_lock:
            self._cancel_tokens.pop(session_id, None)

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

    # ------------------------------------------------------------------
    # Intervention LISTEN/NOTIFY
    # ------------------------------------------------------------------

    def _deliver_intervention_result(
        self, intervention_id: str, result: dict[str, Any]
    ) -> None:
        """Set the result and wake up the waiting coroutine."""
        self._intervention_results[intervention_id] = result
        evt = self._intervention_events.get(intervention_id)
        if evt is not None:
            evt.set()

    async def _intervention_listener(self) -> None:
        """Background task: LISTEN on ``intervention_resolved`` channel."""
        while True:
            try:
                self._listen_conn = await self.db_pool.acquire()
                await self._listen_conn.add_listener(
                    "intervention_resolved", self._on_intervention_notification
                )
                logger.info("LISTEN on intervention_resolved channel active")
                # Keep the connection alive until cancelled
                while True:
                    await asyncio.sleep(60)
            except asyncio.CancelledError:
                break
            except Exception:
                logger.exception("Intervention listener error, reconnecting in 5s")
                await asyncio.sleep(5)
            finally:
                if self._listen_conn is not None:
                    try:
                        await self._listen_conn.remove_listener(
                            "intervention_resolved",
                            self._on_intervention_notification,
                        )
                        await self.db_pool.release(self._listen_conn)
                    except Exception:
                        pass
                    self._listen_conn = None

    def _on_intervention_notification(
        self,
        connection,  # noqa: ARG001  (required by asyncpg callback signature)
        pid: int,  # noqa: ARG001
        channel: str,  # noqa: ARG001
        payload: str,
    ) -> None:
        """Handle a PostgreSQL NOTIFY on intervention_resolved."""
        try:
            data = json.loads(payload)
            intervention_id = data.get("intervention_id", "")
            if intervention_id:
                self._deliver_intervention_result(intervention_id, data)
        except Exception:
            logger.warning("Bad NOTIFY payload: %s", payload, exc_info=True)

    async def _wait_for_intervention(
        self,
        intervention_id: str,
        cancel_token: _CancellationToken,
        timeout: float = 300.0,
    ) -> Optional[dict[str, Any]]:
        """
        Wait for intervention resolution via LISTEN/NOTIFY with DB fallback.
        """
        # Register an asyncio.Event for this intervention
        evt = asyncio.Event()
        self._intervention_events[intervention_id] = evt

        try:
            # Fast path: check if result already delivered (e.g. via resolve_intervention)
            if intervention_id in self._intervention_results:
                return self._intervention_results.pop(intervention_id)

            # Wait for either: event set, cancellation, or timeout
            poll_interval = 30.0  # fallback DB poll every 30s
            elapsed = 0.0

            while elapsed < timeout:
                wait_time = min(poll_interval, timeout - elapsed)

                # Race between: intervention event, cancellation, timeout
                done, _ = await asyncio.wait(
                    [
                        asyncio.create_task(evt.wait()),
                        asyncio.create_task(cancel_token.wait(timeout=wait_time)),
                    ],
                    timeout=wait_time,
                    return_when=asyncio.FIRST_COMPLETED,
                )

                # Check cancellation
                if cancel_token.cancelled:
                    return None

                # Check if event was set (NOTIFY arrived)
                if evt.is_set():
                    return self._intervention_results.pop(intervention_id, None)

                # Fallback: poll database in case NOTIFY was missed
                intervention = await self.repository.get_intervention(intervention_id)
                if intervention and intervention.get("status") == "resolved":
                    return {
                        "intervention_id": intervention_id,
                        "selected_option": intervention.get("response_option"),
                        "comment": intervention.get("response_text"),
                    }

                elapsed += wait_time

            return None  # timeout
        finally:
            self._intervention_events.pop(intervention_id, None)
            self._intervention_results.pop(intervention_id, None)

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
