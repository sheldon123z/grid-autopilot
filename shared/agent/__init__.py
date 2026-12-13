"""Agent Framework for Grid AutoPilot.

This module provides a comprehensive agent framework supporting both
legacy Agent/ReActExecutor patterns and modern LangGraph-based agents.

==============================================================================
API Overview
==============================================================================

Legacy API (Deprecated - will be removed in v2.0.0):
    These APIs are maintained for backward compatibility but new code should
    use the LangGraph API instead.

    - Agent, AgentState, StepResult: Base agent classes
    - ReActExecutor, ExecutorConfig: ReAct-style execution
    - ConversationMemory, WorkingMemory: Memory systems

LangGraph API (Recommended):
    Modern, declarative API for building multi-phase agents.

    - BaseState, AgentStatus: State definitions
    - BaseNode, LLMNode, ToolNode: Node base classes
    - PhaseMachineBuilder: Graph construction
    - create_checkpointer: State persistence

Tool System (Shared):
    Works with both legacy and LangGraph APIs.

    - Tool, ToolResult, ToolRegistry: Tool definitions
    - @tool decorator: Easy tool creation
    - convert_legacy_tool, langchain_tool: LangChain integration

==============================================================================
Quick Start Examples
==============================================================================

Legacy Agent (Deprecated):
    from shared.agent import Agent, tool

    @tool(name="search", description="Search for information")
    async def search(query: str) -> str:
        return f"Results for: {query}"

    class MyAgent(Agent):
        async def step(self, state):
            # Agent logic here
            pass

    agent = MyAgent(tools=[search])
    result = await agent.run(initial_state)

LangGraph Agent (Recommended):
    from shared.agent import PhaseMachineBuilder, BaseState
    from shared.agent.core import AgentStatus

    class MyPhase(str, Enum):
        INIT = "init"
        PROCESS = "process"
        DONE = "done"

    builder = PhaseMachineBuilder(MyState, MyPhase)
    builder.set_entry_phase(MyPhase.INIT)
    builder.add_phase(MyPhase.INIT, init_handler, next_phase=MyPhase.PROCESS)
    builder.add_terminal_phase(MyPhase.DONE, done_handler)

    graph = builder.build(checkpointer=create_checkpointer())

Migration from Legacy to LangGraph:
    from shared.agent.compat import LangGraphAgentAdapter

    # Wrap existing agent for gradual migration
    adapter = LangGraphAgentAdapter(legacy_agent)
    node_fn = adapter.as_node()

==============================================================================
Module Structure
==============================================================================

shared/agent/
    __init__.py          # This file - unified exports
    base.py              # Legacy: Agent, AgentState, StepResult
    executor.py          # Legacy: ReActExecutor
    compat.py            # Migration: LangGraphAgentAdapter

    core/                # LangGraph core components
        state.py         # BaseState, AgentStatus, state helpers
        nodes.py         # BaseNode, LLMNode, ToolNode, PhaseNode
        reducers.py      # add_errors, add_to_list, etc.

    graphs/              # Graph builders
        phase_machine.py # PhaseMachineBuilder, helpers

    tools/               # Tool system (shared)
        base.py          # Tool, ToolResult, ToolInput
        registry.py      # ToolRegistry
        decorators.py    # @tool decorator
        converters.py    # LangChain conversion utilities

    memory/              # Memory and persistence
        base.py          # Memory base class
        conversation.py  # ConversationMemory
        working.py       # WorkingMemory
        checkpointers.py # PostgreSQL checkpointers

==============================================================================
"""

from __future__ import annotations

import warnings
from typing import TYPE_CHECKING

# =============================================================================
# Legacy API Imports (with deprecation support)
# =============================================================================

