"""
PandaPower-based power flow solver.

Provides power flow calculation, contingency analysis, and optimal power flow
using the PandaPower library for accurate grid simulation.
"""

import copy
import logging
import time
from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum, StrEnum
from typing import Any, Protocol
from uuid import uuid4

logger = logging.getLogger(__name__)

# Lazy import of pandapower to support mock mode
try:
    import pandapower as pp
    import pandas as pd

    PANDAPOWER_AVAILABLE = True
except ImportError:
    PANDAPOWER_AVAILABLE = False
    pp = None
    pd = None


class SolverType(StrEnum):
    """Power flow solver algorithms."""

    NEWTON_RAPHSON = "nr"
    BACKWARD_FORWARD = "bfsw"
    GAUSS_SEIDEL = "gs"
    DC_POWER_FLOW = "dc"


class ConvergenceStatus(StrEnum):
    """Power flow convergence status."""

    CONVERGED = "converged"
    NOT_CONVERGED = "not_converged"
    MAX_ITERATIONS = "max_iterations"
    NUMERICAL_ERROR = "numerical_error"


@dataclass
class PowerFlowConfig:
    """Configuration for power flow calculation."""

    solver: SolverType = SolverType.NEWTON_RAPHSON
    max_iterations: int = 50
    tolerance_mva: float = 1e-8
    init: str = "auto"
    enforce_q_limits: bool = True
    check_connectivity: bool = True
    voltage_depend_loads: bool = False
    trafo_model: str = "t"
    trafo_loading: str = "current"


@dataclass
class BusResult:
    """Power flow result for a single bus."""

    bus_id: str
    bus_name: str
    bus_type: str
    voltage_pu: float
    voltage_angle_deg: float
    voltage_kv: float
    p_mw: float
    q_mvar: float
    p_load_mw: float
    q_load_mvar: float
    base_kv: float


@dataclass
class LineResult:
    """Power flow result for a transmission line."""

    line_id: str
    line_name: str
    from_bus_id: str
    to_bus_id: str
    p_from_mw: float
    q_from_mvar: float
    p_to_mw: float
    q_to_mvar: float
    p_loss_mw: float
    q_loss_mvar: float
    loading_pct: float
    current_ka: float
    in_service: bool


@dataclass
class TransformerResult:
    """Power flow result for a transformer."""

    trafo_id: str
    trafo_name: str
    hv_bus_id: str
    lv_bus_id: str
    p_hv_mw: float
    q_hv_mvar: float
    p_lv_mw: float
    q_lv_mvar: float
    p_loss_mw: float
    q_loss_mvar: float
    loading_pct: float
    tap_pos: float
    in_service: bool


@dataclass
class GeneratorResult:
    """Power flow result for a generator."""

    gen_id: str
    gen_name: str
    bus_id: str
    p_mw: float
    q_mvar: float
    vm_pu: float
    at_q_limit: bool
    in_service: bool


