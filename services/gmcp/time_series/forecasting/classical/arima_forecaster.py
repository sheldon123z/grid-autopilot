"""
ARIMA Forecaster

Auto-ARIMA 时序预测模型，特点：
- 自动参数选择 (p, d, q)
- 支持季节性 SARIMA
- 快速推理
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


class ARIMAForecaster(BaseForecaster):
    """
    Auto-ARIMA 预测模型

    使用 pmdarima 自动选择最佳 ARIMA 参数。
    """

    def __init__(self, config: dict | None = None):
        super().__init__(config)
        self._arima_model = None

    @property
    def model_info(self) -> ModelInfo:
        return ModelInfo(
            id="arima",
            name="Auto-ARIMA",
            category=ModelCategory.CLASSICAL,
            description="Automatic ARIMA model selection with seasonal components",
            description_zh="自动参数选择的ARIMA模型，支持季节性",
            supports_multivariate=False,
            supports_probabilistic=True,
            typical_latency_ms=20,
            memory_mb=50,
            min_data_points=20,
            max_horizon=500,
            paper_url="https://www.jstatsoft.org/article/view/v027i03",
        )

    def fit(self, data: np.ndarray, timestamps: list[str] | None = None) -> None:
        """训练 Auto-ARIMA 模型"""
        try:
            import pmdarima as pm
        except ImportError:
            raise ImportError("pmdarima not installed. Run: pip install pmdarima")

        data = data.flatten()

        # 检测季节性周期
        seasonal_period = self.config.get("seasonal_period", None)
        if seasonal_period is None:
            seasonal_period = self._detect_seasonal_period(data)

        seasonal = seasonal_period is not None and seasonal_period > 1

        # Auto-ARIMA 参数
        auto_config = {
            "start_p": self.config.get("start_p", 1),
            "start_q": self.config.get("start_q", 1),
            "max_p": self.config.get("max_p", 5),
            "max_q": self.config.get("max_q", 5),
            "max_d": self.config.get("max_d", 2),
            "seasonal": seasonal,
            "m": seasonal_period if seasonal else 1,
            "stepwise": True,
            "suppress_warnings": True,
            "error_action": "ignore",
            "trace": False,
        }

        logger.info(f"Fitting Auto-ARIMA with seasonal={seasonal}, m={seasonal_period}")

        self._arima_model = pm.auto_arima(data, **auto_config)
        self._is_fitted = True

        logger.info(
            f"Auto-ARIMA fitted: order={self._arima_model.order}, "
            f"seasonal_order={self._arima_model.seasonal_order}"
        )

    def predict(self, request: ForecastRequest) -> ForecastOutput:
        """执行预测"""
        self.validate_request(request)
        start_time = datetime.now()

        # 如果未训练，先训练
        if not self._is_fitted:
            self.fit(request.data, request.timestamps)

        # 预测
        predictions, conf_int = self._arima_model.predict(
            n_periods=request.horizon,
            return_conf_int=True,
            alpha=1 - request.confidence_level,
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
            lower_bound=conf_int[:, 0],
            upper_bound=conf_int[:, 1],
            model_id="arima",
            processing_time_ms=processing_time,
            metadata={
                "order": self._arima_model.order,
                "seasonal_order": self._arima_model.seasonal_order,
                "aic": self._arima_model.aic(),
                "bic": self._arima_model.bic(),
            },
        )

    def _detect_seasonal_period(self, data: np.ndarray) -> int | None:
        """检测季节性周期"""
        try:
            from scipy.signal import find_peaks

            n = len(data)
            if n < 50:
                return None

            # 计算自相关
            data_centered = data - np.mean(data)
            acf = np.correlate(data_centered, data_centered, mode='full')
            acf = acf[n-1:] / acf[n-1]

            # 寻找峰值
            peaks, properties = find_peaks(acf[1:], height=0.3, distance=5)

            if len(peaks) > 0:
                period = peaks[0] + 1
                # 限制合理范围
                if 2 <= period <= min(n // 2, 365):
                    return period

            return None

        except Exception:
            return None
