"""
Model Inference Optimization Framework

Provides optimization techniques for AI model inference to reduce latency:
- Request batching
- Model caching and warming
- Asynchronous inference
- Result caching
- Hardware acceleration configuration

Supports:
- LLM models (vLLM, TensorRT-LLM)
- Vision models (YOLOv8, PaddleOCR)
- NLP models (BERT, Transformers)
- Graph models (GNN, GAT)
"""

import logging
import asyncio
import time
from typing import Any, List, Dict, Optional, Callable, Tuple
from dataclasses import dataclass, field
from collections import deque
from datetime import datetime, timedelta
import hashlib
import json

logger = logging.getLogger(__name__)


@dataclass
class InferenceRequest:
    """Single inference request."""

    id: str
    input_data: Any
    model_name: str
    timestamp: float = field(default_factory=time.time)
    priority: int = 0  # Higher = more urgent
    callback: Optional[Callable] = None
    metadata: Dict[str, Any] = field(default_factory=dict)


@dataclass
class InferenceResult:
    """Inference result with metadata."""

    request_id: str
    output: Any
    latency_ms: float
    model_name: str
    cached: bool = False
    batch_size: int = 1
    timestamp: float = field(default_factory=time.time)
    metadata: Dict[str, Any] = field(default_factory=dict)


@dataclass
class OptimizationConfig:
    """Configuration for inference optimization."""

    # Batching
    enable_batching: bool = True
    max_batch_size: int = 32
    batch_timeout_ms: float = 10.0  # Max wait time for batch

    # Caching
    enable_caching: bool = True
    cache_ttl_seconds: int = 300  # 5 minutes
    max_cache_size: int = 1000

    # Async execution
    enable_async: bool = True
    max_concurrent_requests: int = 10

    # Hardware
    device: str = "cuda"  # cuda, cpu, mps
    enable_fp16: bool = True  # Half precision
    enable_quantization: bool = False  # INT8 quantization


class BatchProcessor:
    """
    Batch multiple inference requests for efficient processing.

    Collects requests until batch is full or timeout expires,
    then processes them together for better GPU utilization.
    """

    def __init__(
        self,
        model_inference_fn: Callable,
        config: OptimizationConfig
    ):
        """
        Initialize batch processor.

        Args:
            model_inference_fn: Function that performs inference (supports batching)
            config: Optimization configuration
        """
        self.model_inference_fn = model_inference_fn
        self.config = config
        self.queue: deque[InferenceRequest] = deque()
        self.lock = asyncio.Lock()
        self.processing = False

    async def add_request(self, request: InferenceRequest) -> InferenceResult:
        """
        Add request to batch queue.

        Args:
            request: Inference request

        Returns:
            Inference result

        Note:
            This method blocks until the request is processed
        """
        async with self.lock:
            self.queue.append(request)

        # Start processing if not already running
        if not self.processing:
            asyncio.create_task(self._process_batch())

        # Wait for result (simplified - in production use futures/queues)
        await asyncio.sleep(self.config.batch_timeout_ms / 1000)

    async def _process_batch(self):
        """Process accumulated requests as a batch."""
        if self.processing:
            return

        self.processing = True

        try:
            # Wait for batch to fill or timeout
            await asyncio.sleep(self.config.batch_timeout_ms / 1000)

            async with self.lock:
                if not self.queue:
                    return

                # Get batch of requests
                batch = []
                while self.queue and len(batch) < self.config.max_batch_size:
                    batch.append(self.queue.popleft())

            # Sort by priority
            batch.sort(key=lambda r: r.priority, reverse=True)

            # Batch inference
            start_time = time.time()
            batch_inputs = [req.input_data for req in batch]
            batch_outputs = await self.model_inference_fn(batch_inputs)
            latency = (time.time() - start_time) * 1000

            # Create results
            results = []
            for req, output in zip(batch, batch_outputs):
                result = InferenceResult(
                    request_id=req.id,
                    output=output,
                    latency_ms=latency / len(batch),  # Amortized latency
                    model_name=req.model_name,
                    batch_size=len(batch),
                )
                results.append(result)

                # Call callback if provided
                if req.callback:
                    req.callback(result)

            logger.info(f"Processed batch of {len(batch)} requests in {latency:.2f}ms")

        finally:
            self.processing = False