# These will be lazily imported with deprecation warnings
_LEGACY_DEPRECATION_MAP = {
    "Agent": ("shared.agent.base", "Use LangGraph StateGraph with BaseNode"),
    "AgentState": ("shared.agent.base", "Use BaseState from shared.agent.core"),
    "StepResult": ("shared.agent.base", "Use dict state updates with LangGraph"),
    "ReActExecutor": (
        "shared.agent.executor",
        "Use LangGraph with create_react_agent from langchain",
    ),
    "ExecutorConfig": (
        "shared.agent.executor",
        "Use LangGraph configuration patterns",
    ),
    "ExecutionResult": (
        "shared.agent.executor",
        "Use LangGraph state for results",
    ),
    "Memory": (
        "shared.agent.memory.base",
        "Use LangGraph checkpointers for state persistence",
    ),
    "SimpleReActAgent": (
        "shared.agent.executor",
        "Use LangGraph with create_react_agent from langchain",
    ),
}

# Import legacy APIs directly (they're still functional)
from shared.agent.base import Agent, AgentState
from shared.agent.base import \
    AgentStatus as \
    LegacyAgentStatus  # noqa: F401 - re-exported for backwards compatibility
from shared.agent.base import StepResult
# =============================================================================
# Compatibility Layer Imports
# =============================================================================
from shared.agent.compat import (  # LangGraph adapter; Legacy adapters; State converters; Deprecation decorators; Migration utilities; Legacy wrapper
    AgentStateConverter, ExecutorAdapter, LangGraphAgentAdapter,
    LegacyAgentState, LegacyToolAdapter, PydanticStateConverter,
    create_adapter_from_graph_builder, create_migration_graph,
    deprecated_agent, deprecated_method, migrate_agent_state,
    migrate_agent_to_langgraph, wrap_legacy_agent)
# =============================================================================
# LangGraph Core Imports (New API)
# =============================================================================
from shared.agent.core import (AgentStatus, BaseNode,  # State; Nodes; Reducers
                               BaseState, LLMNode, ToolNode, add_errors,
                               add_to_list, create_state_class, replace_value)
from shared.agent.core.nodes import (PhaseNode, create_async_node,
                                     create_simple_node)
from shared.agent.core.reducers import (create_list_reducer, deep_merge_dict,
                                        increment_counter, keep_latest,
                                        merge_dict)
# Additional exports from core modules
from shared.agent.core.state import (StateUpdate, create_initial_state,
                                     is_terminal, should_continue)
from shared.agent.executor import (ExecutionResult, ExecutorConfig,
                                   ReActExecutor)
# =============================================================================
# Graph Builders Imports
# =============================================================================
from shared.agent.graphs import (LoopConfig, PhaseConfig, PhaseMachineBuilder,
                                 build_linear_graph, create_approval_condition,
                                 create_error_condition,
                                 create_phase_condition,
                                 create_retry_condition,
                                 create_validation_condition)
# =============================================================================
# Memory System Imports
# =============================================================================
from shared.agent.memory.base import Memory
# Checkpointer imports
from shared.agent.memory.checkpointers import (
    CheckpointerConfig, GridAsyncPostgresCheckpointer,
    GridPostgresCheckpointer, async_checkpointer_context, checkpointer_context,
    close_default_async_checkpointer, close_default_checkpointer,
    create_checkpointer, get_default_async_checkpointer,
    get_default_checkpointer)
from shared.agent.memory.conversation import (ConversationMemory, Message,
                                              MessageRole)
from shared.agent.memory.working import WorkingMemory, WorkingMemoryItem
# =============================================================================
# Tool System Imports (Shared between legacy and LangGraph)
# =============================================================================
from shared.agent.tools.base import (FunctionTool, Tool, ToolInput, ToolResult,
                                     ToolStatus)
# LangChain tool converters
from shared.agent.tools.converters import (LANGCHAIN_AVAILABLE, DualTool,
                                           convert_legacy_tool,
                                           convert_legacy_tools,
                                           create_langchain_tool_from_schema,
                                           dual_tool, langchain_tool)
from shared.agent.tools.decorators import tool
from shared.agent.tools.registry import ToolRegistry

# =============================================================================
# Deprecation Warning Helper
# =============================================================================


