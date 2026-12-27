"""
Deep Learning forecasting models.

基于 Time-Series-Library 和 HuggingFace 的深度学习模型：
- PatchTST
- iTransformer
- TimeMixer
- DLinear
- Informer
- Autoformer
- TimesNet
"""

# 延迟导入以减少启动时间
__all__ = [
    "PatchTSTForecaster",
    "iTransformerForecaster",
    "TimeMixerForecaster",
    "DLinearForecaster",
    "InformerForecaster",
    "AutoformerForecaster",
    "TimesNetForecaster",
]


def __getattr__(name):
    """延迟导入"""
    if name == "PatchTSTForecaster":
        from forecasting.deep.patchtst_forecaster import PatchTSTForecaster

        return PatchTSTForecaster
    if name == "iTransformerForecaster":
        from forecasting.deep.itransformer_forecaster import \
            iTransformerForecaster

        return iTransformerForecaster
    if name == "TimeMixerForecaster":
        from forecasting.deep.timemixer_forecaster import TimeMixerForecaster

        return TimeMixerForecaster
    if name == "DLinearForecaster":
        from forecasting.deep.dlinear_forecaster import DLinearForecaster

        return DLinearForecaster
    if name == "InformerForecaster":
        from forecasting.deep.informer_forecaster import InformerForecaster

        return InformerForecaster
    if name == "AutoformerForecaster":
        from forecasting.deep.autoformer_forecaster import AutoformerForecaster

        return AutoformerForecaster
    if name == "TimesNetForecaster":
        from forecasting.deep.timesnet_forecaster import TimesNetForecaster

        return TimesNetForecaster
    raise AttributeError(f"module {__name__!r} has no attribute {name!r}")
