import pytest

from services.isdp.chat.services.feedback_service import (
    FeedbackService, FeedbackServiceConfig)
from services.isdp.evaluation.models.scenario import (DifficultyLevel,
                                                      ExpectedOutput, Scenario,
                                                      ScenarioCategory,
                                                      ScenarioInput)
from services.isdp.evaluation.runner.benchmark import (BenchmarkConfig,
                                                       BenchmarkRunner)
from services.isdp.evaluation.scorer.composite import CompositeScorer
from services.isdp.evaluation.scorer.llm_judge import LLMJudgeScorer
from services.isdp.evaluation.scorer.llm_judge import \
    MockLLMClient as JudgeMock
from services.isdp.evaluation.scorer.rule_scorer import RuleBasedScorer
from services.isdp.verification.models.ticket import (OperationSequence,
                                                      OperationStep)
from services.isdp.verification.rules.validator import SequenceValidator
from shared.agent.multi.orchestrator.graph import (MultiAgentOrchestrator,
                                                   OrchestrationConfig)
from shared.agent.multi.roles.critic import CriticRole, MockCriticLLMClient
from shared.agent.multi.roles.executor import ExecutorRole
from shared.agent.multi.roles.planner import MockLLMClient as PlannerMock
from shared.agent.multi.roles.planner import PlannerRole
from shared.agent.multi.roles.reviewer import (MockReviewerLLMClient,
                                               ReviewerRole)
from shared.feedback.optimization.aggregator import (AggregationConfig,
                                                     FeedbackAggregator)
from tests.helpers.fault_assistant_imports import load_fault_assistant_modules

_fault_modules = load_fault_assistant_modules()
SemanticAggregator = _fault_modules["semantic"].SemanticAggregator
SemanticMock = _fault_modules["semantic"].MockLLMClient
RawAlarm = _fault_modules["models_alarm"].RawAlarm
AlarmSeverity = _fault_modules["models_alarm"].AlarmSeverity
AlarmType = _fault_modules["models_alarm"].AlarmType
RecommendationEngine = _fault_modules["recommendation"].RecommendationEngine
RecommendationMock = _fault_modules["recommendation"].MockLLMClient
FaultAssistantService = _fault_modules["service"].FaultAssistantService


class DummyDiagnosisClient:
    async def diagnose(self, *args, **kwargs):
        return {"status": "ok", "classification": {"fault_type": "ground_fault", "confidence": 0.8}}


class DummyDecisionClient:
    async def decide(self, *args, **kwargs):
        return {
            "decision": {"decision_id": "dec-1", "steps": []},
            "explanation": {"summary": "mock decision"},
        }


class DummyChatClient:
    def __init__(self):
        self.messages = []

    async def send_message(self, session_id, content, context=None):
        self.messages.append({"session_id": session_id, "content": content, "context": context})
        return {"sent": True}


@pytest.mark.asyncio
async def test_phase5_components_integrate(tmp_path, monkeypatch):
    monkeypatch.setenv("FEATURE_FAULT_ASSISTANT", "true")

    scenario = Scenario(
        id="phase5-s1",
        name="Phase 5 integration scenario",
        description="Integration test for evaluation and verification pipeline.",
        category=ScenarioCategory.FAULT_DIAGNOSIS,
        difficulty=DifficultyLevel.ROUTINE,
        input=ScenarioInput(
            user_query="Diagnose breaker trip and propose mitigation.",
            alarms=[{"id": "alarm-1", "message": "Breaker trip detected"}],
        ),
        expected=ExpectedOutput(
            diagnosis="breaker trip",
            recommendations=["Inspect breaker status"],
            required_fields=["diagnosis"],
        ),
    )

    async def agent_executor(scenario_item: Scenario) -> dict:
        return {
            "diagnosis": scenario_item.expected.diagnosis or "unknown",
            "recommendations": scenario_item.expected.recommendations,
            "actions": scenario_item.expected.actions,
        }

    scorer = CompositeScorer(
        llm_scorer=LLMJudgeScorer(llm_client=JudgeMock()),
        rule_scorer=RuleBasedScorer(),
    )
    runner = BenchmarkRunner(
        config=BenchmarkConfig(save_results=False, parallel_workers=1, timeout_seconds=5),
        scorer=scorer,
        agent_executor=agent_executor,
    )
    benchmark_result = await runner.run(scenarios=[scenario])

    assert benchmark_result.total_scenarios == 1
    assert benchmark_result.scenario_results[0].score.passed

    sequence = OperationSequence(
        ticket_id="ticket-1",
        operation_type="switching",
        steps=[
            OperationStep(step_number=1, action="open_breaker", target="line-1"),
            OperationStep(step_number=2, action="open_disconnector", target="line-1"),
        ],
        equipment_involved=["line-1"],
    )
    validation_report = SequenceValidator().validate(sequence)
    assert validation_report.passed

    orchestrator = MultiAgentOrchestrator(
        config=OrchestrationConfig(
            enable_decomposition=False, enable_consensus=False, max_iterations=4
        ),
        planner=PlannerRole(llm_client=PlannerMock()),
        executor=ExecutorRole(tool_registry={}),
        critic=CriticRole(llm_client=MockCriticLLMClient()),
        reviewer=ReviewerRole(llm_client=MockReviewerLLMClient()),
    )
    orchestration_state = await orchestrator.run(
        "Diagnose alarms and produce operator guidance.",
        context={"source": "phase5-integration"},
    )
    assert orchestration_state.get("final_output")
    assert orchestrator.list_checkpoints()

    replay = orchestrator.get_decision_replay(orchestration_state)
    assert replay["timeline"]

    feedback_path = tmp_path / "feedback.json"
    feedback_service = FeedbackService(
        config=FeedbackServiceConfig(storage_path=str(feedback_path))
    )
    feedback_service.collect_rating(
        session_id="session-1",
        task_id="task-1",
        agent_id="agent-1",
        stars=5,
        tags=["accurate"],
        comment="Looks good",
        context={"task_type": "diagnosis"},
    )
    feedback_items = feedback_service.store.list_feedback()
    aggregation = FeedbackAggregator(
        config=AggregationConfig(min_samples=1, time_window_days=30)
    ).aggregate(feedback_items)
    assert aggregation.total_feedback_count >= 1

    alarms = [
        RawAlarm(
            id="alarm-1",
            type=AlarmType.PROTECTION_ACTION,
            severity=AlarmSeverity.MAJOR,
            device_id="BRK-1",
            device_type="breaker",
            substation="SUB-1",
            message="Protection action triggered",
            timestamp="2024-06-01T10:00:00",
        ),
        RawAlarm(
            id="alarm-2",
            type=AlarmType.BREAKER_TRIP,
            severity=AlarmSeverity.MAJOR,
            device_id="BRK-1",
            device_type="breaker",
            substation="SUB-1",
            message="Breaker trip detected",
            timestamp="2024-06-01T10:00:01",
        ),
    ]
    fault_service = FaultAssistantService(
        aggregator=SemanticAggregator(llm_client=SemanticMock()),
        recommendation_engine=RecommendationEngine(llm_client=RecommendationMock()),
        diagnosis_client=DummyDiagnosisClient(),
        decision_client=DummyDecisionClient(),
        chat_client=DummyChatClient(),
    )
    fault_results = await fault_service.process_alarm_batch(
        alarms,
        context={"chat_session_id": "session-1"},
    )

    assert fault_results
    assert fault_results[0].recommendation
