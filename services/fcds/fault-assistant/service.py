"""
Fault assistant integration service.

Orchestrates alarm aggregation, diagnosis, decision planning, and chat notifications.
"""

from __future__ import annotations

from datetime import datetime, timedelta
import os
from typing import Any, Optional

from pydantic import BaseModel, Field

from .aggregation.semantic import SemanticAggregator
from .evidence.builder import EvidenceChainBuilder
from .integration.clients import (
    AlarmStreamClient,
    DiagnosisClient,
    DecisionClient,
    ChatServiceClient,
    alarm_event_to_raw,
)
from .models.alarm import RawAlarm, AggregatedAlarm
from .models.evidence import EvidenceChain
from .models.recommendation import DisposalRecommendation
from .recommendation.engine import RecommendationEngine


class FaultAssistantConfig(BaseModel):
    """Configuration for fault assistant integration."""

    alarm_batch_window_seconds: int = Field(60, description="Window for alarm batching")
    alarm_batch_size: int = Field(20, description="Maximum alarms per batch")
    decision_max_steps: int = Field(10, description="Maximum decision steps")
    enable_diagnosis: bool = Field(True, description="Enable diagnosis service calls")
    enable_decision: bool = Field(True, description="Enable decision service calls")
    enable_chat_notifications: bool = Field(True, description="Enable chat notifications")


class FaultAssistantResult(BaseModel):
    """Combined fault assistant output."""

    aggregated_alarm: AggregatedAlarm
    evidence: Optional[EvidenceChain] = None
    diagnosis: Optional[dict[str, Any]] = None
    decision: Optional[dict[str, Any]] = None
    recommendation: Optional[DisposalRecommendation] = None
    generated_at: str = Field(default_factory=lambda: datetime.utcnow().isoformat())


class FaultAssistantService:
    """High-level fault assistant orchestration service."""

    def __init__(
        self,
        config: Optional[FaultAssistantConfig] = None,
        aggregator: Optional[SemanticAggregator] = None,
        evidence_builder: Optional[EvidenceChainBuilder] = None,
        recommendation_engine: Optional[RecommendationEngine] = None,
        diagnosis_client: Optional[DiagnosisClient] = None,
        decision_client: Optional[DecisionClient] = None,
        chat_client: Optional[ChatServiceClient] = None,
    ):
        self.config = config or FaultAssistantConfig()
        self.aggregator = aggregator or SemanticAggregator()
        self.evidence_builder = evidence_builder or EvidenceChainBuilder()
        self.recommendation_engine = recommendation_engine or RecommendationEngine()
        self.diagnosis_client = diagnosis_client
        self.decision_client = decision_client
        self.chat_client = chat_client

    async def process_alarm_batch(
        self,
        alarms: list[RawAlarm],
        context: Optional[dict[str, Any]] = None,
    ) -> list[FaultAssistantResult]:
        """Process a batch of alarms into recommendations."""
        if os.getenv("FEATURE_FAULT_ASSISTANT", "true").lower() not in {"1", "true", "yes"}:
            return []
        context = context or {}
        aggregated = await self.aggregator.aggregate(alarms, context.get("topology"))

        results = []
        for agg in aggregated:
            evidence = await self.evidence_builder.build(agg, context=context)
            diagnosis = await self._run_diagnosis(agg, context=context)
            decision = await self._run_decision(agg, diagnosis=diagnosis)
            recommendation = await self.recommendation_engine.generate(
                agg,
                evidence=evidence,
                context={
                    "diagnosis": diagnosis,
                    "decision": decision,
                    "constraints": context.get("constraints", {}),
                },
            )

            result = FaultAssistantResult(
                aggregated_alarm=agg,
                evidence=evidence,
                diagnosis=diagnosis,
                decision=decision,
                recommendation=recommendation,
            )
            results.append(result)

            await self._notify_chat(result, context=context)

        return results

    async def process_alarm_stream(
        self,
        stream_client: AlarmStreamClient,
        context: Optional[dict[str, Any]] = None,
    ) -> list[FaultAssistantResult]:
        """Connect to alarm stream and process batched alarms."""
        context = context or {}
        buffer: list[RawAlarm] = []
        batch_started = datetime.utcnow()
        results: list[FaultAssistantResult] = []

        async for event in stream_client.stream():
            buffer.append(alarm_event_to_raw(event))
            now = datetime.utcnow()
            batch_age = now - batch_started

            if (
                len(buffer) >= self.config.alarm_batch_size
                or batch_age >= timedelta(seconds=self.config.alarm_batch_window_seconds)
            ):
                results.extend(await self.process_alarm_batch(buffer, context=context))
                buffer = []
                batch_started = datetime.utcnow()

        return results

    async def _run_diagnosis(
        self,
        aggregated: AggregatedAlarm,
        context: dict[str, Any],
    ) -> Optional[dict[str, Any]]:
        if not self.diagnosis_client or not self.config.enable_diagnosis:
            return None

        alarms_payload = [
            {
                "alarm_id": alarm.id,
                "device_id": alarm.device_id,
                "alarm_type": alarm.type.value,
                "severity": alarm.severity.value,
                "message": alarm.message,
                "timestamp": alarm.timestamp.isoformat(),
            }
            for alarm in aggregated.raw_alarms
        ]

        electrical_features = context.get("electrical_features", {})
        return await self.diagnosis_client.diagnose(
            event_id=aggregated.id,
            alarms=alarms_payload,
            electrical_features=electrical_features,
            measurements=context.get("measurements", []),
            topology=context.get("topology", {}),
            historical_context=context.get("historical_context"),
        )

    async def _run_decision(
        self,
        aggregated: AggregatedAlarm,
        diagnosis: Optional[dict[str, Any]] = None,
    ) -> Optional[dict[str, Any]]:
        if not self.decision_client or not self.config.enable_decision:
            return None

        fault_scenario = {
            "location": aggregated.group.affected_equipment[0]
            if aggregated.group.affected_equipment
            else "unknown",
            "type": aggregated.probable_cause,
            "severity": aggregated.severity.value,
            "diagnosis": diagnosis,
        }

        return await self.decision_client.decide(
            fault_id=aggregated.id,
            fault_scenario=fault_scenario,
            constraints={},
            max_steps=self.config.decision_max_steps,
        )

    async def _notify_chat(self, result: FaultAssistantResult, context: dict[str, Any]) -> None:
        if not self.chat_client or not self.config.enable_chat_notifications:
            return
        session_id = context.get("chat_session_id")
        if not session_id:
            return

        summary_lines = [
            "故障协同助手已生成建议:",
            result.aggregated_alarm.summary,
        ]
        if result.recommendation:
            summary_lines.append(
                f"优先级: {result.recommendation.priority.value}"
            )
            summary_lines.append(
                f"步骤数: {len(result.recommendation.steps)}"
            )
        summary = "\n".join(summary_lines)

        await self.chat_client.send_message(
            session_id=session_id,
            content=summary,
            context={"source": "fault-assistant"},
        )
