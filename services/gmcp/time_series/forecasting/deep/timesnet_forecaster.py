"""
TimesNet Forecaster

基于 2D 变换的多周期时序预测模型 (ICLR 2023)
论文: https://arxiv.org/abs/2210.02186

核心思想:
1. 将 1D 时序转换为 2D tensor (周期 × 周期内位置)
2. 使用 2D Inception Block 提取周期内和周期间特征
3. 自适应发现多个周期性模式
"""

from __future__ import annotations

import logging
from typing import Any

import numpy as np
from forecasting.base import ForecastOutput, ForecastRequest, ModelCategory, ModelInfo
from forecasting.deep.base_deep_forecaster import BaseDeepForecaster

logger = logging.getLogger(__name__)


class TimesNetForecaster(BaseDeepForecaster):
    """
    TimesNet 预测器

    Multi-periodicity modeling with 2D convolution.
    """

    def __init__(
        self,
        d_model: int = 64,
        d_ff: int = 64,
        n_layers: int = 2,
        top_k: int = 5,  # Number of periods to consider
        dropout: float = 0.1,
        **kwargs,
    ):
        super().__init__(**kwargs)
        self.d_model = d_model
        self.d_ff = d_ff
        self.n_layers = n_layers
        self.top_k = top_k
        self.dropout = dropout

        self._model = None
        self._fitted = False

    @property
    def model_info(self) -> ModelInfo:
        return ModelInfo(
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
        )

    def _build_model(self, input_len: int, pred_len: int, n_features: int) -> Any:
        """构建 TimesNet 模型"""
        try:
            import torch
            import torch.fft
            import torch.nn as nn

            class Inception_Block_V1(nn.Module):
                """2D Inception Block for multi-scale feature extraction"""

                def __init__(self, d_model, d_ff, num_kernels=6):
                    super().__init__()
                    self.num_kernels = num_kernels
                    self.convs = nn.ModuleList(
                        [
                            nn.Sequential(
                                nn.Conv2d(
                                    d_model, d_ff, kernel_size=(1, 2 * i + 1), padding=(0, i)
                                ),
                                nn.BatchNorm2d(d_ff),
                                nn.GELU(),
                            )
                            for i in range(num_kernels)
                        ]
                    )

                def forward(self, x):
                    # x: [B, D, P, F] - batch, d_model, period, freq
                    outputs = [conv(x) for conv in self.convs]
                    return torch.stack(outputs, dim=-1).mean(dim=-1)

            class TimesBlock(nn.Module):
                """TimesNet core block"""

                def __init__(self, input_len, d_model, d_ff, top_k):
                    super().__init__()
                    self.input_len = input_len
                    self.d_model = d_model
                    self.top_k = top_k

                    # 2D convolution block
                    self.conv = nn.Sequential(
                        Inception_Block_V1(d_model, d_ff),
                        nn.GELU(),
                        Inception_Block_V1(d_ff, d_model),
                    )

                def forward(self, x):
                    # x: [B, L, D]
                    B, L, D = x.shape

                    # FFT to find periods
                    xf = torch.fft.rfft(x, dim=1)
                    freq = torch.abs(xf).mean(dim=-1)  # [B, L//2+1]

                    # Get top-k frequencies (excluding DC component)
                    _, top_freq_idx = torch.topk(freq[:, 1:], self.top_k, dim=-1)
                    top_freq_idx = top_freq_idx + 1  # Offset for DC removal

                    # Calculate periods
                    periods = L // (top_freq_idx + 1)
                    periods = periods.clamp(min=2, max=L // 2)

                    # Process each period
                    outputs = []
                    for k in range(self.top_k):
                        period = periods[0, k].item()  # Use first sample's period
                        period = max(2, min(int(period), L // 2))

                        # Reshape to 2D: [B, L, D] -> [B, D, period, L//period]
                        if L % period != 0:
                            # Pad to make divisible
                            pad_len = period - (L % period)
                            x_padded = torch.cat([x, x[:, :pad_len]], dim=1)
                        else:
                            x_padded = x
                            pad_len = 0

                        new_L = x_padded.shape[1]
                        x_2d = x_padded.reshape(B, new_L // period, period, D)
                        x_2d = x_2d.permute(0, 3, 2, 1)  # [B, D, period, L//period]

                        # Apply 2D convolution
                        out_2d = self.conv(x_2d)

                        # Reshape back
                        out_2d = out_2d.permute(0, 3, 2, 1)  # [B, L//period, period, D]
                        out_1d = out_2d.reshape(B, -1, D)[:, :L]  # Remove padding

                        outputs.append(out_1d)

                    # Aggregate
                    output = torch.stack(outputs, dim=-1).mean(dim=-1)
                    return output + x  # Residual

            class TimesNetModel(nn.Module):
                def __init__(
                    self,
                    input_len,
                    pred_len,
                    n_features,
                    d_model,
                    d_ff,
                    n_layers,
                    top_k,
                    dropout,
                ):
                    super().__init__()
                    self.input_len = input_len
                    self.pred_len = pred_len
                    self.n_features = n_features

                    # Embedding
                    self.embedding = nn.Linear(n_features, d_model)

                    # TimesNet layers
                    self.layers = nn.ModuleList(
                        [TimesBlock(input_len, d_model, d_ff, top_k) for _ in range(n_layers)]
                    )

                    self.norm = nn.LayerNorm(d_model)
                    self.dropout_layer = nn.Dropout(dropout)

                    # Projection
                    self.projection = nn.Linear(input_len * d_model, pred_len * n_features)

                def forward(self, x):
                    # x: [B, L, F]
                    B = x.shape[0]

                    # Embed
                    x = self.embedding(x)  # [B, L, D]

                    # Process through layers
                    for layer in self.layers:
                        x = layer(x)
                        x = self.dropout_layer(x)

                    x = self.norm(x)

                    # Flatten and project
                    x = x.reshape(B, -1)
                    output = self.projection(x)
                    output = output.reshape(B, self.pred_len, self.n_features)

                    return output

            return TimesNetModel(
                input_len=input_len,
                pred_len=pred_len,
                n_features=n_features,
                d_model=self.d_model,
                d_ff=self.d_ff,
                n_layers=self.n_layers,
                top_k=self.top_k,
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
                for X_batch, y_batch in train_loader:
                    X_batch, y_batch = X_batch.to(device), y_batch.to(device)
                    optimizer.zero_grad()
                    output = self._model(X_batch)
                    loss = criterion(output, y_batch)
                    loss.backward()
                    optimizer.step()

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
                    new_input = np.vstack([input_data[pred.shape[0] :], pred])
                    input_data = new_input[-self._input_len :]
                    input_data = (input_data - self._mean.squeeze()) / self._std.squeeze()
                    input_tensor = (
                        torch.from_numpy(input_data.astype(np.float32)).unsqueeze(0).to(device)
                    )

        predictions = np.array(predictions[:horizon])
        predictions = predictions * self._std.squeeze() + self._mean.squeeze()
        if self._n_features == 1:
            predictions = predictions.flatten()

        timestamps = self._generate_timestamps(request, horizon)

        return ForecastOutput(
            predictions=predictions,
            timestamps=timestamps,
            model_id="timesnet",
        )

    def _fallback_predict(
        self, data: np.ndarray, horizon: int, request: ForecastRequest
    ) -> ForecastOutput:
        """后备预测：FFT周期分析"""
        # FFT to find dominant periods
        fft = np.fft.rfft(data)
        freqs = np.abs(fft)

        # Find top periods
        top_k = min(3, len(freqs) // 2)
        top_idx = np.argsort(freqs[1:])[-top_k:] + 1
        periods = len(data) // (top_idx + 1)

        # Trend
        x = np.arange(len(data))
        slope, intercept = np.polyfit(x, data, 1)
        future_x = np.arange(len(data), len(data) + horizon)
        trend = slope * future_x + intercept

        # Seasonal (repeat dominant pattern)
        if len(data) >= periods.max():
            dominant_period = int(periods.max())
            seasonal = np.tile(
                data[-dominant_period:] - np.mean(data[-dominant_period:]),
                horizon // dominant_period + 1,
            )[:horizon]
        else:
            seasonal = np.zeros(horizon)

        predictions = trend + seasonal * 0.5
        timestamps = self._generate_timestamps(request, horizon)

        return ForecastOutput(
            predictions=predictions,
            timestamps=timestamps,
            model_id="timesnet",
        )
