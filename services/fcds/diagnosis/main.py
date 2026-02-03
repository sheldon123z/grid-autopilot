"""
FCDS Fault Diagnosis Service

故障诊断服务的FastAPI应用程序。
"""

import logging
import os
import sys
from pathlib import Path
from typing import List, Optional
from datetime import datetime, timedelta
from contextlib import asynccontextmanager

from fastapi import Depends, FastAPI, HTTPException, status, Query
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field

# ==============================================================================
# Path Configuration (Backward Compatibility Shim)
# ==============================================================================
# In production (Docker), PYTHONPATH is set via environment variable.
# This shim provides backward compatibility for local development without Docker.
if not os.environ.get("PYTHONPATH"):
    _service_dir = Path(__file__).parent.resolve()
    _shared_dir = _service_dir.parents[2] / "shared"
    if str(_shared_dir) not in sys.path:
        sys.path.append(str(_shared_dir))
    if str(_service_dir) not in sys.path:
        sys.path.insert(0, str(_service_dir))
# ==============================================================================

from errors import (
    ServiceUnavailableError,
    setup_fastapi_error_handlers,
)
from health import HealthChecker
from telemetry import (
    setup_tracing,
    setup_fastapi_tracing,
    add_span_attribute,
)
from auth import (
    get_current_user_with_org,
    TokenData,
)
from auth.integration_template import setup_service_auth

from config import config
from diagnosis_engine import DiagnosisEngine, DiagnosisRequest, DiagnosisResult, DiagnosisStatus
from fault_classifier import FaultType, ElectricalFeatures, AlarmInfo
from fault_locator import MeasurementData, TopologyInfo, FaultLocation

# 配置日志
logging.basicConfig(
    level=getattr(logging, config.service.log_level),
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
)
logger = logging.getLogger(__name__)


# 全局诊断引擎实例
diagnosis_engine: Optional[DiagnosisEngine] = None
_health_checker: Optional[HealthChecker] = None


@asynccontextmanager
async def lifespan(app: FastAPI):
    """应用生命周期管理"""
    global diagnosis_engine, _health_checker

    logger.info("Starting FCDS Diagnosis Service...")

    # Initialize authentication
    setup_service_auth(
        app,
        jwt_secret_key=(
            config.jwt_secret_key
            if hasattr(config, "jwt_secret_key")
            else "dev-secret-key-change-in-production"
        ),
        service_name="fcds-diagnosis",
    )

    # Initialize distributed tracing
    setup_tracing(
        service_name="fcds-diagnosis",
        console_export=True,
        sampling_rate=1.0,  # 100% sampling in development
    )

    # 初始化诊断引擎
    diagnosis_engine = DiagnosisEngine(confidence_threshold=config.diagnosis.confidence_threshold)

    logger.info(
        f"Diagnosis engine initialized with threshold " f"{config.diagnosis.confidence_threshold}"
    )

    # Initialize health checker
    _health_checker = HealthChecker(
        service_name="fcds-diagnosis",
        version="1.0.0",
    )

    # Register health checks
    async def check_diagnosis_engine() -> tuple[bool, str]:
        """Check if diagnosis engine is initialized."""
        if diagnosis_engine is None:
            return False, "Diagnosis engine not initialized"
        return True, "Diagnosis engine ready"

    _health_checker.add_check(
        "diagnosis_engine",
        check_diagnosis_engine,
        timeout=2.0,
        required_for_readiness=True,
    )

    yield

    logger.info("Shutting down FCDS Diagnosis Service...")


# 创建FastAPI应用
app = FastAPI(
    title="FCDS Fault Diagnosis Service",
    description="故障诊断服务 - 提供故障分类、定位和神经-符号推理",
    version="1.0.0",
    lifespan=lifespan,
)


# 配置CORS - 安全性修复：从配置读取允许的 origins
if config.service.enable_cors:
    app.add_middleware(
        CORSMiddleware,
        allow_origins=config.service.cors_allowed_origins,
        allow_credentials=config.service.cors_allow_credentials,
        allow_methods=["*"],
        allow_headers=["*"],
    )

# Setup global error handlers
setup_fastapi_error_handlers(app)

# Setup FastAPI tracing
setup_fastapi_tracing(app, service_name="fcds-diagnosis")


# ============================================================================
# API Models
# ============================================================================


class DiagnoseRequestAPI(BaseModel):
    """诊断请求API模型"""

    event_id: str = Field(description="事件ID")
    electrical_features: ElectricalFeatures
    alarms: List[AlarmInfo] = Field(default_factory=list)
    measurements: List[MeasurementData] = Field(default_factory=list)
    topology: dict = Field(default_factory=dict, description="拓扑信息字典")
    historical_context: Optional[dict] = None


