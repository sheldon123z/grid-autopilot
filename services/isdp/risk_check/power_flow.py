"""
Power Flow Calculation Module for ISDP Risk-Check Service.

Provides power flow analysis using a mock PandaPower solver for testing,
with proper models for bus voltages, line flows, and convergence handling.
"""

import math
import random
from datetime import datetime
from enum import Enum
from typing import Any, Dict, List, Optional

from pydantic import BaseModel, ConfigDict, Field, field_validator

try:
    from .config import PowerFlowConfig, SolverType
except ImportError:  # pragma: no cover - fallback for direct module imports
    from config import PowerFlowConfig, SolverType  # type: ignore


class ConvergenceStatus(str, Enum):
    """Power flow convergence status enumeration."""

    CONVERGED = "converged"
    NOT_CONVERGED = "not_converged"
    DIVERGED = "diverged"
    MAX_ITERATIONS = "max_iterations"
    NUMERICAL_ERROR = "numerical_error"
    INFEASIBLE = "infeasible"


class BusType(str, Enum):
    """Bus type enumeration (PQ, PV, Slack)."""

    PQ = "pq"  # Load bus
    PV = "pv"  # Generator bus
    SLACK = "slack"  # Reference/swing bus


class BusResult(BaseModel):
    """Power flow result for a single bus."""

    model_config = ConfigDict(
        populate_by_name=True,
        use_enum_values=True,
    )

    bus_id: str = Field(..., description="Unique identifier for the bus")
    bus_name: str = Field(default="", description="Human-readable bus name")
    bus_type: BusType = Field(default=BusType.PQ, description="Bus type")
    voltage_pu: float = Field(
        ...,
        ge=0.0,
        le=2.0,
        description="Voltage magnitude in per-unit",
    )
    voltage_angle_deg: float = Field(
        default=0.0,
        ge=-180.0,
        le=180.0,
        description="Voltage angle in degrees",
    )
    voltage_kv: Optional[float] = Field(
        default=None,
        description="Voltage magnitude in kV",
    )
    p_mw: float = Field(
        default=0.0,
        description="Active power injection in MW (positive = generation)",
    )
    q_mvar: float = Field(
        default=0.0,
        description="Reactive power injection in MVAR (positive = generation)",
    )
    p_load_mw: float = Field(
        default=0.0,
        description="Active power load in MW",
    )
    q_load_mvar: float = Field(
        default=0.0,
        description="Reactive power load in MVAR",
    )
    base_kv: float = Field(
        default=110.0,
        gt=0,
        description="Base voltage level in kV",
    )

    @field_validator("voltage_pu")
    @classmethod
    def validate_voltage_reasonable(cls, v: float) -> float:
        """Validate that voltage is within reasonable bounds."""
        if v < 0.5 or v > 1.5:
            # Warning: unusual voltage, but allow it for contingency scenarios
            pass
        return v


class LineFlowResult(BaseModel):
    """Power flow result for a transmission line or transformer."""

    model_config = ConfigDict(
        populate_by_name=True,
        use_enum_values=True,
    )

    line_id: str = Field(..., description="Unique identifier for the line")
    line_name: str = Field(default="", description="Human-readable line name")
    from_bus_id: str = Field(..., description="ID of the from/source bus")
    to_bus_id: str = Field(..., description="ID of the to/target bus")
    p_from_mw: float = Field(
        default=0.0,
        description="Active power at from-end in MW",
    )
    q_from_mvar: float = Field(
        default=0.0,
        description="Reactive power at from-end in MVAR",
    )
    p_to_mw: float = Field(
        default=0.0,
        description="Active power at to-end in MW",
    )
    q_to_mvar: float = Field(
        default=0.0,
        description="Reactive power at to-end in MVAR",
    )
    p_loss_mw: float = Field(
        default=0.0,
        ge=0.0,
        description="Active power loss in MW",
    )
    q_loss_mvar: float = Field(
        default=0.0,
        description="Reactive power loss in MVAR",
    )
    current_from_ka: float = Field(
        default=0.0,
        ge=0.0,
        description="Current at from-end in kA",
    )
    current_to_ka: float = Field(
        default=0.0,
        ge=0.0,
        description="Current at to-end in kA",
    )
    loading_pct: float = Field(
        default=0.0,
        ge=0.0,
        description="Line loading as percentage of rating",
    )
    rating_mva: float = Field(
        default=100.0,
        gt=0,
        description="Line rating in MVA",
    )
    in_service: bool = Field(
        default=True,
        description="Whether the line is in service",
    )