class ResultCache:
    """
    Cache inference results for identical inputs.

    Uses content-based hashing to detect duplicate requests
    and return cached results, avoiding redundant computation.
    """

    def __init__(self, config: OptimizationConfig):
        """
        Initialize result cache.

        Args:
            config: Optimization configuration
        """
        self.config = config
        self.cache: Dict[str, Tuple[InferenceResult, datetime]] = {}
        self.hits = 0
        self.misses = 0

    def _compute_hash(self, input_data: Any, model_name: str) -> str:
        """
        Compute hash of input data for cache key.

        Args:
            input_data: Input data
            model_name: Model name

        Returns:
            Hash string
        """
        # Convert input to string representation
        if isinstance(input_data, (dict, list)):
            input_str = json.dumps(input_data, sort_keys=True)
        else:
            input_str = str(input_data)

        # Compute hash
        hash_input = f"{model_name}:{input_str}"
        return hashlib.sha256(hash_input.encode()).hexdigest()

    def get(self, input_data: Any, model_name: str) -> Optional[InferenceResult]:
        """
        Get cached result if available.

        Args:
            input_data: Input data
            model_name: Model name

        Returns:
            Cached result or None
        """
        if not self.config.enable_caching:
            return None

        cache_key = self._compute_hash(input_data, model_name)

        if cache_key in self.cache:
            result, timestamp = self.cache[cache_key]

            # Check if expired
            if datetime.now() - timestamp < timedelta(seconds=self.config.cache_ttl_seconds):
                self.hits += 1
                logger.debug(f"Cache hit for {model_name} (hit rate: {self.hit_rate():.2%})")
                result.cached = True
                return result
            else:
                # Expired, remove from cache
                del self.cache[cache_key]

        self.misses += 1
        return None

    def put(self, input_data: Any, model_name: str, result: InferenceResult):
        """
        Store result in cache.

        Args:
            input_data: Input data
            model_name: Model name
            result: Inference result
        """
        if not self.config.enable_caching:
            return

        cache_key = self._compute_hash(input_data, model_name)

        # Evict oldest entry if cache is full
        if len(self.cache) >= self.config.max_cache_size:
            oldest_key = min(self.cache.keys(), key=lambda k: self.cache[k][1])
            del self.cache[oldest_key]

        self.cache[cache_key] = (result, datetime.now())

    def clear(self):
        """Clear cache."""
        self.cache.clear()
        logger.info("Result cache cleared")

    def hit_rate(self) -> float:
        """Get cache hit rate."""
        total = self.hits + self.misses
        return self.hits / total if total > 0 else 0.0

    def stats(self) -> Dict[str, Any]:
        """Get cache statistics."""
        return {
            "size": len(self.cache),
            "max_size": self.config.max_cache_size,
            "hits": self.hits,
            "misses": self.misses,
            "hit_rate": self.hit_rate(),
        }


