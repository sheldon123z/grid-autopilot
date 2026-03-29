"""
Unit tests for Digital Twin Simulation Services.

Tests the PandaPower solver, network builder, and simulation engine.
"""

import sys
from datetime import datetime
from pathlib import Path

import pytest

# Add services path
sys.path.insert(
    0, str(Path(__file__).parent.parent.parent.parent / "services" / "gmcp" / "digital-twin")
)

from services.network_builder import (BusData, BusType, GeneratorData,
                                      LineData, LoadData, NetworkBuilder,
                                      NetworkState, TransformerData)
from services.pandapower_solver import (ConvergenceStatus, PandaPowerSolver,
                                        PowerFlowConfig, PowerFlowResult,
                                        SolverType)
from services.simulation_engine import (SimulationConfig, SimulationEngine,
                                        SimulationEvent, SimulationFrame,
                                        SimulationStatus)


class TestPandaPowerSolver:
    """Tests for PandaPowerSolver class."""

    def test_solver_initialization_mock_mode(self):
        """Test solver initializes in mock mode."""
        solver = PandaPowerSolver(use_mock=True)
        assert solver.use_mock is True
        assert solver.calculation_count == 0

    def test_solver_default_config(self):
        """Test default configuration values."""
        solver = PandaPowerSolver(use_mock=True)
        assert solver.config.solver == SolverType.NEWTON_RAPHSON
        assert solver.config.max_iterations == 50
        assert solver.config.tolerance_mva == 1e-8

    def test_custom_config(self):
        """Test custom configuration."""
        config = PowerFlowConfig(
            solver=SolverType.DC_POWER_FLOW,
            max_iterations=100,
            tolerance_mva=1e-6,
        )
        solver = PandaPowerSolver(config=config, use_mock=True)
        assert solver.config.solver == SolverType.DC_POWER_FLOW
        assert solver.config.max_iterations == 100

    def test_mock_calculation(self):
        """Test mock power flow calculation."""
        solver = PandaPowerSolver(use_mock=True)
        network = {"mock": True}

        result = solver.calculate(network)

        assert isinstance(result, PowerFlowResult)
        assert result.calculation_id.startswith("pf_")
        assert isinstance(result.timestamp, datetime)
        assert result.convergence_status in [
            ConvergenceStatus.CONVERGED,
            ConvergenceStatus.MAX_ITERATIONS,
        ]
        assert solver.calculation_count == 1

    def test_mock_calculation_returns_bus_results(self):
        """Test mock calculation returns bus results."""
        solver = PandaPowerSolver(use_mock=True)
        result = solver.calculate({"mock": True})

        assert len(result.bus_results) > 0
        for bus in result.bus_results:
            assert bus.bus_id is not None
            assert 0.5 <= bus.voltage_pu <= 1.5

    def test_mock_calculation_returns_line_results(self):
        """Test mock calculation returns line results."""
        solver = PandaPowerSolver(use_mock=True)
        result = solver.calculate({"mock": True})

        assert len(result.line_results) > 0
        for line in result.line_results:
            assert line.line_id is not None
            assert line.from_bus_id is not None
            assert line.to_bus_id is not None

    def test_mock_calculation_returns_generator_results(self):
        """Test mock calculation returns generator results."""
        solver = PandaPowerSolver(use_mock=True)
        result = solver.calculate({"mock": True})

        assert len(result.generator_results) > 0
        for gen in result.generator_results:
            assert gen.gen_id is not None
            assert gen.bus_id is not None

    def test_result_to_dict(self):
        """Test PowerFlowResult.to_dict() method."""
        solver = PandaPowerSolver(use_mock=True)
        result = solver.calculate({"mock": True})

        result_dict = result.to_dict()

        assert "calculation_id" in result_dict
        assert "timestamp" in result_dict
        assert "converged" in result_dict
        assert "summary" in result_dict
        assert "voltage_stats" in result_dict
        assert "loading_stats" in result_dict

    def test_mock_contingency_analysis(self):
        """Test mock contingency analysis."""
        solver = PandaPowerSolver(use_mock=True)
        result = solver.run_contingency_analysis({"mock": True})

        assert result.analysis_id.startswith("n1_")
        assert result.total_cases > 0
        assert result.converged_cases + result.failed_cases == result.total_cases
        assert len(result.cases) == result.total_cases

    def test_contingency_result_to_dict(self):
        """Test ContingencyResult.to_dict() method."""
        solver = PandaPowerSolver(use_mock=True)
        result = solver.run_contingency_analysis({"mock": True})

        result_dict = result.to_dict()

        assert "analysis_id" in result_dict
        assert "summary" in result_dict
        assert "cases" in result_dict

    def test_multiple_calculations_increment_count(self):
        """Test calculation count increments."""
        solver = PandaPowerSolver(use_mock=True)

        solver.calculate({"mock": True})
        solver.calculate({"mock": True})
        solver.calculate({"mock": True})

        assert solver.calculation_count == 3