class LocateRequestAPI(BaseModel):
    """定位请求API模型"""

    event_id: str = Field(description="事件ID")
    fault_type: FaultType
    measurements: List[MeasurementData]
    topology: dict = Field(default_factory=dict)
    alarm_devices: List[str] = Field(default_factory=list)


class LocateResponse(BaseModel):
    """定位响应"""

    event_id: str
    locations: List[FaultLocation]
    primary_location: Optional[FaultLocation] = None
    timestamp: datetime = Field(default_factory=datetime.now)


class HistoryQuery(BaseModel):
    """历史查询参数"""

    fault_type: Optional[FaultType] = None
    location: Optional[str] = None
    start_time: Optional[datetime] = None
    end_time: Optional[datetime] = None
    limit: int = Field(default=10, ge=1, le=100)


class StatisticsResponse(BaseModel):
    """统计响应"""

    total_diagnoses: int
    fault_type_distribution: dict
    average_confidence: float
    timestamp: datetime = Field(default_factory=datetime.now)


# ============================================================================
# API Endpoints
# ============================================================================


@app.get("/health")
async def health_check() -> dict:
    """Detailed health check with all component statuses."""
    if _health_checker is None:
        raise ServiceUnavailableError("fcds-diagnosis", "Health checker not initialized")
    return _health_checker.health()


@app.get("/health/live")
async def liveness_check() -> dict:
    """Kubernetes liveness probe - is service running?"""
    if _health_checker is None:
        raise ServiceUnavailableError("fcds-diagnosis", "Health checker not initialized")
    return _health_checker.liveness()


@app.get("/health/ready")
async def readiness_check() -> dict:
    """Kubernetes readiness probe - is service ready for traffic?"""
    if _health_checker is None:
        raise ServiceUnavailableError("fcds-diagnosis", "Health checker not initialized")
    return _health_checker.readiness()


@app.post("/v1/diagnose", response_model=DiagnosisResult, status_code=status.HTTP_200_OK)
async def diagnose_fault(
    request: DiagnoseRequestAPI,
    current_user: TokenData = Depends(get_current_user_with_org),
):
    """
    诊断故障

    执行完整的故障诊断流程，包括分类、定位和推理。

    Args:
        request: 诊断请求

    Returns:
        DiagnosisResult: 诊断结果
    """
    add_span_attribute("user_id", current_user.user_id)
    add_span_attribute("organization_id", str(current_user.organization_id))

    if diagnosis_engine is None:
        raise ServiceUnavailableError("fcds-diagnosis", "Diagnosis engine not initialized")

    try:
        # 生成请求ID
        request_id = f"DIAG_{datetime.now().strftime('%Y%m%d%H%M%S')}_{request.event_id}"

        # 转换拓扑信息
        topology_dict = {}
        for device_id, topo_data in request.topology.items():
            if isinstance(topo_data, dict):
                topology_dict[device_id] = TopologyInfo(**topo_data)
            else:
                topology_dict[device_id] = topo_data

        # 构建诊断请求
        diag_request = DiagnosisRequest(
            request_id=request_id,
            event_id=request.event_id,
            electrical_features=request.electrical_features,
            alarms=request.alarms,
            measurements=request.measurements,
            topology=topology_dict,
            historical_context=request.historical_context,
        )

        # 执行诊断
        result = diagnosis_engine.diagnose(diag_request)

        if result.status == DiagnosisStatus.FAILED:
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail=result.explanation
            )

        logger.info(
            f"Diagnosis completed for event {request.event_id}: "
            f"{result.primary_fault_type.value if result.primary_fault_type else 'unknown'}"
        )

        return result

    except Exception as e:
        logger.error(f"Diagnosis failed: {str(e)}", exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail=f"Diagnosis failed: {str(e)}"
        )


@app.post("/v1/locate", response_model=LocateResponse, status_code=status.HTTP_200_OK)
async def locate_fault(
    request: LocateRequestAPI,
    current_user: TokenData = Depends(get_current_user_with_org),
):
    """
    定位故障位置

    基于故障类型和测量数据进行故障定位。

    Args:
        request: 定位请求

    Returns:
        LocateResponse: 定位结果
    """
    add_span_attribute("user_id", current_user.user_id)
    add_span_attribute("organization_id", str(current_user.organization_id))

    if diagnosis_engine is None:
        raise ServiceUnavailableError("fcds-diagnosis", "Diagnosis engine not initialized")

    try:
        # 转换拓扑信息
        topology_dict = {}
        for device_id, topo_data in request.topology.items():
            if isinstance(topo_data, dict):
                topology_dict[device_id] = TopologyInfo(**topo_data)
            else:
                topology_dict[device_id] = topo_data

        # 执行定位
        locations = diagnosis_engine.locator.locate(
            request.fault_type.value, request.measurements, topology_dict, request.alarm_devices
        )

        primary_location = locations[0] if locations else None

        logger.info(
            f"Location completed for event {request.event_id}: "
            f"{len(locations)} candidates found"
        )

        return LocateResponse(
            event_id=request.event_id, locations=locations, primary_location=primary_location
        )

    except Exception as e:
        logger.error(f"Location failed: {str(e)}", exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail=f"Location failed: {str(e)}"
        )


