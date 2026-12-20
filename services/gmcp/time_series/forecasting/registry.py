"""
Model Registry for Time-Series Forecasting

模型注册表，管理所有可用的预测模型。
支持懒加载以减少启动时间和内存占用。
"""

from __future__ import annotations

import logging
from collections.abc import Callable
from typing import TYPE_CHECKING

from forecasting.base import BaseForecaster, ModelCategory, ModelInfo

if TYPE_CHECKING:
    pass

logger = logging.getLogger(__name__)


class ModelRegistry:
    """
    模型注册表

    使用懒加载策略，只在需要时才实例化模型。
    """

    _instance: ModelRegistry | None = None

    def __init__(self):
        self._model_factories: dict[str, Callable[[], BaseForecaster]] = {}
        self._model_info: dict[str, ModelInfo] = {}
        self._model_instances: dict[str, BaseForecaster] = {}

    @classmethod
    def get_instance(cls) -> ModelRegistry:
        """获取单例实例"""
        if cls._instance is None:
            cls._instance = cls()
            cls._instance._register_default_models()
        return cls._instance

    def register(
        self,
        model_id: str,
        factory: Callable[[], BaseForecaster],
        info: ModelInfo,
    ) -> None:
        """
        注册模型

        Args:
            model_id: 模型唯一标识
            factory: 模型工厂函数（懒加载）
            info: 模型元信息
        """
        if model_id in self._model_factories:
            logger.warning(f"Model {model_id} already registered, overwriting...")

        self._model_factories[model_id] = factory
        self._model_info[model_id] = info
        logger.info(f"Registered model: {model_id} ({info.name})")

    def get_model(self, model_id: str) -> BaseForecaster:
        """
        获取模型实例

        使用懒加载，首次调用时实例化模型。
        """
        if model_id not in self._model_factories:
            raise ValueError(f"Model not found: {model_id}")

        if model_id not in self._model_instances:
            logger.info(f"Instantiating model: {model_id}")
            self._model_instances[model_id] = self._model_factories[model_id]()

        return self._model_instances[model_id]

    def get_model_info(self, model_id: str) -> ModelInfo:
        """获取模型信息"""
        if model_id not in self._model_info:
            raise ValueError(f"Model not found: {model_id}")
        return self._model_info[model_id]

    def list_models(
        self,
        category: ModelCategory | None = None,
        supports_multivariate: bool | None = None,
        supports_probabilistic: bool | None = None,
    ) -> list[ModelInfo]:
        """
        列出所有模型

        Args:
            category: 筛选类别
            supports_multivariate: 筛选多变量支持
            supports_probabilistic: 筛选概率预测支持
        """
        models = list(self._model_info.values())

        if category is not None:
            models = [m for m in models if m.category == category]

        if supports_multivariate is not None:
            models = [m for m in models if m.supports_multivariate == supports_multivariate]

        if supports_probabilistic is not None:
            models = [m for m in models if m.supports_probabilistic == supports_probabilistic]

        return models

    def is_available(self, model_id: str) -> bool:
        """检查模型是否可用"""
        return model_id in self._model_factories

    def _register_default_models(self) -> None:
        """注册默认模型"""
        self._register_classical_models()
        self._register_deep_models()
        self._register_foundation_models()

    def _register_classical_models(self) -> None:
        """注册经典统计模型"""

        # Prophet
        self.register(
            "prophet",
            lambda: _import_prophet_forecaster(),
            ModelInfo(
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
                max_horizon=365 * 96,  # 1年
                paper_url="https://peerj.com/preprints/3190/",
            ),
        )

        # ARIMA
        self.register(
            "arima",
            lambda: _import_arima_forecaster(),
            ModelInfo(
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
            ),
        )

        # Exponential Smoothing
        self.register(
            "ets",
            lambda: _import_ets_forecaster(),
            ModelInfo(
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
            ),
        )

    def _register_deep_models(self) -> None:
        """注册深度学习模型"""

        # PatchTST
        self.register(
            "patchtst",
            lambda: _import_patchtst_forecaster(),
            ModelInfo(
                id="patchtst",
                name="PatchTST",
                category=ModelCategory.DEEP,
                description="Patch-based Transformer for long-term forecasting (ICLR 2023)",
                description_zh="基于Patch的Transformer，SOTA长期预测",
                supports_multivariate=True,
                supports_probabilistic=False,
                typical_latency_ms=100,
                memory_mb=1000,
                min_data_points=96,
                max_horizon=720,
                paper_url="https://arxiv.org/abs/2211.14730",
                huggingface_id="ibm/patchtst-etth1-forecast",
            ),
        )

        # iTransformer
        self.register(
            "itransformer",
            lambda: _import_itransformer_forecaster(),
            ModelInfo(
                id="itransformer",
                name="iTransformer",
                category=ModelCategory.DEEP,
                description="Inverted Transformer for multivariate forecasting (ICLR 2024)",
                description_zh="倒置Transformer，擅长多变量依赖建模",
                supports_multivariate=True,
                supports_probabilistic=False,
                typical_latency_ms=80,
                memory_mb=800,
                min_data_points=96,
                max_horizon=720,
                paper_url="https://arxiv.org/abs/2310.06625",
            ),
        )

        # TimeMixer
        self.register(
            "timemixer",
            lambda: _import_timemixer_forecaster(),
            ModelInfo(
                id="timemixer",
                name="TimeMixer",
                category=ModelCategory.DEEP,
                description="Multi-scale decomposition MLP-Mixer (ICLR 2024)",
                description_zh="多尺度分解MLP-Mixer，高效长序列预测",
                supports_multivariate=True,
                supports_probabilistic=False,
                typical_latency_ms=60,
                memory_mb=600,
                min_data_points=96,
                max_horizon=720,
                paper_url="https://arxiv.org/abs/2405.14616",
            ),
        )

        # DLinear
        self.register(
            "dlinear",
            lambda: _import_dlinear_forecaster(),
            ModelInfo(
                id="dlinear",
                name="DLinear",
                category=ModelCategory.DEEP,
                description="Simple linear model with decomposition (AAAI 2023)",
                description_zh="带分解的简单线性模型，极低延迟",
                supports_multivariate=True,
                supports_probabilistic=False,
                typical_latency_ms=10,
                memory_mb=100,
                min_data_points=48,
                max_horizon=720,
                paper_url="https://arxiv.org/abs/2205.13504",
            ),
        )

        # Informer
        self.register(
            "informer",
            lambda: _import_informer_forecaster(),
            ModelInfo(
                id="informer",
                name="Informer",
                category=ModelCategory.DEEP,
                description="Sparse attention Transformer for long sequences (AAAI 2021 Best Paper)",
                description_zh="稀疏注意力Transformer，AAAI 2021最佳论文",
                supports_multivariate=True,
                supports_probabilistic=False,
                typical_latency_ms=150,
                memory_mb=1200,
                min_data_points=96,
                max_horizon=960,
                paper_url="https://arxiv.org/abs/2012.07436",
                huggingface_id="huggingface/informer-tourism-monthly",
            ),
        )

        # Autoformer
        self.register(
            "autoformer",
            lambda: _import_autoformer_forecaster(),
            ModelInfo(
                id="autoformer",
                name="Autoformer",
                category=ModelCategory.DEEP,
                description="Auto-correlation based Transformer (NeurIPS 2021)",
                description_zh="自相关Transformer，自动季节性分解",
                supports_multivariate=True,
                supports_probabilistic=False,
                typical_latency_ms=120,
                memory_mb=1000,
                min_data_points=96,
                max_horizon=720,
                paper_url="https://arxiv.org/abs/2106.13008",
                huggingface_id="huggingface/autoformer-tourism-monthly",
            ),
        )

        # TimesNet
        self.register(
            "timesnet",
            lambda: _import_timesnet_forecaster(),
            ModelInfo(
                id="timesnet",
                name="TimesNet",
                category=ModelCategory.DEEP,
                description="Multi-periodicity modeling with 2D convolution (ICLR 2023)",
                description_zh="2D卷积多周期建模，适合周期性信号",
                supports_multivariate=True,
                supports_probabilistic=False,
                typical_latency_ms=100,
                memory_mb=900,
                min_data_points=96,
                max_horizon=720,
                paper_url="https://arxiv.org/abs/2210.02186",
            ),
        )

    def _register_foundation_models(self) -> None:
        """注册基础大模型"""

        # TimesFM
        self.register(
            "timesfm",
            lambda: _import_timesfm_forecaster(),
            ModelInfo(
                id="timesfm",
                name="TimesFM",
                category=ModelCategory.FOUNDATION,
                description="Google's foundation model for time series forecasting",
                description_zh="Google时序基础模型，强零样本能力",
                supports_multivariate=False,
                supports_probabilistic=False,
                typical_latency_ms=200,
                memory_mb=2000,
                min_data_points=32,
                max_horizon=512,
                paper_url="https://arxiv.org/abs/2310.10688",
                huggingface_id="google/timesfm-1.0-200m",
            ),
        )

        # Chronos
        self.register(
            "chronos",
            lambda: _import_chronos_forecaster(),
            ModelInfo(
                id="chronos",
                name="Chronos",
                category=ModelCategory.FOUNDATION,
                description="Amazon's probabilistic time series foundation model",
                description_zh="Amazon概率预测基础模型，支持不确定性量化",
                supports_multivariate=False,
                supports_probabilistic=True,
                typical_latency_ms=300,
                memory_mb=3000,
                min_data_points=32,
                max_horizon=512,
                paper_url="https://arxiv.org/abs/2403.07815",
                huggingface_id="amazon/chronos-t5-small",
            ),
        )


