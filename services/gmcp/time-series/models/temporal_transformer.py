"""
Temporal Transformer model for time-series feature extraction.

Architecture per spec:
- Input dimension: 64
- Hidden dimension: 256
- Output dimension: 128
- Attention heads: 8
- Transformer layers: 6
- Positional encoding: Learned

Performance targets:
- Inference latency: <10ms per sample
- Batch throughput: >1000 samples/second
"""

import math
from typing import Any

import torch
import torch.nn as nn
import torch.nn.functional as F


class PositionalEncoding(nn.Module):
    """Positional encoding for transformer (sinusoidal or learned)."""

    def __init__(
        self,
        d_model: int,
        max_len: int = 512,
        dropout: float = 0.1,
        encoding_type: str = "learned",
    ):
        super().__init__()
        self.dropout = nn.Dropout(p=dropout)
        self.encoding_type = encoding_type

        if encoding_type == "learned":
            self.pe = nn.Parameter(torch.randn(1, max_len, d_model) * 0.02)
        else:
            # Sinusoidal encoding
            pe = torch.zeros(max_len, d_model)
            position = torch.arange(0, max_len, dtype=torch.float).unsqueeze(1)
            div_term = torch.exp(
                torch.arange(0, d_model, 2).float() * (-math.log(10000.0) / d_model)
            )
            pe[:, 0::2] = torch.sin(position * div_term)
            pe[:, 1::2] = torch.cos(position * div_term)
            pe = pe.unsqueeze(0)
            self.register_buffer("pe", pe)

    def forward(self, x: torch.Tensor) -> torch.Tensor:
        """
        Args:
            x: Tensor of shape [batch_size, seq_len, d_model]

        Returns:
            Tensor with positional encoding added
        """
        x = x + self.pe[:, : x.size(1), :]
        return self.dropout(x)


class MultiHeadAttention(nn.Module):
    """Multi-head self-attention with optional causal masking."""

    def __init__(
        self,
        d_model: int,
        num_heads: int = 8,
        dropout: float = 0.1,
        causal: bool = False,
    ):
        super().__init__()
        assert d_model % num_heads == 0

        self.d_model = d_model
        self.num_heads = num_heads
        self.d_k = d_model // num_heads
        self.causal = causal

        self.q_proj = nn.Linear(d_model, d_model)
        self.k_proj = nn.Linear(d_model, d_model)
        self.v_proj = nn.Linear(d_model, d_model)
        self.out_proj = nn.Linear(d_model, d_model)

        self.dropout = nn.Dropout(dropout)
        self.scale = math.sqrt(self.d_k)

    def forward(
        self,
        query: torch.Tensor,
        key: torch.Tensor,
        value: torch.Tensor,
        mask: torch.Tensor | None = None,
    ) -> tuple[torch.Tensor, torch.Tensor]:
        """
        Args:
            query: [batch_size, seq_len, d_model]
            key: [batch_size, seq_len, d_model]
            value: [batch_size, seq_len, d_model]
            mask: Optional attention mask

        Returns:
            Tuple of (output, attention_weights)
        """
        batch_size, seq_len, _ = query.size()

        # Project and reshape to [batch, heads, seq_len, d_k]
        q = self.q_proj(query).view(batch_size, seq_len, self.num_heads, self.d_k).transpose(1, 2)
        k = self.k_proj(key).view(batch_size, seq_len, self.num_heads, self.d_k).transpose(1, 2)
        v = self.v_proj(value).view(batch_size, seq_len, self.num_heads, self.d_k).transpose(1, 2)

        # Attention scores
        scores = torch.matmul(q, k.transpose(-2, -1)) / self.scale

        # Apply causal mask if needed
        if self.causal:
            causal_mask = torch.triu(
                torch.ones(seq_len, seq_len, device=scores.device, dtype=torch.bool),
                diagonal=1,
            )
            scores = scores.masked_fill(causal_mask, float("-inf"))

        if mask is not None:
            scores = scores.masked_fill(mask == 0, float("-inf"))

        attn_weights = F.softmax(scores, dim=-1)
        attn_weights = self.dropout(attn_weights)

        # Apply attention to values
        context = torch.matmul(attn_weights, v)

        # Reshape back
        context = context.transpose(1, 2).contiguous().view(batch_size, seq_len, self.d_model)

        output = self.out_proj(context)

        return output, attn_weights


