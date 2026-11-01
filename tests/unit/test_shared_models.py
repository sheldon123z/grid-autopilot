"""Tests for shared models."""

from datetime import datetime

import pytest

from shared.models.base import (AlarmSeverity, Coordinates, DeviceStatus,
                                GridBaseModel, MeasurementType, NamedEntity,
                                QualityCode, SwitchPosition, TimeRange,
                                VoltageLevel)
from shared.models.equipment import (Busbar, Line, Substation, Switch,
                                     Transformer)
from shared.models.event import (AlarmEvent, AlarmType, OperationEvent,
                                 OperationType)
from shared.models.measurement import Measurement, SwitchStatus


class TestEnumerations:
    """Test enum definitions."""

    def test_voltage_levels(self):
        """Test voltage level enum values."""
        assert VoltageLevel.V500KV.value == "500kV"
        assert VoltageLevel.V220KV.value == "220kV"
        assert VoltageLevel.V110KV.value == "110kV"

    def test_device_status(self):
        """Test device status enum."""
        assert DeviceStatus.NORMAL.value == "normal"
        assert DeviceStatus.FAULT.value == "fault"

    def test_switch_position(self):
        """Test switch position enum."""
        assert SwitchPosition.OPEN.value == "open"
        assert SwitchPosition.CLOSED.value == "closed"

    def test_quality_codes(self):
        """Test quality code enum."""
        assert QualityCode.GOOD.value == 0
        assert QualityCode.BAD.value == 2

    def test_measurement_types(self):
        """Test measurement type enum."""
        assert MeasurementType.VOLTAGE.value == "voltage"
        assert MeasurementType.CURRENT.value == "current"


class TestGridBaseModel:
    """Test GridBaseModel."""

    def test_auto_generate_id(self):
        """Test that ID is auto-generated."""
        model = GridBaseModel()
        assert model.id is not None
        assert len(model.id) == 36  # UUID format

    def test_timestamps_auto_set(self):
        """Test that timestamps are auto-set."""
        model = GridBaseModel()
        assert model.created_at is not None
        assert model.updated_at is not None

    def test_json_serialization(self):
        """Test JSON serialization."""
        model = GridBaseModel()
        data = model.model_dump()
        assert "id" in data
        assert "created_at" in data


class TestNamedEntity:
    """Test NamedEntity model."""

    def test_required_name(self):
        """Test that name is required."""
        with pytest.raises(Exception):
            NamedEntity()

    def test_with_name(self):
        """Test entity with name."""
        entity = NamedEntity(name="Test Entity")
        assert entity.name == "Test Entity"
        assert entity.properties == {}

    def test_with_properties(self):
        """Test entity with properties."""
        entity = NamedEntity(name="Test", properties={"key": "value"})
        assert entity.properties["key"] == "value"


class TestCoordinates:
    """Test Coordinates model."""

    def test_valid_coordinates(self):
        """Test valid coordinate creation."""
        coords = Coordinates(latitude=30.5, longitude=114.3)
        assert coords.latitude == 30.5
        assert coords.longitude == 114.3

    def test_invalid_latitude(self):
        """Test invalid latitude is rejected."""
        with pytest.raises(Exception):
            Coordinates(latitude=100, longitude=0)

    def test_invalid_longitude(self):
        """Test invalid longitude is rejected."""
        with pytest.raises(Exception):
            Coordinates(latitude=0, longitude=200)


class TestTimeRange:
    """Test TimeRange model."""

    def test_duration_calculation(self):
        """Test duration calculation."""
        start = datetime(2024, 1, 1, 0, 0, 0)
        end = datetime(2024, 1, 1, 1, 0, 0)
        time_range = TimeRange(start_time=start, end_time=end)
        assert time_range.duration_seconds() == 3600


class TestEquipmentModels:
    """Test equipment models."""

    def test_substation_creation(self):
        """Test substation model."""
        sub = Substation(
            name="Test Substation",
            voltage_levels=[VoltageLevel.V220KV, VoltageLevel.V110KV],
            location=Coordinates(latitude=30.5, longitude=114.3),
        )
        assert sub.name == "Test Substation"
        assert len(sub.voltage_levels) == 2

    def test_transformer_creation(self):
        """Test transformer model."""
        transformer = Transformer(
            name="Main Transformer #1",
            substation_id="sub-001",
            voltage_ratio="220/110kV",
            rated_capacity_mva=180.0,
        )
        assert transformer.rated_capacity_mva == 180.0
        assert transformer.status == DeviceStatus.NORMAL

    def test_busbar_creation(self):
        """Test busbar model."""
        busbar = Busbar(
            name="220kV Bus I",
            substation_id="sub-001",
            voltage_level=VoltageLevel.V220KV,
            busbar_type="single",
        )
        assert busbar.busbar_type == "single"

    def test_switch_creation(self):
        """Test switch model."""
        switch = Switch(
            name="QF1",
            substation_id="sub-001",
            switch_type="circuit_breaker",
            position=SwitchPosition.CLOSED,
        )
        assert switch.position == SwitchPosition.CLOSED

    def test_line_creation(self):
        """Test line model."""
        line = Line(
            name="Line 001",
            from_substation_id="sub-001",
            to_substation_id="sub-002",
            voltage_level=VoltageLevel.V220KV,
            length_km=50.5,
        )
        assert line.length_km == 50.5


class TestMeasurementModels:
    """Test measurement models."""

    def test_measurement_creation(self):
        """Test measurement creation."""
        m = Measurement(
            device_id="eq-001",
            measurement_type=MeasurementType.VOLTAGE,
            value=220.5,
            unit="kV",
        )
        assert m.value == 220.5
        assert m.quality == QualityCode.GOOD

    def test_measurement_quality_check(self):
        """Test measurement quality check."""
        m = Measurement(
            device_id="eq-001",
            measurement_type=MeasurementType.VOLTAGE,
            value=220.5,
            unit="kV",
        )
        assert m.quality == QualityCode.GOOD

        m_bad = Measurement(
            device_id="eq-001",
            measurement_type=MeasurementType.VOLTAGE,
            value=220.5,
            unit="kV",
            quality=QualityCode.BAD,
        )
        assert m_bad.quality == QualityCode.BAD

    def test_switch_status_creation(self):
        """Test switch status creation."""
        status = SwitchStatus(
            switch_id="sw-001",
            position=SwitchPosition.CLOSED,
        )
        assert status.is_closed()


class TestEventModels:
    """Test event models."""

    def test_alarm_event(self):
        """Test alarm event creation."""
        alarm = AlarmEvent(
            device_id="eq-001",
            severity=AlarmSeverity.CRITICAL,
            description="Voltage out of range",
            alarm_type=AlarmType.OVERVOLTAGE,
        )
        assert alarm.severity == AlarmSeverity.CRITICAL
        assert not alarm.acknowledged

    def test_operation_event(self):
        """Test operation event creation."""
        op = OperationEvent(
            device_id="sw-001",
            operation_type=OperationType.SWITCH_OPEN,
            initiated_by="user-001",
            description="Manual switch operation",
        )
        assert op.operation_type == OperationType.SWITCH_OPEN
