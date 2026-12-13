import asyncio
import logging
import os
import sys
import time
from collections.abc import Callable
from dataclasses import dataclass
from datetime import datetime
from typing import Dict, List, Optional

sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))

import pandapower as pp
from domain.models import Measurement, MeasurementType, QualityCode
from mock.network_builder import build_network

logger = logging.getLogger(__name__)


@dataclass
class PowerFlowResult:
    converged: bool
    elapsed_ms: float
    timestamp: datetime
    bus_voltages: dict[int, float]
    bus_angles: dict[int, float]
    line_loading: dict[int, float]
    line_p_from_mw: dict[int, float]
    trafo_loading: dict[int, float]


class PowerFlowEngine:
    def __init__(self, network_size: str = "case118"):
        self.network_size = network_size
        self.net = build_network(network_size)
        self._last_converged = False
        self._last_result: PowerFlowResult | None = None
        self.on_result: Callable | None = None
        from mock.load_variation import LoadVariationModel

        self._load_model = LoadVariationModel()
        logger.info(
            f"PowerFlowEngine initialized: {network_size}, "
            f"{len(self.net.bus)} buses, {len(self.net.line)} lines"
        )

    def run_once(self) -> PowerFlowResult:
        t_start = time.perf_counter()
        try:
            pp.runpp(
                self.net,
                algorithm="nr",
                init="results" if self._last_converged else "flat",
                max_iteration=10,
                tolerance_mva=1e-6,
                check_connectivity=False,
                numba=False,
            )
            self._last_converged = True
            elapsed_ms = (time.perf_counter() - t_start) * 1000
            result = PowerFlowResult(
                converged=True,
                elapsed_ms=round(elapsed_ms, 2),
                timestamp=datetime.utcnow(),
                bus_voltages=self.net.res_bus.vm_pu.to_dict(),
                bus_angles=self.net.res_bus.va_degree.to_dict(),
                line_loading=self.net.res_line.loading_percent.to_dict(),
                line_p_from_mw=self.net.res_line.p_from_mw.to_dict(),
                trafo_loading=(
                    self.net.res_trafo.loading_percent.to_dict()
                    if len(self.net.res_trafo) > 0
                    else {}
                ),
            )
            self._last_result = result
            return result
        except pp.powerflow.LoadflowNotConverged:
            self._last_converged = False
            logger.warning("Power flow did not converge")
            if self._last_result:
                return PowerFlowResult(
                    converged=False,
                    elapsed_ms=(time.perf_counter() - t_start) * 1000,
                    timestamp=datetime.utcnow(),
                    bus_voltages=self._last_result.bus_voltages,
                    bus_angles=self._last_result.bus_angles,
                    line_loading=self._last_result.line_loading,
                    line_p_from_mw=self._last_result.line_p_from_mw,
                    trafo_loading=self._last_result.trafo_loading,
                )
            return PowerFlowResult(
                converged=False,
                elapsed_ms=0,
                timestamp=datetime.utcnow(),
                bus_voltages={},
                bus_angles={},
                line_loading={},
                line_p_from_mw={},
                trafo_loading={},
            )

    def extract_measurements(self, result: PowerFlowResult) -> list[Measurement]:
        measurements = []
        ioa_base = 10000

        for bus_idx, vm_pu in result.bus_voltages.items():
            vn_kv = float(self.net.bus.at[bus_idx, "vn_kv"])
            voltage_kv = vm_pu * vn_kv
            raw_name = self.net.bus.at[bus_idx, "name"]
            bus_name = (
                str(raw_name) if raw_name is not None and raw_name != "" else f"Bus_{bus_idx}"
            )
            measurements.append(
                Measurement(
                    device_id=f"SUB{bus_idx:03d}_VOLTAGE",
                    device_name=f"{bus_name} 母线电压",
                    measurement_type=MeasurementType.VOLTAGE,
                    value=round(voltage_kv, 3),
                    unit="kV",
                    quality=QualityCode.GOOD if result.converged else QualityCode.QUESTIONABLE,
                    timestamp=result.timestamp,
                    ioa=ioa_base + bus_idx * 10 + 1,
                )
            )

        for line_idx, p_mw in result.line_p_from_mw.items():
            raw_name = self.net.line.at[line_idx, "name"]
            line_name = (
                str(raw_name) if raw_name is not None and raw_name != "" else f"Line_{line_idx}"
            )
            measurements.append(
                Measurement(
                    device_id=f"LINE{line_idx:03d}_ACTIVE_POWER",
                    device_name=f"{line_name} 有功功率",
                    measurement_type=MeasurementType.ACTIVE_POWER,
                    value=round(p_mw, 3),
                    unit="MW",
                    quality=QualityCode.GOOD if result.converged else QualityCode.QUESTIONABLE,
                    timestamp=result.timestamp,
                    ioa=ioa_base + 1000 + line_idx * 5 + 1,
                )
            )

        if len(self.net.switch) > 0:
            for sw_idx in self.net.switch.index:
                closed = bool(self.net.switch.at[sw_idx, "closed"])
                bus_id = int(self.net.switch.at[sw_idx, "bus"])
                measurements.append(
                    Measurement(
                        device_id=f"SW_{bus_id}_{sw_idx:03d}_POSITION",
                        device_name=f"{sw_idx}号开关状态",
                        measurement_type=MeasurementType.SWITCH_POSITION,
                        value=1.0 if closed else 0.0,
                        unit="",
                        quality=QualityCode.GOOD,
                        timestamp=result.timestamp,
                        ioa=ioa_base + 2000 + sw_idx * 2 + 1,
                    )
                )

        return measurements

    async def run_continuous(self, interval_s: float = 2.0):
        logger.info(f"Starting continuous power flow calculation, interval={interval_s}s")
        while True:
            loop_start = asyncio.get_event_loop().time()
            self._load_model.apply_to_network(self.net)
            result = self.run_once()
            if self.on_result:
                await self.on_result(result)
            elapsed = asyncio.get_event_loop().time() - loop_start
            sleep_time = max(0.0, interval_s - elapsed)
            await asyncio.sleep(sleep_time)