class FeedForward(nn.Module):
    """Feed-forward network with GELU activation."""

    def __init__(self, d_model: int, d_ff: int, dropout: float = 0.1):
        super().__init__()
        self.linear1 = nn.Linear(d_model, d_ff)
        self.linear2 = nn.Linear(d_ff, d_model)
        self.dropout = nn.Dropout(dropout)

    def forward(self, x: torch.Tensor) -> torch.Tensor:
        return self.linear2(self.dropout(F.gelu(self.linear1(x))))


class TransformerEncoderLayer(nn.Module):
    """Single transformer encoder layer with pre-norm."""

    def __init__(
        self,
        d_model: int,
        num_heads: int = 8,
        d_ff: int = 1024,
        dropout: float = 0.1,
        causal: bool = False,
    ):
        super().__init__()

        self.self_attn = MultiHeadAttention(d_model, num_heads, dropout, causal)
        self.ff = FeedForward(d_model, d_ff, dropout)

        self.norm1 = nn.LayerNorm(d_model)
        self.norm2 = nn.LayerNorm(d_model)

        self.dropout = nn.Dropout(dropout)

    def forward(
        self,
        x: torch.Tensor,
        mask: torch.Tensor | None = None,
    ) -> tuple[torch.Tensor, torch.Tensor]:
        """
        Args:
            x: [batch_size, seq_len, d_model]
            mask: Optional attention mask

        Returns:
            Tuple of (output, attention_weights)
        """
        # Pre-norm attention
        normed = self.norm1(x)
        attn_out, attn_weights = self.self_attn(normed, normed, normed, mask)
        x = x + self.dropout(attn_out)

        # Pre-norm feed-forward
        normed = self.norm2(x)
        ff_out = self.ff(normed)
        x = x + self.dropout(ff_out)

        return x, attn_weights