def _warn_deprecated_import(name: str) -> None:
    """Emit deprecation warning for legacy API usage."""
    if name in _LEGACY_DEPRECATION_MAP:
        _, replacement = _LEGACY_DEPRECATION_MAP[name]
        warnings.warn(
            f"'{name}' is deprecated and will be removed in version 2.0.0. "
            f"{replacement}. See docs/migration.md for migration guide.",
            DeprecationWarning,
            stacklevel=3,
        )


# =============================================================================
# Public API
# =============================================================================

__all__ = [
    # =========================================================================
    # Legacy API (Deprecated but still functional)
    # =========================================================================
    # Base agent classes
    "Agent",
    "AgentState",
    "StepResult",
    # Executor
    "ReActExecutor",
    "ExecutorConfig",
    "ExecutionResult",
    # Legacy memory base
    "Memory",
    # =========================================================================
    # Tool System (Shared - NOT deprecated)
    # =========================================================================
    # Base tool classes
    "Tool",
    "ToolResult",
    "ToolStatus",
    "ToolInput",
    "FunctionTool",
    # Registry
    "ToolRegistry",
    # Decorators
    "tool",
    # LangChain converters
    "convert_legacy_tool",
    "convert_legacy_tools",
    "langchain_tool",
    "DualTool",
    "dual_tool",
    "create_langchain_tool_from_schema",
    "LANGCHAIN_AVAILABLE",
    # =========================================================================
    # Memory System
    # =========================================================================
    # Conversation memory (still useful with LangGraph)
    "ConversationMemory",
    "Message",
    "MessageRole",
    # Working memory
    "WorkingMemory",
    "WorkingMemoryItem",
    # PostgreSQL Checkpointers (NEW - for LangGraph)
    "CheckpointerConfig",
    "GridPostgresCheckpointer",
    "GridAsyncPostgresCheckpointer",
    "create_checkpointer",
    "get_default_checkpointer",
    "get_default_async_checkpointer",
    "close_default_checkpointer",
    "close_default_async_checkpointer",
    "checkpointer_context",
    "async_checkpointer_context",
    # =========================================================================
    # LangGraph Core (NEW - Recommended)
    # =========================================================================
    # State management
    "AgentStatus",
    "BaseState",
    "create_state_class",
    "create_initial_state",
    "StateUpdate",
    "should_continue",
    "is_terminal",
    # Reducers
    "add_errors",
    "add_to_list",
    "replace_value",
    "merge_dict",
    "deep_merge_dict",
    "increment_counter",
    "keep_latest",
    "create_list_reducer",
    # Nodes
    "BaseNode",
    "LLMNode",
    "ToolNode",
    "PhaseNode",
    "create_simple_node",
    "create_async_node",
    # =========================================================================
    # Graph Builders (NEW - Recommended)
    # =========================================================================
    "PhaseMachineBuilder",
    "PhaseConfig",
    "LoopConfig",
    "create_phase_condition",
    "create_error_condition",
    "create_retry_condition",
    "create_validation_condition",
    "create_approval_condition",
    "build_linear_graph",
    # =========================================================================
    # Compatibility Layer (for migration)
    # =========================================================================
    # Deprecation decorators
    "deprecated_agent",
    "deprecated_method",
    # State converters
    "PydanticStateConverter",
    "AgentStateConverter",
    # LangGraph adapter
    "LangGraphAgentAdapter",
    # Legacy adapters
    "LegacyToolAdapter",
    "ExecutorAdapter",
    # Legacy wrapper
    "wrap_legacy_agent",
    "LegacyAgentState",
    # Migration utilities
    "migrate_agent_state",
    "create_migration_graph",
    "create_adapter_from_graph_builder",
    "migrate_agent_to_langgraph",
]

# =============================================================================
# Version Information
# =============================================================================

__version__ = "1.1.0"

# =============================================================================
# Submodule Re-exports for Convenient Access
# =============================================================================

# Make submodules accessible via attribute access
# e.g., from shared.agent import core; core.BaseState
if TYPE_CHECKING:
    from shared.agent import compat, core, graphs, memory, tools  # noqa: F401
