"""
metrics_routes.py - 前端监控指标接收 API

接收前端上报的性能指标和错误报告，支持批量上报和持久化存储。
"""

from datetime import datetime, timedelta
from typing import Any, List, Literal, Optional
from uuid import uuid4

from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException, Request
from pydantic import BaseModel, Field

from ...services.dependencies import get_current_user_id

router = APIRouter(prefix="/metrics", tags=["Metrics"])

# ============================================
# Pydantic Models
# ============================================


class PerformanceMetric(BaseModel):
    """性能指标数据模型"""

    name: str = Field(..., description="指标名称 (LCP, FID, CLS, TTFB, FCP, INP, custom)")
    type: Literal["LCP", "FID", "CLS", "FCP", "TTFB", "INP", "custom"] = Field(
        default="custom", description="指标类型"
    )
    value: float = Field(..., description="指标值")
    unit: str = Field(default="ms", description="单位 (ms, score, 等)")
    rating: Optional[Literal["good", "needs-improvement", "poor"]] = Field(
        default=None, description="评级"
    )
    timestamp: int = Field(..., description="时间戳 (毫秒)")
    context: Optional[dict] = Field(default=None, description="附加上下文")
    url: str = Field(..., description="页面 URL")
    session_id: str = Field(..., description="会话 ID")


class MetricsBatchRequest(BaseModel):
    """批量性能指标上报请求"""

    metrics: List[PerformanceMetric] = Field(..., min_length=1, max_length=100)


class ErrorReport(BaseModel):
    """错误报告数据模型"""

    id: str = Field(..., description="错误 ID")
    message: str = Field(..., description="错误消息")
    stack: Optional[str] = Field(default=None, description="堆栈跟踪")
    category: Literal["javascript", "promise", "resource", "api", "react", "custom"] = Field(
        default="custom", description="错误类别"
    )
    severity: Literal["info", "warning", "error", "fatal"] = Field(
        default="error", description="严重程度"
    )
    timestamp: int = Field(..., description="时间戳 (毫秒)")
    url: str = Field(..., description="页面 URL")
    user_agent: str = Field(..., alias="userAgent", description="用户代理")
    context: Optional[dict] = Field(default=None, description="附加上下文")
    user_id: Optional[str] = Field(default=None, alias="userId", description="用户 ID")
    session_id: str = Field(..., alias="sessionId", description="会话 ID")
    fingerprint: str = Field(..., description="错误指纹 (用于去重)")

    class Config:
        populate_by_name = True


class ErrorsBatchRequest(BaseModel):
    """批量错误报告请求"""

    errors: List[ErrorReport] = Field(..., min_length=1, max_length=50)


class MetricsResponse(BaseModel):
    """指标上报响应"""

    success: bool = True
    received: int = Field(..., description="接收的指标数量")
    request_id: str = Field(..., description="请求 ID")


class ErrorsResponse(BaseModel):
    """错误上报响应"""

    success: bool = True
    received: int = Field(..., description="接收的错误数量")
    deduplicated: int = Field(default=0, description="去重后的数量")
    request_id: str = Field(..., description="请求 ID")


class MetricsSummary(BaseModel):
    """指标汇总"""

    metric_name: str
    count: int
    avg: float
    min: float
    max: float
    p50: Optional[float] = None
    p95: Optional[float] = None
    p99: Optional[float] = None


class AggregatedMetricsResponse(BaseModel):
    """汇总指标响应"""

    period_start: datetime
    period_end: datetime
    total_samples: int
    metrics: List[MetricsSummary]


# ============================================
# In-Memory Storage (Production should use TimescaleDB/ClickHouse)
# ============================================

# Simple in-memory buffer for development
# In production, replace with proper time-series database
_metrics_buffer: List[dict] = []
_errors_buffer: List[dict] = []
_error_fingerprints: set = set()  # For deduplication
_max_buffer_size = 10000
_max_fingerprints = 1000


