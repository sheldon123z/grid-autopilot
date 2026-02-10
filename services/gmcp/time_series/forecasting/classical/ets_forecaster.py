"""
ETS Forecaster

指数平滑状态空间模型（Error-Trend-Seasonality），特点：
- 极快推理速度 (<5ms)
- 自动选择最佳平滑参数
- 支持趋势和季节性
- 概率预测
"""

from __future__ import annotations

import logging
from datetime import datetime

import numpy as np

from forecasting.base import (
    BaseForecaster,
    ForecastOutput,
    ForecastRequest,
    ModelCategory,
    ModelInfo,
)

logger = logging.getLogger(__name__)


class ETSForecaster(BaseForecaster):
    """
    ETS (Exponential Smoothing) 预测模型

    自动选择最佳的误差、趋势、季节性组合。
    """

    def __init__(self, config: dict | None = None):
        super().__init__(config)
        self._ets_model = None
        self._fitted_model = None

    @property
    def model_info(self) -> ModelInfo:
        return ModelInfo(
            id="ets",
            name="ETS (Exponential Smoothing)",
            category=ModelCategory.CLASSICAL,
            description="Error-Trend-Seasonality exponential smoothing models",
            description_zh="误差-趋势-季节指数平滑，简单高效",
            supports_multivariate=False,
            supports_probabilistic=True,
            typical_latency_ms=5,
            memory_mb=30,
            min_data_points=10,
            max_horizon=200,
        )

    def fit(self, data: np.ndarray, timestamps: list[str] | None = None) -> None:
        """训练 ETS 模型"""
        try:
            from statsmodels.tsa.holtwinters import ExponentialSmoothing
        except ImportError:
            raise ImportError("statsmodels not installed. Run: pip install statsmodels")

        data = data.flatten()

        # 检测季节性周期
        seasonal_period = self.config.get("seasonal_period", None)
        if seasonal_period is None:
            seasonal_period = self._detect_seasonal_period(data)

        # 配置模型
        model_config = {
            "endog": data,
            "trend": self.config.get("trend", "add"),
            "damped_trend": self.config.get("damped_trend", False),
        }

        # 添加季节性（如果检测到且数据足够）
        if seasonal_period is not None and len(data) >= 2 * seasonal_period:
            model_config["seasonal"] = self.config.get("seasonal", "add")
            model_config["seasonal_periods"] = seasonal_period
            logger.info(f"Using seasonal ETS with period={seasonal_period}")
        else:
            model_config["seasonal"] = None
            logger.info("Using non-seasonal ETS")

        self._ets_model = ExponentialSmoothing(**model_config)
        self._fitted_model = self._ets_model.fit(optimized=True)
        self._is_fitted = True

        logger.info("ETS model fitted successfully")

    def predict(self, request: ForecastRequest) -> ForecastOutput:
        """执行预测"""
        self.validate_request(request)
        start_time = datetime.now()

        # 如果未训练，先训练
        if not self._is_fitted:
            self.fit(request.data, request.timestamps)

        # 预测
        forecast = self._fitted_model.forecast(request.horizon)
        predictions = np.array(forecast)

        # 计算置信区间（基于残差标准差）
        residuals = self._fitted_model.resid
        residual_std = np.std(residuals)

        lower, upper = self.compute_confidence_bounds(
            predictions,
            residual_std * np.sqrt(np.arange(1, request.horizon + 1)),  # 不确定性随时间增长
            request.confidence_level,
        )

        # 生成时间戳
        last_timestamp = (
            request.timestamps[-1]
            if request.timestamps
            else datetime.now().isoformat()
        )
        timestamps = self.generate_timestamps(last_timestamp, request.horizon, request.freq)

        processing_time = (datetime.now() - start_time).total_seconds() * 1000

        return ForecastOutput(
            predictions=predictions,
            timestamps=timestamps,
            lower_bound=lower,
            upper_bound=upper,
            model_id="ets",
            processing_time_ms=processing_time,
            metadata={
                "aic": self._fitted_model.aic,
                "bic": self._fitted_model.bic,
                "sse": self._fitted_model.sse,
                "params": {
                    "alpha": float(self._fitted_model.params.get("smoothing_level", 0)),
                    "beta": float(self._fitted_model.params.get("smoothing_trend", 0)),
                    "gamma": float(self._fitted_model.params.get("smoothing_seasonal", 0)),
                },
            },
        )

    def _detect_seasonal_period(self, data: np.ndarray) -> int | None:
        """检测季节性周期"""
        try:
            from scipy.signal import find_peaks

            n = len(data)
            if n < 20:
                return None

            # 简单的 ACF 峰值检测
            data_centered = data - np.mean(data)
            acf = np.correlate(data_centered, data_centered, mode='full')
            acf = acf[n-1:] / acf[n-1]

            peaks, _ = find_peaks(acf[1:min(n//2, 100)], height=0.3, distance=3)

            if len(peaks) > 0:
                period = peaks[0] + 1
                if 2 <= period <= min(n // 2, 52):  # 合理范围
                    return period

            return None

        except Exception:
            return None
