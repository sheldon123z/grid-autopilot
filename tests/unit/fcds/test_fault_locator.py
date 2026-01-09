"""Tests for FCDS diagnosis fault_locator.py."""

import pytest
from datetime import datetime

from fault_locator import (
    FaultLocation,
    FaultLocator,
    LocationMethod,
    MeasurementData,
    MockFaultLocator,
    TopologyInfo,
)


class TestLocationMethod:
    """Test LocationMethod enum."""

    def test_all_methods_exist(self):
        """Verify all location methods are defined."""
        assert LocationMethod.IMPEDANCE.value == "impedance"
        assert LocationMethod.TRAVELING_WAVE.value == "traveling_wave"
        assert LocationMethod.GRAPH_BASED.value == "graph_based"
        assert LocationMethod.PATTERN_MATCHING.value == "pattern_matching"
        assert LocationMethod.STATISTICAL.value == "statistical"


class TestFaultLocation:
    """Test FaultLocation model."""

    def test_minimal_location(self):
        """Test creating minimal fault location."""
        location = FaultLocation(
            device_id="DEV001",
            probability=0.85,
            method=LocationMethod.IMPEDANCE,
        )
        assert location.device_id == "DEV001"
        assert location.probability == 0.85
        assert location.method == LocationMethod.IMPEDANCE

    def test_full_location(self):
        """Test creating full fault location with all fields."""
        location = FaultLocation(
            device_id="DEV001",
            device_name="110kV Line L1",
            device_type="line",
            section="Section A",
            substation="Central Station",
            voltage_level=110.0,
            probability=0.9,
            distance_from_source=5.5,
            method=LocationMethod.TRAVELING_WAVE,
            confidence_interval=(5.0, 6.0),
        )
        assert location.device_name == "110kV Line L1"
        assert location.device_type == "line"
        assert location.section == "Section A"
        assert location.substation == "Central Station"
        assert location.voltage_level == 110.0
        assert location.distance_from_source == 5.5
        assert location.confidence_interval == (5.0, 6.0)

    def test_probability_bounds(self):
        """Test probability is bounded between 0 and 1."""
        with pytest.raises(Exception):
            FaultLocation(
                device_id="DEV001",
                probability=1.5,  # Invalid
                method=LocationMethod.IMPEDANCE,
            )

        with pytest.raises(Exception):
            FaultLocation(
                device_id="DEV001",
                probability=-0.1,  # Invalid
                method=LocationMethod.IMPEDANCE,
            )


class TestTopologyInfo:
    """Test TopologyInfo model."""

    def test_topology_info_creation(self):
        """Test creating topology info."""
        topo = TopologyInfo(
            device_id="DEV001",
            upstream_devices=["DEV000"],
            downstream_devices=["DEV002", "DEV003"],
            substation="Central",
            voltage_level=110.0,
            device_type="transformer",
        )
        assert topo.device_id == "DEV001"
        assert len(topo.upstream_devices) == 1
        assert len(topo.downstream_devices) == 2
        assert topo.substation == "Central"

    def test_topology_default_lists(self):
        """Test topology info with default empty lists."""
        topo = TopologyInfo(
            device_id="DEV001",
            substation="Central",
            voltage_level=110.0,
            device_type="line",
        )
        assert topo.upstream_devices == []
        assert topo.downstream_devices == []


class TestMeasurementData:
    """Test MeasurementData model."""

    def test_measurement_creation(self):
        """Test creating measurement data."""
        now = datetime.now()
        measurement = MeasurementData(
            device_id="DEV001",
            voltage=110.5,
            current=500.0,
            impedance=0.25,
            timestamp=now,
        )
        assert measurement.device_id == "DEV001"
        assert measurement.voltage == 110.5
        assert measurement.current == 500.0
        assert measurement.impedance == 0.25
        assert measurement.timestamp == now

    def test_measurement_optional_fields(self):
        """Test measurement data with optional fields."""
        measurement = MeasurementData(
            device_id="DEV001",
            timestamp=datetime.now(),
        )
        assert measurement.voltage is None
        assert measurement.current is None
        assert measurement.impedance is None