class TemporalTransformer(nn.Module):
    """
    Temporal Transformer for power grid time-series analysis.

    Processes sequences of measurement data to extract temporal features
    for anomaly detection, forecasting, and pattern recognition.

    Architecture:
    - Input projection: input_dim -> hidden_dim
    - Positional encoding (learned by default)
    - N transformer encoder layers
    - Output projection: hidden_dim -> output_dim
    """

    def __init__(self, config: dict[str, Any]):
        super().__init__()

        self.config = config
        self.input_dim = config.get("input_dim", 64)
        self.hidden_dim = config.get("hidden_dim", 256)
        self.output_dim = config.get("output_dim", 128)
        self.num_heads = config.get("num_heads", 8)
        self.num_layers = config.get("num_layers", 6)
        self.dropout = config.get("dropout", 0.1)
        self.max_seq_length = config.get("max_seq_length", 512)
        self.encoding_type = config.get("positional_encoding", "learned")

        # Input projection
        self.input_projection = nn.Sequential(
            nn.Linear(self.input_dim, self.hidden_dim),
            nn.LayerNorm(self.hidden_dim),
            nn.GELU(),
            nn.Dropout(self.dropout),
        )

        # Positional encoding
        self.pos_encoding = PositionalEncoding(
            d_model=self.hidden_dim,
            max_len=self.max_seq_length,
            dropout=self.dropout,
            encoding_type=self.encoding_type,
        )

        # Transformer encoder layers
        self.layers = nn.ModuleList(
            [
                TransformerEncoderLayer(
                    d_model=self.hidden_dim,
                    num_heads=self.num_heads,
                    d_ff=self.hidden_dim * 4,
                    dropout=self.dropout,
                    causal=False,
                )
                for _ in range(self.num_layers)
            ]
        )

        # Final layer norm
        self.final_norm = nn.LayerNorm(self.hidden_dim)

        # Output projection
        self.output_projection = nn.Sequential(
            nn.Linear(self.hidden_dim, self.hidden_dim),
            nn.GELU(),
            nn.Dropout(self.dropout),
            nn.Linear(self.hidden_dim, self.output_dim),
        )

        # CLS token for sequence-level representation
        self.cls_token = nn.Parameter(torch.randn(1, 1, self.hidden_dim) * 0.02)

        # Initialize weights
        self._init_weights()

    def _init_weights(self) -> None:
        """Initialize model weights."""
        for module in self.modules():
            if isinstance(module, nn.Linear):
                nn.init.xavier_uniform_(module.weight)
                if module.bias is not None:
                    nn.init.zeros_(module.bias)
            elif isinstance(module, nn.LayerNorm):
                nn.init.ones_(module.weight)
                nn.init.zeros_(module.bias)

    def forward(
        self,
        x: torch.Tensor,
        mask: torch.Tensor | None = None,
        return_attention: bool = False,
    ) -> dict[str, torch.Tensor]:
        """
        Forward pass of the temporal transformer.

        Args:
            x: Input tensor [batch_size, seq_len, input_dim]
            mask: Optional attention mask [batch_size, seq_len]
            return_attention: Whether to return attention weights

        Returns:
            Dictionary containing:
                - sequence_embedding: [batch_size, output_dim]
                - token_embeddings: [batch_size, seq_len, output_dim]
                - attention_weights: Optional list of attention weights per layer
        """
        batch_size, seq_len, _ = x.size()

        # Input projection
        x = self.input_projection(x)

        # Add CLS token
        cls_tokens = self.cls_token.expand(batch_size, -1, -1)
        x = torch.cat([cls_tokens, x], dim=1)

        # Positional encoding
        x = self.pos_encoding(x)

        # Extend mask for CLS token
        if mask is not None:
            cls_mask = torch.ones(batch_size, 1, device=mask.device, dtype=mask.dtype)
            mask = torch.cat([cls_mask, mask], dim=1)

        # Transformer layers
        attention_weights = []
        for layer in self.layers:
            x, attn = layer(x, mask)
            if return_attention:
                attention_weights.append(attn)

        # Final norm
        x = self.final_norm(x)

        # Split CLS token and sequence tokens
        cls_output = x[:, 0]
        token_outputs = x[:, 1:]

        # Output projections
        sequence_embedding = self.output_projection(cls_output)
        token_embeddings = self.output_projection(token_outputs)

        result = {
            "sequence_embedding": sequence_embedding,
            "token_embeddings": token_embeddings,
        }

        if return_attention:
            result["attention_weights"] = attention_weights

        return result

    def get_sequence_embedding(self, x: torch.Tensor) -> torch.Tensor:
        """Get sequence-level embedding (convenience method)."""
        result = self.forward(x, return_attention=False)
        return result["sequence_embedding"]

    def count_parameters(self) -> int:
        """Count total trainable parameters."""
        return sum(p.numel() for p in self.parameters() if p.requires_grad)

    @property
    def embedding_dim(self) -> int:
        """Return the output embedding dimension."""
        return self.output_dim


def create_temporal_transformer(config: dict[str, Any] | None = None) -> TemporalTransformer:
    """
    Factory function to create a temporal transformer with default config.

    Args:
        config: Optional configuration dictionary

    Returns:
        Initialized TemporalTransformer model
    """
    default_config = {
        "input_dim": 64,
        "hidden_dim": 256,
        "output_dim": 128,
        "num_heads": 8,
        "num_layers": 6,
        "dropout": 0.1,
        "max_seq_length": 512,
        "positional_encoding": "learned",
    }

    if config:
        default_config.update(config)

    return TemporalTransformer(default_config)


# Aliases for backward compatibility
TemporalAttention = MultiHeadAttention
TemporalTransformerBlock = TransformerEncoderLayer
TemporalTransformerEncoder = TemporalTransformer


def get_default_config() -> dict[str, Any]:
    """Get default configuration for temporal transformer."""
    return {
        "input_dim": 64,
        "hidden_dim": 256,
        "output_dim": 128,
        "num_heads": 8,
        "num_layers": 6,
        "dropout": 0.1,
        "max_seq_length": 512,
        "positional_encoding": "learned",
    }