class TestNetworkBuilder:
    """Tests for NetworkBuilder class."""

    def test_builder_initialization_mock_mode(self):
        """Test builder initializes in mock mode."""
        builder = NetworkBuilder(use_mock=True)
        assert builder.use_mock is True

    def test_create_sample_network(self):
        """Test sample network creation."""
        state = NetworkBuilder.create_sample_network()

        assert state.network_id == "sample_5bus"
        assert len(state.buses) == 5
        assert len(state.lines) == 3
        assert len(state.transformers) == 2
        assert len(state.generators) == 1
        assert len(state.loads) == 3
        assert len(state.external_grids) == 1

    def test_network_state_add_bus(self):
        """Test adding bus to network state."""
        state = NetworkState(network_id="test")
        state.add_bus(BusData(bus_id="bus_1", name="Test Bus", vn_kv=110.0))

        assert len(state.buses) == 1
        assert state.buses[0].bus_id == "bus_1"

    def test_network_state_add_line(self):
        """Test adding line to network state."""
        state = NetworkState(network_id="test")
        state.add_line(
            LineData(
                line_id="line_1",
                from_bus="bus_1",
                to_bus="bus_2",
                length_km=10.0,
            )
        )

        assert len(state.lines) == 1
        assert state.lines[0].line_id == "line_1"

    def test_network_state_get_bus_by_id(self):
        """Test getting bus by ID."""
        state = NetworkBuilder.create_sample_network()

        bus = state.get_bus_by_id("bus_1")
        assert bus is not None
        assert bus.name == "Slack Bus"

        not_found = state.get_bus_by_id("nonexistent")
        assert not_found is None

    def test_mock_build(self):
        """Test mock network building."""
        builder = NetworkBuilder(use_mock=True)
        state = NetworkBuilder.create_sample_network()

        network = builder.build(state)

        assert isinstance(network, dict)
        assert network["name"] == state.name
        assert network["bus_count"] == len(state.buses)
        assert network["line_count"] == len(state.lines)

    def test_bus_data_defaults(self):
        """Test BusData default values."""
        bus = BusData(bus_id="test")

        assert bus.name == ""
        assert bus.vn_kv == 110.0
        assert bus.bus_type == BusType.PQ
        assert bus.in_service is True
        assert bus.min_vm_pu == 0.95
        assert bus.max_vm_pu == 1.05

    def test_line_data_defaults(self):
        """Test LineData default values."""
        line = LineData(line_id="test", from_bus="a", to_bus="b")

        assert line.length_km == 1.0
        assert line.in_service is True
        assert line.parallel == 1

    def test_transformer_data_defaults(self):
        """Test TransformerData default values."""
        trafo = TransformerData(trafo_id="test", hv_bus="a", lv_bus="b")

        assert trafo.sn_mva == 100.0
        assert trafo.vn_hv_kv == 220.0
        assert trafo.vn_lv_kv == 110.0
        assert trafo.in_service is True

    def test_generator_data_defaults(self):
        """Test GeneratorData default values."""
        gen = GeneratorData(gen_id="test", bus="a")

        assert gen.p_mw == 0.0
        assert gen.vm_pu == 1.0
        assert gen.in_service is True

    def test_load_data_defaults(self):
        """Test LoadData default values."""
        load = LoadData(load_id="test", bus="a")

        assert load.p_mw == 0.0
        assert load.q_mvar == 0.0
        assert load.scaling == 1.0
        assert load.in_service is True


