"""
Forecasting API Router

时序预测 API 端点：
- POST /api/v1/forecast - 执行预测
- GET /api/v1/models - 列出可用模型
- POST /api/v1/autoselect - 自动模型选择
- POST /api/v1/models/{model_id}/benchmark - 模型基准测试
"""

from __future__ import annotations

import logging
from datetime import datetime
from typing import Annotated, Literal

import numpy as np
from auth import TokenData, get_current_user_with_org
from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel, Field
from telemetry import add_span_attribute

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/api/v1", tags=["forecasting"])


# ============================================================================
# Request/Response Models
# ============================================================================


class ForecastRequest(BaseModel):
    """预测请求"""

    data: list[float] = Field(..., description="历史时序数据", min_length=10)
    timestamps: list[str] | None = Field(None, description="时间戳 (ISO 8601)")
    model_id: str = Field(default="auto", description="模型ID，'auto'表示自动选择")
    horizon: int = Field(default=96, description="预测步长", ge=1, le=960)
    freq: str = Field(default="15min", description="数据频率")
    confidence_level: float = Field(default=0.95, description="置信水平", ge=0.5, le=0.99)
    return_components: bool = Field(default=False, description="是否返回分解组件")


class ModelInfo(BaseModel):
    """模型信息"""

    id: str
    name: str
    category: Literal["classical", "deep", "foundation"]
    description: str
    description_zh: str
    supports_multivariate: bool
    supports_probabilistic: bool
    typical_latency_ms: float
    memory_mb: float
    min_data_points: int
    max_horizon: int
    paper_url: str | None = None
    huggingface_id: str | None = None


class ForecastMetrics(BaseModel):
    """预测质量指标"""

    mape: float | None = None
    rmse: float | None = None
    mae: float | None = None
    smape: float | None = None


class ForecastResponse(BaseModel):
    """预测响应"""

    predictions: list[float]
    timestamps: list[str]
    lower_bound: list[float] | None = None
    upper_bound: list[float] | None = None
    components: dict[str, list[float]] | None = None
    model_used: str
    model_info: ModelInfo
    auto_select_reason: str | None = None
    processing_time_ms: float


class ModelListResponse(BaseModel):
    """模型列表响应"""

    models: list[ModelInfo]
    total: int


class AutoSelectRequest(BaseModel):
    """自动选择请求"""

    data: list[float] = Field(..., description="历史数据", min_length=10)
    timestamps: list[str] | None = None
    horizon: int = Field(default=96, ge=1, le=960)
    latency_budget_ms: float = Field(default=500, description="延迟预算（毫秒）")
    prefer_probabilistic: bool = Field(default=False, description="是否偏好概率预测")


class AutoSelectResponse(BaseModel):
    """自动选择响应"""

    recommended_model: str
    score: float
    reason: str
    reason_zh: str
    alternatives: list[str]
    data_characteristics: dict


class BenchmarkRequest(BaseModel):
    """基准测试请求"""

    data: list[float] = Field(..., min_length=50)
    timestamps: list[str] | None = None
    test_ratio: float = Field(default=0.2, ge=0.1, le=0.5)
    horizon: int = Field(default=96, ge=1, le=200)


class BenchmarkResponse(BaseModel):
    """基准测试响应"""

    model_id: str
    metrics: ForecastMetrics
    training_time_ms: float
    inference_time_ms: float
    memory_used_mb: float


# ============================================================================
# API Endpoints
# ============================================================================


