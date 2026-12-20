"""
iTransformer Forecaster

倒置 Transformer 时序预测模型 (ICLR 2024)
论文: https://arxiv.org/abs/2310.06625

核心思想:
1. 将注意力机制应用于变量维度而非时间维度
2. 保留时间序列的时序特性
3. 更好地捕获多变量之间的依赖关系
"""

from __future__ import annotations

import logging
from typing import Any

import numpy as np
from forecasting.base import (ForecastOutput, ForecastRequest, ModelCategory,
                              ModelInfo)
from forecasting.deep.base_deep_forecaster import BaseDeepForecaster

logger = logging.getLogger(__name__)


class iTransformerForecaster(BaseDeepForecaster):
    """
    iTransformer 预测器

    Inverted Transformer for multivariate time series forecasting.
    将 Transformer 的注意力机制倒置，在变量维度而非时间维度进行计算。
    """

    def __init__(
        self,
        d_model: int = 512,
        n_heads: int = 8,
        n_layers: int = 3,
        d_ff: int = 512,
        dropout: float = 0.1,
        **kwargs,
    ):
        super().__init__(**kwargs)
        self.d_model = d_model
        self.n_heads = n_heads
        self.n_layers = n_layers
        self.d_ff = d_ff
        self.dropout = dropout

        self._model = None
        self._fitted = False

    @property
    def model_info(self) -> ModelInfo:
        return ModelInfo(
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
        )

    def _build_model(self, input_len: int, pred_len: int, n_features: int) -> Any:
        """构建 iTransformer 模型"""
        try:
            import torch
            import torch.nn as nn

            class iTransformerModel(nn.Module):
                """
                iTransformer: 在变量维度应用注意力机制

                传统 Transformer: attention(time_tokens)
                iTransformer: attention(variable_tokens)
                """

                def __init__(
                    self,
                    input_len,
                    pred_len,
                    n_features,
                    d_model,
                    n_heads,
                    n_layers,
                    d_ff,
                    dropout,
                ):
                    super().__init__()
                    self.input_len = input_len
                    self.pred_len = pred_len
                    self.n_features = n_features

                    # Embed each variable's time series into d_model dimension
                    self.embedding = nn.Linear(input_len, d_model)

                    # Transformer encoder operates on variable dimension
                    encoder_layer = nn.TransformerEncoderLayer(
                        d_model=d_model,
                        nhead=n_heads,
                        dim_feedforward=d_ff,
                        dropout=dropout,
                        batch_first=True,
                    )
                    self.encoder = nn.TransformerEncoder(encoder_layer, num_layers=n_layers)

                    # Project back to prediction length
                    self.projection = nn.Linear(d_model, pred_len)

                def forward(self, x):
                    # x: [batch, input_len, n_features]
                    # Transpose to [batch, n_features, input_len]
                    x = x.permute(0, 2, 1)

                    # Embed: [batch, n_features, d_model]
                    x = self.embedding(x)

                    # Transformer on variable dimension
                    # [batch, n_features, d_model] -> attention on n_features
                    x = self.encoder(x)

                    # Project: [batch, n_features, pred_len]
                    x = self.projection(x)

                    # Transpose back: [batch, pred_len, n_features]
                    return x.permute(0, 2, 1)

            return iTransformerModel(
                input_len=input_len,
                pred_len=pred_len,
                n_features=n_features,
                d_model=self.d_model,
                n_heads=self.n_heads,
                n_layers=self.n_layers,
                d_ff=self.d_ff,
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
        val_ratio: float = 0.1,
    ) -> None:
        """训练模型"""
        try:
            import torch
            import torch.nn as nn
            from torch.utils.data import DataLoader, TensorDataset

            # Prepare data
            data = np.atleast_2d(data)
            if data.shape[0] == 1:
                data = data.T
            n_features = data.shape[1] if len(data.shape) > 1 else 1
            data = data.reshape(-1, n_features)

            # Build model
            input_len = min(len(data) // 2, 96)
            pred_len = min(input_len, 96)

            # iTransformer needs at least 2 features to show its advantage
            # For univariate, we can add lagged features
            if n_features == 1:
                # Add lagged features
                lags = [1, 2, 4, 8, 12, 24]
                lagged_data = [data]
                for lag in lags:
                    lagged = np.roll(data, lag, axis=0)
                    lagged[:lag] = data[:lag]  # Fill beginning
                    lagged_data.append(lagged)
                data = np.hstack(lagged_data)
                n_features = data.shape[1]

            self._model = self._build_model(input_len, pred_len, n_features)
            if self._model is None:
                self._fitted = True
                return

            # Create sequences
            X, y = [], []
            for i in range(len(data) - input_len - pred_len + 1):
                X.append(data[i : i + input_len])
                y.append(
                    data[i + input_len : i + input_len + pred_len, :1]
                )  # Only predict first feature

            X = np.array(X, dtype=np.float32)
            y = np.array(y, dtype=np.float32)

            # Normalize
            self._mean = X.mean(axis=(0, 1), keepdims=True)
            self._std = X.std(axis=(0, 1), keepdims=True) + 1e-8
            X = (X - self._mean) / self._std

            self._y_mean = y.mean()
            self._y_std = y.std() + 1e-8
            y = (y - self._y_mean) / self._y_std

            # Training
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
                    output = self._model(X_batch)[:, :, :1]  # First feature
                    loss = criterion(output, y_batch)
                    loss.backward()
                    optimizer.step()
                    total_loss += loss.item()

                if (epoch + 1) % 20 == 0:
                    logger.info(
                        f"Epoch {epoch+1}/{epochs}, Loss: {total_loss/len(train_loader):.6f}"
                    )

            self._fitted = True
            self._input_len = input_len
            self._pred_len = pred_len
            self._n_features = n_features
            self._original_n_features = 1

        except ImportError:
            logger.warning("PyTorch not available")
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

        # Add lagged features
        data = data.reshape(-1, 1)
        lags = [1, 2, 4, 8, 12, 24]
        lagged_data = [data]
        for lag in lags:
            lagged = np.roll(data, lag, axis=0)
            lagged[:lag] = data[:lag]
            lagged_data.append(lagged)
        data = np.hstack(lagged_data)

        # Normalize and prepare
        if len(data) < self._input_len:
            pad = np.full((self._input_len - len(data), data.shape[1]), data.mean())
            data = np.vstack([pad, data])

        input_data = data[-self._input_len :]
        input_data = (input_data - self._mean.squeeze()) / self._std.squeeze()
        input_tensor = torch.from_numpy(input_data.astype(np.float32)).unsqueeze(0).to(device)

        # Predict
        predictions = []
        self._model.eval()
        with torch.no_grad():
            while len(predictions) < horizon:
                output = self._model(input_tensor)
                pred = output[:, :, 0].cpu().numpy()[0]
                predictions.extend(pred.tolist())

                if len(predictions) < horizon:
                    # Update input (slide window)
                    new_values = pred * self._y_std + self._y_mean
                    for i, v in enumerate(new_values[: min(len(new_values), self._input_len)]):
                        # Create new row with lagged features
                        new_row = np.zeros(data.shape[1])
                        new_row[0] = v
                        for j, lag in enumerate(lags):
                            if i >= lag:
                                new_row[j + 1] = new_values[i - lag]
                            else:
                                new_row[j + 1] = data[-1, j + 1]
                        input_data = np.vstack([input_data[1:], new_row])
                    input_data = (input_data - self._mean.squeeze()) / self._std.squeeze()
                    input_tensor = (
                        torch.from_numpy(input_data.astype(np.float32)).unsqueeze(0).to(device)
                    )

        predictions = np.array(predictions[:horizon]) * self._y_std + self._y_mean
        timestamps = self._generate_timestamps(request, horizon)

        return ForecastOutput(
            predictions=predictions,
            timestamps=timestamps,
            model_id="itransformer",
        )

    def _fallback_predict(
        self, data: np.ndarray, horizon: int, request: ForecastRequest
    ) -> ForecastOutput:
        """后备预测"""
        # Linear trend + seasonality
        n = len(data)
        x = np.arange(n)
        slope, intercept = np.polyfit(x, data, 1)

        future_x = np.arange(n, n + horizon)
        trend = slope * future_x + intercept

        # Add seasonal component if data is long enough
        if n >= 48:
            period = 24  # Assume hourly data
            seasonal = np.tile(data[-period:] - np.mean(data[-period:]), horizon // period + 1)[
                :horizon
            ]
            predictions = trend + seasonal * 0.5
        else:
            predictions = trend

        timestamps = self._generate_timestamps(request, horizon)

        return ForecastOutput(
            predictions=predictions,
            timestamps=timestamps,
            model_id="itransformer",
        )
