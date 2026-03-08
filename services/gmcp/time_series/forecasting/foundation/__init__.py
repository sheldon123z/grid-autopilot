"""
Foundation Models for Time Series Forecasting

基础大模型预测器:
- TimesFM: Google 时序基础模型
- Chronos: Amazon 概率预测基础模型
"""

from forecasting.foundation.chronos_forecaster import ChronosForecaster
from forecasting.foundation.timesfm_forecaster import TimesFMForecaster

__all__ = ["TimesFMForecaster", "ChronosForecaster"]