@router.post("/forecast", response_model=ForecastResponse)
async def forecast_time_series(
    request: ForecastRequest,
    current_user: TokenData = Depends(get_current_user_with_org),
) -> ForecastResponse:
    """
    执行时序预测

    支持多种模型：
    - auto: 自动选择最佳模型
    - prophet: Facebook Prophet
    - arima: Auto-ARIMA
    - ets: 指数平滑
    - patchtst: PatchTST (ICLR 2023)
    - itransformer: iTransformer (ICLR 2024)
    - timemixer: TimeMixer (ICLR 2024)
    - dlinear: DLinear (AAAI 2023)
    - informer: Informer (AAAI 2021)
    - autoformer: Autoformer (NeurIPS 2021)
    - timesnet: TimesNet (ICLR 2023)
    - timesfm: Google TimesFM
    - chronos: Amazon Chronos
    """
    add_span_attribute("user_id", current_user.user_id)
    add_span_attribute("model_id", request.model_id)
    add_span_attribute("horizon", request.horizon)

    start_time = datetime.now()

    # --- Custom model routing (custom:<model_id>) -------------------------
    if request.model_id.startswith("custom:"):
        return await _forecast_with_custom_model(request, start_time)

    try:
        from forecasting.auto_select import AutoModelSelector
        from forecasting.registry import get_model_registry

        registry = get_model_registry()
        data = np.array(request.data)

        # 自动模型选择
        auto_select_reason = None
        if request.model_id == "auto":
            selector = AutoModelSelector(registry)
            recommendation = selector.select(
                data=data,
                timestamps=request.timestamps,
                horizon=request.horizon,
            )
            model_id = recommendation.model_id
            auto_select_reason = recommendation.reason_zh
            logger.info(f"Auto-selected model: {model_id} ({recommendation.reason})")
        else:
            model_id = request.model_id

        # 获取模型
        if not registry.is_available(model_id):
            raise HTTPException(
                status_code=400,
                detail=f"Model not available: {model_id}. "
                f"Available models: {[m.id for m in registry.list_models()]}",
            )

        model = registry.get_model(model_id)
        model_info_obj = registry.get_model_info(model_id)

        # 执行预测
        from forecasting.base import ForecastRequest as ForecastReq

        forecast_request = ForecastReq(
            data=data,
            timestamps=request.timestamps,
            horizon=request.horizon,
            freq=request.freq,
            confidence_level=request.confidence_level,
            return_components=request.return_components,
        )

        output = model.predict(forecast_request)

        processing_time = (datetime.now() - start_time).total_seconds() * 1000

        # 构建响应
        return ForecastResponse(
            predictions=output.predictions.tolist(),
            timestamps=output.timestamps,
            lower_bound=output.lower_bound.tolist() if output.lower_bound is not None else None,
            upper_bound=output.upper_bound.tolist() if output.upper_bound is not None else None,
            components=(
                {k: v.tolist() for k, v in output.components.items()} if output.components else None
            ),
            model_used=model_id,
            model_info=ModelInfo(
                id=model_info_obj.id,
                name=model_info_obj.name,
                category=model_info_obj.category.value,
                description=model_info_obj.description,
                description_zh=model_info_obj.description_zh,
                supports_multivariate=model_info_obj.supports_multivariate,
                supports_probabilistic=model_info_obj.supports_probabilistic,
                typical_latency_ms=model_info_obj.typical_latency_ms,
                memory_mb=model_info_obj.memory_mb,
                min_data_points=model_info_obj.min_data_points,
                max_horizon=model_info_obj.max_horizon,
                paper_url=model_info_obj.paper_url,
                huggingface_id=model_info_obj.huggingface_id,
            ),
            auto_select_reason=auto_select_reason,
            processing_time_ms=processing_time,
        )

    except ImportError as e:
        logger.error(f"Missing dependency: {e}", exc_info=True)
        # Return generic error for dependency issues
        raise HTTPException(
            status_code=503,
            detail="Required model dependency not available. Please check server configuration.",
        )
    except ValueError as e:
        logger.error(f"Validation error: {e}")
        # Validation errors are safe to expose as they come from user input
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        logger.exception(f"Forecast error: {e}")
        # Return generic error message to avoid leaking internal details
        raise HTTPException(status_code=500, detail="Forecast failed. Please check server logs.")


async def _forecast_with_custom_model(
    request: ForecastRequest, start_time: datetime
) -> ForecastResponse:
    """Handle prediction with a custom model (model_id starts with 'custom:')."""
    from models_store import ModelIndex

    custom_model_id = request.model_id.removeprefix("custom:")
    index = ModelIndex.get_instance()
    metadata = index.get(custom_model_id)

    if metadata is None:
        raise HTTPException(
            status_code=404,
            detail=f"Custom model not found: {custom_model_id}",
        )

    try:
        result = index.predict(
            model_id=custom_model_id,
            data=request.data,
            horizon=request.horizon,
            freq=request.freq,
        )
        processing_time = (datetime.now() - start_time).total_seconds() * 1000

        return ForecastResponse(
            predictions=result.predictions,
            timestamps=result.timestamps,
            lower_bound=None,
            upper_bound=None,
            components=None,
            model_used=f"custom:{custom_model_id}",
            model_info=ModelInfo(
                id=f"custom:{custom_model_id}",
                name=metadata.name,
                category="deep",
                description=f"Custom model: {metadata.class_name}",
                description_zh=metadata.description_zh or f"自定义模型: {metadata.name}",
                supports_multivariate=False,
                supports_probabilistic=False,
                typical_latency_ms=result.processing_time_ms,
                memory_mb=metadata.file_size_mb,
                min_data_points=10,
                max_horizon=960,
            ),
            auto_select_reason=None,
            processing_time_ms=processing_time,
        )
    except Exception as exc:
        logger.exception("Custom model prediction failed: %s", exc)
        raise HTTPException(
            status_code=500,
            detail="Custom model prediction failed. Please check server logs.",
        )