# Lazy import functions to avoid loading all models at startup
def _import_prophet_forecaster():
    from forecasting.classical.prophet_forecaster import ProphetForecaster

    return ProphetForecaster()


def _import_arima_forecaster():
    from forecasting.classical.arima_forecaster import ARIMAForecaster

    return ARIMAForecaster()


def _import_ets_forecaster():
    from forecasting.classical.ets_forecaster import ETSForecaster

    return ETSForecaster()


def _import_patchtst_forecaster():
    from forecasting.deep.patchtst_forecaster import PatchTSTForecaster

    return PatchTSTForecaster()


def _import_itransformer_forecaster():
    from forecasting.deep.itransformer_forecaster import iTransformerForecaster

    return iTransformerForecaster()


def _import_timemixer_forecaster():
    from forecasting.deep.timemixer_forecaster import TimeMixerForecaster

    return TimeMixerForecaster()


def _import_dlinear_forecaster():
    from forecasting.deep.dlinear_forecaster import DLinearForecaster

    return DLinearForecaster()


def _import_informer_forecaster():
    from forecasting.deep.informer_forecaster import InformerForecaster

    return InformerForecaster()


def _import_autoformer_forecaster():
    from forecasting.deep.autoformer_forecaster import AutoformerForecaster

    return AutoformerForecaster()


def _import_timesnet_forecaster():
    from forecasting.deep.timesnet_forecaster import TimesNetForecaster

    return TimesNetForecaster()


def _import_timesfm_forecaster():
    from forecasting.foundation.timesfm_forecaster import TimesFMForecaster

    return TimesFMForecaster()


def _import_chronos_forecaster():
    from forecasting.foundation.chronos_forecaster import ChronosForecaster

    return ChronosForecaster()


def get_model_registry() -> ModelRegistry:
    """获取模型注册表单例"""
    return ModelRegistry.get_instance()
