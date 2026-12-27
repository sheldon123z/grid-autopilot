from typing import Optional

from fastapi import APIRouter, HTTPException
from mock.scenario_injector import PRESET_SCENARIOS, FaultType, ScenarioConfig
from pydantic import BaseModel

router = APIRouter(prefix="/scenarios", tags=["场景注入（Mock专用）"])


class InjectRequest(BaseModel):
    fault_type: FaultType
    target_element: str = "line:0"
    magnitude: float = 1.0
    duration_s: int | None = None


@router.post("/inject", summary="注入故障场景")
async def inject_scenario(req: InjectRequest):
    from config import get_settings
    from main import scenario_injector

    settings = get_settings()
    if settings.D5000_MODE.value != "mock":
        raise HTTPException(403, "场景注入仅在 Mock 模式下可用")
    return await scenario_injector.inject(ScenarioConfig(**req.model_dump()))


@router.post("/preset/{preset_name}", summary="使用预置场景")
async def load_preset(preset_name: str):
    if preset_name not in PRESET_SCENARIOS:
        raise HTTPException(404, f"预置场景 '{preset_name}' 不存在")
    from main import scenario_injector

    return await scenario_injector.inject(PRESET_SCENARIOS[preset_name])


@router.get("/presets", summary="列出可用预置场景")
async def list_presets():
    return {"presets": list(PRESET_SCENARIOS.keys())}
