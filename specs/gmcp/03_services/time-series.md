# 时序分析服务 (gmcp-time-series)

[返回服务列表](./README.md) | [上一服务：数据接入服务](./data-ingestion.md)

---

## 3.2.1 功能概述

时序分析服务负责对SCADA/PMU等时序数据进行特征提取、模式识别和异常检测，生成用于下游拓扑识别和状态感知的时序特征向量。

## 3.2.2 模块架构

```
┌─────────────────────────────────────────────────────────────────────────┐
│                    gmcp-time-series 模块架构                             │
├─────────────────────────────────────────────────────────────────────────┤
│                                                                         │
│  ┌───────────────────────────────────────────────────────────────────┐ │
│  │                        【数据预处理层】                             │ │
│  │  ┌─────────────┐  ┌─────────────┐  ┌─────────────┐               │ │
│  │  │ 缺失值处理  │  │ 异常值处理  │  │ 数据对齐    │               │ │
│  │  │ Imputation  │  │ Outlier     │  │ Alignment   │               │ │
│  │  └─────────────┘  └─────────────┘  └─────────────┘               │ │
│  └───────────────────────────────────────────────────────────────────┘ │
│                                  │                                      │
│  ┌───────────────────────────────▼───────────────────────────────────┐ │
│  │                        【特征提取层】                               │ │
│  │  ┌─────────────┐  ┌─────────────┐  ┌─────────────┐               │ │
│  │  │ 时域特征    │  │ 频域特征    │  │ 深度特征    │               │ │
│  │  │ Statistical │  │ Spectral    │  │ Transformer │               │ │
│  │  └─────────────┘  └─────────────┘  └─────────────┘               │ │
│  └───────────────────────────────────────────────────────────────────┘ │
│                                  │                                      │
│  ┌───────────────────────────────▼───────────────────────────────────┐ │
│  │                        【分析推理层】                               │ │
│  │  ┌─────────────┐  ┌─────────────┐  ┌─────────────┐               │ │
│  │  │ 异常检测    │  │ 模式识别    │  │ 趋势预测    │               │ │
│  │  │ Anomaly     │  │ Pattern     │  │ Forecast    │               │ │
│  │  └─────────────┘  └─────────────┘  └─────────────┘               │ │
│  └───────────────────────────────────────────────────────────────────┘ │
│                                                                         │
└─────────────────────────────────────────────────────────────────────────┘
```

## 3.2.3 时序编码器模型规范

### Temporal Transformer 模型配置

```yaml
# config/models/temporal_transformer.yaml
model:
  name: TemporalTransformer
  version: 1.0.0
  architecture:
    input_dim: 64          # 输入特征维度
    hidden_dim: 256        # 隐藏层维度
    output_dim: 128        # 输出嵌入维度
    num_heads: 8           # 注意力头数
    num_layers: 6          # Transformer层数
    dropout: 0.1           # Dropout率
    max_seq_length: 512    # 最大序列长度
    positional_encoding: learned  # 位置编码类型

  training:
    batch_size: 64
    learning_rate: 1e-4
    warmup_steps: 1000
    max_epochs: 100
    early_stopping_patience: 10
    optimizer: AdamW
    scheduler: cosine_annealing
    gradient_clip: 1.0

  inference:
    batch_size: 256
    precision: fp16
    device: cuda
```

### 模型实现

