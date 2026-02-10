"""
GMCP Time-Series Forecasting Module

多模型时序预测引擎，支持：
- 经典统计模型 (ARIMA, Prophet, ETS)
- 深度学习模型 (PatchTST, iTransformer, TimeMixer, Informer)
- 基础大模型 (TimesFM, Chronos, Moirai)

Reference:
- Time-Series-Library: https://github.com/thuml/Time-Series-Library
- HuggingFace Transformers: https://huggingface.co/docs/transformers/model_doc/time_series_transformer
"""

from forecasting.base import BaseForecaster, ForecastOutput
from forecasting.registry import ModelRegistry, get_model_registry

__all__ = [
    "BaseForecaster",
    "ForecastOutput",
    "ModelRegistry",
    "get_model_registry",
]
