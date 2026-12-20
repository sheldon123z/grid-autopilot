import os
import sys
from dataclasses import dataclass

import pandapower.networks as pn

sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))
from domain.models import (
    Busbar,
    BusbarStatus,
    Line,
    Substation,
    Switch,
    SwitchPosition,
    TopologySnapshot,
)


def build_network(network_size: str = "case118"):
    builders = {
        "case14": pn.case14,
        "case33bw": pn.case33bw,
        "case118": pn.case118,
        "case300": pn.case300,
    }
    if network_size not in builders:
        raise ValueError(f"Unknown network size: {network_size}. Valid: {list(builders)}")
    net = builders[network_size]()
    if len(net.load) > 0:
        net.load["p_mw_base"] = net.load["p_mw"].copy()
        net.load["q_mvar_base"] = net.load["q_mvar"].copy()
    return net


@dataclass
class NetworkMeta:
    network_name: str
    bus_count: int
    line_count: int
    trafo_count: int
    load_count: int
    gen_count: int
    switch_count: int

    @classmethod
    def from_pandapower(cls, net, network_name: str) -> "NetworkMeta":
        return cls(
            network_name=network_name,
            bus_count=len(net.bus),
            line_count=len(net.line),
            trafo_count=len(net.trafo),
            load_count=len(net.load),
            gen_count=len(net.gen) + len(net.sgen),
            switch_count=len(net.switch),
        )


def extract_topology_snapshot(net, source_mode: str = "mock") -> TopologySnapshot:
    substations = []
    for bus_idx in net.bus.index:
        bus = net.bus.loc[bus_idx]
        vn_kv = bus.get("vn_kv", 0.0)
        raw_name = bus.get("name", None)
        name = str(raw_name) if raw_name is not None and raw_name != "" else f"Bus_{bus_idx}"

        switches = []
        if len(net.switch) > 0:
            sw_mask = (net.switch.bus == bus_idx) | (net.switch.element == bus_idx)
            for sw_idx in net.switch[sw_mask].index:
                sw = net.switch.loc[sw_idx]
                closed = bool(sw.get("closed", True))
                switches.append(
                    Switch(
                        id=f"SW_{bus_idx}_{sw_idx}",
                        name=f"{sw_idx}号开关",
                        position=SwitchPosition.CLOSED if closed else SwitchPosition.OPEN,
                    )
                )

        busbars = [
            Busbar(
                id=f"BUS_{bus_idx}_A",
                name=f"{name} I母",
                voltage_level=f"{vn_kv:.0f}kV",
                status=(
                    BusbarStatus.ENERGIZED
                    if bus.get("in_service", True)
                    else BusbarStatus.DE_ENERGIZED
                ),
            )
        ]

        substations.append(
            Substation(
                id=f"SUB{bus_idx:03d}",
                name=name,
                voltage_levels=[f"{vn_kv:.0f}kV"],
                switches=switches,
                busbars=busbars,
            )
        )

    lines = []
    for line_idx in net.line.index:
        line = net.line.loc[line_idx]
        from_bus = int(line.from_bus)
        to_bus = int(line.to_bus)
        raw_line_name = line.get("name", None)
        line_name = (
            str(raw_line_name)
            if raw_line_name is not None and raw_line_name != ""
            else f"Line_{line_idx}"
        )
        lines.append(
            Line(
                id=f"LINE_{from_bus:03d}_{to_bus:03d}_{line_idx}",
                name=line_name,
                from_substation_id=f"SUB{from_bus:03d}",
                to_substation_id=f"SUB{to_bus:03d}",
                voltage_level=f"{net.bus.at[from_bus, 'vn_kv']:.0f}kV",
                length_km=float(line.get("length_km", 0.0)),
            )
        )

    return TopologySnapshot(
        substations=substations,
        lines=lines,
        source_mode=source_mode,
        cim_source=f"pandapower_{net.name or 'unknown'}",
    )
