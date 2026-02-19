import asyncio
import logging
from contextlib import asynccontextmanager
from datetime import datetime
import sys
import os

sys.path.insert(0, os.path.dirname(__file__))

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from config import get_settings, D5000Mode
from domain.measurement_service import MeasurementService
from domain.topology_service import TopologyService
from domain.alarm_service import AlarmService
from mock.power_flow_engine import PowerFlowEngine
from mock.network_builder import extract_topology_snapshot
from mock.scenario_injector import ScenarioInjector
from api.v1 import measurements as measurements_router
from api.v1 import topology as topology_router
from api.v1 import scenarios as scenarios_router
from api.v1 import alarms as alarms_router

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

measurement_service: MeasurementService = None
topology_service: TopologyService = None
alarm_service: AlarmService = None
scenario_injector: ScenarioInjector = None
_engine: PowerFlowEngine = None
_calc_task = None


@asynccontextmanager
async def lifespan(app: FastAPI):
    global measurement_service, topology_service, alarm_service, scenario_injector, _engine, _calc_task
    settings = get_settings()
    logger.info(f"Starting d5000-gateway in {settings.D5000_MODE.value.upper()} mode")

    measurement_service = MeasurementService()
    topology_service = TopologyService()
    alarm_service = AlarmService()

    if settings.D5000_MODE == D5000Mode.MOCK:
        _engine = PowerFlowEngine(network_size=settings.PANDAPOWER_NETWORK_SIZE)

        snapshot = extract_topology_snapshot(_engine.net, source_mode="mock")
        topology_service.update(snapshot)
        logger.info(
            f"Topology initialized: {len(snapshot.substations)} substations, "
            f"{len(snapshot.lines)} lines"
        )

        initial_result = _engine.run_once()
        measurements = _engine.extract_measurements(initial_result)
        measurement_service.update(measurements)
        logger.info(f"Initial measurements: {len(measurements)} points loaded")

        scenario_injector = ScenarioInjector(
            net=_engine.net,
            alarm_callback=lambda alarm: alarm_service.push(alarm),
        )
        logger.info("ScenarioInjector initialized")

        async def on_result(result):
            ms = _engine.extract_measurements(result)
            measurement_service.update(ms)

        _engine.on_result = on_result
        _calc_task = asyncio.create_task(
            _engine.run_continuous(interval_s=settings.CALC_INTERVAL_SECONDS)
        )
        logger.info(
            f"Continuous calculation started, interval={settings.CALC_INTERVAL_SECONDS}s"
        )
    else:
        logger.warning("REAL mode: IEC 104 / CIM adapter not yet implemented")

    yield

    if _calc_task is not None:
        _calc_task.cancel()
        logger.info("Calculation task stopped")


def create_app() -> FastAPI:
    settings = get_settings()
    app = FastAPI(
        title="D5000 Gateway",
        description="D5000电力调度系统适配器（反腐层）——提供统一的业务API",
        version=settings.VERSION,
        lifespan=lifespan,
    )
    app.add_middleware(
        CORSMiddleware,
        allow_origins=["*"],
        allow_methods=["*"],
        allow_headers=["*"],
    )

    @app.get("/health", tags=["健康检查"])
    async def health():
        return {
            "status": "healthy",
            "service": settings.SERVICE_NAME,
            "version": settings.VERSION,
            "d5000_mode": settings.D5000_MODE.value,
            "timestamp": datetime.utcnow().isoformat(),
            "measurements_count": (
                len(measurement_service._cache) if measurement_service else 0
            ),
        }

    app.include_router(measurements_router.router, prefix="/api/v1")
    app.include_router(topology_router.router, prefix="/api/v1")
    app.include_router(scenarios_router.router, prefix="/api/v1")
    app.include_router(alarms_router.router, prefix="/api/v1")
    return app


app = create_app()

if __name__ == "__main__":
    import uvicorn

    # 使用字符串引用避免 __main__ vs main 模块名冲突导致全局变量丢失
    uvicorn.run("main:app", host="0.0.0.0", port=get_settings().PORT)
