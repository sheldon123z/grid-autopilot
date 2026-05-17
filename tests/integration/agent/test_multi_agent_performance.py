import time

import pytest

from shared.agent.multi.orchestrator.graph import (MultiAgentOrchestrator,
                                                   OrchestrationConfig)
from shared.agent.multi.roles.critic import CriticRole, MockCriticLLMClient
from shared.agent.multi.roles.executor import ExecutorRole
from shared.agent.multi.roles.planner import MockLLMClient as PlannerMock
from shared.agent.multi.roles.planner import PlannerRole
from shared.agent.multi.roles.reviewer import (MockReviewerLLMClient,
                                               ReviewerRole)


@pytest.mark.asyncio
async def test_multi_agent_latency_overhead():
    orchestrator = MultiAgentOrchestrator(
        config=OrchestrationConfig(enable_decomposition=False),
        planner=PlannerRole(llm_client=PlannerMock()),
        executor=ExecutorRole(tool_registry={}),
        critic=CriticRole(llm_client=MockCriticLLMClient()),
        reviewer=ReviewerRole(llm_client=MockReviewerLLMClient()),
    )

    start = time.perf_counter()
    await orchestrator.run("Quick latency check")
    duration = time.perf_counter() - start

    assert duration < 2.0
