from typing import Optional

from domain.models import MeasurementType
from fastapi import APIRouter, Query

router = APIRouter(prefix="/measurements", tags=["量测值"])


@router.get("", summary="获取最新量测值")
async def get_measurements(
    measurement_type: MeasurementType | None = Query(None),
    limit: int = Query(default=500, le=5000),
):
    from config import get_settings
    from main import measurement_service

    measurements = measurement_service.get_latest(measurement_type=measurement_type, limit=limit)
    settings = get_settings()
    return {
        "data": [m.model_dump() for m in measurements],
        "meta": {
            "total": len(measurements),
            "source_mode": settings.D5000_MODE.value,
            "snapshot_age_ms": measurement_service.snapshot_age_ms,
        },
    }