@dataclass
class PowerFlowResult:
    """Complete power flow calculation result."""

    calculation_id: str
    timestamp: datetime
    converged: bool
    convergence_status: ConvergenceStatus
    iterations: int
    mismatch_mva: float
    computation_time_ms: float

    # Component results
    bus_results: list[BusResult] = field(default_factory=list)
    line_results: list[LineResult] = field(default_factory=list)
    trafo_results: list[TransformerResult] = field(default_factory=list)
    generator_results: list[GeneratorResult] = field(default_factory=list)

    # Summary statistics
    total_generation_mw: float = 0.0
    total_generation_mvar: float = 0.0
    total_load_mw: float = 0.0
    total_load_mvar: float = 0.0
    total_losses_mw: float = 0.0
    total_losses_mvar: float = 0.0

    # Voltage statistics
    min_voltage_pu: float = 1.0
    max_voltage_pu: float = 1.0
    min_voltage_bus_id: str | None = None
    max_voltage_bus_id: str | None = None

    # Loading statistics
    max_line_loading_pct: float = 0.0
    max_loading_line_id: str | None = None
    max_trafo_loading_pct: float = 0.0
    max_loading_trafo_id: str | None = None

    # Violations
    voltage_violations: list[str] = field(default_factory=list)
    overloaded_lines: list[str] = field(default_factory=list)
    overloaded_trafos: list[str] = field(default_factory=list)

    # Error info
    error_message: str | None = None
    warnings: list[str] = field(default_factory=list)

    def to_dict(self) -> dict[str, Any]:
        """Convert to dictionary for JSON serialization."""
        return {
            "calculation_id": self.calculation_id,
            "timestamp": self.timestamp.isoformat(),
            "converged": self.converged,
            "convergence_status": self.convergence_status.value,
            "iterations": self.iterations,
            "mismatch_mva": self.mismatch_mva,
            "computation_time_ms": self.computation_time_ms,
            "summary": {
                "total_generation_mw": self.total_generation_mw,
                "total_generation_mvar": self.total_generation_mvar,
                "total_load_mw": self.total_load_mw,
                "total_load_mvar": self.total_load_mvar,
                "total_losses_mw": self.total_losses_mw,
                "total_losses_mvar": self.total_losses_mvar,
            },
            "voltage_stats": {
                "min_voltage_pu": self.min_voltage_pu,
                "max_voltage_pu": self.max_voltage_pu,
                "min_voltage_bus_id": self.min_voltage_bus_id,
                "max_voltage_bus_id": self.max_voltage_bus_id,
            },
            "loading_stats": {
                "max_line_loading_pct": self.max_line_loading_pct,
                "max_loading_line_id": self.max_loading_line_id,
                "max_trafo_loading_pct": self.max_trafo_loading_pct,
                "max_loading_trafo_id": self.max_loading_trafo_id,
            },
            "violations": {
                "voltage_violations": self.voltage_violations,
                "overloaded_lines": self.overloaded_lines,
                "overloaded_trafos": self.overloaded_trafos,
            },
            "error_message": self.error_message,
            "warnings": self.warnings,
        }


@dataclass
class ContingencyCase:
    """Result of a single contingency analysis case."""

    contingency_id: str
    element_type: str
    element_id: str
    element_name: str
    converged: bool
    voltage_violations: list[str] = field(default_factory=list)
    overloaded_lines: list[str] = field(default_factory=list)
    overloaded_trafos: list[str] = field(default_factory=list)
    is_secure: bool = True
    severity_score: float = 0.0


@dataclass
class ContingencyResult:
    """Complete N-1 contingency analysis result."""

    analysis_id: str
    timestamp: datetime
    total_cases: int
    converged_cases: int
    failed_cases: int
    secure_cases: int
    insecure_cases: int
    cases: list[ContingencyCase] = field(default_factory=list)
    computation_time_ms: float = 0.0

    def to_dict(self) -> dict[str, Any]:
        """Convert to dictionary for JSON serialization."""
        return {
            "analysis_id": self.analysis_id,
            "timestamp": self.timestamp.isoformat(),
            "summary": {
                "total_cases": self.total_cases,
                "converged_cases": self.converged_cases,
                "failed_cases": self.failed_cases,
                "secure_cases": self.secure_cases,
                "insecure_cases": self.insecure_cases,
            },
            "cases": [
                {
                    "contingency_id": c.contingency_id,
                    "element_type": c.element_type,
                    "element_id": c.element_id,
                    "element_name": c.element_name,
                    "converged": c.converged,
                    "is_secure": c.is_secure,
                    "severity_score": c.severity_score,
                    "violations": {
                        "voltage": c.voltage_violations,
                        "line_overload": c.overloaded_lines,
                        "trafo_overload": c.overloaded_trafos,
                    },
                }
                for c in self.cases
            ],
            "computation_time_ms": self.computation_time_ms,
        }


class PowerFlowSolverProtocol(Protocol):
    """Protocol for power flow solver implementations."""

    def calculate(self, network: Any, config: PowerFlowConfig | None = None) -> PowerFlowResult:
        """Run power flow calculation."""
        ...

    def run_contingency_analysis(
        self,
        network: Any,
        config: PowerFlowConfig | None = None,
        elements: list[tuple[str, str]] | None = None,
    ) -> ContingencyResult:
        """Run N-1 contingency analysis."""
        ...