@app.get("/v1/history", status_code=status.HTTP_200_OK)
async def get_diagnosis_history(
    current_user: TokenData = Depends(get_current_user_with_org),
    fault_type: Optional[FaultType] = Query(None, description="故障类型"),
    location: Optional[str] = Query(None, description="位置"),
    days: int = Query(7, ge=1, le=30, description="查询天数"),
    limit: int = Query(10, ge=1, le=100, description="返回数量"),
):
    """
    获取诊断历史

    查询历史诊断记录。

    Args:
        fault_type: 故障类型过滤
        location: 位置过滤
        days: 查询最近N天的记录
        limit: 返回记录数量限制

    Returns:
        历史诊断记录列表
    """
    add_span_attribute("user_id", current_user.user_id)
    add_span_attribute("organization_id", str(current_user.organization_id))

    if diagnosis_engine is None:
        raise ServiceUnavailableError("fcds-diagnosis", "Diagnosis engine not initialized")

    try:
        # 获取历史记录
        if fault_type:
            history = diagnosis_engine.get_similar_historical_cases(
                fault_type=fault_type, location=location, limit=limit
            )
        else:
            # 获取所有历史记录
            history = diagnosis_engine.history

            # 过滤时间范围
            cutoff_time = datetime.now() - timedelta(days=days)
            history = [h for h in history if h.timestamp >= cutoff_time]

            # 位置过滤
            if location:
                history = [h for h in history if h.location == location]

            # 排序和限制
            history = sorted(history, key=lambda x: x.timestamp, reverse=True)
            history = history[:limit]

        logger.info(f"Retrieved {len(history)} historical records")

        return {
            "total": len(history),
            "records": history,
            "query_params": {
                "fault_type": fault_type.value if fault_type else None,
                "location": location,
                "days": days,
                "limit": limit,
            },
        }

    except Exception as e:
        logger.error(f"Failed to retrieve history: {str(e)}", exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to retrieve history: {str(e)}",
        )


@app.get("/v1/statistics", response_model=StatisticsResponse, status_code=status.HTTP_200_OK)
async def get_statistics(
    current_user: TokenData = Depends(get_current_user_with_org),
):
    """
    获取诊断统计

    返回诊断服务的统计信息。

    Returns:
        StatisticsResponse: 统计信息
    """
    add_span_attribute("user_id", current_user.user_id)
    add_span_attribute("organization_id", str(current_user.organization_id))

    if diagnosis_engine is None:
        raise ServiceUnavailableError("fcds-diagnosis", "Diagnosis engine not initialized")

    try:
        stats = diagnosis_engine.get_statistics()

        return StatisticsResponse(
            total_diagnoses=stats["total_diagnoses"],
            fault_type_distribution=stats["fault_type_distribution"],
            average_confidence=stats["average_confidence"],
        )

    except Exception as e:
        logger.error(f"Failed to get statistics: {str(e)}", exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to get statistics: {str(e)}",
        )


@app.post("/v1/history/{event_id}/outcome", status_code=status.HTTP_200_OK)
async def update_outcome(
    event_id: str,
    outcome: str = Query(..., description="实际结果"),
    current_user: TokenData = Depends(get_current_user_with_org),
):
    """
    更新诊断结果

    更新历史诊断记录的实际结果（用于验证和改进）。

    Args:
        event_id: 事件ID
        outcome: 实际结果

    Returns:
        更新确认
    """
    add_span_attribute("user_id", current_user.user_id)
    add_span_attribute("organization_id", str(current_user.organization_id))

    if diagnosis_engine is None:
        raise ServiceUnavailableError("fcds-diagnosis", "Diagnosis engine not initialized")

    try:
        diagnosis_engine.update_historical_outcome(event_id, outcome)

        return {"event_id": event_id, "outcome": outcome, "updated_at": datetime.now()}

    except Exception as e:
        logger.error(f"Failed to update outcome: {str(e)}", exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to update outcome: {str(e)}",
        )


# ============================================================================
# Main
# ============================================================================


if __name__ == "__main__":
    import uvicorn

    uvicorn.run(
        app,
        host=config.service.host,
        port=config.service.port,
        log_level=config.service.log_level.lower(),
    )
