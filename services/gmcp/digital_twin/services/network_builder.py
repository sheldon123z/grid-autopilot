"""
Network model builder for PandaPower.

Converts digital twin state representation to PandaPower network model
for power flow calculation and simulation.
"""

import logging
from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum, StrEnum
from typing import Any

logger = logging.getLogger(__name__)

# Lazy import of pandapower
try:
    import pandapower as pp
    import pandas as pd

    PANDAPOWER_AVAILABLE = True
except ImportError:
    PANDAPOWER_AVAILABLE = False
    pp = None
    pd = None


class BusType(StrEnum):
    """Bus type for power flow."""

    PQ = "pq"
    PV = "pv"
    SLACK = "slack"


class EquipmentType(StrEnum):
    """Equipment types in the grid."""

    BUS = "bus"
    LINE = "line"
    TRANSFORMER = "transformer"
    GENERATOR = "generator"
    LOAD = "load"
    SHUNT = "shunt"
    EXTERNAL_GRID = "ext_grid"
    SWITCH = "switch"
    STORAGE = "storage"


@dataclass
class BusData:
    """Bus (node) data for network building."""

    bus_id: str
    name: str = ""
    vn_kv: float = 110.0  # Nominal voltage in kV
    bus_type: BusType = BusType.PQ
    geodata: tuple[float, float] | None = None
    zone: str | None = None
    in_service: bool = True
    min_vm_pu: float = 0.95
    max_vm_pu: float = 1.05


@dataclass
class LineData:
    """Transmission line data."""

    line_id: str
    from_bus: str
    to_bus: str
    length_km: float = 1.0
    r_ohm_per_km: float = 0.1
    x_ohm_per_km: float = 0.4
    c_nf_per_km: float = 10.0
    max_i_ka: float = 0.5
    name: str = ""
    in_service: bool = True
    parallel: int = 1


@dataclass
class TransformerData:
    """Two-winding transformer data."""

    trafo_id: str
    hv_bus: str
    lv_bus: str
    sn_mva: float = 100.0  # Rated power
    vn_hv_kv: float = 220.0  # HV side nominal voltage
    vn_lv_kv: float = 110.0  # LV side nominal voltage
    vk_percent: float = 10.0  # Short circuit voltage
    vkr_percent: float = 0.5  # Copper losses
    pfe_kw: float = 10.0  # Iron losses
    i0_percent: float = 0.1  # No-load current
    name: str = ""
    tap_pos: int = 0
    tap_min: int = -5
    tap_max: int = 5
    tap_step_percent: float = 1.25
    in_service: bool = True


@dataclass
class GeneratorData:
    """Generator data."""

    gen_id: str
    bus: str
    p_mw: float = 0.0  # Active power setpoint
    vm_pu: float = 1.0  # Voltage setpoint
    name: str = ""
    max_p_mw: float = 100.0
    min_p_mw: float = 0.0
    max_q_mvar: float = 50.0
    min_q_mvar: float = -50.0
    in_service: bool = True
    controllable: bool = True
    slack: bool = False


@dataclass
class LoadData:
    """Load data."""

    load_id: str
    bus: str
    p_mw: float = 0.0  # Active power
    q_mvar: float = 0.0  # Reactive power
    name: str = ""
    scaling: float = 1.0
    in_service: bool = True


@dataclass
class ShuntData:
    """Shunt capacitor/reactor data."""

    shunt_id: str
    bus: str
    q_mvar: float = 0.0  # Negative for capacitor, positive for reactor
    p_mw: float = 0.0
    name: str = ""
    in_service: bool = True


@dataclass
class ExternalGridData:
    """External grid (slack bus) data."""

    ext_grid_id: str
    bus: str
    vm_pu: float = 1.0  # Voltage magnitude
    va_degree: float = 0.0  # Voltage angle
    name: str = ""
    max_p_mw: float = 1000.0
    min_p_mw: float = -1000.0
    max_q_mvar: float = 1000.0
    min_q_mvar: float = -1000.0
    in_service: bool = True