class GeneratorResult(BaseModel):
    """Power flow result for a generator."""

    model_config = ConfigDict(
        populate_by_name=True,
        use_enum_values=True,
    )

    gen_id: str = Field(..., description="Unique identifier for the generator")
    gen_name: str = Field(default="", description="Human-readable generator name")
    bus_id: str = Field(..., description="ID of the connected bus")
    p_mw: float = Field(
        default=0.0,
        description="Active power output in MW",
    )
    q_mvar: float = Field(
        default=0.0,
        description="Reactive power output in MVAR",
    )
    voltage_setpoint_pu: float = Field(
        default=1.0,
        ge=0.9,
        le=1.1,
        description="Voltage setpoint in per-unit",
    )
    p_max_mw: float = Field(
        default=100.0,
        description="Maximum active power capacity in MW",
    )
    p_min_mw: float = Field(
        default=0.0,
        description="Minimum active power capacity in MW",
    )
    q_max_mvar: float = Field(
        default=50.0,
        description="Maximum reactive power capacity in MVAR",
    )
    q_min_mvar: float = Field(
        default=-50.0,
        description="Minimum reactive power capacity in MVAR",
    )
    at_q_limit: bool = Field(
        default=False,
        description="Whether generator is at reactive power limit",
    )
    in_service: bool = Field(
        default=True,
        description="Whether the generator is in service",
    )


class PowerFlowResult(BaseModel):
    """Complete power flow calculation result."""

    model_config = ConfigDict(
        populate_by_name=True,
        use_enum_values=True,
    )

    calculation_id: str = Field(..., description="Unique identifier for this calculation")
    timestamp: datetime = Field(
        default_factory=datetime.now,
        description="Timestamp of the calculation",
    )
    convergence_status: ConvergenceStatus = Field(
        ...,
        description="Convergence status of the power flow",
    )
    converged: bool = Field(
        default=False,
        description="Whether the power flow converged successfully",
    )
    iterations: int = Field(
        default=0,
        ge=0,
        description="Number of iterations performed",
    )
    mismatch: float = Field(
        default=0.0,
        ge=0.0,
        description="Maximum power mismatch at convergence",
    )
    solver_type: SolverType = Field(
        default=SolverType.NEWTON_RAPHSON,
        description="Solver algorithm used",
    )
    computation_time_ms: float = Field(
        default=0.0,
        ge=0.0,
        description="Computation time in milliseconds",
    )

    # Results
    bus_results: List[BusResult] = Field(
        default_factory=list,
        description="Results for each bus",
    )
    line_results: List[LineFlowResult] = Field(
        default_factory=list,
        description="Results for each line/transformer",
    )
    generator_results: List[GeneratorResult] = Field(
        default_factory=list,
        description="Results for each generator",
    )

    # Summary statistics
    total_generation_mw: float = Field(
        default=0.0,
        description="Total active power generation in MW",
    )
    total_generation_mvar: float = Field(
        default=0.0,
        description="Total reactive power generation in MVAR",
    )
    total_load_mw: float = Field(
        default=0.0,
        description="Total active power load in MW",
    )
    total_load_mvar: float = Field(
        default=0.0,
        description="Total reactive power load in MVAR",
    )
    total_losses_mw: float = Field(
        default=0.0,
        ge=0.0,
        description="Total active power losses in MW",
    )
    total_losses_mvar: float = Field(
        default=0.0,
        description="Total reactive power losses in MVAR",
    )

    # Voltage statistics
    min_voltage_pu: float = Field(
        default=1.0,
        description="Minimum voltage magnitude in per-unit",
    )
    max_voltage_pu: float = Field(
        default=1.0,
        description="Maximum voltage magnitude in per-unit",
    )
    min_voltage_bus_id: Optional[str] = Field(
        default=None,
        description="Bus ID with minimum voltage",
    )
    max_voltage_bus_id: Optional[str] = Field(
        default=None,
        description="Bus ID with maximum voltage",
    )

    # Loading statistics
    max_line_loading_pct: float = Field(
        default=0.0,
        ge=0.0,
        description="Maximum line loading percentage",
    )
    max_loading_line_id: Optional[str] = Field(
        default=None,
        description="Line ID with maximum loading",
    )

    # Error information
    error_message: Optional[str] = Field(
        default=None,
        description="Error message if calculation failed",
    )
    warnings: List[str] = Field(
        default_factory=list,
        description="Warning messages from the calculation",
    )

    def get_bus_by_id(self, bus_id: str) -> Optional[BusResult]:
        """Find a bus result by its ID."""
        for bus in self.bus_results:
            if bus.bus_id == bus_id:
                return bus
        return None

    def get_line_by_id(self, line_id: str) -> Optional[LineFlowResult]:
        """Find a line result by its ID."""
        for line in self.line_results:
            if line.line_id == line_id:
                return line
        return None

    def get_overloaded_lines(self, threshold_pct: float = 100.0) -> List[LineFlowResult]:
        """Get all lines with loading above threshold."""
        return [line for line in self.line_results if line.loading_pct > threshold_pct]

    def get_voltage_violations(
        self, min_voltage_pu: float = 0.95, max_voltage_pu: float = 1.05
    ) -> List[BusResult]:
        """Get all buses with voltage violations."""
        return [
            bus
            for bus in self.bus_results
            if bus.voltage_pu < min_voltage_pu or bus.voltage_pu > max_voltage_pu
        ]


