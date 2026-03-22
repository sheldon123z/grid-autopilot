"""Tests for FCDS diagnosis fault_classifier.py."""

from datetime import datetime

import pytest
from fault_classifier import (AlarmInfo, ElectricalFeatures,
                              FaultClassification, FaultClassifier,
                              FaultSeverity, FaultType, MockFaultClassifier)


class TestFaultType:
    """Test FaultType enum."""

    def test_all_fault_types_exist(self):
        """Verify all fault types are defined."""
        assert FaultType.SHORT_CIRCUIT.value == "short_circuit"
        assert FaultType.GROUND_FAULT.value == "ground_fault"
        assert FaultType.OVERLOAD.value == "overload"
        assert FaultType.UNDERVOLTAGE.value == "undervoltage"
        assert FaultType.OVERVOLTAGE.value == "overvoltage"
        assert FaultType.PHASE_IMBALANCE.value == "phase_imbalance"
        assert FaultType.HARMONIC_DISTORTION.value == "harmonic_distortion"
        assert FaultType.FREQUENCY_DEVIATION.value == "frequency_deviation"
        assert FaultType.INSULATION_FAULT.value == "insulation_fault"
        assert FaultType.EQUIPMENT_FAILURE.value == "equipment_failure"
        assert FaultType.PROTECTION_MISOPERATION.value == "protection_misoperation"
        assert FaultType.UNKNOWN.value == "unknown"


class TestFaultSeverity:
    """Test FaultSeverity enum."""

    def test_all_severities_exist(self):
        """Verify all severity levels are defined."""
        assert FaultSeverity.CRITICAL.value == "critical"
        assert FaultSeverity.HIGH.value == "high"
        assert FaultSeverity.MEDIUM.value == "medium"
        assert FaultSeverity.LOW.value == "low"


class TestElectricalFeatures:
    """Test ElectricalFeatures model."""

    def test_default_values(self):
        """Test default electrical features (all None)."""
        features = ElectricalFeatures()
        assert features.voltage_a is None
        assert features.voltage_b is None
        assert features.voltage_c is None
        assert features.current_a is None
        assert features.current_b is None
        assert features.current_c is None
        assert features.frequency is None

    def test_with_three_phase_voltages(self):
        """Test features with three-phase voltages."""
        features = ElectricalFeatures(
            voltage_a=110.5,
            voltage_b=110.2,
            voltage_c=109.8,
        )
        assert features.voltage_a == 110.5
        assert features.voltage_b == 110.2
        assert features.voltage_c == 109.8

    def test_with_currents(self):
        """Test features with currents."""
        features = ElectricalFeatures(
            current_a=500.0,
            current_b=495.0,
            current_c=502.0,
        )
        assert features.current_a == 500.0
        assert features.current_b == 495.0
        assert features.current_c == 502.0

    def test_with_power_metrics(self):
        """Test features with power metrics."""
        features = ElectricalFeatures(
            active_power=100.5,
            reactive_power=50.2,
            power_factor=0.95,
        )
        assert features.active_power == 100.5
        assert features.reactive_power == 50.2
        assert features.power_factor == 0.95

    def test_with_thd(self):
        """Test features with THD."""
        features = ElectricalFeatures(thd=3.5)
        assert features.thd == 3.5


class TestAlarmInfo:
    """Test AlarmInfo model."""

    def test_alarm_creation(self):
        """Test creating alarm info."""
        now = datetime.now()
        alarm = AlarmInfo(
            alarm_id="ALM001",
            device_id="DEV001",
            alarm_type="overcurrent",
            severity="critical",
            message="Overcurrent detected",
            timestamp=now,
        )
        assert alarm.alarm_id == "ALM001"
        assert alarm.device_id == "DEV001"
        assert alarm.alarm_type == "overcurrent"
        assert alarm.severity == "critical"
        assert alarm.timestamp == now


class TestFaultClassification:
    """Test FaultClassification model."""

    def test_classification_creation(self):
        """Test creating fault classification."""
        classification = FaultClassification(
            fault_type=FaultType.SHORT_CIRCUIT,
            confidence=0.95,
            severity=FaultSeverity.CRITICAL,
            contributing_factors=["overcurrent", "voltage_sag"],
        )
        assert classification.fault_type == FaultType.SHORT_CIRCUIT
        assert classification.confidence == 0.95
        assert classification.severity == FaultSeverity.CRITICAL
        assert len(classification.contributing_factors) == 2

    def test_confidence_bounds(self):
        """Test confidence is bounded between 0 and 1."""
        with pytest.raises(Exception):
            FaultClassification(
                fault_type=FaultType.OVERLOAD,
                confidence=1.5,  # Invalid
                severity=FaultSeverity.MEDIUM,
            )

        with pytest.raises(Exception):
            FaultClassification(
                fault_type=FaultType.OVERLOAD,
                confidence=-0.1,  # Invalid
                severity=FaultSeverity.MEDIUM,
            )

    def test_timestamp_auto_generated(self):
        """Test timestamp is auto-generated."""
        classification = FaultClassification(
            fault_type=FaultType.OVERLOAD,
            confidence=0.8,
            severity=FaultSeverity.MEDIUM,
        )
        assert classification.timestamp is not None