@dataclass
class SwitchData:
    """Switch data."""

    switch_id: str
    bus: str
    element: str  # Connected element ID
    element_type: str  # "line", "trafo", etc.
    closed: bool = True
    name: str = ""
    switch_type: str = "CB"  # CB, LBS, DS


@dataclass
class NetworkState:
    """Complete network state representation."""

    network_id: str
    name: str = ""
    timestamp: datetime = field(default_factory=datetime.now)

    # Equipment data
    buses: list[BusData] = field(default_factory=list)
    lines: list[LineData] = field(default_factory=list)
    transformers: list[TransformerData] = field(default_factory=list)
    generators: list[GeneratorData] = field(default_factory=list)
    loads: list[LoadData] = field(default_factory=list)
    shunts: list[ShuntData] = field(default_factory=list)
    external_grids: list[ExternalGridData] = field(default_factory=list)
    switches: list[SwitchData] = field(default_factory=list)

    def add_bus(self, bus: BusData) -> "NetworkState":
        """Add a bus to the network."""
        self.buses.append(bus)
        return self

    def add_line(self, line: LineData) -> "NetworkState":
        """Add a line to the network."""
        self.lines.append(line)
        return self

    def add_transformer(self, trafo: TransformerData) -> "NetworkState":
        """Add a transformer to the network."""
        self.transformers.append(trafo)
        return self

    def add_generator(self, gen: GeneratorData) -> "NetworkState":
        """Add a generator to the network."""
        self.generators.append(gen)
        return self

    def add_load(self, load: LoadData) -> "NetworkState":
        """Add a load to the network."""
        self.loads.append(load)
        return self

    def add_external_grid(self, ext_grid: ExternalGridData) -> "NetworkState":
        """Add an external grid connection."""
        self.external_grids.append(ext_grid)
        return self

    def get_bus_by_id(self, bus_id: str) -> BusData | None:
        """Get bus by ID."""
        for bus in self.buses:
            if bus.bus_id == bus_id:
                return bus
        return None


