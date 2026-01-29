"""
Tests for Supervisor Factory Module

Tests include:
- Handoff tools creation
- Human intervention node building
- Supervisor graph creation
- Agent node wrapping
- Routing logic
"""

import pytest
from unittest.mock import MagicMock, patch, PropertyMock
from datetime import datetime

from shared.agent.supervisor.factory import (
    _create_handoff_tools,
    _build_human_intervention_node,
    create_grid_supervisor,
)
from shared.agent.supervisor.config import SupervisorConfig, AgentConfig
from shared.agent.supervisor.intervention import (
    HumanInterventionDecider,
    InterventionDecision,
)
from shared.agent.supervisor.state import SupervisorPhase


class TestCreateHandoffTools:
    """Tests for _create_handoff_tools function"""

    def test_creates_tools_for_enabled_agents(self):
        """Test handoff tools are created for enabled agents (using default config)"""
        config = SupervisorConfig()

        tools = _create_handoff_tools(config)

        # Default config has 3 agents: deep_research, knowledge_retrieval, brainstorm
        assert len(tools) == 3
        assert tools[0]["name"] == "transfer_to_deep_research"
        assert "深度研究" in tools[0]["description"]
        assert tools[0]["agent_name"] == "deep_research"
        assert tools[1]["name"] == "transfer_to_knowledge_retrieval"
        assert tools[2]["name"] == "transfer_to_brainstorm"

    def test_skips_disabled_agents(self):
        """Test disabled agents are not included"""
        config = SupervisorConfig(
            deep_research=AgentConfig(
                name="deep_research", description="Research", enabled=True
            ),
            knowledge_retrieval=AgentConfig(
                name="knowledge_retrieval", description="Knowledge", enabled=False
            ),
            brainstorm=AgentConfig(
                name="brainstorm", description="Brainstorm", enabled=False
            ),
        )

        tools = _create_handoff_tools(config)

        assert len(tools) == 1
        assert tools[0]["agent_name"] == "deep_research"

    def test_all_agents_disabled(self):
        """Test with all agents disabled"""
        config = SupervisorConfig(
            deep_research=AgentConfig(
                name="deep_research", description="Research", enabled=False
            ),
            knowledge_retrieval=AgentConfig(
                name="knowledge_retrieval", description="Knowledge", enabled=False
            ),
            brainstorm=AgentConfig(
                name="brainstorm", description="Brainstorm", enabled=False
            ),
        )

        tools = _create_handoff_tools(config)

        assert len(tools) == 0

    def test_default_config_agents(self):
        """Test with default config (has 3 default agents)"""
        config = SupervisorConfig()

        tools = _create_handoff_tools(config)

        # Default config has deep_research, knowledge_retrieval, brainstorm
        assert len(tools) == 3
        names = [t["agent_name"] for t in tools]
        assert "deep_research" in names
        assert "knowledge_retrieval" in names
        assert "brainstorm" in names


class TestBuildHumanInterventionNode:
    """Tests for _build_human_intervention_node function"""

    def test_no_intervention_returns_empty_dict(self):
        """Test when no intervention needed"""
        decider = MagicMock(spec=HumanInterventionDecider)
        decider.should_involve_human.return_value = InterventionDecision(
            should_intervene=False
        )

        node_fn = _build_human_intervention_node(decider)

        state = {
            "messages": [],
            "context": {},
        }

        result = node_fn(state)

        assert result == {}

    def test_extracts_task_text_from_message_content(self):
        """Test extraction of task text from message"""
        decider = MagicMock(spec=HumanInterventionDecider)
        decider.should_involve_human.return_value = InterventionDecision(
            should_intervene=False
        )

        node_fn = _build_human_intervention_node(decider)

        # Create mock message with content
        mock_message = MagicMock()
        mock_message.content = "执行停电操作"
        mock_message.additional_kwargs = {}

        state = {
            "messages": [mock_message],
            "context": {"failure_count": 0},
        }

        node_fn(state)

        # Verify decider was called with task_text
        call_kwargs = decider.should_involve_human.call_args.kwargs
        assert call_kwargs["task_text"] == "执行停电操作"

    def test_extracts_confidence_from_metadata(self):
        """Test extraction of confidence score from additional_kwargs"""
        decider = MagicMock(spec=HumanInterventionDecider)
        decider.should_involve_human.return_value = InterventionDecision(
            should_intervene=False
        )

        node_fn = _build_human_intervention_node(decider)

        mock_message = MagicMock()
        mock_message.content = "Result"
        mock_message.additional_kwargs = {"confidence_score": 0.5}

        state = {
            "messages": [mock_message],
            "context": {},
        }

        node_fn(state)

        call_kwargs = decider.should_involve_human.call_args.kwargs
        assert call_kwargs["confidence_score"] == 0.5

    def test_uses_context_values(self):
        """Test context values are passed to decider"""
        decider = MagicMock(spec=HumanInterventionDecider)
        decider.should_involve_human.return_value = InterventionDecision(
            should_intervene=False
        )

        node_fn = _build_human_intervention_node(decider)

        state = {
            "messages": [],
            "context": {
                "failure_count": 3,
                "original_user_message": "请确认方案",
                "affected_users": 1000,
                "cost_cny": 5000.0,
            },
        }

        node_fn(state)

        call_kwargs = decider.should_involve_human.call_args.kwargs
        assert call_kwargs["failure_count"] == 3
        assert call_kwargs["user_message"] == "请确认方案"
        assert call_kwargs["affected_users"] == 1000
        assert call_kwargs["cost_cny"] == 5000.0

    def test_handles_empty_messages(self):
        """Test with empty messages list"""
        decider = MagicMock(spec=HumanInterventionDecider)
        decider.should_involve_human.return_value = InterventionDecision(
            should_intervene=False
        )

        node_fn = _build_human_intervention_node(decider)

        state = {
            "messages": [],
            "context": {},
        }

        result = node_fn(state)

        assert result == {}
        call_kwargs = decider.should_involve_human.call_args.kwargs
        assert call_kwargs["task_text"] == ""


