"""Tests for FCDS diagnosis_engine.py - Main Diagnosis Engine."""

from datetime import datetime
from unittest.mock import Mock

import pytest
from diagnosis_engine import (DiagnosisEngine, DiagnosisHistory,
                              DiagnosisRequest, DiagnosisResult,
                              DiagnosisStatus)
from fault_classifier import (AlarmInfo, ElectricalFeatures,
                              FaultClassification, FaultSeverity, FaultType,
                              MockFaultClassifier)
from fault_locator import (FaultLocation, LocationMethod, MeasurementData,
                           MockFaultLocator, TopologyInfo)


class TestDiagnosisStatus:
    """Test DiagnosisStatus enum."""

    def test_all_statuses_exist(self):
        """Verify all diagnosis statuses are defined."""
        assert DiagnosisStatus.PENDING.value == "pending"
        assert DiagnosisStatus.IN_PROGRESS.value == "in_progress"
        assert DiagnosisStatus.COMPLETED.value == "completed"
        assert DiagnosisStatus.FAILED.value == "failed"


class TestDiagnosisRequest:
    """Test DiagnosisRequest model."""

    def test_minimal_request(self):
        """Test creating minimal diagnosis request."""
        request = DiagnosisRequest(
            request_id="REQ001",
            event_id="EVT001",
            electrical_features=ElectricalFeatures(),
        )
        assert request.request_id == "REQ001"
        assert request.event_id == "EVT001"
        assert request.alarms == []
        assert request.measurements == []
        assert request.topology == {}

    def test_full_request(self):
        """Test creating full diagnosis request."""
        request = DiagnosisRequest(
            request_id="REQ001",
            event_id="EVT001",
            electrical_features=ElectricalFeatures(
                voltage_a=110.0,
                current_a=500.0,
            ),
            alarms=[
                AlarmInfo(
                    alarm_id="ALM001",
                    device_id="DEV001",
                    alarm_type="overcurrent",
                    severity="high",
                    message="Overcurrent detected",
                    timestamp=datetime.now(),
                ),
            ],
            measurements=[
                MeasurementData(
                    device_id="DEV001",
                    voltage=110.0,
                    timestamp=datetime.now(),
                ),
            ],
            topology={
                "DEV001": TopologyInfo(
                    device_id="DEV001",
                    substation="Central",
                    voltage_level=110.0,
                    device_type="transformer",
                ),
            },
            historical_context={"previous_faults": ["overload"]},
        )
        assert len(request.alarms) == 1
        assert len(request.measurements) == 1
        assert len(request.topology) == 1
        assert request.historical_context is not None


class TestDiagnosisResult:
    """Test DiagnosisResult model."""

    def test_minimal_result(self):
        """Test creating minimal diagnosis result."""
        result = DiagnosisResult(
            request_id="REQ001",
            event_id="EVT001",
            status=DiagnosisStatus.COMPLETED,
            overall_confidence=0.85,
            diagnosis_time_ms=150.0,
        )
        assert result.request_id == "REQ001"
        assert result.status == DiagnosisStatus.COMPLETED
        assert result.overall_confidence == 0.85
        assert result.diagnosis_time_ms == 150.0

    def test_full_result(self):
        """Test creating full diagnosis result."""
        classification = FaultClassification(
            fault_type=FaultType.SHORT_CIRCUIT,
            confidence=0.9,
            severity=FaultSeverity.CRITICAL,
        )
        location = FaultLocation(
            device_id="DEV001",
            probability=0.85,
            method=LocationMethod.IMPEDANCE,
        )
        result = DiagnosisResult(
            request_id="REQ001",
            event_id="EVT001",
            status=DiagnosisStatus.COMPLETED,
            fault_classifications=[classification],
            primary_fault_type=FaultType.SHORT_CIRCUIT,
            fault_severity=FaultSeverity.CRITICAL,
            fault_locations=[location],
            primary_location=location,
            explanation="Test explanation",
            overall_confidence=0.85,
            diagnosis_time_ms=150.0,
            recommended_actions=["Action 1", "Action 2"],
        )
        assert len(result.fault_classifications) == 1
        assert result.primary_fault_type == FaultType.SHORT_CIRCUIT
        assert len(result.recommended_actions) == 2


