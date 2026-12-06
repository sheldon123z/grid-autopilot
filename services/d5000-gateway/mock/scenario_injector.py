import asyncio
import logging
import os
import sys
from collections.abc import Callable
from dataclasses import dataclass
from enum import Enum, StrEnum
from typing import List, Optional

sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))
from domain.models import Alarm, AlarmSeverity, AlarmType

logger = logging.getLogger(__name__)


class FaultType(StrEnum):
    LINE_TRIP = "line_trip"
    TRANSFORMER_FAULT = "transformer_fault"
    BUS_VOLTAGE_LOSS = "bus_voltage_loss"
    LOAD_SURGE = "load_surge"
    RENEWABLE_FLUCTUATION = "renewable_fluctuation"
    RESTORE_NORMAL = "restore_normal"


@dataclass
class ScenarioConfig:
    fault_type: FaultType
    target_element: str = "line:0"
    magnitude: float = 1.0
    duration_s: int | None = None


PRESET_SCENARIOS = {
    "n1_line_trip": ScenarioConfig(FaultType.LINE_TRIP, "line:5"),
    "transformer_fault": ScenarioConfig(FaultType.TRANSFORMER_FAULT, "trafo:0"),
    "load_surge": ScenarioConfig(FaultType.LOAD_SURGE, "bus:all", magnitude=1.3),
    "renewable_cliff": ScenarioConfig(FaultType.RENEWABLE_FLUCTUATION, "sgen:all", magnitude=0.7),
}


class ScenarioInjector:
    def __init__(self, net, alarm_callback: Callable | None = None):
        self.net = net
        self._alarm_callback = alarm_callback
        self._net_backups = {}

    async def inject(self, config: ScenarioConfig) -> dict:
        affected = []

        if config.fault_type == FaultType.LINE_TRIP:
            idx = self._parse_idx(config.target_element, "line")
            if idx is not None and idx in self.net.line.index:
                self._backup_line(idx)
                self.net.line.at[idx, "in_service"] = False
                affected.append(f"line:{idx}")
                await self._emit_alarm(
                    Alarm(
                        alarm_type=AlarmType.LINE_TRIP,
                        severity=AlarmSeverity.CRITICAL,
                        device_id=f"LINE_{idx:03d}",
                        device_name=str(self.net.line.at[idx, "name"] or f"Line_{idx}"),
                        message=f"线路{idx}跳闸，保护动作",
                    )
                )

        elif config.fault_type == FaultType.TRANSFORMER_FAULT:
            idx = self._parse_idx(config.target_element, "trafo")
            if idx is not None and idx in self.net.trafo.index:
                self.net.trafo.at[idx, "in_service"] = False
                affected.append(f"trafo:{idx}")
                await self._emit_alarm(
                    Alarm(
                        alarm_type=AlarmType.TRANSFORMER_TRIP,
                        severity=AlarmSeverity.CRITICAL,
                        device_id=f"TRAFO_{idx:03d}",
                        device_name=str(self.net.trafo.at[idx, "name"] or f"Trafo_{idx}"),
                        message=f"变压器{idx}差动保护动作，跳闸",
                    )
                )

        elif config.fault_type == FaultType.LOAD_SURGE:
            factor = config.magnitude
            if len(self.net.load) > 0:
                base_col = self.net.load.get("p_mw_base", self.net.load["p_mw"])
                self.net.load["p_mw"] = base_col * factor
                await self._emit_alarm(
                    Alarm(
                        alarm_type=AlarmType.OVERLOAD,
                        severity=AlarmSeverity.WARNING,
                        device_id="SYSTEM_LOAD",
                        message=f"系统负荷骤增至额定的{factor*100:.0f}%",
                    )
                )

        elif config.fault_type == FaultType.RENEWABLE_FLUCTUATION:
            if len(self.net.sgen) > 0:
                drop_factor = 1.0 - config.magnitude
                self.net.sgen["p_mw"] = self.net.sgen["p_mw"] * drop_factor
                await self._emit_alarm(
                    Alarm(
                        alarm_type=AlarmType.RENEWABLE_OUTPUT_DROP,
                        severity=AlarmSeverity.WARNING,
                        device_id="SGEN_ALL",
                        message=f"新能源出力骤降{config.magnitude*100:.0f}%",
                    )
                )

        elif config.fault_type == FaultType.RESTORE_NORMAL:
            await self.restore_normal()
            return {"injected": "restore_normal", "affected_elements": ["all"]}

        if config.duration_s:
            asyncio.create_task(self._auto_restore(config.duration_s))

        logger.info(f"Scenario injected: {config.fault_type.value}, affected: {affected}")
        return {"injected": config.fault_type.value, "affected_elements": affected}

    async def restore_normal(self):
        self.net.line["in_service"] = True
        self.net.trafo["in_service"] = True
        if "p_mw_base" in self.net.load.columns:
            self.net.load["p_mw"] = self.net.load["p_mw_base"].copy()
        logger.info("Network restored to normal operation")

    async def _emit_alarm(self, alarm: Alarm):
        if self._alarm_callback:
            result = self._alarm_callback(alarm)
            if asyncio.iscoroutine(result):
                await result

    def _parse_idx(self, target: str, element_type: str) -> int | None:
        try:
            parts = target.split(":")
            if len(parts) == 2 and parts[0] == element_type:
                return int(parts[1])
        except (ValueError, IndexError):
            pass
        return None

    def _backup_line(self, idx: int):
        self._net_backups[f"line:{idx}"] = {"in_service": self.net.line.at[idx, "in_service"]}

    async def _auto_restore(self, delay_s: int):
        await asyncio.sleep(delay_s)
        await self.restore_normal()