```python
# src/gmcp_time_series/models/temporal_transformer.py

import torch
import torch.nn as nn
import torch.nn.functional as F
from typing import Optional, Tuple
import math

class PositionalEncoding(nn.Module):
    """可学习的位置编码"""

    def __init__(self, d_model: int, max_len: int = 512, dropout: float = 0.1):
        super().__init__()
        self.dropout = nn.Dropout(p=dropout)
        self.pe = nn.Parameter(torch.zeros(1, max_len, d_model))
        nn.init.normal_(self.pe, mean=0, std=0.02)

    def forward(self, x: torch.Tensor) -> torch.Tensor:
        """
        Args:
            x: Tensor of shape [batch_size, seq_len, d_model]
        Returns:
            Tensor of same shape with positional encoding added
        """
        x = x + self.pe[:, :x.size(1), :]
        return self.dropout(x)


class TemporalAttention(nn.Module):
    """时序注意力模块"""

    def __init__(
        self,
        d_model: int,
        num_heads: int,
        dropout: float = 0.1,
        causal: bool = False
    ):
        super().__init__()
        assert d_model % num_heads == 0

        self.d_model = d_model
        self.num_heads = num_heads
        self.d_k = d_model // num_heads
        self.causal = causal

        self.w_q = nn.Linear(d_model, d_model)
        self.w_k = nn.Linear(d_model, d_model)
        self.w_v = nn.Linear(d_model, d_model)
        self.w_o = nn.Linear(d_model, d_model)

        self.dropout = nn.Dropout(dropout)
        self.scale = math.sqrt(self.d_k)

    def forward(
        self,
        query: torch.Tensor,
        key: torch.Tensor,
        value: torch.Tensor,
        mask: Optional[torch.Tensor] = None
    ) -> Tuple[torch.Tensor, torch.Tensor]:
        batch_size, seq_len, _ = query.shape

        # Linear projections
        Q = self.w_q(query).view(batch_size, -1, self.num_heads, self.d_k).transpose(1, 2)
        K = self.w_k(key).view(batch_size, -1, self.num_heads, self.d_k).transpose(1, 2)
        V = self.w_v(value).view(batch_size, -1, self.num_heads, self.d_k).transpose(1, 2)

        # Attention scores
        scores = torch.matmul(Q, K.transpose(-2, -1)) / self.scale

        # Causal mask for autoregressive modeling
        if self.causal:
            causal_mask = torch.triu(
                torch.ones(seq_len, seq_len, device=query.device, dtype=torch.bool),
                diagonal=1
            )
            scores = scores.masked_fill(causal_mask, float('-inf'))

        if mask is not None:
            scores = scores.masked_fill(mask.unsqueeze(1).unsqueeze(2), float('-inf'))

        attention_weights = F.softmax(scores, dim=-1)
        attention_weights = self.dropout(attention_weights)

        # Apply attention to values
        context = torch.matmul(attention_weights, V)
        context = context.transpose(1, 2).contiguous().view(batch_size, -1, self.d_model)

        output = self.w_o(context)

        return output, attention_weights


class TemporalTransformerBlock(nn.Module):
    """Transformer编码器块"""

    def __init__(
        self,
        d_model: int,
        num_heads: int,
        d_ff: int,
        dropout: float = 0.1
    ):
        super().__init__()

        self.attention = TemporalAttention(d_model, num_heads, dropout)
        self.norm1 = nn.LayerNorm(d_model)
        self.norm2 = nn.LayerNorm(d_model)

        self.ff = nn.Sequential(
            nn.Linear(d_model, d_ff),
            nn.GELU(),
            nn.Dropout(dropout),
            nn.Linear(d_ff, d_model),
            nn.Dropout(dropout)
        )

    def forward(
        self,
        x: torch.Tensor,
        mask: Optional[torch.Tensor] = None
    ) -> Tuple[torch.Tensor, torch.Tensor]:
        # Self-attention with residual
        attn_out, attn_weights = self.attention(x, x, x, mask)
        x = self.norm1(x + attn_out)

        # Feed-forward with residual
        ff_out = self.ff(x)
        x = self.norm2(x + ff_out)

        return x, attn_weights


class TemporalTransformerEncoder(nn.Module):
    """时序Transformer编码器"""

    def __init__(self, config: dict):
        super().__init__()

        self.config = config
        d_model = config['hidden_dim']

        # Input projection
        self.input_projection = nn.Linear(config['input_dim'], d_model)

        # Positional encoding
        self.pos_encoding = PositionalEncoding(
            d_model,
            config['max_seq_length'],
            config['dropout']
        )

        # Transformer blocks
        self.blocks = nn.ModuleList([
            TemporalTransformerBlock(
                d_model=d_model,
                num_heads=config['num_heads'],
                d_ff=d_model * 4,
                dropout=config['dropout']
            )
            for _ in range(config['num_layers'])
        ])

        # Output projection
        self.output_projection = nn.Linear(d_model, config['output_dim'])

        # Pooling layer for sequence-level representation
        self.pool = nn.AdaptiveAvgPool1d(1)

    def forward(
        self,
        x: torch.Tensor,
        mask: Optional[torch.Tensor] = None,
        return_attention: bool = False
    ) -> dict:
        """
        Args:
            x: Input tensor of shape [batch_size, seq_len, input_dim]
            mask: Optional padding mask of shape [batch_size, seq_len]
            return_attention: Whether to return attention weights

        Returns:
            Dictionary containing:
                - embedding: Sequence-level embedding [batch_size, output_dim]
                - token_embeddings: Token-level embeddings [batch_size, seq_len, output_dim]
                - attention_weights: (optional) Attention weights from all layers
        """
        # Input projection
        x = self.input_projection(x)

        # Add positional encoding
        x = self.pos_encoding(x)

        # Apply transformer blocks
        attention_weights = []
        for block in self.blocks:
            x, attn = block(x, mask)
            if return_attention:
                attention_weights.append(attn)

        # Output projection
        token_embeddings = self.output_projection(x)

        # Global average pooling for sequence embedding
        embedding = self.pool(token_embeddings.transpose(1, 2)).squeeze(-1)

        result = {
            'embedding': embedding,
            'token_embeddings': token_embeddings
        }

        if return_attention:
            result['attention_weights'] = attention_weights

        return result


class TimeSeriesAnomalyDetector(nn.Module):
    """时序异常检测模型"""

    def __init__(self, encoder: TemporalTransformerEncoder, config: dict):
        super().__init__()

        self.encoder = encoder
        self.reconstruction_head = nn.Sequential(
            nn.Linear(config['output_dim'], config['hidden_dim']),
            nn.GELU(),
            nn.Linear(config['hidden_dim'], config['input_dim'])
        )

        self.anomaly_threshold = config.get('anomaly_threshold', 0.5)

    def forward(self, x: torch.Tensor) -> dict:
        # Encode
        encoded = self.encoder(x)

        # Reconstruct
        reconstructed = self.reconstruction_head(encoded['token_embeddings'])

        # Compute reconstruction error
        recon_error = F.mse_loss(reconstructed, x, reduction='none')
        recon_error = recon_error.mean(dim=-1)  # [batch, seq_len]

        # Anomaly scores
        anomaly_scores = recon_error / (recon_error.mean(dim=-1, keepdim=True) + 1e-8)

        return {
            'embedding': encoded['embedding'],
            'reconstructed': reconstructed,
            'reconstruction_error': recon_error,
            'anomaly_scores': anomaly_scores,
            'is_anomaly': anomaly_scores > self.anomaly_threshold
        }
```

## 3.2.4 特征提取配置

```yaml
# config/feature_extraction.yaml
feature_extraction:
  statistical_features:
    enabled: true
    features:
      - mean
      - std
      - min
      - max
      - median
      - skewness
      - kurtosis
      - q25
      - q75
      - iqr
    window_sizes: [60, 300, 900]  # 1min, 5min, 15min

  spectral_features:
    enabled: true
    fft_bins: 64
    wavelet: db4
    decomposition_levels: 5

  deep_features:
    enabled: true
    model: temporal_transformer
    embedding_dim: 128
    batch_size: 256
```

---

[下一服务：视觉识别服务](./vision.md)