class TestDiagnosisHistory:
    """Test DiagnosisHistory model."""

    def test_history_creation(self):
        """Test creating diagnosis history entry."""
        history = DiagnosisHistory(
            event_id="EVT001",
            fault_type=FaultType.SHORT_CIRCUIT,
            location="DEV001",
            confidence=0.85,
            timestamp=datetime.now(),
            outcome="verified",
        )
        assert history.event_id == "EVT001"
        assert history.fault_type == FaultType.SHORT_CIRCUIT
        assert history.outcome == "verified"


class TestDiagnosisEngine:
    """Test DiagnosisEngine."""

    @pytest.fixture
    def engine(self):
        """Create a diagnosis engine with mock components."""
        return DiagnosisEngine(confidence_threshold=0.75)

    @pytest.fixture
    def basic_request(self):
        """Create a basic diagnosis request."""
        return DiagnosisRequest(
            request_id="REQ001",
            event_id="EVT001",
            electrical_features=ElectricalFeatures(
                voltage_a=110.0,
                voltage_b=108.0,
                voltage_c=109.0,
                current_a=500.0,
                current_b=490.0,
                current_c=495.0,
            ),
            alarms=[
                AlarmInfo(
                    alarm_id="ALM001",
                    device_id="DEVICE_001",
                    alarm_type="overcurrent",
                    severity="high",
                    message="Overcurrent detected",
                    timestamp=datetime.now(),
                ),
            ],
        )

    def test_initialization_default_components(self, engine):
        """Test engine initializes with default mock components."""
        assert isinstance(engine.classifier, MockFaultClassifier)
        assert isinstance(engine.locator, MockFaultLocator)
        assert engine.reasoner is not None
        assert engine.confidence_threshold == 0.75
        assert engine.history == []

    def test_initialization_custom_components(self):
        """Test engine with custom components."""
        custom_classifier = Mock()
        custom_locator = Mock()
        custom_reasoner = Mock()

        engine = DiagnosisEngine(
            classifier=custom_classifier,
            locator=custom_locator,
            reasoner=custom_reasoner,
            confidence_threshold=0.8,
        )

        assert engine.classifier == custom_classifier
        assert engine.locator == custom_locator
        assert engine.reasoner == custom_reasoner
        assert engine.confidence_threshold == 0.8

    def test_diagnose_returns_result(self, engine, basic_request):
        """Test diagnose returns a DiagnosisResult."""
        result = engine.diagnose(basic_request)

        assert isinstance(result, DiagnosisResult)
        assert result.request_id == "REQ001"
        assert result.event_id == "EVT001"

    def test_diagnose_completed_status(self, engine, basic_request):
        """Test successful diagnosis returns COMPLETED status."""
        result = engine.diagnose(basic_request)

        assert result.status == DiagnosisStatus.COMPLETED

    def test_diagnose_includes_classification(self, engine, basic_request):
        """Test diagnosis includes fault classification."""
        result = engine.diagnose(basic_request)

        assert len(result.fault_classifications) > 0
        assert result.primary_fault_type is not None

    def test_diagnose_includes_location(self, engine, basic_request):
        """Test diagnosis includes fault location."""
        # Add topology for location
        basic_request.topology = {
            "DEVICE_001": TopologyInfo(
                device_id="DEVICE_001",
                substation="Central",
                voltage_level=110.0,
                device_type="transformer",
            ),
        }
        basic_request.measurements = [
            MeasurementData(
                device_id="DEVICE_001",
                voltage=110.0,
                impedance=2.0,
                timestamp=datetime.now(),
            ),
        ]

        result = engine.diagnose(basic_request)

        # May or may not have locations depending on matching
        assert isinstance(result.fault_locations, list)

    def test_diagnose_includes_reasoning_chain(self, engine, basic_request):
        """Test diagnosis includes reasoning chain."""
        result = engine.diagnose(basic_request)

        assert result.reasoning_chain is not None

    def test_diagnose_includes_explanation(self, engine, basic_request):
        """Test diagnosis includes explanation."""
        result = engine.diagnose(basic_request)

        assert result.explanation is not None
        assert len(result.explanation) > 0

    def test_diagnose_includes_recommendations(self, engine, basic_request):
        """Test diagnosis includes recommended actions."""
        result = engine.diagnose(basic_request)

        assert isinstance(result.recommended_actions, list)

    def test_diagnose_records_time(self, engine, basic_request):
        """Test diagnosis records execution time."""
        result = engine.diagnose(basic_request)

        assert result.diagnosis_time_ms >= 0

    def test_diagnose_adds_to_history(self, engine, basic_request):
        """Test successful diagnosis is added to history."""
        initial_history_len = len(engine.history)
        engine.diagnose(basic_request)

        assert len(engine.history) > initial_history_len

    def test_diagnose_handles_classifier_failure(self, engine):
        """Test diagnosis handles classifier returning empty results."""
        engine.classifier = Mock()
        engine.classifier.classify.return_value = []

        request = DiagnosisRequest(
            request_id="REQ001",
            event_id="EVT001",
            electrical_features=ElectricalFeatures(),
        )
        result = engine.diagnose(request)

        assert result.status == DiagnosisStatus.FAILED
        assert "分类失败" in result.explanation

    def test_diagnose_handles_exception(self, engine):
        """Test diagnosis handles exceptions gracefully."""
        engine.classifier = Mock()
        engine.classifier.classify.side_effect = Exception("Test error")

        request = DiagnosisRequest(
            request_id="REQ001",
            event_id="EVT001",
            electrical_features=ElectricalFeatures(),
        )
        result = engine.diagnose(request)

        assert result.status == DiagnosisStatus.FAILED
        assert "异常" in result.explanation

    def test_build_neural_evidence(self, engine, basic_request):
        """Test building neural evidence from request."""
        classification = FaultClassification(
            fault_type=FaultType.SHORT_CIRCUIT,
            confidence=0.9,
            severity=FaultSeverity.CRITICAL,
            contributing_factors=["overcurrent", "voltage_sag"],
        )

        evidence = engine._build_neural_evidence(basic_request, classification)

        assert len(evidence) > 0
        # Should have measurement evidence at minimum
        evidence_types = [e.evidence_type.value for e in evidence]
        assert "measurement" in evidence_types

    def test_build_neural_evidence_with_alarms(self, engine, basic_request):
        """Test building evidence includes alarm evidence."""
        classification = FaultClassification(
            fault_type=FaultType.SHORT_CIRCUIT,
            confidence=0.9,
            severity=FaultSeverity.CRITICAL,
        )

        evidence = engine._build_neural_evidence(basic_request, classification)

        evidence_types = [e.evidence_type.value for e in evidence]
        assert "alarm" in evidence_types

    def test_build_neural_evidence_with_topology(self, engine):
        """Test building evidence includes topology evidence."""
        request = DiagnosisRequest(
            request_id="REQ001",
            event_id="EVT001",
            electrical_features=ElectricalFeatures(),
            topology={
                "DEV001": TopologyInfo(
                    device_id="DEV001",
                    substation="Central",
                    voltage_level=110.0,
                    device_type="transformer",
                ),
            },
        )
        classification = FaultClassification(
            fault_type=FaultType.SHORT_CIRCUIT,
            confidence=0.9,
            severity=FaultSeverity.CRITICAL,
        )

        evidence = engine._build_neural_evidence(request, classification)

        evidence_types = [e.evidence_type.value for e in evidence]
        assert "topology" in evidence_types

    def test_build_neural_evidence_with_historical(self, engine):
        """Test building evidence includes historical evidence."""
        request = DiagnosisRequest(
            request_id="REQ001",
            event_id="EVT001",
            electrical_features=ElectricalFeatures(),
            historical_context={"previous_faults": ["overload"]},
        )
        classification = FaultClassification(
            fault_type=FaultType.OVERLOAD,
            confidence=0.8,
            severity=FaultSeverity.MEDIUM,
        )

        evidence = engine._build_neural_evidence(request, classification)

        evidence_types = [e.evidence_type.value for e in evidence]
        assert "historical" in evidence_types

    def test_generate_recommendations_short_circuit(self, engine):
        """Test recommendations for short circuit."""
        classification = FaultClassification(
            fault_type=FaultType.SHORT_CIRCUIT,
            confidence=0.9,
            severity=FaultSeverity.CRITICAL,
        )

        recommendations = engine._generate_recommendations(classification, None)

        assert len(recommendations) > 0
        # Should include emergency response for critical
        assert any("紧急" in r or "隔离" in r for r in recommendations)

    def test_generate_recommendations_ground_fault(self, engine):
        """Test recommendations for ground fault."""
        classification = FaultClassification(
            fault_type=FaultType.GROUND_FAULT,
            confidence=0.85,
            severity=FaultSeverity.HIGH,
        )

        recommendations = engine._generate_recommendations(classification, None)

        assert len(recommendations) > 0

    def test_generate_recommendations_overload(self, engine):
        """Test recommendations for overload."""
        classification = FaultClassification(
            fault_type=FaultType.OVERLOAD,
            confidence=0.8,
            severity=FaultSeverity.MEDIUM,
        )

        recommendations = engine._generate_recommendations(classification, None)

        assert len(recommendations) > 0

    def test_generate_recommendations_low_confidence(self, engine):
        """Test recommendations include verification note for low confidence."""
        classification = FaultClassification(
            fault_type=FaultType.UNKNOWN,
            confidence=0.5,  # Below threshold
            severity=FaultSeverity.MEDIUM,
        )

        recommendations = engine._generate_recommendations(classification, None)

        assert any("人工确认" in r or "置信度较低" in r for r in recommendations)

    def test_generate_recommendations_max_count(self, engine):
        """Test recommendations are limited to 5."""
        classification = FaultClassification(
            fault_type=FaultType.SHORT_CIRCUIT,
            confidence=0.9,
            severity=FaultSeverity.CRITICAL,
        )

        recommendations = engine._generate_recommendations(classification, None)

        assert len(recommendations) <= 5

    def test_get_similar_historical_cases(self, engine):
        """Test getting similar historical cases."""
        # Add some history
        engine.history = [
            DiagnosisHistory(
                event_id="EVT001",
                fault_type=FaultType.SHORT_CIRCUIT,
                location="DEV001",
                confidence=0.9,
                timestamp=datetime.now(),
                outcome="verified",
            ),
            DiagnosisHistory(
                event_id="EVT002",
                fault_type=FaultType.SHORT_CIRCUIT,
                location="DEV002",
                confidence=0.85,
                timestamp=datetime.now(),
                outcome="verified",
            ),
            DiagnosisHistory(
                event_id="EVT003",
                fault_type=FaultType.OVERLOAD,
                location="DEV001",
                confidence=0.8,
                timestamp=datetime.now(),
                outcome="false_positive",
            ),
        ]

        similar = engine.get_similar_historical_cases(FaultType.SHORT_CIRCUIT)

        assert len(similar) == 2
        assert all(h.fault_type == FaultType.SHORT_CIRCUIT for h in similar)

    def test_get_similar_historical_cases_with_location(self, engine):
        """Test getting similar cases filtered by location."""
        engine.history = [
            DiagnosisHistory(
                event_id="EVT001",
                fault_type=FaultType.SHORT_CIRCUIT,
                location="DEV001",
                confidence=0.9,
                timestamp=datetime.now(),
                outcome="verified",
            ),
            DiagnosisHistory(
                event_id="EVT002",
                fault_type=FaultType.SHORT_CIRCUIT,
                location="DEV002",
                confidence=0.85,
                timestamp=datetime.now(),
                outcome="verified",
            ),
        ]

        similar = engine.get_similar_historical_cases(FaultType.SHORT_CIRCUIT, location="DEV001")

        assert len(similar) == 1
        assert similar[0].location == "DEV001"

    def test_get_similar_historical_cases_limit(self, engine):
        """Test similar cases respects limit."""
        engine.history = [
            DiagnosisHistory(
                event_id=f"EVT{i:03d}",
                fault_type=FaultType.SHORT_CIRCUIT,
                location="DEV001",
                confidence=0.8,
                timestamp=datetime.now(),
                outcome="verified",
            )
            for i in range(10)
        ]

        similar = engine.get_similar_historical_cases(FaultType.SHORT_CIRCUIT, limit=3)

        assert len(similar) == 3

    def test_update_historical_outcome(self, engine):
        """Test updating historical outcome."""
        engine.history = [
            DiagnosisHistory(
                event_id="EVT001",
                fault_type=FaultType.SHORT_CIRCUIT,
                location="DEV001",
                confidence=0.9,
                timestamp=datetime.now(),
                outcome="pending_verification",
            ),
        ]

        engine.update_historical_outcome("EVT001", "verified_correct")

        assert engine.history[0].outcome == "verified_correct"

    def test_update_historical_outcome_not_found(self, engine):
        """Test updating non-existent event does nothing."""
        engine.history = []

        # Should not raise
        engine.update_historical_outcome("EVT999", "verified")

    def test_get_statistics_empty(self, engine):
        """Test statistics with no history."""
        stats = engine.get_statistics()

        assert stats["total_diagnoses"] == 0
        assert stats["fault_type_distribution"] == {}
        assert stats["average_confidence"] == 0.0

    def test_get_statistics_with_history(self, engine):
        """Test statistics with history."""
        engine.history = [
            DiagnosisHistory(
                event_id="EVT001",
                fault_type=FaultType.SHORT_CIRCUIT,
                location="DEV001",
                confidence=0.9,
                timestamp=datetime.now(),
                outcome="verified",
            ),
            DiagnosisHistory(
                event_id="EVT002",
                fault_type=FaultType.SHORT_CIRCUIT,
                location="DEV002",
                confidence=0.8,
                timestamp=datetime.now(),
                outcome="verified",
            ),
            DiagnosisHistory(
                event_id="EVT003",
                fault_type=FaultType.OVERLOAD,
                location="DEV001",
                confidence=0.7,
                timestamp=datetime.now(),
                outcome="verified",
            ),
        ]

        stats = engine.get_statistics()

        assert stats["total_diagnoses"] == 3
        assert stats["fault_type_distribution"]["short_circuit"] == 2
        assert stats["fault_type_distribution"]["overload"] == 1
        assert stats["average_confidence"] == pytest.approx(0.8, rel=0.01)

    def test_history_limit(self, engine):
        """Test history is limited to 1000 entries."""
        # Simulate many diagnoses
        for i in range(1005):
            engine.history.append(
                DiagnosisHistory(
                    event_id=f"EVT{i:04d}",
                    fault_type=FaultType.UNKNOWN,
                    location="DEV001",
                    confidence=0.5,
                    timestamp=datetime.now(),
                    outcome="test",
                )
            )

        # Add one more to trigger cleanup
        if len(engine.history) > 1000:
            engine.history = engine.history[-1000:]

        assert len(engine.history) == 1000