class NetworkBuilder:
    """
    Builds PandaPower network from NetworkState.

    Handles conversion between digital twin state representation
    and PandaPower network model for power flow calculation.
    """

    def __init__(self, use_mock: bool = False):
        """
        Initialize the network builder.

        Args:
            use_mock: If True, use mock network building (for testing)
        """
        self.use_mock = use_mock or not PANDAPOWER_AVAILABLE
        self._bus_id_map: dict[str, int] = {}  # Maps bus_id string to pp index

        if self.use_mock:
            logger.warning(
                "PandaPower not available or mock mode enabled. "
                "Network building will return mock objects."
            )

    def build(self, state: NetworkState) -> Any:
        """
        Build PandaPower network from NetworkState.

        Args:
            state: Network state to convert

        Returns:
            PandaPower network object (or mock dict in mock mode)
        """
        if self.use_mock:
            return self._build_mock(state)

        return self._build_real(state)

    def _build_real(self, state: NetworkState) -> Any:
        """Build real PandaPower network."""
        net = pp.create_empty_network(name=state.name)
        self._bus_id_map.clear()

        # Create buses
        for bus in state.buses:
            idx = pp.create_bus(
                net,
                vn_kv=bus.vn_kv,
                name=bus.name or bus.bus_id,
                geodata=bus.geodata,
                zone=bus.zone,
                in_service=bus.in_service,
                min_vm_pu=bus.min_vm_pu,
                max_vm_pu=bus.max_vm_pu,
            )
            self._bus_id_map[bus.bus_id] = idx

        # Create external grids (slack buses)
        for ext_grid in state.external_grids:
            bus_idx = self._get_bus_index(ext_grid.bus)
            if bus_idx is None:
                logger.warning(f"Bus {ext_grid.bus} not found for ext_grid {ext_grid.ext_grid_id}")
                continue

            pp.create_ext_grid(
                net,
                bus=bus_idx,
                vm_pu=ext_grid.vm_pu,
                va_degree=ext_grid.va_degree,
                name=ext_grid.name or ext_grid.ext_grid_id,
                max_p_mw=ext_grid.max_p_mw,
                min_p_mw=ext_grid.min_p_mw,
                max_q_mvar=ext_grid.max_q_mvar,
                min_q_mvar=ext_grid.min_q_mvar,
                in_service=ext_grid.in_service,
            )

        # Create generators
        for gen in state.generators:
            bus_idx = self._get_bus_index(gen.bus)
            if bus_idx is None:
                logger.warning(f"Bus {gen.bus} not found for generator {gen.gen_id}")
                continue

            pp.create_gen(
                net,
                bus=bus_idx,
                p_mw=gen.p_mw,
                vm_pu=gen.vm_pu,
                name=gen.name or gen.gen_id,
                max_p_mw=gen.max_p_mw,
                min_p_mw=gen.min_p_mw,
                max_q_mvar=gen.max_q_mvar,
                min_q_mvar=gen.min_q_mvar,
                in_service=gen.in_service,
                controllable=gen.controllable,
                slack=gen.slack,
            )

        # Create loads
        for load in state.loads:
            bus_idx = self._get_bus_index(load.bus)
            if bus_idx is None:
                logger.warning(f"Bus {load.bus} not found for load {load.load_id}")
                continue

            pp.create_load(
                net,
                bus=bus_idx,
                p_mw=load.p_mw,
                q_mvar=load.q_mvar,
                name=load.name or load.load_id,
                scaling=load.scaling,
                in_service=load.in_service,
            )

        # Create lines
        for line in state.lines:
            from_bus_idx = self._get_bus_index(line.from_bus)
            to_bus_idx = self._get_bus_index(line.to_bus)

            if from_bus_idx is None or to_bus_idx is None:
                logger.warning(
                    f"Bus not found for line {line.line_id}: "
                    f"from={line.from_bus}, to={line.to_bus}"
                )
                continue

            pp.create_line_from_parameters(
                net,
                from_bus=from_bus_idx,
                to_bus=to_bus_idx,
                length_km=line.length_km,
                r_ohm_per_km=line.r_ohm_per_km,
                x_ohm_per_km=line.x_ohm_per_km,
                c_nf_per_km=line.c_nf_per_km,
                max_i_ka=line.max_i_ka,
                name=line.name or line.line_id,
                in_service=line.in_service,
                parallel=line.parallel,
            )

        # Create transformers
        for trafo in state.transformers:
            hv_bus_idx = self._get_bus_index(trafo.hv_bus)
            lv_bus_idx = self._get_bus_index(trafo.lv_bus)

            if hv_bus_idx is None or lv_bus_idx is None:
                logger.warning(
                    f"Bus not found for transformer {trafo.trafo_id}: "
                    f"hv={trafo.hv_bus}, lv={trafo.lv_bus}"
                )
                continue

            pp.create_transformer_from_parameters(
                net,
                hv_bus=hv_bus_idx,
                lv_bus=lv_bus_idx,
                sn_mva=trafo.sn_mva,
                vn_hv_kv=trafo.vn_hv_kv,
                vn_lv_kv=trafo.vn_lv_kv,
                vk_percent=trafo.vk_percent,
                vkr_percent=trafo.vkr_percent,
                pfe_kw=trafo.pfe_kw,
                i0_percent=trafo.i0_percent,
                name=trafo.name or trafo.trafo_id,
                tap_pos=trafo.tap_pos,
                in_service=trafo.in_service,
            )

        # Create shunts
        for shunt in state.shunts:
            bus_idx = self._get_bus_index(shunt.bus)
            if bus_idx is None:
                logger.warning(f"Bus {shunt.bus} not found for shunt {shunt.shunt_id}")
                continue

            pp.create_shunt(
                net,
                bus=bus_idx,
                q_mvar=shunt.q_mvar,
                p_mw=shunt.p_mw,
                name=shunt.name or shunt.shunt_id,
                in_service=shunt.in_service,
            )

        logger.info(
            f"Built network '{state.name}': "
            f"{len(net.bus)} buses, {len(net.line)} lines, "
            f"{len(net.trafo)} trafos, {len(net.gen)} gens, "
            f"{len(net.load)} loads"
        )

        return net

    def _build_mock(self, state: NetworkState) -> dict[str, Any]:
        """Build mock network representation."""
        return {
            "name": state.name,
            "network_id": state.network_id,
            "bus_count": len(state.buses),
            "line_count": len(state.lines),
            "trafo_count": len(state.transformers),
            "gen_count": len(state.generators),
            "load_count": len(state.loads),
            "buses": [b.bus_id for b in state.buses],
            "lines": [line.line_id for line in state.lines],
            "converged": False,  # Mock attribute
            "_bus_id_map": {b.bus_id: i for i, b in enumerate(state.buses)},
        }

    def _get_bus_index(self, bus_id: str) -> int | None:
        """Get PandaPower bus index from bus ID."""
        return self._bus_id_map.get(bus_id)

    def apply_event(self, network: Any, event: dict[str, Any]) -> None:
        """
        Apply an event to the network.

        Args:
            network: PandaPower network
            event: Event dictionary with type and parameters
        """
        if self.use_mock:
            return self._apply_event_mock(network, event)

        event_type = event.get("event_type")
        target = event.get("target_equipment")
        params = event.get("parameters", {})

        if event_type == "fault" or event_type == "line_trip":
            self._apply_line_trip(network, target, params)
        elif event_type == "load_change":
            self._apply_load_change(network, target, params)
        elif event_type == "generation_change":
            self._apply_generation_change(network, target, params)
        elif event_type == "switch_operation":
            self._apply_switch_operation(network, target, params)
        elif event_type == "transformer_tap":
            self._apply_transformer_tap(network, target, params)
        else:
            logger.warning(f"Unknown event type: {event_type}")
        return None

    def _apply_line_trip(self, network: Any, line_id: str, params: dict[str, Any]) -> None:
        """Take a line out of service."""
        try:
            idx = int(line_id.replace("line_", ""))
            if idx in network.line.index:
                network.line.at[idx, "in_service"] = False
                logger.info(f"Line {line_id} tripped")
        except (ValueError, KeyError) as e:
            logger.error(f"Failed to trip line {line_id}: {e}")

    def _apply_load_change(self, network: Any, load_id: str, params: dict[str, Any]) -> None:
        """Modify load values."""
        try:
            idx = int(load_id.replace("load_", ""))
            if idx in network.load.index:
                if "p_mw" in params:
                    network.load.at[idx, "p_mw"] = params["p_mw"]
                if "q_mvar" in params:
                    network.load.at[idx, "q_mvar"] = params["q_mvar"]
                if "scaling" in params:
                    network.load.at[idx, "scaling"] = params["scaling"]
                logger.info(f"Load {load_id} modified: {params}")
        except (ValueError, KeyError) as e:
            logger.error(f"Failed to modify load {load_id}: {e}")

    def _apply_generation_change(self, network: Any, gen_id: str, params: dict[str, Any]) -> None:
        """Modify generator output."""
        try:
            idx = int(gen_id.replace("gen_", ""))
            if idx in network.gen.index:
                if "p_mw" in params:
                    network.gen.at[idx, "p_mw"] = params["p_mw"]
                if "vm_pu" in params:
                    network.gen.at[idx, "vm_pu"] = params["vm_pu"]
                if "in_service" in params:
                    network.gen.at[idx, "in_service"] = params["in_service"]
                logger.info(f"Generator {gen_id} modified: {params}")
        except (ValueError, KeyError) as e:
            logger.error(f"Failed to modify generator {gen_id}: {e}")

    def _apply_switch_operation(self, network: Any, switch_id: str, params: dict[str, Any]) -> None:
        """Operate a switch."""
        closed = params.get("closed", False)
        try:
            idx = int(switch_id.replace("switch_", ""))
            if idx in network.switch.index:
                network.switch.at[idx, "closed"] = closed
                logger.info(f"Switch {switch_id} {'closed' if closed else 'opened'}")
        except (ValueError, KeyError) as e:
            logger.error(f"Failed to operate switch {switch_id}: {e}")

    def _apply_transformer_tap(self, network: Any, trafo_id: str, params: dict[str, Any]) -> None:
        """Change transformer tap position."""
        try:
            idx = int(trafo_id.replace("trafo_", ""))
            if idx in network.trafo.index and "tap_pos" in params:
                network.trafo.at[idx, "tap_pos"] = params["tap_pos"]
                logger.info(f"Transformer {trafo_id} tap changed to {params['tap_pos']}")
        except (ValueError, KeyError) as e:
            logger.error(f"Failed to change transformer tap {trafo_id}: {e}")

    def _apply_event_mock(self, network: dict, event: dict[str, Any]) -> None:
        """Apply event in mock mode."""
        logger.info(
            f"Mock event applied: {event.get('event_type')} on {event.get('target_equipment')}"
        )

    @staticmethod
    def create_sample_network() -> NetworkState:
        """
        Create a sample 5-bus test network.

        Returns:
            NetworkState for a simple radial network
        """
        state = NetworkState(
            network_id="sample_5bus",
            name="Sample 5-Bus Network",
        )

        # Add buses
        state.add_bus(
            BusData(bus_id="bus_1", name="Slack Bus", vn_kv=220.0, bus_type=BusType.SLACK)
        )
        state.add_bus(BusData(bus_id="bus_2", name="Gen Bus", vn_kv=220.0, bus_type=BusType.PV))
        state.add_bus(BusData(bus_id="bus_3", name="Load Bus 1", vn_kv=110.0, bus_type=BusType.PQ))
        state.add_bus(BusData(bus_id="bus_4", name="Load Bus 2", vn_kv=110.0, bus_type=BusType.PQ))
        state.add_bus(BusData(bus_id="bus_5", name="Load Bus 3", vn_kv=110.0, bus_type=BusType.PQ))

        # Add external grid (slack)
        state.add_external_grid(
            ExternalGridData(
                ext_grid_id="ext_grid_1",
                bus="bus_1",
                vm_pu=1.0,
                va_degree=0.0,
                name="External Grid",
            )
        )

        # Add generator
        state.add_generator(
            GeneratorData(
                gen_id="gen_1",
                bus="bus_2",
                p_mw=100.0,
                vm_pu=1.02,
                name="Generator 1",
                max_p_mw=200.0,
                min_p_mw=20.0,
            )
        )

        # Add transformers (220/110 kV)
        state.add_transformer(
            TransformerData(
                trafo_id="trafo_1",
                hv_bus="bus_1",
                lv_bus="bus_3",
                sn_mva=100.0,
                vn_hv_kv=220.0,
                vn_lv_kv=110.0,
                name="Transformer 1",
            )
        )
        state.add_transformer(
            TransformerData(
                trafo_id="trafo_2",
                hv_bus="bus_2",
                lv_bus="bus_4",
                sn_mva=100.0,
                vn_hv_kv=220.0,
                vn_lv_kv=110.0,
                name="Transformer 2",
            )
        )

        # Add lines (110 kV)
        state.add_line(
            LineData(
                line_id="line_1",
                from_bus="bus_3",
                to_bus="bus_4",
                length_km=20.0,
                name="Line 3-4",
            )
        )
        state.add_line(
            LineData(
                line_id="line_2",
                from_bus="bus_3",
                to_bus="bus_5",
                length_km=30.0,
                name="Line 3-5",
            )
        )
        state.add_line(
            LineData(
                line_id="line_3",
                from_bus="bus_4",
                to_bus="bus_5",
                length_km=25.0,
                name="Line 4-5",
            )
        )

        # Add loads
        state.add_load(
            LoadData(load_id="load_1", bus="bus_3", p_mw=50.0, q_mvar=20.0, name="Load 1")
        )
        state.add_load(
            LoadData(load_id="load_2", bus="bus_4", p_mw=70.0, q_mvar=30.0, name="Load 2")
        )
        state.add_load(
            LoadData(load_id="load_3", bus="bus_5", p_mw=60.0, q_mvar=25.0, name="Load 3")
        )

        return state

    @staticmethod
    def is_available() -> bool:
        """Check if real PandaPower network building is available."""
        return PANDAPOWER_AVAILABLE