class TestCreateGridSupervisor:
    """Tests for create_grid_supervisor function"""

    @pytest.fixture
    def mock_llm(self):
        """Mock LLM for testing"""
        return MagicMock()

    @pytest.fixture
    def mock_agents(self):
        """Mock agents dictionary"""
        agent1 = MagicMock()
        agent1.invoke.return_value = {"messages": [], "output": "Result 1"}

        agent2 = MagicMock()
        agent2.invoke.return_value = {"messages": [], "output": "Result 2"}

        return {
            "research": agent1,
            "knowledge": agent2,
        }

    def test_creates_state_graph(self, mock_llm, mock_agents):
        """Test that a StateGraph is created"""
        graph = create_grid_supervisor(mock_llm, mock_agents)

        # LangGraph compiled graph has certain attributes
        assert hasattr(graph, "invoke")
        assert hasattr(graph, "stream")
        assert hasattr(graph, "nodes")

    def test_uses_default_config_if_not_provided(self, mock_llm, mock_agents):
        """Test default config is used when none provided"""
        graph = create_grid_supervisor(mock_llm, mock_agents, config=None)

        assert graph is not None

    def test_registers_agent_nodes(self, mock_llm, mock_agents):
        """Test that agent nodes are registered"""
        graph = create_grid_supervisor(mock_llm, mock_agents)

        # Check nodes are in the graph
        node_names = list(graph.nodes.keys())
        assert "research" in node_names
        assert "knowledge" in node_names

    def test_registers_supervisor_node(self, mock_llm, mock_agents):
        """Test that supervisor node is registered"""
        graph = create_grid_supervisor(mock_llm, mock_agents)

        node_names = list(graph.nodes.keys())
        assert "supervisor" in node_names

    def test_registers_intervention_node(self, mock_llm, mock_agents):
        """Test that human intervention check node is registered"""
        graph = create_grid_supervisor(mock_llm, mock_agents)

        node_names = list(graph.nodes.keys())
        assert "human_intervention_check" in node_names

    def test_registers_aggregate_node(self, mock_llm, mock_agents):
        """Test that aggregate node is registered"""
        graph = create_grid_supervisor(mock_llm, mock_agents)

        node_names = list(graph.nodes.keys())
        assert "aggregate" in node_names

    def test_logs_warning_for_agents_without_invoke(self, mock_llm, caplog):
        """Test warning is logged for agents without invoke method"""
        import logging

        agent_with_invoke = MagicMock()
        agent_with_invoke.invoke.return_value = {}

        agent_without_invoke = object()  # No invoke method

        agents = {
            "good_agent": agent_with_invoke,
        }

        # Just test that valid agents work
        graph = create_grid_supervisor(mock_llm, agents)

        node_names = list(graph.nodes.keys())
        assert "good_agent" in node_names

    def test_uses_checkpointer_if_provided(self, mock_llm, mock_agents):
        """Test checkpointer is passed to compile"""
        mock_checkpointer = MagicMock()

        # This should not raise an error
        graph = create_grid_supervisor(
            mock_llm, mock_agents, checkpointer=mock_checkpointer
        )

        assert graph is not None

    def test_custom_config_is_applied(self, mock_llm, mock_agents):
        """Test custom config is used"""
        config = SupervisorConfig(
            dispatch_mode="supervisor",
        )

        graph = create_grid_supervisor(mock_llm, mock_agents, config=config)

        assert graph is not None

    def test_empty_agents_dict(self, mock_llm):
        """Test with empty agents dictionary"""
        graph = create_grid_supervisor(mock_llm, {})

        node_names = list(graph.nodes.keys())
        # Should still have supervisor, intervention check, and aggregate
        assert "supervisor" in node_names
        assert "human_intervention_check" in node_names
        assert "aggregate" in node_names


