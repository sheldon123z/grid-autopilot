"""
Phase 5 performance benchmarking script.

Runs lightweight benchmarks for multi-agent orchestration, fault assistant,
and feedback aggregation.
"""

import argparse
import asyncio
import importlib.util
import json
import sys
import time
from pathlib import Path

from shared.agent.multi.orchestrator.graph import (MultiAgentOrchestrator,
                                                   OrchestrationConfig)
from shared.agent.multi.roles.critic import CriticRole, MockCriticLLMClient
from shared.agent.multi.roles.executor import ExecutorRole
from shared.agent.multi.roles.planner import MockLLMClient as PlannerMock
from shared.agent.multi.roles.planner import PlannerRole
from shared.agent.multi.roles.reviewer import (MockReviewerLLMClient,
                                               ReviewerRole)
from shared.feedback.collection.models import Feedback, FeedbackType, Rating
from shared.feedback.optimization.aggregator import (AggregationConfig,
                                                     FeedbackAggregator)


# Import from hyphenated directory using importlib
def _import_from_hyphenated_path(module_path: str, module_name: str):
    """Import module from a path containing hyphens."""
    spec = importlib.util.spec_from_file_location(module_name, module_path)
    if spec is None or spec.loader is None:
        raise ImportError(f"Cannot load module from {module_path}")
    module = importlib.util.module_from_spec(spec)
    sys.modules[module_name] = module
    spec.loader.exec_module(module)
    return module


_base_path = Path(__file__).parent.parent / "services" / "fcds" / "fault-assistant"

_semantic_module = _import_from_hyphenated_path(
    str(_base_path / "aggregation" / "semantic.py"), "fault_assistant_semantic"
)
SemanticAggregator = _semantic_module.SemanticAggregator
MockLLMClient = _semantic_module.MockLLMClient

_alarm_module = _import_from_hyphenated_path(
    str(_base_path / "models" / "alarm.py"), "fault_assistant_alarm"
)
RawAlarm = _alarm_module.RawAlarm
AlarmSeverity = _alarm_module.AlarmSeverity
AlarmType = _alarm_module.AlarmType

_service_module = _import_from_hyphenated_path(
    str(_base_path / "service.py"), "fault_assistant_service"
)
FaultAssistantService = _service_module.FaultAssistantService


async def benchmark_multi_agent() -> float:
    orchestrator = MultiAgentOrchestrator(
        config=OrchestrationConfig(enable_decomposition=False),
        planner=PlannerRole(llm_client=PlannerMock()),
        executor=ExecutorRole(tool_registry={}),
        critic=CriticRole(llm_client=MockCriticLLMClient()),
        reviewer=ReviewerRole(llm_client=MockReviewerLLMClient()),
    )
    start = time.perf_counter()
    await orchestrator.run("Benchmark multi-agent task")
    return time.perf_counter() - start


async def benchmark_fault_assistant() -> float:
    alarms = [
        RawAlarm(
            id="alarm-b1",
            type=AlarmType.PROTECTION_ACTION,
            severity=AlarmSeverity.MAJOR,
            device_id="BRK-1",
            device_type="breaker",
            substation="SUB-1",
            message="Protection action triggered",
            timestamp="2024-06-01T10:00:00",
        ),
        RawAlarm(
            id="alarm-b2",
            type=AlarmType.BREAKER_TRIP,
            severity=AlarmSeverity.MAJOR,
            device_id="BRK-1",
            device_type="breaker",
            substation="SUB-1",
            message="Breaker trip detected",
            timestamp="2024-06-01T10:00:01",
        ),
    ]
    service = FaultAssistantService(
        aggregator=SemanticAggregator(llm_client=MockLLMClient()),
    )
    start = time.perf_counter()
    await service.process_alarm_batch(alarms)
    return time.perf_counter() - start


def benchmark_feedback_aggregation() -> float:
    feedback_items = [
        Feedback(
            feedback_id="fb-1",
            feedback_type=FeedbackType.RATING,
            session_id="s1",
            task_id="t1",
            agent_id="a1",
            rating=Rating(stars=4, tags=[]),
            context={"task_type": "diagnosis"},
        )
        for _ in range(10)
    ]
    aggregator = FeedbackAggregator(config=AggregationConfig(min_samples=1, time_window_days=30))
    start = time.perf_counter()
    aggregator.aggregate(feedback_items)
    return time.perf_counter() - start


async def main() -> int:
    parser = argparse.ArgumentParser(description="Phase 5 benchmark runner")
    parser.add_argument(
        "--output",
        default="data/benchmarks/phase5_benchmark.json",
        help="Output JSON path",
    )
    args = parser.parse_args()

    results = {
        "multi_agent_seconds": await benchmark_multi_agent(),
        "fault_assistant_seconds": await benchmark_fault_assistant(),
        "feedback_aggregation_seconds": benchmark_feedback_aggregation(),
    }

    output_path = Path(args.output)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    with open(output_path, "w") as f:
        json.dump(results, f, indent=2)

    print(json.dumps(results, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(asyncio.run(main()))