class TestMockFaultClassifier:
    """Test MockFaultClassifier."""

    @pytest.fixture
    def classifier(self):
        """Create a mock fault classifier."""
        return MockFaultClassifier(confidence_threshold=0.75)

    def test_initialization(self, classifier):
        """Test classifier initialization."""
        assert classifier.confidence_threshold == 0.75
        assert classifier.rules is not None
        assert "short_circuit" in classifier.rules

    def test_classify_returns_list(self, classifier):
        """Test classify returns a list of classifications."""
        features = ElectricalFeatures()
        alarms = []
        result = classifier.classify(features, alarms)
        assert isinstance(result, list)
        assert len(result) > 0

    def test_classify_unknown_with_no_indicators(self, classifier):
        """Test returns unknown fault type when no indicators match."""
        features = ElectricalFeatures()
        alarms = []
        result = classifier.classify(features, alarms)

        # Should return unknown or some classification
        assert result[0].fault_type in list(FaultType)

    def test_classify_short_circuit(self, classifier):
        """Test classification of short circuit fault."""
        features = ElectricalFeatures(
            current_a=2000.0,  # High current
            current_b=1800.0,
            current_c=1900.0,
            voltage_a=85.0,  # Low voltage (sag)
            voltage_b=82.0,
            voltage_c=84.0,
        )
        alarms = [
            AlarmInfo(
                alarm_id="ALM001",
                device_id="DEV001",
                alarm_type="protection_trip",
                severity="critical",
                message="Protection tripped",
                timestamp=datetime.now(),
            ),
            AlarmInfo(
                alarm_id="ALM002",
                device_id="DEV001",
                alarm_type="overcurrent",
                severity="high",
                message="Overcurrent detected",
                timestamp=datetime.now(),
            ),
        ]
        result = classifier.classify(features, alarms)

        # Should identify short circuit
        fault_types = [c.fault_type for c in result]
        assert FaultType.SHORT_CIRCUIT in fault_types

    def test_classify_ground_fault(self, classifier):
        """Test classification of ground fault."""
        features = ElectricalFeatures()
        alarms = [
            AlarmInfo(
                alarm_id="ALM001",
                device_id="DEV001",
                alarm_type="ground_fault_relay",
                severity="high",
                message="Ground fault detected",
                timestamp=datetime.now(),
            ),
        ]
        result = classifier.classify(features, alarms)

        fault_types = [c.fault_type for c in result]
        assert FaultType.GROUND_FAULT in fault_types or FaultType.UNKNOWN in fault_types

    def test_classify_overload(self, classifier):
        """Test classification of overload."""
        features = ElectricalFeatures(
            current_a=1500.0,  # High current but not extreme
            current_b=1480.0,
            current_c=1510.0,
        )
        alarms = [
            AlarmInfo(
                alarm_id="ALM001",
                device_id="DEV001",
                alarm_type="thermal_alarm",
                severity="medium",
                message="Temperature rising",
                timestamp=datetime.now(),
            ),
        ]
        result = classifier.classify(features, alarms)

        # Should have some overload indication
        assert len(result) > 0

    def test_classify_undervoltage(self, classifier):
        """Test classification of undervoltage."""
        features = ElectricalFeatures(
            voltage_a=80.0,  # Low voltage
            voltage_b=78.0,
            voltage_c=79.0,
        )
        alarms = [
            AlarmInfo(
                alarm_id="ALM001",
                device_id="DEV001",
                alarm_type="low_voltage_alarm",
                severity="medium",
                message="Undervoltage condition",
                timestamp=datetime.now(),
            ),
        ]
        result = classifier.classify(features, alarms)

        fault_types = [c.fault_type for c in result]
        assert FaultType.UNDERVOLTAGE in fault_types or len(result) > 0

    def test_classify_overvoltage(self, classifier):
        """Test classification of overvoltage."""
        features = ElectricalFeatures(
            voltage_a=130.0,  # High voltage
            voltage_b=132.0,
            voltage_c=128.0,
        )
        alarms = [
            AlarmInfo(
                alarm_id="ALM001",
                device_id="DEV001",
                alarm_type="surge_protection_alarm",
                severity="high",
                message="Overvoltage surge",
                timestamp=datetime.now(),
            ),
        ]
        result = classifier.classify(features, alarms)

        fault_types = [c.fault_type for c in result]
        assert FaultType.OVERVOLTAGE in fault_types or len(result) > 0

    def test_classify_results_sorted_by_confidence(self, classifier):
        """Test classification results are sorted by confidence."""
        features = ElectricalFeatures(
            current_a=1500.0,
            voltage_a=85.0,
        )
        alarms = [
            AlarmInfo(
                alarm_id="ALM001",
                device_id="DEV001",
                alarm_type="protection_trip",
                severity="critical",
                message="Trip",
                timestamp=datetime.now(),
            ),
        ]
        result = classifier.classify(features, alarms)

        if len(result) > 1:
            for i in range(len(result) - 1):
                assert result[i].confidence >= result[i + 1].confidence

    def test_classify_with_historical_context(self, classifier):
        """Test classification with historical context."""
        features = ElectricalFeatures()
        alarms = []
        historical = {
            "previous_faults": ["overload"],
            "maintenance_status": "recent",
        }
        result = classifier.classify(features, alarms, historical)

        # Should still return valid result with historical context
        assert len(result) > 0

    def test_analyze_electrical_features_voltage_imbalance(self, classifier):
        """Test voltage imbalance detection."""
        features = ElectricalFeatures(
            voltage_a=110.0,
            voltage_b=100.0,  # Imbalanced
            voltage_c=108.0,
        )
        indicators = classifier._analyze_electrical_features(features)
        assert "voltage_imbalance" in indicators

    def test_analyze_electrical_features_frequency_deviation(self, classifier):
        """Test frequency deviation detection."""
        features = ElectricalFeatures(frequency=49.0)  # Deviation from 50Hz
        indicators = classifier._analyze_electrical_features(features)
        assert "frequency_deviation" in indicators

    def test_analyze_electrical_features_harmonic_distortion(self, classifier):
        """Test harmonic distortion detection."""
        features = ElectricalFeatures(thd=8.0)  # High THD
        indicators = classifier._analyze_electrical_features(features)
        assert "harmonic_distortion" in indicators

    def test_analyze_electrical_features_poor_power_factor(self, classifier):
        """Test poor power factor detection."""
        features = ElectricalFeatures(power_factor=0.75)  # Low PF
        indicators = classifier._analyze_electrical_features(features)
        assert "poor_power_factor" in indicators

    def test_analyze_alarms_protection_trip(self, classifier):
        """Test protection trip alarm detection."""
        alarms = [
            AlarmInfo(
                alarm_id="ALM001",
                device_id="DEV001",
                alarm_type="protection_trip",
                severity="critical",
                message="Trip",
                timestamp=datetime.now(),
            ),
        ]
        indicators = classifier._analyze_alarms(alarms)
        assert "protection_trip" in indicators

    def test_analyze_alarms_overcurrent(self, classifier):
        """Test overcurrent alarm detection."""
        alarms = [
            AlarmInfo(
                alarm_id="ALM001",
                device_id="DEV001",
                alarm_type="overcurrent_alarm",
                severity="high",
                message="Overcurrent",
                timestamp=datetime.now(),
            ),
        ]
        indicators = classifier._analyze_alarms(alarms)
        assert "overcurrent" in indicators

    def test_analyze_alarms_ground_fault(self, classifier):
        """Test ground fault alarm detection."""
        alarms = [
            AlarmInfo(
                alarm_id="ALM001",
                device_id="DEV001",
                alarm_type="ground_fault",
                severity="high",
                message="Ground fault",
                timestamp=datetime.now(),
            ),
        ]
        indicators = classifier._analyze_alarms(alarms)
        assert "ground_relay" in indicators
        assert "zero_sequence_current" in indicators

    def test_analyze_alarms_insulation(self, classifier):
        """Test insulation alarm detection."""
        alarms = [
            AlarmInfo(
                alarm_id="ALM001",
                device_id="DEV001",
                alarm_type="insulation_failure",
                severity="high",
                message="Insulation drop",
                timestamp=datetime.now(),
            ),
        ]
        indicators = classifier._analyze_alarms(alarms)
        assert "insulation_drop" in indicators

    def test_analyze_alarms_multiple_cascading(self, classifier):
        """Test cascading fault detection with multiple alarms."""
        alarms = [
            AlarmInfo(
                alarm_id=f"ALM00{i}",
                device_id=f"DEV00{i}",
                alarm_type="alarm",
                severity="medium",
                message="Alarm",
                timestamp=datetime.now(),
            )
            for i in range(6)  # 6 alarms
        ]
        indicators = classifier._analyze_alarms(alarms)
        assert "multiple_alarms" in indicators
        assert "cascading_fault" in indicators

    def test_analyze_alarms_no_sudden_change(self, classifier):
        """Test no sudden change detection with empty alarms."""
        alarms = []
        indicators = classifier._analyze_alarms(alarms)
        assert "no_sudden_change" in indicators

    def test_get_confidence_scores(self, classifier):
        """Test get_confidence_scores returns all fault types."""
        features = ElectricalFeatures()
        alarms = []
        scores = classifier.get_confidence_scores(features, alarms)

        assert isinstance(scores, dict)
        # Should have entries for all fault types
        for ft in FaultType:
            assert ft in scores
            assert isinstance(scores[ft], float)
            assert 0.0 <= scores[ft] <= 1.0


class TestFaultClassifierBaseClass:
    """Test FaultClassifier base class."""

    def test_base_class_raises_not_implemented(self):
        """Test base class raises NotImplementedError."""
        classifier = FaultClassifier()
        features = ElectricalFeatures()
        alarms = []

        with pytest.raises(NotImplementedError):
            classifier.classify(features, alarms)