class PowerFlowInput(BaseModel):
    """Input data for power flow calculation."""

    model_config = ConfigDict(
        populate_by_name=True,
        use_enum_values=True,
    )

    network_id: str = Field(..., description="Network/case identifier")
    buses: List[Dict[str, Any]] = Field(
        default_factory=list,
        description="Bus data (id, name, base_kv, type, vm_pu, va_deg, p_mw, q_mvar)",
    )
    lines: List[Dict[str, Any]] = Field(
        default_factory=list,
        description="Line data (id, from_bus, to_bus, r_ohm, x_ohm, c_nf, rating_mva)",
    )
    transformers: List[Dict[str, Any]] = Field(
        default_factory=list,
        description="Transformer data",
    )
    generators: List[Dict[str, Any]] = Field(
        default_factory=list,
        description="Generator data (id, bus_id, p_mw, vm_pu, p_max, p_min, q_max, q_min)",
    )
    loads: List[Dict[str, Any]] = Field(
        default_factory=list,
        description="Load data (id, bus_id, p_mw, q_mvar)",
    )
    options: Optional[PowerFlowConfig] = Field(
        default=None,
        description="Power flow solver options",
    )


class PowerFlowError(Exception):
    """Exception raised for power flow calculation errors."""

    def __init__(self, message: str, status: ConvergenceStatus = ConvergenceStatus.NUMERICAL_ERROR):
        self.message = message
        self.status = status
        super().__init__(self.message)