@router.get("/models", response_model=ModelListResponse)
async def list_models(
    category: Annotated[str | None, Query(description="筛选类别")] = None,
    supports_multivariate: Annotated[bool | None, Query()] = None,
    supports_probabilistic: Annotated[bool | None, Query()] = None,
    include_custom: Annotated[bool, Query(description="包含自定义模型")] = False,
    current_user: TokenData = Depends(get_current_user_with_org),
) -> ModelListResponse:
    """列出所有可用的预测模型"""
    add_span_attribute("user_id", current_user.user_id)

    try:
        from forecasting.base import ModelCategory
        from forecasting.registry import get_model_registry

        registry = get_model_registry()

        # 转换 category 字符串为枚举
        category_enum = None
        if category:
            try:
                category_enum = ModelCategory(category)
            except ValueError:
                raise HTTPException(
                    status_code=400,
                    detail=f"Invalid category: {category}. "
                    f"Valid values: {[c.value for c in ModelCategory]}",
                )

        models = registry.list_models(
            category=category_enum,
            supports_multivariate=supports_multivariate,
            supports_probabilistic=supports_probabilistic,
        )

        model_infos = [
            ModelInfo(
                id=m.id,
                name=m.name,
                category=m.category.value,
                description=m.description,
                description_zh=m.description_zh,
                supports_multivariate=m.supports_multivariate,
                supports_probabilistic=m.supports_probabilistic,
                typical_latency_ms=m.typical_latency_ms,
                memory_mb=m.memory_mb,
                min_data_points=m.min_data_points,
                max_horizon=m.max_horizon,
                paper_url=m.paper_url,
                huggingface_id=m.huggingface_id,
            )
            for m in models
        ]

        # Append custom models if requested
        if include_custom:
            from models_store import ModelIndex

            index = ModelIndex.get_instance()
            custom_models = index.list_all()
            for cm in custom_models:
                model_infos.append(
                    ModelInfo(
                        id=f"custom:{cm.model_id}",
                        name=cm.name,
                        category="deep",
                        description=f"Custom model: {cm.class_name}",
                        description_zh=cm.description_zh or f"自定义模型: {cm.name}",
                        supports_multivariate=False,
                        supports_probabilistic=False,
                        typical_latency_ms=0.0,
                        memory_mb=cm.file_size_mb,
                        min_data_points=10,
                        max_horizon=960,
                    )
                )

        return ModelListResponse(
            models=model_infos,
            total=len(model_infos),
        )

    except Exception as e:
        logger.exception(f"List models error: {e}")
        # Return generic error message to avoid leaking internal details
        raise HTTPException(
            status_code=500, detail="Failed to list models. Please check server logs."
        )