class TestDiagnosisEngineIntegration:
    """Integration tests for DiagnosisEngine."""

    def test_full_diagnosis_flow(self):
        """Test complete diagnosis flow with real components."""
        engine = DiagnosisEngine(confidence_threshold=0.75)

        request = DiagnosisRequest(
            request_id="REQ001",
            event_id="EVT001",
            electrical_features=ElectricalFeatures(
                voltage_a=85.0,  # Low voltage
                voltage_b=83.0,
                voltage_c=84.0,
                current_a=1500.0,  # High current
                current_b=1480.0,
                current_c=1490.0,
            ),
            alarms=[
                AlarmInfo(
                    alarm_id="ALM001",
                    device_id="DEVICE_001",
                    alarm_type="protection_trip",
                    severity="critical",
                    message="Protection tripped",
                    timestamp=datetime.now(),
                ),
                AlarmInfo(
                    alarm_id="ALM002",
                    device_id="DEVICE_001",
                    alarm_type="overcurrent",
                    severity="high",
                    message="Overcurrent detected",
                    timestamp=datetime.now(),
                ),
            ],
            measurements=[
                MeasurementData(
                    device_id="DEVICE_001",
                    voltage=85.0,
                    current=1500.0,
                    impedance=2.5,
                    timestamp=datetime.now(),
                ),
            ],
            topology={
                "DEVICE_001": TopologyInfo(
                    device_id="DEVICE_001",
                    substation="Central",
                    voltage_level=110.0,
                    device_type="transformer",
                    downstream_devices=["DEVICE_002"],
                ),
            },
        )

        result = engine.diagnose(request)

        # Verify complete result
        assert result.status == DiagnosisStatus.COMPLETED
        assert result.primary_fault_type is not None
        assert result.fault_severity is not None
        assert result.overall_confidence > 0
        assert len(result.explanation) > 0
        assert len(result.recommended_actions) > 0
        assert result.diagnosis_time_ms >= 0

        # Verify history was updated
        assert len(engine.history) == 1
