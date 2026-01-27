"""
Base class for deep learning forecasters.

提供 Time-Series-Library 和 HuggingFace 模型的通用功能。
"""

from __future__ import annotations

import logging
from abc import abstractmethod
from datetime import datetime
from pathlib import Path
from typing import Any

import numpy as np

from forecasting.base import (
    BaseForecaster,
    ForecastOutput,
    ForecastRequest,
    ModelCategory,
    ModelInfo,
)

logger = logging.getLogger(__name__)


class BaseDeepForecaster(BaseForecaster):
    """
    深度学习预测模型基类

    提供 PyTorch 模型的通用功能。
    """

    def __init__(self, config: dict | None = None):
        super().__init__(config)
        self._torch_model = None
        self._device = None
        self._scaler = None

    @property
    @abstractmethod
    def model_info(self) -> ModelInfo:
        """返回模型元信息"""
        pass

    @property
    def device(self) -> str:
        """获取计算设备"""
        if self._device is None:
            import torch
            if torch.cuda.is_available():
                self._device = "cuda"
            elif hasattr(torch.backends, "mps") and torch.backends.mps.is_available():
                self._device = "mps"
            else:
                self._device = "cpu"
            logger.info(f"Using device: {self._device}")
        return self._device

    def fit(self, data: np.ndarray, timestamps: list[str] | None = None) -> None:
        """
        训练模型

        对于预训练模型，这一步主要是加载权重和配置。
        对于需要微调的模型，可以在这里实现训练逻辑。
        """
        # 数据标准化
        self._fit_scaler(data)

        # 加载预训练模型
        self._load_model()

        self._is_fitted = True

    def predict(self, request: ForecastRequest) -> ForecastOutput:
        """执行预测"""
        self.validate_request(request)
        start_time = datetime.now()

        import torch

        # 如果未加载模型，先加载
        if self._torch_model is None:
            self._load_model()

        # 准备输入数据
        input_tensor = self._prepare_input(request.data)

        # 推理
        self._torch_model.eval()
        with torch.no_grad():
            output = self._torch_model(input_tensor)

        # 后处理
        predictions = self._postprocess_output(output, request.horizon)

        # 反标准化
        if self._scaler is not None:
            predictions = self._inverse_transform(predictions)

        # 生成时间戳
        last_timestamp = (
            request.timestamps[-1]
            if request.timestamps
            else datetime.now().isoformat()
        )
        timestamps = self.generate_timestamps(last_timestamp, request.horizon, request.freq)

        # 计算置信区间（如果支持）
        lower_bound, upper_bound = None, None
        if request.confidence_level and self.model_info.supports_probabilistic:
            lower_bound, upper_bound = self._compute_uncertainty(
                predictions, request.confidence_level
            )

        processing_time = (datetime.now() - start_time).total_seconds() * 1000

        return ForecastOutput(
            predictions=predictions,
            timestamps=timestamps,
            lower_bound=lower_bound,
            upper_bound=upper_bound,
            model_id=self.model_info.id,
            processing_time_ms=processing_time,
        )

    @abstractmethod
    def _load_model(self) -> None:
        """加载模型"""
        pass

    def _fit_scaler(self, data: np.ndarray) -> None:
        """拟合标准化器"""
        from sklearn.preprocessing import StandardScaler

        self._scaler = StandardScaler()
        data_2d = data.reshape(-1, 1) if data.ndim == 1 else data
        self._scaler.fit(data_2d)

    def _transform(self, data: np.ndarray) -> np.ndarray:
        """标准化数据"""
        if self._scaler is None:
            return data
        data_2d = data.reshape(-1, 1) if data.ndim == 1 else data
        return self._scaler.transform(data_2d)

    def _inverse_transform(self, data: np.ndarray) -> np.ndarray:
        """反标准化数据"""
        if self._scaler is None:
            return data
        data_2d = data.reshape(-1, 1) if data.ndim == 1 else data
        result = self._scaler.inverse_transform(data_2d)
        return result.flatten() if data.ndim == 1 else result

    def _prepare_input(self, data: np.ndarray) -> Any:
        """准备模型输入"""
        import torch

        # 标准化
        data_normalized = self._transform(data)

        # 转换为 tensor
        if data_normalized.ndim == 1:
            data_normalized = data_normalized.reshape(1, -1, 1)  # [batch, seq_len, features]
        elif data_normalized.ndim == 2:
            data_normalized = data_normalized.reshape(1, *data_normalized.shape)

        tensor = torch.FloatTensor(data_normalized).to(self.device)
        return tensor

    def _postprocess_output(self, output: Any, horizon: int) -> np.ndarray:
        """后处理模型输出"""
        import torch

        if isinstance(output, torch.Tensor):
            output = output.cpu().numpy()

        # 取最后 horizon 个预测值
        if output.ndim == 3:
            output = output[0, :horizon, 0]
        elif output.ndim == 2:
            output = output[0, :horizon]
        else:
            output = output[:horizon]

        return output.flatten()

    def _compute_uncertainty(
        self,
        predictions: np.ndarray,
        confidence_level: float,
    ) -> tuple[np.ndarray, np.ndarray]:
        """
        计算不确定性

        默认实现使用简单的启发式方法，子类可以覆盖。
        """
        # 基于预测值的比例估计不确定性
        std = np.abs(predictions) * 0.1 * np.sqrt(np.arange(1, len(predictions) + 1))
        return self.compute_confidence_bounds(predictions, std, confidence_level)


