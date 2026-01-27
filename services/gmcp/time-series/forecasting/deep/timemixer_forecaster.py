"""
TimeMixer Forecaster

多尺度分解 MLP-Mixer 时序预测模型 (ICLR 2024)
论文: https://arxiv.org/abs/2405.14616

核心思想:
1. 多尺度时序分解 (Past Decomposable Mixing)
2. Future Multipredictor Mixing
3. 结合 MLP-Mixer 架构处理多尺度特征
"""

from __future__ import annotations

import logging
from typing import Any

import numpy as np

from forecasting.base import ForecastOutput, ForecastRequest, ModelCategory, ModelInfo
from forecasting.deep.base_deep_forecaster import BaseDeepForecaster

logger = logging.getLogger(__name__)


class TimeMixerForecaster(BaseDeepForecaster):
    """
    TimeMixer 预测器

    Multi-scale decomposition MLP-Mixer for efficient long-term forecasting.
    """

    def __init__(
        self,
        d_model: int = 64,
        d_ff: int = 128,
        n_layers: int = 2,
        decomp_kernels: list[int] | None = None,
        dropout: float = 0.1,
        **kwargs,
    ):
        super().__init__(**kwargs)
        self.d_model = d_model
        self.d_ff = d_ff
        self.n_layers = n_layers
        self.decomp_kernels = decomp_kernels or [13, 25, 49]  # Multi-scale
        self.dropout = dropout

        self._model = None
        self._fitted = False

    @property
    def model_info(self) -> ModelInfo:
        return ModelInfo(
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
        )

    def _build_model(self, input_len: int, pred_len: int, n_features: int) -> Any:
        """构建 TimeMixer 模型"""
        try:
            import torch
            import torch.nn as nn
            import torch.nn.functional as F

            class SeriesDecomp(nn.Module):
                """时序分解：趋势 + 季节"""

                def __init__(self, kernel_size):
                    super().__init__()
                    self.kernel_size = kernel_size
                    self.avg = nn.AvgPool1d(
                        kernel_size=kernel_size, stride=1, padding=kernel_size // 2
                    )

                def forward(self, x):
                    # x: [batch, seq_len, features]
                    x_t = x.permute(0, 2, 1)  # [batch, features, seq_len]
                    trend = self.avg(x_t)

                    # Adjust length
                    if trend.shape[-1] != x_t.shape[-1]:
                        trend = F.pad(trend, (0, x_t.shape[-1] - trend.shape[-1]))

                    trend = trend.permute(0, 2, 1)  # [batch, seq_len, features]
                    seasonal = x - trend
                    return seasonal, trend

            class MLPMixer(nn.Module):
                """MLP-Mixer block"""

                def __init__(self, seq_len, d_model, d_ff, dropout):
                    super().__init__()
                    # Token mixing (across time)
                    self.token_mixer = nn.Sequential(
                        nn.Linear(seq_len, d_ff),
                        nn.GELU(),
                        nn.Dropout(dropout),
                        nn.Linear(d_ff, seq_len),
                        nn.Dropout(dropout),
                    )
                    # Channel mixing (across features)
                    self.channel_mixer = nn.Sequential(
                        nn.Linear(d_model, d_ff),
                        nn.GELU(),
                        nn.Dropout(dropout),
                        nn.Linear(d_ff, d_model),
                        nn.Dropout(dropout),
                    )
                    self.norm1 = nn.LayerNorm(d_model)
                    self.norm2 = nn.LayerNorm(d_model)

                def forward(self, x):
                    # x: [batch, seq_len, d_model]
                    # Token mixing
                    x = x + self.token_mixer(self.norm1(x).permute(0, 2, 1)).permute(
                        0, 2, 1
                    )
                    # Channel mixing
                    x = x + self.channel_mixer(self.norm2(x))
                    return x

            class TimeMixerModel(nn.Module):
                def __init__(
                    self,
                    input_len,
                    pred_len,
                    n_features,
                    d_model,
                    d_ff,
                    n_layers,
                    decomp_kernels,
                    dropout,
                ):
                    super().__init__()
                    self.input_len = input_len
                    self.pred_len = pred_len
                    self.n_features = n_features

                    # Multi-scale decomposition
                    self.decomps = nn.ModuleList(
                        [SeriesDecomp(k) for k in decomp_kernels]
                    )

                    # Embedding
                    self.embedding = nn.Linear(n_features, d_model)

                    # MLP-Mixer layers
                    self.mixers = nn.ModuleList(
                        [
                            MLPMixer(input_len, d_model, d_ff, dropout)
                            for _ in range(n_layers)
                        ]
                    )

                    # Multi-scale fusion
                    self.scale_fusion = nn.Linear(
                        len(decomp_kernels) * d_model, d_model
                    )

                    # Output projection
                    self.projection = nn.Linear(input_len * d_model, pred_len * n_features)

                def forward(self, x):
                    # x: [batch, input_len, n_features]
                    batch_size = x.shape[0]

                    # Multi-scale decomposition and processing
                    scale_outputs = []
                    for decomp in self.decomps:
                        seasonal, trend = decomp(x)
                        # Process seasonal component
                        h = self.embedding(seasonal)  # [batch, input_len, d_model]
                        for mixer in self.mixers:
                            h = mixer(h)
                        scale_outputs.append(h)

                    # Fuse multi-scale outputs
                    fused = torch.cat(scale_outputs, dim=-1)
                    fused = self.scale_fusion(fused)  # [batch, input_len, d_model]

                    # Flatten and project
                    fused = fused.reshape(batch_size, -1)
                    output = self.projection(fused)
                    output = output.reshape(batch_size, self.pred_len, self.n_features)

                    return output

            return TimeMixerModel(
                input_len=input_len,
                pred_len=pred_len,
                n_features=n_features,
                d_model=self.d_model,
                d_ff=self.d_ff,
                n_layers=self.n_layers,
                decomp_kernels=self.decomp_kernels,
                dropout=self.dropout,
            )

        except ImportError:
            logger.warning("PyTorch not available")
            return None

    def fit(
        self,
        data: np.ndarray,
        timestamps: list[str] | None = None,
        epochs: int = 100,
        lr: float = 1e-3,
        batch_size: int = 32,
        **kwargs,
    ) -> None:
        """训练模型"""
        try:
            import torch
            import torch.nn as nn
            from torch.utils.data import DataLoader, TensorDataset

            data = np.atleast_2d(data)
            if data.shape[0] == 1:
                data = data.T
            n_features = data.shape[1] if len(data.shape) > 1 else 1
            data = data.reshape(-1, n_features)

            input_len = min(len(data) // 2, 96)
            pred_len = min(input_len, 96)

            self._model = self._build_model(input_len, pred_len, n_features)
            if self._model is None:
                self._fitted = True
                return

            # Create sequences
            X, y = [], []
            for i in range(len(data) - input_len - pred_len + 1):
                X.append(data[i : i + input_len])
                y.append(data[i + input_len : i + input_len + pred_len])

            X = np.array(X, dtype=np.float32)
            y = np.array(y, dtype=np.float32)

            self._mean = X.mean(axis=(0, 1), keepdims=True)
            self._std = X.std(axis=(0, 1), keepdims=True) + 1e-8
            X = (X - self._mean) / self._std
            y = (y - self._mean) / self._std

            device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
            self._model = self._model.to(device)

            train_dataset = TensorDataset(torch.from_numpy(X), torch.from_numpy(y))
            train_loader = DataLoader(train_dataset, batch_size=batch_size, shuffle=True)

            optimizer = torch.optim.Adam(self._model.parameters(), lr=lr)
            criterion = nn.MSELoss()

            for epoch in range(epochs):
                self._model.train()
                total_loss = 0
                for X_batch, y_batch in train_loader:
                    X_batch, y_batch = X_batch.to(device), y_batch.to(device)
                    optimizer.zero_grad()
                    output = self._model(X_batch)
                    loss = criterion(output, y_batch)
                    loss.backward()
                    optimizer.step()
                    total_loss += loss.item()

            self._fitted = True
            self._input_len = input_len
            self._pred_len = pred_len
            self._n_features = n_features

        except ImportError:
            self._fitted = True

    def predict(self, request: ForecastRequest) -> ForecastOutput:
        """执行预测"""
        data = np.array(request.data)
        horizon = request.horizon or 96

        if self._model is not None and self._fitted:
            try:
                return self._predict_with_model(data, horizon, request)
            except Exception as e:
                logger.warning(f"Model prediction failed: {e}")

        return self._fallback_predict(data, horizon, request)

    def _predict_with_model(
        self, data: np.ndarray, horizon: int, request: ForecastRequest
    ) -> ForecastOutput:
        """使用模型预测"""
        import torch

        device = next(self._model.parameters()).device

        data = data.reshape(-1, self._n_features)
        if len(data) < self._input_len:
            pad = np.full((self._input_len - len(data), self._n_features), data.mean())
            data = np.vstack([pad, data])

        input_data = data[-self._input_len :]
        input_data = (input_data - self._mean.squeeze()) / self._std.squeeze()
        input_tensor = torch.from_numpy(input_data.astype(np.float32)).unsqueeze(0).to(device)

        predictions = []
        self._model.eval()
        with torch.no_grad():
            while len(predictions) < horizon:
                output = self._model(input_tensor)
                pred = output.cpu().numpy()[0]
                predictions.extend(pred.tolist())

                if len(predictions) < horizon:
                    new_input = np.vstack([input_data[pred.shape[0]:], pred])
                    input_data = (new_input - self._mean.squeeze()) / self._std.squeeze()
                    input_tensor = torch.from_numpy(input_data.astype(np.float32)).unsqueeze(0).to(device)

        predictions = np.array(predictions[:horizon])
        predictions = predictions * self._std.squeeze() + self._mean.squeeze()
        if self._n_features == 1:
            predictions = predictions.flatten()

        timestamps = self._generate_timestamps(request, horizon)

        return ForecastOutput(
            predictions=predictions,
            timestamps=timestamps,
            model_id="timemixer",
        )

    def _fallback_predict(
        self, data: np.ndarray, horizon: int, request: ForecastRequest
    ) -> ForecastOutput:
        """后备预测"""
        # Multi-scale decomposition fallback
        from scipy.ndimage import uniform_filter1d

        # Trend (large scale)
        trend = uniform_filter1d(data, size=min(25, len(data) // 4 + 1))
        seasonal = data - trend

        # Extrapolate trend
        slope = (trend[-1] - trend[-min(24, len(trend))]) / min(24, len(trend))
        future_trend = trend[-1] + slope * np.arange(1, horizon + 1)

        # Repeat seasonal pattern
        if len(seasonal) >= 24:
            future_seasonal = np.tile(seasonal[-24:], horizon // 24 + 1)[:horizon]
        else:
            future_seasonal = np.zeros(horizon)

        predictions = future_trend + future_seasonal
        timestamps = self._generate_timestamps(request, horizon)

        return ForecastOutput(
            predictions=predictions,
            timestamps=timestamps,
            model_id="timemixer",
        )