def _trim_buffer() -> None:
    """Trim buffers to prevent memory overflow"""
    global _metrics_buffer, _errors_buffer, _error_fingerprints

    if len(_metrics_buffer) > _max_buffer_size:
        _metrics_buffer = _metrics_buffer[-_max_buffer_size // 2 :]

    if len(_errors_buffer) > _max_buffer_size:
        _errors_buffer = _errors_buffer[-_max_buffer_size // 2 :]

    if len(_error_fingerprints) > _max_fingerprints:
        _error_fingerprints = set(list(_error_fingerprints)[-_max_fingerprints // 2 :])


async def _process_metrics_batch(metrics: List[PerformanceMetric], user_id: Optional[str]) -> None:
    """Background task to process metrics batch"""
    global _metrics_buffer

    for metric in metrics:
        _metrics_buffer.append(
            {
                **metric.model_dump(),
                "user_id": user_id,
                "received_at": datetime.utcnow().isoformat(),
            }
        )

    _trim_buffer()

    # TODO: In production, flush to TimescaleDB/ClickHouse
    # Example: await timescale_client.insert_metrics(metrics)


async def _process_errors_batch(errors: List[ErrorReport]) -> int:
    """Background task to process errors batch, returns deduplicated count"""
    global _errors_buffer, _error_fingerprints

    deduplicated = 0
    for error in errors:
        if error.fingerprint not in _error_fingerprints:
            _error_fingerprints.add(error.fingerprint)
            _errors_buffer.append(
                {
                    **error.model_dump(by_alias=True),
                    "received_at": datetime.utcnow().isoformat(),
                }
            )
            deduplicated += 1

    _trim_buffer()

    # TODO: In production, flush to error tracking system
    # Example: await sentry_client.capture_errors(errors)

    return deduplicated


# ============================================
# API Routes
# ============================================


@router.post("/performance", response_model=MetricsResponse)
async def receive_performance_metrics(
    request: MetricsBatchRequest,
    background_tasks: BackgroundTasks,
    user_id: Optional[str] = Depends(get_current_user_id),
) -> MetricsResponse:
    """
    接收前端性能指标批量上报

    支持 Core Web Vitals 和自定义业务指标:
    - LCP (Largest Contentful Paint)
    - FID (First Input Delay)
    - CLS (Cumulative Layout Shift)
    - FCP (First Contentful Paint)
    - TTFB (Time to First Byte)
    - INP (Interaction to Next Paint)
    - custom (自定义指标)
    """
    request_id = str(uuid4())

    # Process in background to avoid blocking
    background_tasks.add_task(_process_metrics_batch, request.metrics, user_id)

    return MetricsResponse(
        success=True,
        received=len(request.metrics),
        request_id=request_id,
    )


@router.post("/errors", response_model=ErrorsResponse)
async def receive_error_reports(
    request: ErrorsBatchRequest,
    background_tasks: BackgroundTasks,
) -> ErrorsResponse:
    """
    接收前端错误报告批量上报

    支持的错误类别:
    - javascript: JavaScript 运行时错误
    - promise: 未处理的 Promise 拒绝
    - resource: 资源加载失败 (图片、脚本等)
    - api: API 调用错误
    - react: React 组件错误 (Error Boundary 捕获)
    - custom: 自定义错误
    """
    request_id = str(uuid4())

    # Process synchronously for deduplication count
    deduplicated = await _process_errors_batch(request.errors)

    return ErrorsResponse(
        success=True,
        received=len(request.errors),
        deduplicated=deduplicated,
        request_id=request_id,
    )


@router.get("/summary", response_model=AggregatedMetricsResponse)
async def get_metrics_summary(
    period_hours: int = 24,
    user_id: Optional[str] = Depends(get_current_user_id),
) -> AggregatedMetricsResponse:
    """
    获取指标汇总统计

    Args:
        period_hours: 统计周期 (小时)，默认 24 小时
    """
    now = datetime.utcnow()
    period_start = now - timedelta(hours=period_hours)

    # Filter metrics by time period
    period_metrics = [
        m
        for m in _metrics_buffer
        if datetime.fromisoformat(m["received_at"]) >= period_start
    ]

    # Group by metric name
    grouped: dict[str, List[float]] = {}
    for m in period_metrics:
        name = m["name"]
        if name not in grouped:
            grouped[name] = []
        grouped[name].append(m["value"])

    # Calculate summaries
    summaries = []
    for name, values in grouped.items():
        if not values:
            continue

        sorted_values = sorted(values)
        n = len(sorted_values)

        summaries.append(
            MetricsSummary(
                metric_name=name,
                count=n,
                avg=sum(values) / n,
                min=min(values),
                max=max(values),
                p50=sorted_values[n // 2] if n > 0 else None,
                p95=sorted_values[int(n * 0.95)] if n >= 20 else None,
                p99=sorted_values[int(n * 0.99)] if n >= 100 else None,
            )
        )

    return AggregatedMetricsResponse(
        period_start=period_start,
        period_end=now,
        total_samples=len(period_metrics),
        metrics=summaries,
    )


@router.get("/web-vitals")
async def get_web_vitals_summary(
    period_hours: int = 24,
) -> dict:
    """
    获取 Core Web Vitals 汇总

    返回 LCP, FID, CLS, TTFB, FCP, INP 的统计数据和健康评级
    """
    now = datetime.utcnow()
    period_start = now - timedelta(hours=period_hours)

    # Web Vitals thresholds (Google's recommendations)
    thresholds = {
        "LCP": {"good": 2500, "poor": 4000, "unit": "ms"},
        "FID": {"good": 100, "poor": 300, "unit": "ms"},
        "CLS": {"good": 0.1, "poor": 0.25, "unit": "score"},
        "FCP": {"good": 1800, "poor": 3000, "unit": "ms"},
        "TTFB": {"good": 800, "poor": 1800, "unit": "ms"},
        "INP": {"good": 200, "poor": 500, "unit": "ms"},
    }

    # Filter and group
    vitals_data: dict[str, List[float]] = {k: [] for k in thresholds.keys()}

    for m in _metrics_buffer:
        if datetime.fromisoformat(m["received_at"]) < period_start:
            continue
        if m["type"] in vitals_data:
            vitals_data[m["type"]].append(m["value"])

    result = {}
    for name, values in vitals_data.items():
        if not values:
            result[name] = {"status": "no_data", "samples": 0}
            continue

        avg = sum(values) / len(values)
        threshold = thresholds[name]

        if avg <= threshold["good"]:
            status = "good"
        elif avg >= threshold["poor"]:
            status = "poor"
        else:
            status = "needs-improvement"

        p75 = sorted(values)[int(len(values) * 0.75)] if len(values) >= 4 else avg

        result[name] = {
            "status": status,
            "samples": len(values),
            "avg": round(avg, 2),
            "p75": round(p75, 2),
            "unit": threshold["unit"],
            "threshold": {
                "good": f"<= {threshold['good']}",
                "poor": f">= {threshold['poor']}",
            },
        }

    return {
        "period_start": period_start.isoformat(),
        "period_end": now.isoformat(),
        "vitals": result,
        "overall_score": _calculate_overall_score(result),
    }


def _calculate_overall_score(vitals: dict) -> str:
    """Calculate overall Core Web Vitals score"""
    statuses = [v.get("status") for v in vitals.values() if v.get("status") != "no_data"]

    if not statuses:
        return "no_data"

    if all(s == "good" for s in statuses):
        return "good"
    elif any(s == "poor" for s in statuses):
        return "poor"
    else:
        return "needs-improvement"


@router.get("/errors/recent")
async def get_recent_errors(
    limit: int = 50,
    category: Optional[str] = None,
    severity: Optional[str] = None,
) -> dict:
    """
    获取最近的错误报告

    Args:
        limit: 返回数量限制
        category: 过滤错误类别
        severity: 过滤严重程度
    """
    filtered = _errors_buffer.copy()

    if category:
        filtered = [e for e in filtered if e.get("category") == category]
    if severity:
        filtered = [e for e in filtered if e.get("severity") == severity]

    # Sort by timestamp descending
    filtered.sort(key=lambda x: x.get("timestamp", 0), reverse=True)

    return {
        "total": len(_errors_buffer),
        "filtered": len(filtered),
        "errors": filtered[:limit],
    }


@router.delete("/clear")
async def clear_metrics_buffer(
    confirm: bool = False,
) -> dict:
    """
    清空指标缓冲区 (仅用于开发/测试)

    Args:
        confirm: 确认清空
    """
    global _metrics_buffer, _errors_buffer, _error_fingerprints

    if not confirm:
        raise HTTPException(status_code=400, detail="Must confirm with ?confirm=true")

    metrics_count = len(_metrics_buffer)
    errors_count = len(_errors_buffer)

    _metrics_buffer = []
    _errors_buffer = []
    _error_fingerprints = set()

    return {
        "cleared": True,
        "metrics_cleared": metrics_count,
        "errors_cleared": errors_count,
    }