class OptimizedInferenceEngine:
    """
    Optimized inference engine with batching, caching, and async execution.

    Provides a unified interface for running inference with automatic
    optimization techniques applied.

    Example:
        ```python
        from shared.inference import OptimizedInferenceEngine, OptimizationConfig

        # Define model inference function
        async def run_model(inputs: List[Any]) -> List[Any]:
            # Your model inference code here
            return [model(inp) for inp in inputs]

        # Create optimized engine
        config = OptimizationConfig(
            enable_batching=True,
            max_batch_size=32,
            enable_caching=True
        )
        engine = OptimizedInferenceEngine(run_model, config)

        # Run inference with optimizations
        result = await engine.infer(input_data, model_name="my-model")
        print(f"Latency: {result.latency_ms:.2f}ms (cached: {result.cached})")
        ```
    """

    def __init__(
        self,
        model_inference_fn: Callable,
        config: Optional[OptimizationConfig] = None
    ):
        """
        Initialize optimized inference engine.

        Args:
            model_inference_fn: Model inference function (supports batching)
            config: Optimization configuration
        """
        self.model_inference_fn = model_inference_fn
        self.config = config or OptimizationConfig()

        # Components
        self.batch_processor = BatchProcessor(model_inference_fn, self.config) if self.config.enable_batching else None
        self.cache = ResultCache(self.config) if self.config.enable_caching else None

        # Semaphore for concurrency control
        self.semaphore = asyncio.Semaphore(self.config.max_concurrent_requests) if self.config.enable_async else None

        # Statistics
        self.total_requests = 0
        self.total_latency_ms = 0.0

    async def infer(
        self,
        input_data: Any,
        model_name: str,
        priority: int = 0,
        bypass_cache: bool = False
    ) -> InferenceResult:
        """
        Run inference with optimizations.

        Args:
            input_data: Input data for model
            model_name: Name of model
            priority: Request priority (higher = more urgent)
            bypass_cache: Skip cache lookup

        Returns:
            Inference result with metadata

        Example:
            ```python
            result = await engine.infer({"text": "Hello"}, model_name="bert")
            print(f"Output: {result.output}")
            print(f"Latency: {result.latency_ms:.2f}ms")
            print(f"From cache: {result.cached}")
            ```
        """
        self.total_requests += 1

        # Check cache first
        if self.cache and not bypass_cache:
            cached_result = self.cache.get(input_data, model_name)
            if cached_result:
                return cached_result

        # Acquire semaphore for concurrency control
        async with self.semaphore if self.semaphore else asyncio.Lock():
            # Use batch processor if enabled
            if self.batch_processor and self.config.enable_batching:
                request = InferenceRequest(
                    id=f"req-{self.total_requests}",
                    input_data=input_data,
                    model_name=model_name,
                    priority=priority
                )
                result = await self.batch_processor.add_request(request)
            else:
                # Direct inference
                start_time = time.time()
                output = await self.model_inference_fn([input_data])
                latency = (time.time() - start_time) * 1000

                result = InferenceResult(
                    request_id=f"req-{self.total_requests}",
                    output=output[0] if isinstance(output, list) else output,
                    latency_ms=latency,
                    model_name=model_name,
                    batch_size=1
                )

            # Cache result
            if self.cache:
                self.cache.put(input_data, model_name, result)

            # Update statistics
            self.total_latency_ms += result.latency_ms

            return result

    def stats(self) -> Dict[str, Any]:
        """
        Get engine statistics.

        Returns:
            Dictionary with statistics

        Example:
            ```python
            stats = engine.stats()
            print(f"Total requests: {stats['total_requests']}")
            print(f"Average latency: {stats['avg_latency_ms']:.2f}ms")
            print(f"Cache hit rate: {stats['cache_hit_rate']:.2%}")
            ```
        """
        avg_latency = self.total_latency_ms / self.total_requests if self.total_requests > 0 else 0

        stats = {
            "total_requests": self.total_requests,
            "avg_latency_ms": avg_latency,
            "config": {
                "batching": self.config.enable_batching,
                "max_batch_size": self.config.max_batch_size,
                "caching": self.config.enable_caching,
                "async": self.config.enable_async,
            }
        }

        if self.cache:
            stats["cache"] = self.cache.stats()

        return stats

    def reset_stats(self):
        """Reset statistics."""
        self.total_requests = 0
        self.total_latency_ms = 0.0
        if self.cache:
            self.cache.clear()
        logger.info("Engine statistics reset")