class PandaPowerSolver:
    """
    PandaPower-based power flow solver.

    Supports both real PandaPower calculations and mock mode for testing.
    """

    def __init__(
        self,
        config: PowerFlowConfig | None = None,
        use_mock: bool = False,
    ):
        """
        Initialize the solver.

        Args:
            config: Default power flow configuration
            use_mock: If True, use mock calculations even if PandaPower is available
        """
        self.config = config or PowerFlowConfig()
        self.use_mock = use_mock or not PANDAPOWER_AVAILABLE
        self._calculation_count = 0

        if self.use_mock:
            logger.warning(
                "PandaPower not available or mock mode enabled. "
                "Using mock power flow calculations."
            )
        else:
            logger.info("PandaPower solver initialized with real calculations")

    def calculate(
        self,
        network: Any,
        config: PowerFlowConfig | None = None,
    ) -> PowerFlowResult:
        """
        Execute power flow calculation.

        Args:
            network: PandaPower network object
            config: Optional configuration override

        Returns:
            PowerFlowResult with calculation results
        """
        cfg = config or self.config
        start_time = time.time()
        self._calculation_count += 1
        calc_id = f"pf_{uuid4().hex[:12]}"

        if self.use_mock:
            return self._calculate_mock(network, cfg, calc_id, start_time)

        return self._calculate_real(network, cfg, calc_id, start_time)

    def _calculate_real(
        self,
        network: Any,
        config: PowerFlowConfig,
        calc_id: str,
        start_time: float,
    ) -> PowerFlowResult:
        """Execute real PandaPower calculation."""
        try:
            # Run power flow
            pp.runpp(
                network,
                algorithm=config.solver.value,
                init=config.init,
                max_iteration=config.max_iterations,
                tolerance_mva=config.tolerance_mva,
                enforce_q_lims=config.enforce_q_limits,
                check_connectivity=config.check_connectivity,
                voltage_depend_loads=config.voltage_depend_loads,
                trafo_model=config.trafo_model,
                trafo_loading=config.trafo_loading,
            )

            converged = network.converged
            iterations = network._ppc.get("iterations", 0) if hasattr(network, "_ppc") else 0
            convergence_status = (
                ConvergenceStatus.CONVERGED if converged else ConvergenceStatus.NOT_CONVERGED
            )

        except Exception as e:
            logger.error(f"Power flow calculation failed: {e}")
            computation_time_ms = (time.time() - start_time) * 1000
            return PowerFlowResult(
                calculation_id=calc_id,
                timestamp=datetime.now(),
                converged=False,
                convergence_status=ConvergenceStatus.NUMERICAL_ERROR,
                iterations=0,
                mismatch_mva=float("inf"),
                computation_time_ms=computation_time_ms,
                error_message=str(e),
            )

        # Extract results
        result = self._extract_results(network, calc_id, config)
        result.iterations = iterations
        result.convergence_status = convergence_status
        result.computation_time_ms = (time.time() - start_time) * 1000

        return result

    def _extract_results(
        self,
        network: Any,
        calc_id: str,
        config: PowerFlowConfig,
    ) -> PowerFlowResult:
        """Extract results from PandaPower network after calculation."""
        bus_results = []
        line_results = []
        trafo_results = []
        generator_results = []
        warnings = []

        # Extract bus results
        if hasattr(network, "res_bus") and not network.res_bus.empty:
            for idx, row in network.res_bus.iterrows():
                bus_data = network.bus.loc[idx]
                bus_name = bus_data.get("name", f"Bus {idx}")
                base_kv = bus_data.get("vn_kv", 110.0)

                # Determine bus type
                bus_type = "pq"
                if idx in network.gen["bus"].values:
                    bus_type = "pv"
                if idx in network.ext_grid["bus"].values:
                    bus_type = "slack"

                bus_results.append(
                    BusResult(
                        bus_id=str(idx),
                        bus_name=bus_name,
                        bus_type=bus_type,
                        voltage_pu=row["vm_pu"],
                        voltage_angle_deg=row["va_degree"],
                        voltage_kv=row["vm_pu"] * base_kv,
                        p_mw=row.get("p_mw", 0.0),
                        q_mvar=row.get("q_mvar", 0.0),
                        p_load_mw=0.0,  # Will calculate from load
                        q_load_mvar=0.0,
                        base_kv=base_kv,
                    )
                )

        # Extract line results
        if hasattr(network, "res_line") and not network.res_line.empty:
            for idx, row in network.res_line.iterrows():
                line_data = network.line.loc[idx]
                line_results.append(
                    LineResult(
                        line_id=str(idx),
                        line_name=line_data.get("name", f"Line {idx}"),
                        from_bus_id=str(line_data["from_bus"]),
                        to_bus_id=str(line_data["to_bus"]),
                        p_from_mw=row["p_from_mw"],
                        q_from_mvar=row["q_from_mvar"],
                        p_to_mw=row["p_to_mw"],
                        q_to_mvar=row["q_to_mvar"],
                        p_loss_mw=row["pl_mw"],
                        q_loss_mvar=row["ql_mvar"],
                        loading_pct=row["loading_percent"],
                        current_ka=row.get("i_ka", 0.0),
                        in_service=line_data.get("in_service", True),
                    )
                )

        # Extract transformer results
        if hasattr(network, "res_trafo") and not network.res_trafo.empty:
            for idx, row in network.res_trafo.iterrows():
                trafo_data = network.trafo.loc[idx]
                trafo_results.append(
                    TransformerResult(
                        trafo_id=str(idx),
                        trafo_name=trafo_data.get("name", f"Trafo {idx}"),
                        hv_bus_id=str(trafo_data["hv_bus"]),
                        lv_bus_id=str(trafo_data["lv_bus"]),
                        p_hv_mw=row["p_hv_mw"],
                        q_hv_mvar=row["q_hv_mvar"],
                        p_lv_mw=row["p_lv_mw"],
                        q_lv_mvar=row["q_lv_mvar"],
                        p_loss_mw=row["pl_mw"],
                        q_loss_mvar=row["ql_mvar"],
                        loading_pct=row["loading_percent"],
                        tap_pos=trafo_data.get("tap_pos", 0),
                        in_service=trafo_data.get("in_service", True),
                    )
                )

        # Extract generator results
        if hasattr(network, "res_gen") and not network.res_gen.empty:
            for idx, row in network.res_gen.iterrows():
                gen_data = network.gen.loc[idx]
                generator_results.append(
                    GeneratorResult(
                        gen_id=str(idx),
                        gen_name=gen_data.get("name", f"Gen {idx}"),
                        bus_id=str(gen_data["bus"]),
                        p_mw=row["p_mw"],
                        q_mvar=row["q_mvar"],
                        vm_pu=row.get("vm_pu", 1.0),
                        at_q_limit=False,  # TODO: Check Q limits
                        in_service=gen_data.get("in_service", True),
                    )
                )

        # Calculate summary statistics
        total_gen_mw = sum(g.p_mw for g in generator_results if g.in_service)
        total_gen_mvar = sum(g.q_mvar for g in generator_results if g.in_service)

        # Add external grid contribution
        if hasattr(network, "res_ext_grid") and not network.res_ext_grid.empty:
            total_gen_mw += network.res_ext_grid["p_mw"].sum()
            total_gen_mvar += network.res_ext_grid["q_mvar"].sum()

        # Get load totals
        total_load_mw = network.load["p_mw"].sum() if not network.load.empty else 0.0
        total_load_mvar = network.load["q_mvar"].sum() if not network.load.empty else 0.0

        # Calculate losses
        total_line_losses_mw = sum(lr.p_loss_mw for lr in line_results)
        total_line_losses_mvar = sum(lr.q_loss_mvar for lr in line_results)
        total_trafo_losses_mw = sum(t.p_loss_mw for t in trafo_results)
        total_trafo_losses_mvar = sum(t.q_loss_mvar for t in trafo_results)

        # Voltage statistics
        voltages = [(b.voltage_pu, b.bus_id) for b in bus_results]
        min_v = min(voltages, key=lambda x: x[0], default=(1.0, None))
        max_v = max(voltages, key=lambda x: x[0], default=(1.0, None))

        # Check voltage violations
        voltage_violations = []
        for bus in bus_results:
            if bus.voltage_pu < 0.95:
                voltage_violations.append(f"{bus.bus_id}: {bus.voltage_pu:.4f} pu (low)")
                warnings.append(f"Low voltage at bus {bus.bus_name}: {bus.voltage_pu:.4f} pu")
            elif bus.voltage_pu > 1.05:
                voltage_violations.append(f"{bus.bus_id}: {bus.voltage_pu:.4f} pu (high)")
                warnings.append(f"High voltage at bus {bus.bus_name}: {bus.voltage_pu:.4f} pu")

        # Loading statistics and violations
        line_loadings = [(lr.loading_pct, lr.line_id, lr.line_name) for lr in line_results]
        max_line = max(line_loadings, key=lambda x: x[0], default=(0.0, None, None))

        overloaded_lines = []
        for line in line_results:
            if line.loading_pct > 100:
                overloaded_lines.append(f"{line.line_id}: {line.loading_pct:.1f}%")
                warnings.append(f"Overloaded line {line.line_name}: {line.loading_pct:.1f}%")

        trafo_loadings = [(t.loading_pct, t.trafo_id, t.trafo_name) for t in trafo_results]
        max_trafo = max(trafo_loadings, key=lambda x: x[0], default=(0.0, None, None))

        overloaded_trafos = []
        for trafo in trafo_results:
            if trafo.loading_pct > 100:
                overloaded_trafos.append(f"{trafo.trafo_id}: {trafo.loading_pct:.1f}%")
                warnings.append(
                    f"Overloaded transformer {trafo.trafo_name}: {trafo.loading_pct:.1f}%"
                )

        return PowerFlowResult(
            calculation_id=calc_id,
            timestamp=datetime.now(),
            converged=network.converged,
            convergence_status=(
                ConvergenceStatus.CONVERGED
                if network.converged
                else ConvergenceStatus.NOT_CONVERGED
            ),
            iterations=0,
            mismatch_mva=0.0,
            computation_time_ms=0.0,
            bus_results=bus_results,
            line_results=line_results,
            trafo_results=trafo_results,
            generator_results=generator_results,
            total_generation_mw=total_gen_mw,
            total_generation_mvar=total_gen_mvar,
            total_load_mw=total_load_mw,
            total_load_mvar=total_load_mvar,
            total_losses_mw=total_line_losses_mw + total_trafo_losses_mw,
            total_losses_mvar=total_line_losses_mvar + total_trafo_losses_mvar,
            min_voltage_pu=min_v[0],
            max_voltage_pu=max_v[0],
            min_voltage_bus_id=min_v[1],
            max_voltage_bus_id=max_v[1],
            max_line_loading_pct=max_line[0],
            max_loading_line_id=max_line[1],
            max_trafo_loading_pct=max_trafo[0],
            max_loading_trafo_id=max_trafo[1],
            voltage_violations=voltage_violations,
            overloaded_lines=overloaded_lines,
            overloaded_trafos=overloaded_trafos,
            warnings=warnings,
        )

    def _calculate_mock(
        self,
        network: Any,
        config: PowerFlowConfig,
        calc_id: str,
        start_time: float,
    ) -> PowerFlowResult:
        """Execute mock power flow calculation for testing."""
        import random

        # Simulate calculation time
        time.sleep(0.02 * random.uniform(0.5, 1.5))

        converged = random.random() > 0.05  # 95% success rate
        iterations = random.randint(3, 15) if converged else config.max_iterations

        # Generate mock results
        bus_results = self._generate_mock_bus_results(network, converged)
        line_results = self._generate_mock_line_results(network, converged)
        generator_results = self._generate_mock_generator_results(network, converged)

        computation_time_ms = (time.time() - start_time) * 1000

        return PowerFlowResult(
            calculation_id=calc_id,
            timestamp=datetime.now(),
            converged=converged,
            convergence_status=(
                ConvergenceStatus.CONVERGED if converged else ConvergenceStatus.MAX_ITERATIONS
            ),
            iterations=iterations,
            mismatch_mva=random.uniform(1e-9, config.tolerance_mva) if converged else 0.01,
            computation_time_ms=computation_time_ms,
            bus_results=bus_results,
            line_results=line_results,
            generator_results=generator_results,
            total_generation_mw=sum(g.p_mw for g in generator_results),
            total_generation_mvar=sum(g.q_mvar for g in generator_results),
            total_load_mw=200.0,
            total_load_mvar=80.0,
            total_losses_mw=sum(lr.p_loss_mw for lr in line_results),
            total_losses_mvar=sum(lr.q_loss_mvar for lr in line_results),
            min_voltage_pu=0.97,
            max_voltage_pu=1.03,
            min_voltage_bus_id="bus_3",
            max_voltage_bus_id="bus_1",
        )

    def _generate_mock_bus_results(self, network: Any, converged: bool) -> list[BusResult]:
        """Generate mock bus results."""
        import random

        results = []
        for i in range(5):
            bus_type = "slack" if i == 0 else ("pv" if i == 1 else "pq")
            voltage_pu = random.uniform(0.97, 1.03) if converged else random.uniform(0.9, 1.1)
            results.append(
                BusResult(
                    bus_id=f"bus_{i+1}",
                    bus_name=f"Bus {i+1}",
                    bus_type=bus_type,
                    voltage_pu=voltage_pu,
                    voltage_angle_deg=random.uniform(-15, 15) if i > 0 else 0.0,
                    voltage_kv=voltage_pu * 110.0,
                    p_mw=random.uniform(-50, 50),
                    q_mvar=random.uniform(-20, 20),
                    p_load_mw=random.uniform(10, 50) if bus_type == "pq" else 0.0,
                    q_load_mvar=random.uniform(5, 20) if bus_type == "pq" else 0.0,
                    base_kv=110.0,
                )
            )
        return results

    def _generate_mock_line_results(self, network: Any, converged: bool) -> list[LineResult]:
        """Generate mock line results."""
        import random

        results = []
        lines = [
            ("1", "bus_1", "bus_2"),
            ("2", "bus_2", "bus_3"),
            ("3", "bus_2", "bus_4"),
            ("4", "bus_3", "bus_5"),
            ("5", "bus_4", "bus_5"),
        ]
        for line_id, from_bus, to_bus in lines:
            p_flow = random.uniform(-50, 80)
            results.append(
                LineResult(
                    line_id=f"line_{line_id}",
                    line_name=f"Line {from_bus[-1]}-{to_bus[-1]}",
                    from_bus_id=from_bus,
                    to_bus_id=to_bus,
                    p_from_mw=p_flow,
                    q_from_mvar=p_flow * random.uniform(0.1, 0.3),
                    p_to_mw=-p_flow * 0.98,
                    q_to_mvar=-p_flow * 0.1,
                    p_loss_mw=abs(p_flow) * random.uniform(0.01, 0.03),
                    q_loss_mvar=abs(p_flow) * random.uniform(0.01, 0.02),
                    loading_pct=random.uniform(20, 80),
                    current_ka=random.uniform(0.1, 0.5),
                    in_service=True,
                )
            )
        return results

    def _generate_mock_generator_results(
        self, network: Any, converged: bool
    ) -> list[GeneratorResult]:
        """Generate mock generator results."""
        import random

        return [
            GeneratorResult(
                gen_id="gen_1",
                gen_name="Slack Gen",
                bus_id="bus_1",
                p_mw=random.uniform(100, 200),
                q_mvar=random.uniform(-50, 50),
                vm_pu=1.0,
                at_q_limit=False,
                in_service=True,
            ),
            GeneratorResult(
                gen_id="gen_2",
                gen_name="Gen 2",
                bus_id="bus_2",
                p_mw=random.uniform(50, 100),
                q_mvar=random.uniform(-30, 30),
                vm_pu=1.02,
                at_q_limit=False,
                in_service=True,
            ),
        ]

    def run_contingency_analysis(
        self,
        network: Any,
        config: PowerFlowConfig | None = None,
        elements: list[tuple[str, str]] | None = None,
    ) -> ContingencyResult:
        """
        Run N-1 contingency analysis.

        Args:
            network: PandaPower network object
            config: Optional configuration override
            elements: Optional list of (element_type, element_id) to analyze.
                     If None, analyzes all lines and transformers.

        Returns:
            ContingencyResult with all case results
        """
        cfg = config or self.config
        start_time = time.time()
        analysis_id = f"n1_{uuid4().hex[:12]}"

        if self.use_mock:
            return self._contingency_mock(network, cfg, analysis_id, start_time)

        return self._contingency_real(network, cfg, analysis_id, elements, start_time)

    def _contingency_real(
        self,
        network: Any,
        config: PowerFlowConfig,
        analysis_id: str,
        elements: list[tuple[str, str]] | None,
        start_time: float,
    ) -> ContingencyResult:
        """Execute real N-1 contingency analysis."""
        cases = []

        # Build element list if not provided
        if elements is None:
            elements = []
            # Add all lines
            for idx in network.line.index:
                if network.line.at[idx, "in_service"]:
                    elements.append(("line", str(idx)))
            # Add all transformers
            for idx in network.trafo.index:
                if network.trafo.at[idx, "in_service"]:
                    elements.append(("trafo", str(idx)))

        converged_count = 0
        secure_count = 0

        for element_type, element_id in elements:
            # Create network copy
            net_copy = copy.deepcopy(network)

            # Take element out of service
            if element_type == "line":
                idx = int(element_id)
                element_name = (
                    net_copy.line.at[idx, "name"]
                    if "name" in net_copy.line.columns
                    else f"Line {idx}"
                )
                net_copy.line.at[idx, "in_service"] = False
            elif element_type == "trafo":
                idx = int(element_id)
                element_name = (
                    net_copy.trafo.at[idx, "name"]
                    if "name" in net_copy.trafo.columns
                    else f"Trafo {idx}"
                )
                net_copy.trafo.at[idx, "in_service"] = False
            else:
                continue

            # Run power flow
            result = self.calculate(net_copy, config)

            # Build contingency case
            is_secure = (
                result.converged
                and len(result.voltage_violations) == 0
                and len(result.overloaded_lines) == 0
                and len(result.overloaded_trafos) == 0
            )

            # Calculate severity score
            severity = 0.0
            if not result.converged:
                severity = 100.0
            else:
                # Voltage violation severity
                severity += len(result.voltage_violations) * 10.0
                # Overload severity
                severity += len(result.overloaded_lines) * 15.0
                severity += len(result.overloaded_trafos) * 20.0

            case = ContingencyCase(
                contingency_id=f"{element_type}_{element_id}",
                element_type=element_type,
                element_id=element_id,
                element_name=element_name,
                converged=result.converged,
                voltage_violations=result.voltage_violations,
                overloaded_lines=result.overloaded_lines,
                overloaded_trafos=result.overloaded_trafos,
                is_secure=is_secure,
                severity_score=severity,
            )
            cases.append(case)

            if result.converged:
                converged_count += 1
            if is_secure:
                secure_count += 1

        computation_time_ms = (time.time() - start_time) * 1000

        return ContingencyResult(
            analysis_id=analysis_id,
            timestamp=datetime.now(),
            total_cases=len(cases),
            converged_cases=converged_count,
            failed_cases=len(cases) - converged_count,
            secure_cases=secure_count,
            insecure_cases=len(cases) - secure_count,
            cases=cases,
            computation_time_ms=computation_time_ms,
        )

    def _contingency_mock(
        self,
        network: Any,
        config: PowerFlowConfig,
        analysis_id: str,
        start_time: float,
    ) -> ContingencyResult:
        """Execute mock contingency analysis."""
        import random

        cases = []
        num_cases = 10

        for i in range(num_cases):
            element_type = "line" if i < 7 else "trafo"
            converged = random.random() > 0.1
            is_secure = converged and random.random() > 0.2

            cases.append(
                ContingencyCase(
                    contingency_id=f"{element_type}_{i+1}",
                    element_type=element_type,
                    element_id=str(i + 1),
                    element_name=f"{element_type.capitalize()} {i+1}",
                    converged=converged,
                    voltage_violations=[] if is_secure else [f"bus_{random.randint(1,5)}"],
                    overloaded_lines=[] if is_secure else [f"line_{random.randint(1,5)}"],
                    is_secure=is_secure,
                    severity_score=0.0 if is_secure else random.uniform(10, 50),
                )
            )

        converged_count = sum(1 for c in cases if c.converged)
        secure_count = sum(1 for c in cases if c.is_secure)
        computation_time_ms = (time.time() - start_time) * 1000

        return ContingencyResult(
            analysis_id=analysis_id,
            timestamp=datetime.now(),
            total_cases=num_cases,
            converged_cases=converged_count,
            failed_cases=num_cases - converged_count,
            secure_cases=secure_count,
            insecure_cases=num_cases - secure_count,
            cases=cases,
            computation_time_ms=computation_time_ms,
        )

    @property
    def calculation_count(self) -> int:
        """Return total number of calculations performed."""
        return self._calculation_count

    @staticmethod
    def is_available() -> bool:
        """Check if real PandaPower calculations are available."""
        return PANDAPOWER_AVAILABLE