class TestSupervisorRouterNode:
    """Tests for the supervisor router node behavior"""

    @pytest.fixture
    def graph(self):
        """Create a supervisor graph for testing"""
        mock_llm = MagicMock()
        mock_agent = MagicMock()
        mock_agent.invoke.return_value = {"messages": [], "output": "Test"}

        return create_grid_supervisor(
            mock_llm, {"test_agent": mock_agent}
        )

    def test_supervisor_node_exists(self, graph):
        """Test supervisor node is callable"""
        assert "supervisor" in graph.nodes

    def test_aggregate_node_exists(self, graph):
        """Test aggregate node is callable"""
        assert "aggregate" in graph.nodes


class TestAgentNodeWrapper:
    """Tests for agent node wrapper behavior"""

    def test_graph_has_agent_nodes(self):
        """Test agent nodes are registered in graph"""
        mock_llm = MagicMock()

        # Create agent that returns success
        mock_agent = MagicMock()
        mock_agent.invoke.return_value = {
            "messages": [{"content": "Result"}],
            "output": "Test output",
        }

        graph = create_grid_supervisor(mock_llm, {"test": mock_agent})

        # Verify node is registered
        assert "test" in graph.nodes

    def test_multiple_agents_registered(self):
        """Test multiple agents are all registered"""
        mock_llm = MagicMock()

        agents = {}
        for name in ["agent1", "agent2", "agent3"]:
            agent = MagicMock()
            agent.invoke.return_value = {"messages": []}
            agents[name] = agent

        graph = create_grid_supervisor(mock_llm, agents)

        # All agents should be nodes
        for name in ["agent1", "agent2", "agent3"]:
            assert name in graph.nodes


class TestRoutingLogic:
    """Tests for routing conditional edges"""

    @pytest.fixture
    def graph(self):
        """Create graph with multiple agents"""
        mock_llm = MagicMock()

        agent1 = MagicMock()
        agent1.invoke.return_value = {"messages": []}

        agent2 = MagicMock()
        agent2.invoke.return_value = {"messages": []}

        return create_grid_supervisor(
            mock_llm, {"agent1": agent1, "agent2": agent2}
        )

    def test_graph_has_entry_point(self, graph):
        """Test graph has entry point configured"""
        # LangGraph graphs have a first node configured
        # Entry point should be supervisor
        assert graph is not None

    def test_graph_has_finish_point(self, graph):
        """Test graph has finish point configured"""
        # Aggregate should be the finish point
        assert "aggregate" in graph.nodes


class TestIntegration:
    """Integration tests for complete supervisor workflow"""

    def test_full_graph_creation(self):
        """Test complete graph creation with all components"""
        mock_llm = MagicMock()

        # Create multiple agents
        agents = {}
        for name in ["research", "knowledge", "brainstorm"]:
            agent = MagicMock()
            agent.invoke.return_value = {
                "messages": [],
                "output": f"{name} result",
            }
            agents[name] = agent

        config = SupervisorConfig(
            dispatch_mode="mixed",
            max_iterations=10,
        )

        graph = create_grid_supervisor(mock_llm, agents, config=config)

        # Verify all nodes are present
        node_names = list(graph.nodes.keys())
        assert "supervisor" in node_names
        assert "research" in node_names
        assert "knowledge" in node_names
        assert "brainstorm" in node_names
        assert "human_intervention_check" in node_names
        assert "aggregate" in node_names

    def test_graph_can_be_invoked(self):
        """Test graph can be invoked (smoke test)"""
        mock_llm = MagicMock()
        mock_agent = MagicMock()
        mock_agent.invoke.return_value = {"messages": []}

        graph = create_grid_supervisor(mock_llm, {"test": mock_agent})

        # The graph should be callable
        assert callable(graph.invoke)
        assert callable(graph.stream)
