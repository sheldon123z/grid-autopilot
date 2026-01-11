import pytest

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
async def test_fault_assistant_end_to_end():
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

    service = FaultAssistantService(
        aggregator=SemanticAggregator(llm_client=SemanticMock()),
        recommendation_engine=RecommendationEngine(llm_client=RecommendationMock()),
        diagnosis_client=DummyDiagnosisClient(),
        decision_client=DummyDecisionClient(),
        chat_client=DummyChatClient(),
    )

    results = await service.process_alarm_batch(
        alarms,
        context={"chat_session_id": "session-1"},
    )

    assert results
    assert results[0].recommendation
    assert results[0].recommendation.steps
