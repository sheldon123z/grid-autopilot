"""
DLinear Forecaster

简单而高效的线性模型，带趋势-季节分解。
论文: Are Transformers Effective for Time Series Forecasting? (AAAI 2023)

特点：
- 极低延迟 (<10ms)
- 简单的线性层
- 趋势和季节分解
- 可作为强基线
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


class DLinearForecaster(BaseForecaster):
    """
    DLinear 预测模型

    极简但有效的时序预测模型，适合低延迟场景。
    """

    def __init__(self, config: dict | None = None):
        super().__init__(config)
        self._model = None
        self._scaler = None

    @property
    def model_info(self) -> ModelInfo:
        return ModelInfo(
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
        )

    def fit(self, data: np.ndarray, timestamps: list[str] | None = None) -> None:
        """初始化模型"""
        import torch
        import torch.nn as nn

        # 数据标准化
        from sklearn.preprocessing import StandardScaler
        self._scaler = StandardScaler()
        data_2d = data.reshape(-1, 1) if data.ndim == 1 else data
        self._scaler.fit(data_2d)

        # 配置
        seq_len = self.config.get("seq_len", min(len(data), 96))
        pred_len = self.config.get("pred_len", 96)
        enc_in = 1 if data.ndim == 1 else data.shape[1]
        kernel_size = self.config.get("kernel_size", 25)

        # 创建模型
        self._model = DLinearModel(
            seq_len=seq_len,
            pred_len=pred_len,
            enc_in=enc_in,
            kernel_size=kernel_size,
            individual=self.config.get("individual", False),
        )

        # 设备
        device = "cuda" if torch.cuda.is_available() else "cpu"
        self._model.to(device)
        self._model.eval()

        self._is_fitted = True
        logger.info(f"DLinear model initialized: seq_len={seq_len}, pred_len={pred_len}")

    def predict(self, request: ForecastRequest) -> ForecastOutput:
        """执行预测"""
        self.validate_request(request)
        start_time = datetime.now()

        import torch

        # 如果未初始化，先初始化
        if not self._is_fitted:
            self.fit(request.data, request.timestamps)

        # 准备输入
        data = request.data.flatten()
        data_normalized = self._scaler.transform(data.reshape(-1, 1)).flatten()

        # 取最后 seq_len 个点
        seq_len = self._model.seq_len
        if len(data_normalized) > seq_len:
            data_normalized = data_normalized[-seq_len:]
        elif len(data_normalized) < seq_len:
            # 填充
            pad_len = seq_len - len(data_normalized)
            data_normalized = np.pad(data_normalized, (pad_len, 0), mode='edge')

        # 转换为 tensor [batch, seq_len, features]
        device = next(self._model.parameters()).device
        x = torch.FloatTensor(data_normalized).reshape(1, seq_len, 1).to(device)

        # 推理
        with torch.no_grad():
            output = self._model(x)

        # 后处理
        predictions = output.cpu().numpy().flatten()[:request.horizon]

        # 反标准化
        predictions = self._scaler.inverse_transform(predictions.reshape(-1, 1)).flatten()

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
            model_id="dlinear",
            processing_time_ms=processing_time,
            metadata={
                "seq_len": seq_len,
                "pred_len": self._model.pred_len,
            },
        )


class DLinearModel:
    """
    DLinear 模型实现

    使用 PyTorch 实现的简化版 DLinear。
    """

    def __init__(
        self,
        seq_len: int,
        pred_len: int,
        enc_in: int = 1,
        kernel_size: int = 25,
        individual: bool = False,
    ):
        import torch
        import torch.nn as nn

        self.seq_len = seq_len
        self.pred_len = pred_len
        self.enc_in = enc_in
        self.individual = individual

        # 移动平均用于分解
        self.kernel_size = kernel_size
        self.avg_pool = nn.AvgPool1d(kernel_size=kernel_size, stride=1, padding=0)

        # 线性层
        if individual:
            self.Linear_Seasonal = nn.ModuleList([
                nn.Linear(seq_len, pred_len) for _ in range(enc_in)
            ])
            self.Linear_Trend = nn.ModuleList([
                nn.Linear(seq_len, pred_len) for _ in range(enc_in)
            ])
        else:
            self.Linear_Seasonal = nn.Linear(seq_len, pred_len)
            self.Linear_Trend = nn.Linear(seq_len, pred_len)

        self._device = None
        self._modules = nn.ModuleDict({
            'avg_pool': self.avg_pool,
        })
        if individual:
            self._modules['Linear_Seasonal'] = nn.ModuleList(self.Linear_Seasonal)
            self._modules['Linear_Trend'] = nn.ModuleList(self.Linear_Trend)
        else:
            self._modules['Linear_Seasonal'] = self.Linear_Seasonal
            self._modules['Linear_Trend'] = self.Linear_Trend

    def to(self, device):
        """移动到设备"""
        self._device = device
        self._modules.to(device)
        return self

    def parameters(self):
        """返回参数"""
        return self._modules.parameters()

    def eval(self):
        """设置为评估模式"""
        self._modules.eval()
        return self

    def __call__(self, x):
        """前向传播"""
        import torch
        import torch.nn.functional as F

        # x: [batch, seq_len, channels]
        batch_size, seq_len, n_channels = x.shape

        # 分解：趋势 + 季节
        # 移动平均得到趋势
        padding = (self.kernel_size - 1) // 2
        x_padded = F.pad(x.permute(0, 2, 1), (padding, padding), mode='replicate')
        trend = self.avg_pool(x_padded).permute(0, 2, 1)

        # 确保 trend 长度与 x 相同
        if trend.shape[1] > seq_len:
            trend = trend[:, :seq_len, :]
        elif trend.shape[1] < seq_len:
            trend = F.pad(trend, (0, 0, 0, seq_len - trend.shape[1]), mode='replicate')

        seasonal = x - trend

        # 线性预测
        if self.individual:
            seasonal_output = torch.zeros(batch_size, self.pred_len, n_channels, device=x.device)
            trend_output = torch.zeros(batch_size, self.pred_len, n_channels, device=x.device)
            for i in range(n_channels):
                seasonal_output[:, :, i] = self.Linear_Seasonal[i](seasonal[:, :, i])
                trend_output[:, :, i] = self.Linear_Trend[i](trend[:, :, i])
        else:
            seasonal_output = self.Linear_Seasonal(seasonal.permute(0, 2, 1)).permute(0, 2, 1)
            trend_output = self.Linear_Trend(trend.permute(0, 2, 1)).permute(0, 2, 1)

        output = seasonal_output + trend_output

        return output