class TSLibForecaster(BaseDeepForecaster):
    """
    Time-Series-Library 模型适配器基类

    用于集成 https://github.com/thuml/Time-Series-Library 中的模型。
    """

    TSLIB_MODEL_CLASS: type | None = None  # 子类覆盖

    def __init__(self, config: dict | None = None):
        super().__init__(config)
        self._model_config = None

    def _load_model(self) -> None:
        """加载 TSLib 模型"""
        import torch

        if self.TSLIB_MODEL_CLASS is None:
            raise NotImplementedError("TSLIB_MODEL_CLASS must be set in subclass")

        # 构建模型配置
        self._model_config = self._build_model_config()

        # 实例化模型
        self._torch_model = self.TSLIB_MODEL_CLASS(self._model_config)
        self._torch_model.to(self.device)

        # 加载预训练权重（如果有）
        weights_path = self.config.get("weights_path")
        if weights_path and Path(weights_path).exists():
            state_dict = torch.load(weights_path, map_location=self.device)
            self._torch_model.load_state_dict(state_dict)
            logger.info(f"Loaded weights from {weights_path}")

        self._torch_model.eval()

    def _build_model_config(self) -> Any:
        """构建 TSLib 模型配置"""
        import argparse

        default_config = {
            "seq_len": self.config.get("seq_len", 96),
            "label_len": self.config.get("label_len", 48),
            "pred_len": self.config.get("pred_len", 96),
            "enc_in": self.config.get("enc_in", 1),
            "dec_in": self.config.get("dec_in", 1),
            "c_out": self.config.get("c_out", 1),
            "d_model": self.config.get("d_model", 512),
            "n_heads": self.config.get("n_heads", 8),
            "e_layers": self.config.get("e_layers", 2),
            "d_layers": self.config.get("d_layers", 1),
            "d_ff": self.config.get("d_ff", 2048),
            "dropout": self.config.get("dropout", 0.05),
            "embed": self.config.get("embed", "timeF"),
            "freq": self.config.get("freq", "h"),
            "activation": self.config.get("activation", "gelu"),
        }

        return argparse.Namespace(**default_config)


class HuggingFaceForecaster(BaseDeepForecaster):
    """
    HuggingFace Transformers 模型适配器基类

    用于集成 HuggingFace 上的时序预测模型。
    """

    HF_MODEL_ID: str | None = None  # 子类覆盖
    HF_MODEL_CLASS: type | None = None  # 子类覆盖

    def _load_model(self) -> None:
        """从 HuggingFace 加载模型"""
        if self.HF_MODEL_ID is None or self.HF_MODEL_CLASS is None:
            raise NotImplementedError("HF_MODEL_ID and HF_MODEL_CLASS must be set in subclass")

        model_id = self.config.get("model_id", self.HF_MODEL_ID)

        logger.info(f"Loading model from HuggingFace: {model_id}")

        self._torch_model = self.HF_MODEL_CLASS.from_pretrained(model_id)
        self._torch_model.to(self.device)
        self._torch_model.eval()

        logger.info(f"Model loaded successfully: {model_id}")