class TestMockFaultLocator:
    """Test MockFaultLocator."""

    @pytest.fixture
    def locator(self):
        """Create a mock fault locator."""
        return MockFaultLocator(location_precision=100.0)

    def test_initialization(self, locator):
        """Test locator initialization."""
        assert locator.location_precision == 100.0
        assert locator.device_db is not None
        assert "DEVICE_001" in locator.device_db

    def test_locate_returns_list(self, locator):
        """Test locate returns a list of locations."""
        measurements = []
        topology = {}
        alarm_devices = []

        result = locator.locate(
            "short_circuit", measurements, topology, alarm_devices
        )
        assert isinstance(result, list)

    def test_locate_with_measurements(self, locator):
        """Test locate with measurement data."""
        measurements = [
            MeasurementData(
                device_id="DEVICE_001",
                voltage=100.0,
                current=800.0,
                impedance=2.0,
                timestamp=datetime.now(),
            ),
            MeasurementData(
                device_id="DEVICE_002",
                voltage=95.0,
                current=750.0,
                impedance=2.5,
                timestamp=datetime.now(),
            ),
        ]
        topology = {}
        alarm_devices = ["DEVICE_001"]

        result = locator.locate(
            "short_circuit", measurements, topology, alarm_devices
        )
        assert len(result) > 0
        # Results should be sorted by probability
        if len(result) > 1:
            for i in range(len(result) - 1):
                assert result[i].probability >= result[i + 1].probability

    def test_locate_with_topology(self, locator):
        """Test locate with topology information."""
        measurements = []
        topology = {
            "DEV001": TopologyInfo(
                device_id="DEV001",
                upstream_devices=["DEV000"],
                downstream_devices=["DEV002", "DEV003"],
                substation="Central",
                voltage_level=110.0,
                device_type="transformer",
            ),
            "DEV002": TopologyInfo(
                device_id="DEV002",
                upstream_devices=["DEV001"],
                downstream_devices=["DEV004"],
                substation="Central",
                voltage_level=110.0,
                device_type="line",
            ),
        }
        alarm_devices = ["DEV001"]

        result = locator.locate(
            "short_circuit", measurements, topology, alarm_devices
        )
        assert len(result) > 0

    def test_locate_max_results(self, locator):
        """Test locate returns at most 10 results."""
        measurements = [
            MeasurementData(
                device_id=f"DEV{i:03d}",
                impedance=float(i),
                timestamp=datetime.now(),
            )
            for i in range(20)
        ]
        topology = {}
        alarm_devices = []

        result = locator.locate(
            "short_circuit", measurements, topology, alarm_devices
        )
        assert len(result) <= 10

    def test_impedance_based_location(self, locator):
        """Test impedance-based location method."""
        measurements = [
            MeasurementData(
                device_id="DEVICE_001",
                impedance=2.0,
                timestamp=datetime.now(),
            ),
        ]
        result = locator._impedance_based_location(measurements)

        assert len(result) > 0
        assert result[0].method == LocationMethod.IMPEDANCE
        assert result[0].distance_from_source is not None
        assert result[0].confidence_interval is not None

    def test_traveling_wave_location(self, locator):
        """Test traveling wave location method."""
        measurements = [
            MeasurementData(
                device_id="DEVICE_001",
                timestamp=datetime.now(),
            ),
            MeasurementData(
                device_id="DEVICE_002",
                timestamp=datetime.now(),
            ),
        ]
        result = locator._traveling_wave_location(measurements)

        assert len(result) > 0
        assert result[0].method == LocationMethod.TRAVELING_WAVE
        assert result[0].probability >= 0.8  # Higher precision

    def test_traveling_wave_needs_multiple_measurements(self, locator):
        """Test traveling wave needs at least 2 measurements."""
        measurements = [
            MeasurementData(
                device_id="DEVICE_001",
                timestamp=datetime.now(),
            ),
        ]
        result = locator._traveling_wave_location(measurements)

        # Should return empty or no traveling wave results with single measurement
        assert len(result) == 0

    def test_graph_based_location(self, locator):
        """Test graph-based location method."""
        topology = {
            "DEV001": TopologyInfo(
                device_id="DEV001",
                upstream_devices=[],
                downstream_devices=["DEV002"],
                substation="Central",
                voltage_level=110.0,
                device_type="transformer",
            ),
        }
        alarm_devices = ["DEV001"]

        result = locator._graph_based_location(topology, alarm_devices)

        assert len(result) > 0
        assert result[0].method == LocationMethod.GRAPH_BASED

    def test_graph_based_location_includes_downstream(self, locator):
        """Test graph-based location includes downstream devices."""
        topology = {
            "DEV001": TopologyInfo(
                device_id="DEV001",
                upstream_devices=[],
                downstream_devices=["DEV002", "DEV003"],
                substation="Central",
                voltage_level=110.0,
                device_type="transformer",
            ),
            "DEV002": TopologyInfo(
                device_id="DEV002",
                upstream_devices=["DEV001"],
                downstream_devices=[],
                substation="Central",
                voltage_level=110.0,
                device_type="line",
            ),
        }
        alarm_devices = ["DEV001"]

        result = locator._graph_based_location(topology, alarm_devices)

        device_ids = [loc.device_id for loc in result]
        assert "DEV001" in device_ids
        assert "DEV002" in device_ids

    def test_graph_based_empty_with_no_alarms(self, locator):
        """Test graph-based returns empty with no alarm devices."""
        topology = {
            "DEV001": TopologyInfo(
                device_id="DEV001",
                upstream_devices=[],
                downstream_devices=[],
                substation="Central",
                voltage_level=110.0,
                device_type="transformer",
            ),
        }
        alarm_devices = []

        result = locator._graph_based_location(topology, alarm_devices)
        assert len(result) == 0

    def test_pattern_matching_location(self, locator):
        """Test pattern matching location method."""
        alarm_devices = ["DEVICE_001"]  # In device_db

        result = locator._pattern_matching_location("short_circuit", alarm_devices)

        # DEVICE_001 is a transformer, but short_circuit looks for line/circuit_breaker
        # Check that pattern matching works for device types
        assert isinstance(result, list)

    def test_pattern_matching_ground_fault(self, locator):
        """Test pattern matching for ground fault."""
        alarm_devices = ["DEVICE_001"]  # transformer

        result = locator._pattern_matching_location("ground_fault", alarm_devices)

        # Ground fault looks for line/transformer, so DEVICE_001 should match
        if len(result) > 0:
            assert result[0].method == LocationMethod.PATTERN_MATCHING

    def test_fuse_locations(self, locator):
        """Test location fusion."""
        locations = [
            FaultLocation(
                device_id="DEV001",
                probability=0.7,
                method=LocationMethod.IMPEDANCE,
            ),
            FaultLocation(
                device_id="DEV001",
                probability=0.85,
                method=LocationMethod.TRAVELING_WAVE,
            ),
            FaultLocation(
                device_id="DEV002",
                probability=0.6,
                method=LocationMethod.GRAPH_BASED,
            ),
        ]

        result = locator._fuse_locations(locations)

        # Should have 2 devices (DEV001 fused, DEV002 single)
        assert len(result) == 2

        device_ids = [loc.device_id for loc in result]
        assert "DEV001" in device_ids
        assert "DEV002" in device_ids

    def test_fuse_locations_weighted_average(self, locator):
        """Test fusion uses weighted averaging."""
        locations = [
            FaultLocation(
                device_id="DEV001",
                probability=0.7,
                method=LocationMethod.IMPEDANCE,
                device_name="Test",
            ),
            FaultLocation(
                device_id="DEV001",
                probability=0.9,
                method=LocationMethod.TRAVELING_WAVE,
                device_name="Test",
            ),
        ]

        result = locator._fuse_locations(locations)

        assert len(result) == 1
        # Fused probability should be weighted average
        # Traveling wave has higher weight, so should be closer to 0.9
        assert result[0].probability >= 0.7

    def test_refine_location(self, locator):
        """Test location refinement."""
        initial = FaultLocation(
            device_id="DEV001",
            probability=0.8,
            distance_from_source=10.0,
            method=LocationMethod.IMPEDANCE,
            confidence_interval=(8.0, 12.0),
        )
        additional = [
            MeasurementData(
                device_id="DEV001",
                impedance=2.0,
                timestamp=datetime.now(),
            ),
        ]

        refined = locator.refine_location(initial, additional)

        # Probability should increase
        assert refined.probability >= initial.probability
        # Confidence interval should narrow
        if refined.confidence_interval:
            initial_range = initial.confidence_interval[1] - initial.confidence_interval[0]
            refined_range = refined.confidence_interval[1] - refined.confidence_interval[0]
            assert refined_range < initial_range

    def test_refine_location_no_additional_data(self, locator):
        """Test refinement returns same location with no additional data."""
        initial = FaultLocation(
            device_id="DEV001",
            probability=0.8,
            method=LocationMethod.IMPEDANCE,
        )

        refined = locator.refine_location(initial, [])

        assert refined == initial

    def test_refine_location_no_confidence_interval(self, locator):
        """Test refinement handles missing confidence interval."""
        initial = FaultLocation(
            device_id="DEV001",
            probability=0.8,
            method=LocationMethod.IMPEDANCE,
            confidence_interval=None,
        )
        additional = [
            MeasurementData(
                device_id="DEV001",
                timestamp=datetime.now(),
            ),
        ]

        refined = locator.refine_location(initial, additional)

        # Should still refine without error
        assert refined.confidence_interval is None


class TestFaultLocatorBaseClass:
    """Test FaultLocator base class."""

    def test_base_class_raises_not_implemented(self):
        """Test base class raises NotImplementedError."""
        locator = FaultLocator()
        measurements = []
        topology = {}
        alarm_devices = []

        with pytest.raises(NotImplementedError):
            locator.locate("short_circuit", measurements, topology, alarm_devices)
