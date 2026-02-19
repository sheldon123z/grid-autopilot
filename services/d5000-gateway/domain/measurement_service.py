from typing import Dict, List, Optional
from datetime import datetime
import sys
import os

sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))
from domain.models import Measurement, MeasurementType


class MeasurementService:
    def __init__(self):
        self._cache: Dict[str, Measurement] = {}
        self._last_updated: Optional[datetime] = None

    def update(self, measurements: List[Measurement]) -> None:
        for m in measurements:
            self._cache[m.device_id] = m
        if measurements:
            self._last_updated = measurements[-1].timestamp

    def get_latest(
        self,
        measurement_type: Optional[MeasurementType] = None,
        substation_prefix: Optional[str] = None,
        limit: int = 1000,
    ) -> List[Measurement]:
        results = list(self._cache.values())
        if measurement_type:
            results = [m for m in results if m.measurement_type == measurement_type]
        if substation_prefix:
            results = [m for m in results if m.device_id.startswith(substation_prefix)]
        return results[:limit]

    def get_by_device(self, device_id: str) -> Optional[Measurement]:
        return self._cache.get(device_id)

    @property
    def snapshot_age_ms(self) -> float:
        if self._last_updated is None:
            return -1
        return (datetime.utcnow() - self._last_updated).total_seconds() * 1000
