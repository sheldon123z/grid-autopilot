"""
GMCP Time-Series Service Routers

API 路由模块：
- forecast: 时序预测 API
"""

from routers.forecast import router as forecast_router

__all__ = ["forecast_router"]