class TestSimulationEngine:
    """Tests for SimulationEngine class."""

    @pytest.fixture
    def engine(self):
        """Create simulation engine in mock mode."""
        solver = PandaPowerSolver(use_mock=True)
        builder = NetworkBuilder(use_mock=True)
        config = SimulationConfig(time_step_ms=100)
        return SimulationEngine(solver=solver, builder=builder, config=config)

    @pytest.fixture
    def sample_network(self):
        """Create sample network state."""
        return NetworkBuilder.create_sample_network()

    def test_engine_initialization(self, engine):
        """Test engine initializes correctly."""
        assert engine.status == SimulationStatus.PENDING
        assert engine.simulation_id is None
        assert engine.current_time_ms == 0
        assert engine.frame_count == 0

    @pytest.mark.asyncio
    async def test_initialize_simulation(self, engine, sample_network):
        """Test simulation initialization."""
        sim_id = await engine.initialize(sample_network)

        assert sim_id.startswith("sim_")
        assert engine.simulation_id == sim_id
        assert engine.status == SimulationStatus.PENDING

    @pytest.mark.asyncio
    async def test_quick_simulation(self, engine, sample_network):
        """Test quick simulation run."""
        result = await engine.run_quick_simulation(
            sample_network,
            duration_ms=500,
            time_step_ms=100,
        )

        assert result.status == SimulationStatus.COMPLETED
        assert result.total_frames == 5  # 500ms / 100ms
        assert result.duration_ms == 500

    @pytest.mark.asyncio
    async def test_simulation_with_events(self, engine, sample_network):
        """Test simulation with scheduled events."""
        events = [
            SimulationEngine.create_load_change_event(
                "load_1", p_mw=80.0, q_mvar=30.0, timestamp_ms=200
            ),
            SimulationEngine.create_line_trip_event("line_1", timestamp_ms=300),
        ]

        result = await engine.run_quick_simulation(
            sample_network,
            events=events,
            duration_ms=500,
            time_step_ms=100,
        )

        assert result.status == SimulationStatus.COMPLETED
        assert result.summary["events_processed"] == 2

    def test_create_fault_event(self):
        """Test fault event creation."""
        event = SimulationEngine.create_fault_event("line_1", timestamp_ms=1000)

        assert event.event_id.startswith("fault_")
        assert event.event_type == "fault"
        assert event.target_equipment == "line_1"
        assert event.timestamp_ms == 1000

    def test_create_load_change_event(self):
        """Test load change event creation."""
        event = SimulationEngine.create_load_change_event(
            "load_1", p_mw=50.0, q_mvar=20.0, timestamp_ms=500
        )

        assert event.event_id.startswith("load_change_")
        assert event.event_type == "load_change"
        assert event.parameters["p_mw"] == 50.0
        assert event.parameters["q_mvar"] == 20.0

    def test_create_line_trip_event(self):
        """Test line trip event creation."""
        event = SimulationEngine.create_line_trip_event("line_2", timestamp_ms=2000)

        assert event.event_id.startswith("line_trip_")
        assert event.event_type == "line_trip"
        assert event.target_equipment == "line_2"

    def test_set_playback_speed(self, engine):
        """Test playback speed setting."""
        engine.set_playback_speed(2.0)
        assert engine._playback_speed == 2.0

        # Test bounds
        engine.set_playback_speed(0.01)
        assert engine._playback_speed == 0.1  # Minimum

        engine.set_playback_speed(100.0)
        assert engine._playback_speed == 10.0  # Maximum

    @pytest.mark.asyncio
    async def test_get_frames(self, engine, sample_network):
        """Test getting frames after simulation."""
        await engine.run_quick_simulation(
            sample_network,
            duration_ms=500,
            time_step_ms=100,
        )

        frames = engine.get_frames(start_index=0, limit=10)
        # 500ms / 100ms = 5 simulation steps + 1 initial frame = 6 total frames
        assert len(frames) == 6

    @pytest.mark.asyncio
    async def test_get_latest_frame(self, engine, sample_network):
        """Test getting latest frame."""
        await engine.run_quick_simulation(
            sample_network,
            duration_ms=300,
            time_step_ms=100,
        )

        frame = engine.get_latest_frame()
        assert frame is not None
        assert frame.frame_index == 3
        assert frame.timestamp_ms == 300

    @pytest.mark.asyncio
    async def test_simulation_result(self, engine, sample_network):
        """Test simulation result retrieval."""
        await engine.run_quick_simulation(sample_network, duration_ms=200)

        result = engine.get_result()
        assert result.simulation_id is not None
        assert result.status == SimulationStatus.COMPLETED
        assert isinstance(result.start_time, datetime)

    def test_simulation_frame_to_dict(self):
        """Test SimulationFrame.to_dict() method."""
        frame = SimulationFrame(
            frame_index=5,
            timestamp_ms=5000,
            is_keyframe=True,
        )

        frame_dict = frame.to_dict()

        assert frame_dict["frame_index"] == 5
        assert frame_dict["timestamp_ms"] == 5000
        assert frame_dict["is_keyframe"] is True


