"""
Inference Optimization Module

Provides optimization techniques for AI model inference:
- Request batching for GPU efficiency
- Result caching to avoid redundant computation
- Asynchronous execution with concurrency control
- Hardware acceleration configuration

Example:
    ```python
    from shared.inference import OptimizedInferenceEngine, OptimizationConfig

    # Configure optimization
    config = OptimizationConfig(
        enable_batching=True,
        max_batch_size=32,
        batch_timeout_ms=10.0,
        enable_caching=True,
        cache_ttl_seconds=300
    )

    # Create engine
    async def run_model(inputs):
        # Your model inference code
        return [model(inp) for inp in inputs]

    engine = OptimizedInferenceEngine(run_model, config)

    # Run inference
    result = await engine.infer(input_data, model_name="bert-ner")
    print(f"Latency: {result.latency_ms:.2f}ms")
    print(f"Cached: {result.cached}")

    # Get statistics
    stats = engine.stats()
    print(f"Average latency: {stats['avg_latency_ms']:.2f}ms")
    print(f"Cache hit rate: {stats['cache']['hit_rate']:.2%}")
    ```
"""

from .optimization import (BatchProcessor, InferenceRequest, InferenceResult,
                           OptimizationConfig, OptimizedInferenceEngine,
                           ResultCache)

__all__ = [
    "OptimizedInferenceEngine",
    "OptimizationConfig",
    "InferenceRequest",
    "InferenceResult",
    "BatchProcessor",
    "ResultCache",
]