class MockPowerFlowSolver:
    """
    Mock power flow solver for testing purposes.

    Simulates PandaPower behavior without requiring the actual library.
    Produces realistic-looking results for testing the risk check service.
    """

    def __init__(self, config: Optional[PowerFlowConfig] = None):
        """Initialize the mock solver with configuration."""
        self.config = config or PowerFlowConfig()
        self._calculation_count = 0

    def calculate(self, input_data: PowerFlowInput) -> PowerFlowResult:
        """
        Perform mock power flow calculation.

        Args:
            input_data: Power flow input data

        Returns:
            PowerFlowResult with simulated results

        Raises:
            PowerFlowError: If calculation fails
        """
        import time
        from uuid import uuid4

        start_time = time.time()
        self._calculation_count += 1

        # Use config from input or instance
        config = input_data.options or self.config

        # Simulate calculation time (Newton-Raphson is fast, DC is faster)
        base_delay = 0.01 if config.solver == SolverType.DC_POWER_FLOW else 0.05
        time.sleep(base_delay * random.uniform(0.5, 1.5))

        # Generate calculation ID
        calc_id = f"pf_{uuid4().hex[:12]}"

        # Simulate convergence (occasionally fail for realism)
        converged = random.random() > 0.05  # 95% success rate
        iterations = random.randint(3, 15) if converged else config.max_iterations

        # Determine convergence status
        if converged:
            convergence_status = ConvergenceStatus.CONVERGED
            mismatch = random.uniform(1e-9, config.tolerance)
        else:
            convergence_status = ConvergenceStatus.MAX_ITERATIONS
            mismatch = random.uniform(0.001, 0.1)

        # Generate bus results
        bus_results = self._generate_bus_results(input_data, converged)

        # Generate line results
        line_results = self._generate_line_results(input_data, bus_results, converged)

        # Generate generator results
        generator_results = self._generate_generator_results(input_data, converged)

        # Calculate statistics
        total_gen_mw = sum(g.p_mw for g in generator_results if g.in_service)
        total_gen_mvar = sum(g.q_mvar for g in generator_results if g.in_service)
        total_load_mw = sum(b.p_load_mw for b in bus_results)
        total_load_mvar = sum(b.q_load_mvar for b in bus_results)
        total_losses_mw = sum(lr.p_loss_mw for lr in line_results)
        total_losses_mvar = sum(lr.q_loss_mvar for lr in line_results)

        # Voltage statistics
        min_voltage_bus = min(bus_results, key=lambda b: b.voltage_pu, default=None)
        max_voltage_bus = max(bus_results, key=lambda b: b.voltage_pu, default=None)

        # Loading statistics
        max_loading_line = max(line_results, key=lambda lr: lr.loading_pct, default=None)

        computation_time_ms = (time.time() - start_time) * 1000

        warnings = []
        if not converged:
            warnings.append(f"Power flow did not converge after {iterations} iterations")
        if min_voltage_bus and min_voltage_bus.voltage_pu < 0.95:
            warnings.append(
                f"Low voltage at bus {min_voltage_bus.bus_id}: {min_voltage_bus.voltage_pu:.4f} pu"
            )
        if max_loading_line and max_loading_line.loading_pct > 90:
            warnings.append(
                f"High loading on line {max_loading_line.line_id}: {max_loading_line.loading_pct:.1f}%"
            )

        return PowerFlowResult(
            calculation_id=calc_id,
            timestamp=datetime.now(),
            convergence_status=convergence_status,
            converged=converged,
            iterations=iterations,
            mismatch=mismatch,
            solver_type=config.solver,
            computation_time_ms=computation_time_ms,
            bus_results=bus_results,
            line_results=line_results,
            generator_results=generator_results,
            total_generation_mw=total_gen_mw,
            total_generation_mvar=total_gen_mvar,
            total_load_mw=total_load_mw,
            total_load_mvar=total_load_mvar,
            total_losses_mw=total_losses_mw,
            total_losses_mvar=total_losses_mvar,
            min_voltage_pu=min_voltage_bus.voltage_pu if min_voltage_bus else 1.0,
            max_voltage_pu=max_voltage_bus.voltage_pu if max_voltage_bus else 1.0,
            min_voltage_bus_id=min_voltage_bus.bus_id if min_voltage_bus else None,
            max_voltage_bus_id=max_voltage_bus.bus_id if max_voltage_bus else None,
            max_line_loading_pct=max_loading_line.loading_pct if max_loading_line else 0.0,
            max_loading_line_id=max_loading_line.line_id if max_loading_line else None,
            warnings=warnings,
        )

    def _generate_bus_results(self, input_data: PowerFlowInput, converged: bool) -> List[BusResult]:
        """Generate mock bus results."""
        bus_results = []

        # Use provided buses or generate default
        buses = input_data.buses or self._default_buses()

        for i, bus_data in enumerate(buses):
            bus_id = bus_data.get("id", f"bus_{i+1}")
            bus_name = bus_data.get("name", f"Bus {i+1}")
            base_kv = bus_data.get("base_kv", 110.0)
            bus_type = BusType(bus_data.get("type", "pq"))

            # Generate realistic voltage (with some variation)
            if converged:
                base_voltage = 1.0 if bus_type == BusType.SLACK else random.uniform(0.96, 1.04)
                voltage_pu = base_voltage + random.uniform(-0.02, 0.02)
            else:
                voltage_pu = random.uniform(0.85, 1.15)

            voltage_angle = random.uniform(-15, 15) if bus_type != BusType.SLACK else 0.0

            # Get load from input or generate
            p_load = 0.0
            q_load = 0.0
            for load in input_data.loads:
                if load.get("bus_id") == bus_id:
                    p_load = load.get("p_mw", 0.0)
                    q_load = load.get("q_mvar", 0.0)
                    break

            if not input_data.loads and bus_type == BusType.PQ:
                p_load = random.uniform(10, 100)
                q_load = p_load * random.uniform(0.2, 0.4)

            bus_results.append(
                BusResult(
                    bus_id=bus_id,
                    bus_name=bus_name,
                    bus_type=bus_type,
                    voltage_pu=voltage_pu,
                    voltage_angle_deg=voltage_angle,
                    voltage_kv=voltage_pu * base_kv,
                    p_mw=-p_load if bus_type == BusType.PQ else random.uniform(50, 200),
                    q_mvar=-q_load if bus_type == BusType.PQ else random.uniform(-50, 50),
                    p_load_mw=p_load,
                    q_load_mvar=q_load,
                    base_kv=base_kv,
                )
            )

        return bus_results

    def _generate_line_results(
        self, input_data: PowerFlowInput, bus_results: List[BusResult], converged: bool
    ) -> List[LineFlowResult]:
        """Generate mock line flow results."""
        line_results = []

        # Use provided lines or generate default
        lines = input_data.lines or self._default_lines(bus_results)

        for i, line_data in enumerate(lines):
            line_id = line_data.get("id", f"line_{i+1}")
            line_name = line_data.get("name", f"Line {i+1}")
            from_bus = line_data.get("from_bus", f"bus_{i+1}")
            to_bus = line_data.get("to_bus", f"bus_{i+2}")
            rating_mva = line_data.get("rating_mva", 100.0)

            # Generate realistic power flows
            p_from = random.uniform(-50, 80)
            q_from = p_from * random.uniform(0.1, 0.3)
            loss_factor = random.uniform(0.01, 0.03)
            p_loss = abs(p_from) * loss_factor
            q_loss = abs(q_from) * loss_factor * random.uniform(0.5, 1.5)
            p_to = -p_from + p_loss
            q_to = -q_from + q_loss

            # Calculate apparent power and loading
            s_from = math.sqrt(p_from**2 + q_from**2)
            loading_pct = (s_from / rating_mva) * 100 if rating_mva > 0 else 0

            # Calculate current (approximate)
            # Assuming 110kV nominal
            voltage_kv = 110.0
            current_from = s_from / (math.sqrt(3) * voltage_kv) if voltage_kv > 0 else 0
            current_to = (
                abs(p_to + 1j * q_to) / (math.sqrt(3) * voltage_kv) if voltage_kv > 0 else 0
            )

            line_results.append(
                LineFlowResult(
                    line_id=line_id,
                    line_name=line_name,
                    from_bus_id=from_bus,
                    to_bus_id=to_bus,
                    p_from_mw=p_from,
                    q_from_mvar=q_from,
                    p_to_mw=p_to,
                    q_to_mvar=q_to,
                    p_loss_mw=p_loss,
                    q_loss_mvar=q_loss,
                    current_from_ka=current_from,
                    current_to_ka=current_to,
                    loading_pct=loading_pct,
                    rating_mva=rating_mva,
                    in_service=True,
                )
            )

        return line_results

    def _generate_generator_results(
        self, input_data: PowerFlowInput, converged: bool
    ) -> List[GeneratorResult]:
        """Generate mock generator results."""
        generator_results = []

        # Use provided generators or generate default
        generators = input_data.generators or self._default_generators()

        for i, gen_data in enumerate(generators):
            gen_id = gen_data.get("id", f"gen_{i+1}")
            gen_name = gen_data.get("name", f"Generator {i+1}")
            bus_id = gen_data.get("bus_id", f"bus_{i+1}")
            p_max = gen_data.get("p_max", 200.0)
            p_min = gen_data.get("p_min", 20.0)
            q_max = gen_data.get("q_max", 100.0)
            q_min = gen_data.get("q_min", -100.0)

            # Generate realistic output
            p_mw = random.uniform(p_min + 10, p_max - 10)
            q_mvar = random.uniform(q_min + 10, q_max - 10)

            # Check if at Q limits
            at_q_limit = q_mvar <= q_min + 1 or q_mvar >= q_max - 1

            generator_results.append(
                GeneratorResult(
                    gen_id=gen_id,
                    gen_name=gen_name,
                    bus_id=bus_id,
                    p_mw=p_mw,
                    q_mvar=q_mvar,
                    voltage_setpoint_pu=gen_data.get("vm_pu", 1.0),
                    p_max_mw=p_max,
                    p_min_mw=p_min,
                    q_max_mvar=q_max,
                    q_min_mvar=q_min,
                    at_q_limit=at_q_limit,
                    in_service=True,
                )
            )

        return generator_results

    def _default_buses(self) -> List[Dict[str, Any]]:
        """Generate default bus data for testing."""
        return [
            {"id": "bus_1", "name": "Slack Bus", "base_kv": 220, "type": "slack"},
            {"id": "bus_2", "name": "Generator Bus", "base_kv": 220, "type": "pv"},
            {"id": "bus_3", "name": "Load Bus 1", "base_kv": 110, "type": "pq"},
            {"id": "bus_4", "name": "Load Bus 2", "base_kv": 110, "type": "pq"},
            {"id": "bus_5", "name": "Load Bus 3", "base_kv": 110, "type": "pq"},
        ]

    def _default_lines(self, bus_results: List[BusResult]) -> List[Dict[str, Any]]:
        """Generate default line data for testing."""
        return [
            {
                "id": "line_1",
                "name": "Line 1-2",
                "from_bus": "bus_1",
                "to_bus": "bus_2",
                "rating_mva": 150,
            },
            {
                "id": "line_2",
                "name": "Line 2-3",
                "from_bus": "bus_2",
                "to_bus": "bus_3",
                "rating_mva": 100,
            },
            {
                "id": "line_3",
                "name": "Line 2-4",
                "from_bus": "bus_2",
                "to_bus": "bus_4",
                "rating_mva": 100,
            },
            {
                "id": "line_4",
                "name": "Line 3-4",
                "from_bus": "bus_3",
                "to_bus": "bus_4",
                "rating_mva": 80,
            },
            {
                "id": "line_5",
                "name": "Line 4-5",
                "from_bus": "bus_4",
                "to_bus": "bus_5",
                "rating_mva": 80,
            },
        ]

    def _default_generators(self) -> List[Dict[str, Any]]:
        """Generate default generator data for testing."""
        return [
            {
                "id": "gen_1",
                "name": "Slack Gen",
                "bus_id": "bus_1",
                "p_max": 500,
                "p_min": 50,
                "q_max": 200,
                "q_min": -200,
            },
            {
                "id": "gen_2",
                "name": "Gen 2",
                "bus_id": "bus_2",
                "p_max": 200,
                "p_min": 20,
                "q_max": 100,
                "q_min": -100,
            },
        ]

    @property
    def calculation_count(self) -> int:
        """Return the number of calculations performed."""
        return self._calculation_count
