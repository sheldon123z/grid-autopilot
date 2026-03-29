"""
Prophet Forecaster

Facebook Prophet 时序预测模型，特点：
- 自动处理季节性和节假日
- 支持多重季节性
- 可添加回归变量
- 概率预测
"""

from __future__ import annotations

import logging
from datetime import datetime
from typing import Any

import numpy as np
from forecasting.base import (BaseForecaster, ForecastOutput, ForecastRequest,
                              ModelCategory, ModelInfo)

logger = logging.getLogger(__name__)


class ProphetForecaster(BaseForecaster):
    """
    Prophet 预测模型

    基于 Facebook Prophet，适合具有强季节性的业务数据。
    """

    def __init__(self, config: dict | None = None):
        super().__init__(config)
        self._prophet_model: Any = None

    @property
    def model_info(self) -> ModelInfo:
        return ModelInfo(
            id="prophet",
            name="Prophet",
            category=ModelCategory.CLASSICAL,
            description="Facebook's time series forecasting with automatic seasonality detection",
            description_zh="Facebook开源，自动处理季节性和节假日",
            supports_multivariate=False,
            supports_probabilistic=True,
            typical_latency_ms=50,
            memory_mb=200,
            min_data_points=30,
            max_horizon=365 * 96,  # 1年（15分钟间隔）
            paper_url="https://peerj.com/preprints/3190/",
        )

    def fit(self, data: np.ndarray, timestamps: list[str] | None = None) -> None:
        """训练 Prophet 模型"""
        try:
            from prophet import Prophet
        except ImportError:
            raise ImportError("Prophet not installed. Run: pip install prophet")

        import pandas as pd

        # 准备数据
        if timestamps is None:
            # 生成默认时间戳
            timestamps = [
                (datetime.now() - pd.Timedelta(minutes=15 * (len(data) - i - 1))).isoformat()
                for i in range(len(data))
            ]

        df = pd.DataFrame(
            {
                "ds": pd.to_datetime(timestamps),
                "y": data.flatten(),
            }
        )

        # 配置模型
        model_config = {
            "yearly_seasonality": self.config.get("yearly_seasonality", True),
            "weekly_seasonality": self.config.get("weekly_seasonality", True),
            "daily_seasonality": self.config.get("daily_seasonality", True),
            "seasonality_mode": self.config.get("seasonality_mode", "multiplicative"),
            "changepoint_prior_scale": self.config.get("changepoint_prior_scale", 0.05),
            "seasonality_prior_scale": self.config.get("seasonality_prior_scale", 10.0),
        }

        self._prophet_model = Prophet(**model_config)

        # 添加中国节假日（如果配置了）
        if self.config.get("chinese_holidays", False):
            self._add_chinese_holidays()

        # 训练
        self._prophet_model.fit(df)
        self._is_fitted = True

        logger.info("Prophet model fitted successfully")

    def predict(self, request: ForecastRequest) -> ForecastOutput:
        """执行预测"""
        self.validate_request(request)
        start_time = datetime.now()

        import pandas as pd

        # 如果未训练，先训练
        if not self._is_fitted:
            self.fit(request.data, request.timestamps)

        # 创建未来时间框架
        future = self._prophet_model.make_future_dataframe(
            periods=request.horizon,
            freq=self._convert_freq(request.freq),
        )

        # 预测
        forecast = self._prophet_model.predict(future)

        # 提取预测结果（只取未来部分）
        forecast_future = forecast.tail(request.horizon)

        predictions = forecast_future["yhat"].values
        lower_bound = forecast_future["yhat_lower"].values
        upper_bound = forecast_future["yhat_upper"].values

        # 生成时间戳
        timestamps = [dt.isoformat() for dt in forecast_future["ds"]]

        # 提取分解组件（如果请求）
        components = None
        if request.return_components:
            components = {
                "trend": forecast_future["trend"].values,
            }
            if "yearly" in forecast_future.columns:
                components["yearly"] = forecast_future["yearly"].values
            if "weekly" in forecast_future.columns:
                components["weekly"] = forecast_future["weekly"].values
            if "daily" in forecast_future.columns:
                components["daily"] = forecast_future["daily"].values

        processing_time = (datetime.now() - start_time).total_seconds() * 1000

        return ForecastOutput(
            predictions=predictions,
            timestamps=timestamps,
            lower_bound=lower_bound,
            upper_bound=upper_bound,
            components=components,
            model_id="prophet",
            processing_time_ms=processing_time,
            metadata={
                "changepoints": (
                    len(self._prophet_model.changepoints)
                    if self._prophet_model.changepoints is not None
                    else 0
                ),
            },
        )

    def _convert_freq(self, freq: str) -> str:
        """转换频率字符串为 Prophet 格式"""
        freq_map = {
            "1min": "min",
            "5min": "5min",
            "15min": "15min",
            "1h": "h",
            "1d": "D",
            "1w": "W",
        }
        return freq_map.get(freq, freq)

    def _add_chinese_holidays(self) -> None:
        """添加中国节假日"""
        try:
            import pandas as pd
            from chinese_calendar import get_holidays

            holidays = []
            for year in range(2020, 2030):
                for date in get_holidays(year):
                    holidays.append(
                        {
                            "holiday": "chinese_holiday",
                            "ds": pd.Timestamp(date),
                            "lower_window": -1,
                            "upper_window": 1,
                        }
                    )

            if holidays:
                self._prophet_model.holidays = pd.DataFrame(holidays)
                logger.info(f"Added {len(holidays)} Chinese holidays")

        except ImportError:
            logger.warning("chinese_calendar not installed, skipping Chinese holidays")
