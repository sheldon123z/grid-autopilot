"""
LangGraph Graph Builders

This module provides utilities for building LangGraph state graphs
with common patterns used across the Grid AutoPilot agents.

Components:
- PhaseMachineBuilder: Declarative builder for phase-driven state machines
- Helper functions for creating condition functions

Example:
    from shared.agent.graphs import (
        PhaseMachineBuilder,
        create_phase_condition,
        create_error_condition,
        build_linear_graph,
    )

    # Create a phase-driven agent
    builder = PhaseMachineBuilder(MyState, MyPhase)
    builder.set_entry_phase(MyPhase.INIT)
    builder.add_phase(MyPhase.INIT, init_handler, next_phase=MyPhase.PROCESS)
    builder.add_terminal_phase(MyPhase.COMPLETED, completed_handler)
    graph = builder.build()
"""

from shared.agent.graphs.phase_machine import (
    LoopConfig,
    # Configuration classes
    PhaseConfig,
    # Main builder class
    PhaseMachineBuilder,
    # Convenience function
    build_linear_graph,
    create_approval_condition,
    create_error_condition,
    # Condition creators
    create_phase_condition,
    create_retry_condition,
    create_validation_condition,
)

__all__ = [
    # Main builder
    "PhaseMachineBuilder",
    # Configuration
    "PhaseConfig",
    "LoopConfig",
    # Condition helpers
    "create_phase_condition",
    "create_error_condition",
    "create_retry_condition",
    "create_validation_condition",
    "create_approval_condition",
    # Convenience
    "build_linear_graph",
]
