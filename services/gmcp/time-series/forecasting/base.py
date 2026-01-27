"""
Base classes for time-series forecasting models.

所有预测模型的基类定义，提供统一的接口规范。
"""

from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum
from typing import Any, Literal

import numpy as np


class ModelCategory(str, Enum):
    """模型类别"""
    CLASSICAL = "classical"      # 经典统计模型
    DEEP = "deep"                # 深度学习模型
    FOUNDATION = "foundation"    # 基础大模型


@dataclass
class ModelInfo:
    """模型元信息"""
    id: str
    name: str
    category: ModelCategory
    description: str
    description_zh: str
    supports_multivariate: bool = False
    supports_probabilistic: bool = False
    typical_latency_ms: float = 100.0
    memory_mb: float = 500.0
    min_data_points: int = 30
    max_horizon: int = 720
    paper_url: str | None = None
    huggingface_id: str | None = None


@dataclass
class ForecastOutput:
    """预测输出"""
    predictions: np.ndarray                    # 点预测值 [horizon]
    timestamps: list[str]                      # 预测时间戳
    lower_bound: np.ndarray | None = None      # 置信下界 [horizon]
    upper_bound: np.ndarray | None = None      # 置信上界 [horizon]
    samples: np.ndarray | None = None          # 概率样本 [num_samples, horizon]
    components: dict[str, np.ndarray] | None = None  # 分解组件 (trend, seasonal, etc.)
    model_id: str = ""
    processing_time_ms: float = 0.0
    metadata: dict[str, Any] = field(default_factory=dict)


@dataclass
class ForecastRequest:
    """预测请求"""
    data: np.ndarray                           # 历史数据 [seq_len] or [seq_len, num_vars]
    timestamps: list[str] | None = None        # 时间戳
    horizon: int = 96                          # 预测步长
    freq: str = "15min"                        # 数据频率
    confidence_level: float = 0.95             # 置信水平
    return_components: bool = False            # 是否返回分解组件
    return_samples: bool = False               # 是否返回概率样本
    num_samples: int = 100                     # 概率样本数量
    exog_features: np.ndarray | None = None    # 外生特征 (温度等)


class BaseForecaster(ABC):
    """
    预测模型基类

    所有预测模型必须实现此接口，确保统一的调用方式。
    """

    def __init__(self, config: dict | None = None):
        self.config = config or {}
        self._is_fitted = False
        self._model = None

    @property
    @abstractmethod
    def model_info(self) -> ModelInfo:
        """返回模型元信息"""
        pass

    @abstractmethod
    def fit(self, data: np.ndarray, timestamps: list[str] | None = None) -> None:
        """
        训练模型（如果需要）

        Args:
            data: 历史数据
            timestamps: 时间戳
        """
        pass

    @abstractmethod
    def predict(self, request: ForecastRequest) -> ForecastOutput:
        """
        执行预测

        Args:
            request: 预测请求

        Returns:
            预测输出
        """
        pass

    def validate_request(self, request: ForecastRequest) -> None:
        """验证预测请求"""
        info = self.model_info

        if len(request.data) < info.min_data_points:
            raise ValueError(
                f"数据点不足: 需要至少 {info.min_data_points} 个点，"
                f"实际 {len(request.data)} 个"
            )

        if request.horizon > info.max_horizon:
            raise ValueError(
                f"预测步长超出范围: 最大 {info.max_horizon}，"
                f"请求 {request.horizon}"
            )

        if not info.supports_multivariate and request.data.ndim > 1:
            raise ValueError(f"模型 {info.id} 不支持多变量预测")

    def generate_timestamps(
        self,
        last_timestamp: str,
        horizon: int,
        freq: str,
    ) -> list[str]:
        """生成预测时间戳"""
        import pandas as pd

        last_dt = pd.Timestamp(last_timestamp)
        future_dates = pd.date_range(
            start=last_dt,
            periods=horizon + 1,
            freq=freq,
        )[1:]  # 排除起始点

        return [dt.isoformat() for dt in future_dates]

    def compute_confidence_bounds(
        self,
        predictions: np.ndarray,
        std: float | np.ndarray,
        confidence_level: float = 0.95,
    ) -> tuple[np.ndarray, np.ndarray]:
        """计算置信区间"""
        from scipy import stats

        z_score = stats.norm.ppf((1 + confidence_level) / 2)

        if isinstance(std, (int, float)):
            std = np.full_like(predictions, std)

        lower = predictions - z_score * std
        upper = predictions + z_score * std

        return lower, upper


class EnsembleForecaster(BaseForecaster):
    """
    集成预测器

    支持多种集成策略：
    - 简单平均
    - 加权平均
    - 堆叠 (Stacking)
    """

    def __init__(
        self,
        forecasters: list[BaseForecaster],
        strategy: Literal["mean", "weighted", "stacking"] = "mean",
        weights: list[float] | None = None,
    ):
        super().__init__()
        self.forecasters = forecasters
        self.strategy = strategy
        self.weights = weights or [1.0 / len(forecasters)] * len(forecasters)

    @property
    def model_info(self) -> ModelInfo:
        return ModelInfo(
            id="ensemble",
            name="Ensemble Model",
            category=ModelCategory.DEEP,
            description="Ensemble of multiple forecasting models",
            description_zh="多模型集成预测",
            supports_multivariate=all(f.model_info.supports_multivariate for f in self.forecasters),
            supports_probabilistic=True,
            typical_latency_ms=sum(f.model_info.typical_latency_ms for f in self.forecasters),
        )

    def fit(self, data: np.ndarray, timestamps: list[str] | None = None) -> None:
        for forecaster in self.forecasters:
            forecaster.fit(data, timestamps)
        self._is_fitted = True

    def predict(self, request: ForecastRequest) -> ForecastOutput:
        start_time = datetime.now()

        # 收集所有模型的预测
        all_predictions = []
        for forecaster in self.forecasters:
            output = forecaster.predict(request)
            all_predictions.append(output.predictions)

        all_predictions = np.array(all_predictions)

        # 根据策略集成
        if self.strategy == "mean":
            ensemble_pred = np.mean(all_predictions, axis=0)
        elif self.strategy == "weighted":
            ensemble_pred = np.average(all_predictions, axis=0, weights=self.weights)
        else:
            raise ValueError(f"Unknown strategy: {self.strategy}")

        # 计算集成的不确定性
        std = np.std(all_predictions, axis=0)
        lower, upper = self.compute_confidence_bounds(
            ensemble_pred, std, request.confidence_level
        )

        processing_time = (datetime.now() - start_time).total_seconds() * 1000

        return ForecastOutput(
            predictions=ensemble_pred,
            timestamps=self.generate_timestamps(
                request.timestamps[-1] if request.timestamps else datetime.now().isoformat(),
                request.horizon,
                request.freq,
            ),
            lower_bound=lower,
            upper_bound=upper,
            model_id="ensemble",
            processing_time_ms=processing_time,
            metadata={
                "strategy": self.strategy,
                "num_models": len(self.forecasters),
                "model_ids": [f.model_info.id for f in self.forecasters],
            },
        )