@router.post("/autoselect", response_model=AutoSelectResponse)
async def auto_select_model(
    request: AutoSelectRequest,
    current_user: TokenData = Depends(get_current_user_with_org),
) -> AutoSelectResponse:
    """
    根据数据特征自动选择最佳模型

    分析数据的趋势、季节性、平稳性等特征，推荐最合适的预测模型。
    """
    add_span_attribute("user_id", current_user.user_id)

    try:
        from forecasting.auto_select import (AutoModelSelector,
                                             TimeSeriesAnalyzer)
        from forecasting.registry import get_model_registry

        registry = get_model_registry()
        selector = AutoModelSelector(registry)
        analyzer = TimeSeriesAnalyzer()

        data = np.array(request.data)

        # 分析数据特征
        characteristics = analyzer.analyze(data, request.timestamps)

        # 自动选择
        recommendation = selector.select(
            data=data,
            timestamps=request.timestamps,
            horizon=request.horizon,
            latency_budget_ms=request.latency_budget_ms,
            prefer_probabilistic=request.prefer_probabilistic,
        )

        return AutoSelectResponse(
            recommended_model=recommendation.model_id,
            score=recommendation.score,
            reason=recommendation.reason,
            reason_zh=recommendation.reason_zh,
            alternatives=recommendation.alternatives,
            data_characteristics={
                "length": characteristics.length,
                "frequency": characteristics.frequency,
                "num_variables": characteristics.num_variables,
                "has_trend": characteristics.has_trend,
                "trend_direction": characteristics.trend_direction,
                "has_seasonality": characteristics.has_seasonality,
                "seasonality_period": characteristics.seasonality_period,
                "stationarity": characteristics.stationarity,
                "complexity": characteristics.complexity,
                "volatility": characteristics.volatility,
                "has_outliers": characteristics.has_outliers,
            },
        )

    except Exception as e:
        logger.exception(f"Auto select error: {e}")
        # Return generic error message to avoid leaking internal details
        raise HTTPException(
            status_code=500, detail="Auto model selection failed. Please check server logs."
        )


@router.post("/models/{model_id}/benchmark", response_model=BenchmarkResponse)
async def benchmark_model(
    model_id: str,
    request: BenchmarkRequest,
    current_user: TokenData = Depends(get_current_user_with_org),
) -> BenchmarkResponse:
    """
    对特定模型进行基准测试

    使用时间序列交叉验证评估模型性能。
    """
    add_span_attribute("user_id", current_user.user_id)
    add_span_attribute("model_id", model_id)

    try:
        import tracemalloc

        from forecasting.base import ForecastRequest as ForecastReq
        from forecasting.registry import get_model_registry

        registry = get_model_registry()

        if not registry.is_available(model_id):
            raise HTTPException(status_code=404, detail=f"Model not found: {model_id}")

        data = np.array(request.data)
        n = len(data)

        # 划分训练/测试集
        train_size = int(n * (1 - request.test_ratio))
        train_data = data[:train_size]
        test_data = data[train_size : train_size + request.horizon]

        if len(test_data) < request.horizon:
            raise HTTPException(
                status_code=400,
                detail=f"Not enough test data. Need {request.horizon}, got {len(test_data)}",
            )

        # 训练
        tracemalloc.start()
        train_start = datetime.now()

        model = registry.get_model(model_id)
        model.fit(train_data, request.timestamps[:train_size] if request.timestamps else None)

        train_time = (datetime.now() - train_start).total_seconds() * 1000

        # 推理
        infer_start = datetime.now()

        forecast_request = ForecastReq(
            data=train_data,
            timestamps=request.timestamps[:train_size] if request.timestamps else None,
            horizon=request.horizon,
        )
        output = model.predict(forecast_request)

        infer_time = (datetime.now() - infer_start).total_seconds() * 1000

        # 内存使用
        current, peak = tracemalloc.get_traced_memory()
        tracemalloc.stop()
        memory_mb = peak / 1024 / 1024

        # 计算指标
        predictions = output.predictions[: len(test_data)]
        actual = test_data

        mae = np.mean(np.abs(predictions - actual))
        mse = np.mean((predictions - actual) ** 2)
        rmse = np.sqrt(mse)

        # MAPE (避免除零)
        mask = actual != 0
        if mask.sum() > 0:
            mape = np.mean(np.abs((actual[mask] - predictions[mask]) / actual[mask])) * 100
        else:
            mape = None

        # SMAPE
        smape = (
            np.mean(
                2 * np.abs(predictions - actual) / (np.abs(predictions) + np.abs(actual) + 1e-8)
            )
            * 100
        )

        return BenchmarkResponse(
            model_id=model_id,
            metrics=ForecastMetrics(
                mape=float(mape) if mape is not None else None,
                rmse=float(rmse),
                mae=float(mae),
                smape=float(smape),
            ),
            training_time_ms=train_time,
            inference_time_ms=infer_time,
            memory_used_mb=memory_mb,
        )

    except HTTPException:
        raise
    except Exception as e:
        logger.exception(f"Benchmark error: {e}")
        # Return generic error message to avoid leaking internal details
        raise HTTPException(status_code=500, detail="Benchmark failed. Please check server logs.")