class TestEventQueue:
    """Tests for EventQueue class."""

    def test_add_and_pop_events(self):
        """Test adding and popping events from queue."""
        from services.simulation_engine import EventQueue

        queue = EventQueue()

        e1 = SimulationEvent(
            event_id="e1", timestamp_ms=100, event_type="test", target_equipment="eq1"
        )
        e2 = SimulationEvent(
            event_id="e2", timestamp_ms=200, event_type="test", target_equipment="eq2"
        )
        e3 = SimulationEvent(
            event_id="e3", timestamp_ms=50, event_type="test", target_equipment="eq3"
        )

        queue.add_event(e1)
        queue.add_event(e2)
        queue.add_event(e3)

        # Pop events up to time 100
        events = queue.pop_events(100)
        assert len(events) == 2
        assert events[0].event_id == "e3"  # Earlier event first
        assert events[1].event_id == "e1"

        # Pop remaining
        events = queue.pop_events(300)
        assert len(events) == 1
        assert events[0].event_id == "e2"

    def test_peek_next(self):
        """Test peeking at next event."""
        from services.simulation_engine import EventQueue

        queue = EventQueue()
        e1 = SimulationEvent(
            event_id="e1", timestamp_ms=100, event_type="test", target_equipment="eq1"
        )
        queue.add_event(e1)

        assert queue.peek_next() == e1
        assert not queue.is_empty()

    def test_empty_queue(self):
        """Test empty queue behavior."""
        from services.simulation_engine import EventQueue

        queue = EventQueue()
        assert queue.is_empty()
        assert queue.peek_next() is None
        assert queue.pop_events(1000) == []


class TestIntegration:
    """Integration tests for the simulation system."""

    @pytest.mark.asyncio
    async def test_full_simulation_workflow(self):
        """Test complete simulation workflow."""
        # Setup
        solver = PandaPowerSolver(use_mock=True)
        builder = NetworkBuilder(use_mock=True)
        engine = SimulationEngine(solver=solver, builder=builder)

        # Create network
        network = NetworkBuilder.create_sample_network()

        # Create events
        events = [
            SimulationEngine.create_load_change_event("load_1", 60.0, 25.0, 100),
            SimulationEngine.create_line_trip_event("line_2", 200),
        ]

        # Run simulation
        result = await engine.run_quick_simulation(
            network, events=events, duration_ms=300, time_step_ms=100
        )

        # Verify
        assert result.status == SimulationStatus.COMPLETED
        assert result.total_frames == 3
        assert engine.solver.calculation_count > 0

    @pytest.mark.asyncio
    async def test_power_flow_in_simulation(self):
        """Test power flow calculation within simulation."""
        solver = PandaPowerSolver(use_mock=True)
        builder = NetworkBuilder(use_mock=True)
        config = SimulationConfig(enable_power_flow=True)
        engine = SimulationEngine(solver=solver, builder=builder, config=config)

        network = NetworkBuilder.create_sample_network()
        await engine.run_quick_simulation(network, duration_ms=200, time_step_ms=100)

        # Check that power flow was calculated
        frame = engine.get_latest_frame()
        assert frame is not None
        assert frame.power_flow_result is not None


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
