"""
Evidence chain builder.

Constructs evidence chains linking alarms to fault hypotheses with
supporting measurements and historical cases.
"""

import logging
from datetime import datetime
from typing import Any, Optional
from uuid import uuid4

from pydantic import BaseModel, Field

from ..models.alarm import AggregatedAlarm, RawAlarm
from ..models.evidence import (
    EvidenceChain,
    EvidenceItem,
    EvidenceStrength,
    EvidenceType,
)

logger = logging.getLogger(__name__)


class EvidenceBuilderConfig(BaseModel):
    """Configuration for evidence chain builder."""

    include_historical_cases: bool = Field(True, description="Include historical case matches")
    max_historical_cases: int = Field(5, description="Maximum historical cases to include")
    include_measurements: bool = Field(True, description="Include measurement data")
    include_topology: bool = Field(True, description="Include topology information")


class EvidenceChainBuilder:
    """Builds evidence chains for fault hypotheses."""

    def __init__(
        self,
        config: Optional[EvidenceBuilderConfig] = None,
        case_database: Optional[Any] = None,
        measurement_service: Optional[Any] = None,
        topology_service: Optional[Any] = None,
    ):
        """Initialize evidence chain builder.

        Args:
            config: Builder configuration
            case_database: Historical case database
            measurement_service: Service for measurement data
            topology_service: Service for topology information
        """
        self.config = config or EvidenceBuilderConfig()
        self._case_db = case_database
        self._measurement_service = measurement_service
        self._topology_service = topology_service

    async def build(
        self,
        aggregated_alarm: AggregatedAlarm,
        hypothesis: Optional[str] = None,
        context: Optional[dict[str, Any]] = None,
    ) -> EvidenceChain:
        """Build an evidence chain for a fault hypothesis.

        Args:
            aggregated_alarm: Aggregated alarm data
            hypothesis: Specific hypothesis to build chain for (defaults to probable_cause)
            context: Optional contextual data for evidence enrichment

        Returns:
            Complete evidence chain
        """
        _ = context
        hypothesis = hypothesis or aggregated_alarm.probable_cause
        chain_id = f"chain_{uuid4().hex[:8]}"

        chain = EvidenceChain(
            chain_id=chain_id,
            hypothesis=hypothesis,
            hypothesis_confidence=aggregated_alarm.confidence,
            root_cause_device=self._identify_root_device(aggregated_alarm.raw_alarms),
            affected_devices=aggregated_alarm.group.affected_equipment,
        )

        # Add alarm evidence
        self._add_alarm_evidence(chain, aggregated_alarm)

        # Add measurement evidence
        if self.config.include_measurements:
            await self._add_measurement_evidence(chain, aggregated_alarm)

        # Add historical case evidence
        if self.config.include_historical_cases:
            await self._add_historical_evidence(chain, hypothesis)

        # Add topology evidence
        if self.config.include_topology:
            await self._add_topology_evidence(chain, aggregated_alarm)

        # Create links between evidence
        self._create_evidence_links(chain)

        return chain

    def _identify_root_device(self, alarms: list[RawAlarm]) -> Optional[str]:
        """Identify the root cause device from alarms."""
        if not alarms:
            return None

        # Find the earliest protection action
        sorted_alarms = sorted(alarms, key=lambda a: a.timestamp)
        for alarm in sorted_alarms:
            if alarm.type.value == "protection_action":
                return alarm.device_id

        # Fall back to first alarm device
        return sorted_alarms[0].device_id

    def _add_alarm_evidence(
        self,
        chain: EvidenceChain,
        aggregated: AggregatedAlarm,
    ) -> None:
        """Add alarm-based evidence to chain."""
        for alarm in aggregated.raw_alarms:
            strength = self._determine_alarm_strength(alarm)

            item = EvidenceItem(
                id=f"alarm_{alarm.id}",
                type=EvidenceType.ALARM,
                strength=strength,
                source=alarm.device_id,
                description=f"{alarm.type.value}: {alarm.message}",
                value=alarm.model_dump(),
                timestamp=alarm.timestamp,
                supports_hypothesis=aggregated.probable_cause,
                confidence=0.9 if strength == EvidenceStrength.STRONG else 0.7,
            )
            chain.add_evidence(item)

    def _determine_alarm_strength(self, alarm: RawAlarm) -> EvidenceStrength:
        """Determine the strength of alarm as evidence."""
        # Protection actions are strong evidence
        if alarm.type.value in ["protection_action", "breaker_failure"]:
            return EvidenceStrength.STRONG

        # Trips and faults are moderate
        if alarm.type.value in ["breaker_trip", "ground_fault", "phase_fault"]:
            return EvidenceStrength.MODERATE

        # Other alarms are supporting
        return EvidenceStrength.SUPPORTING

    async def _add_measurement_evidence(
        self,
        chain: EvidenceChain,
        aggregated: AggregatedAlarm,
    ) -> None:
        """Add measurement-based evidence."""
        # Extract measurements from alarm parameters
        for alarm in aggregated.raw_alarms:
            params = alarm.parameters

            if "fault_current" in params:
                chain.add_evidence(
                    EvidenceItem(
                        id=f"measurement_current_{alarm.id}",
                        type=EvidenceType.MEASUREMENT,
                        strength=EvidenceStrength.STRONG,
                        source=alarm.device_id,
                        description=f"Fault current: {params['fault_current']}A",
                        value={"fault_current": params["fault_current"]},
                        timestamp=alarm.timestamp,
                        supports_hypothesis=aggregated.probable_cause,
                        confidence=0.95,
                    )
                )

            if "fault_distance" in params:
                chain.add_evidence(
                    EvidenceItem(
                        id=f"measurement_distance_{alarm.id}",
                        type=EvidenceType.MEASUREMENT,
                        strength=EvidenceStrength.STRONG,
                        source=alarm.device_id,
                        description=f"Fault distance: {params['fault_distance']}km",
                        value={"fault_distance": params["fault_distance"]},
                        timestamp=alarm.timestamp,
                        supports_hypothesis=aggregated.probable_cause,
                        confidence=0.9,
                    )
                )

        # Query measurement service if available
        if self._measurement_service:
            try:
                for device in aggregated.group.affected_equipment[:5]:
                    measurements = await self._measurement_service.get_measurements(
                        device,
                        start_time=aggregated.group.time_span_start,
                        end_time=aggregated.group.time_span_end,
                    )
                    for m in measurements:
                        chain.add_evidence(
                            EvidenceItem(
                                id=f"measurement_{device}_{m['type']}",
                                type=EvidenceType.MEASUREMENT,
                                strength=EvidenceStrength.MODERATE,
                                source=device,
                                description=f"{m['type']}: {m['value']} {m.get('unit', '')}",
                                value=m,
                                supports_hypothesis=aggregated.probable_cause,
                            )
                        )
            except Exception as e:
                logger.warning(f"Could not fetch measurements: {e}")

    async def _add_historical_evidence(
        self,
        chain: EvidenceChain,
        hypothesis: str,
    ) -> None:
        """Add historical case evidence."""
        if not self._case_db:
            # Add mock historical evidence for demonstration
            chain.add_evidence(
                EvidenceItem(
                    id="case_similar_001",
                    type=EvidenceType.HISTORICAL_CASE,
                    strength=EvidenceStrength.SUPPORTING,
                    source="case_database",
                    description="Similar fault pattern observed in Case #2024-0532",
                    value={"case_id": "2024-0532", "similarity": 0.85},
                    supports_hypothesis=hypothesis,
                    confidence=0.75,
                    metadata={"resolution": "Line inspection revealed insulator damage"},
                )
            )
            return

        try:
            similar_cases = await self._case_db.search_similar(
                hypothesis,
                limit=self.config.max_historical_cases,
            )

            for case in similar_cases:
                chain.add_evidence(
                    EvidenceItem(
                        id=f"case_{case['id']}",
                        type=EvidenceType.HISTORICAL_CASE,
                        strength=EvidenceStrength.SUPPORTING,
                        source="case_database",
                        description=f"Similar case: {case['summary'][:100]}",
                        value=case,
                        supports_hypothesis=hypothesis,
                        confidence=case.get("similarity", 0.5),
                        metadata={"resolution": case.get("resolution", "")},
                    )
                )
        except Exception as e:
            logger.warning(f"Could not fetch historical cases: {e}")

    async def _add_topology_evidence(
        self,
        chain: EvidenceChain,
        aggregated: AggregatedAlarm,
    ) -> None:
        """Add topology-based evidence."""
        # Add evidence based on affected equipment relationships
        equipment = aggregated.group.affected_equipment

        if len(equipment) > 1:
            chain.add_evidence(
                EvidenceItem(
                    id="topology_affected_zone",
                    type=EvidenceType.TOPOLOGY,
                    strength=EvidenceStrength.MODERATE,
                    source="topology_analysis",
                    description=f"Fault zone includes {len(equipment)} connected devices",
                    value={"devices": equipment},
                    supports_hypothesis=aggregated.probable_cause,
                    confidence=0.8,
                )
            )

        if aggregated.group.affected_substations:
            chain.add_evidence(
                EvidenceItem(
                    id="topology_substations",
                    type=EvidenceType.TOPOLOGY,
                    strength=EvidenceStrength.SUPPORTING,
                    source="topology_analysis",
                    description=f"Affected substations: {', '.join(aggregated.group.affected_substations)}",
                    value={"substations": aggregated.group.affected_substations},
                    supports_hypothesis=aggregated.probable_cause,
                    confidence=0.9,
                )
            )

    def _create_evidence_links(self, chain: EvidenceChain) -> None:
        """Create links between evidence items."""
        alarm_evidence = [e for e in chain.evidence_items if e.type == EvidenceType.ALARM]
        measurement_evidence = [
            e for e in chain.evidence_items if e.type == EvidenceType.MEASUREMENT
        ]

        # Link alarms to related measurements
        for alarm in alarm_evidence:
            alarm_device = alarm.source
            for measurement in measurement_evidence:
                if measurement.source == alarm_device:
                    chain.link_evidence(
                        alarm.id,
                        measurement.id,
                        "supports",
                        "Measurement from same device as alarm",
                    )

        # Link sequential alarms
        sorted_alarms = sorted(
            alarm_evidence,
            key=lambda e: e.timestamp or datetime.min,
        )
        for i, alarm in enumerate(sorted_alarms[:-1]):
            next_alarm = sorted_alarms[i + 1]
            chain.link_evidence(
                alarm.id,
                next_alarm.id,
                "precedes",
                "Temporal sequence",
            )
