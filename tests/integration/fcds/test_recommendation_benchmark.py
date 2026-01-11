import pytest

from tests.helpers.fault_assistant_imports import load_fault_assistant_modules

_fault_modules = load_fault_assistant_modules()
AggregatedAlarm = _fault_modules["models_alarm"].AggregatedAlarm
AlarmGroup = _fault_modules["models_alarm"].AlarmGroup
AlarmSeverity = _fault_modules["models_alarm"].AlarmSeverity
RawAlarm = _fault_modules["models_alarm"].RawAlarm
AlarmType = _fault_modules["models_alarm"].AlarmType
RecommendationEngine = _fault_modules["recommendation"].RecommendationEngine
RecommendationMock = _fault_modules["recommendation"].MockLLMClient


@pytest.mark.asyncio
async def test_recommendation_quality_benchmark():
    alarm = RawAlarm(
        id="alarm-100",
        type=AlarmType.GROUND_FAULT,
        severity=AlarmSeverity.MAJOR,
        device_id="LINE-10",
        device_type="line",
        substation="SUB-1",
        message="Ground fault detected",
        timestamp="2024-06-01T12:00:00",
    )
    group = AlarmGroup(
        group_id="group-1",
        primary_alarm_id="alarm-100",
        alarm_ids=["alarm-100"],
        time_span_start=alarm.timestamp,
        time_span_end=alarm.timestamp,
        affected_equipment=["LINE-10"],
        affected_substations=["SUB-1"],
    )
    aggregated = AggregatedAlarm(
        id="agg-1",
        group=group,
        raw_alarms=[alarm],
        summary="Ground fault on LINE-10",
        probable_cause="ground_fault",
        confidence=0.8,
        hypotheses=[],
        severity=AlarmSeverity.MAJOR,
    )

    engine = RecommendationEngine(llm_client=RecommendationMock())
    recommendation = await engine.generate(aggregated, evidence=None, context={})

    assert recommendation.priority is not None
    assert recommendation.steps
    assert any(step.safety_precautions for step in recommendation.steps)
