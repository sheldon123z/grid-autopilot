# Performance Benchmark Tests

## Overview

Comprehensive performance benchmark suite for Grid AutoPilot services measuring:

- **Latency**: Response time for individual operations
- **Throughput**: Requests per second under various load levels
- **Resource Usage**: CPU, memory, and disk utilization
- **Scalability**: Performance characteristics under increasing load

## Test Categories

### 1. Latency Benchmarks (`TestServiceLatencyBenchmarks`)

Measures response time for key operations:

| Test | Target | Description |
|------|--------|-------------|
| `test_health_check_latency` | < 50ms | Health endpoint response time (100 requests) |
| `test_llm_inference_latency` | < 1s | LLM completion latency (20 inferences) |
| `test_vision_recognition_latency` | < 1s | YOLO + OCR processing (10 images) |
| `test_alarm_fusion_latency` | < 500ms | Alarm batch processing (50 batches of 10 alarms) |

**Metrics Reported**:
- Min/Mean/Median/P95/P99/Max latency (ms)
- Success rate
- Throughput (requests/second)

### 2. Throughput Benchmarks (`TestThroughputBenchmarks`)

Measures concurrent request handling capacity:

| Test | Concurrency Levels | Description |
|------|-------------------|-------------|
| `test_concurrent_request_throughput` | 10, 50, 100 | Concurrent health check requests |

**Metrics Reported**:
- Throughput (req/s) at each concurrency level
- Success rate
- Mean and P95 latency

### 3. Resource Usage Benchmarks (`TestResourceUsageBenchmarks`)

Monitors system resource consumption:

| Test | Metrics | Description |
|------|---------|-------------|
| `test_service_cpu_memory_usage` | CPU%, Memory, Disk | Baseline resource usage |
| `test_memory_leak_detection` | Memory growth | 1000 requests with memory sampling |

**Metrics Reported**:
- CPU usage (%)
- Memory usage (GB, %)
- Disk usage (GB, %)
- Process RSS/VMS memory
- Memory growth over time

### 4. Scalability Benchmarks (`TestScalabilityBenchmarks`)

Tests performance under increasing load:

| Test | Load Levels | Description |
|------|------------|-------------|
| `test_load_scaling` | 10, 100, 500, 1000 | Health check requests at various loads |

**Metrics Reported**:
- Throughput at each load level
- P95/P99 latency
- Scalability score (1.0 = perfect linear scaling)

## Running Benchmarks

### Prerequisites

1. **Install dependencies**:
   ```bash
   pip install pytest pytest-asyncio httpx psutil
   ```

2. **Start all services** (or specific services you want to test):
   ```bash
   # Using Docker Compose
   docker-compose up -d

   # Or using Helm
   helm install grid-autopilot ./infrastructure/helm/grid-autopilot
   ```

3. **Verify services are running**:
   ```bash
   # Check health endpoints
   curl http://localhost:8000/health/live
   curl http://localhost:9000/health/live
   curl http://localhost:7000/health/live
   ```

### Run All Benchmarks

```bash
# Run all performance tests
pytest tests/performance/ -v -s -m benchmark

# Run with coverage
pytest tests/performance/ -v -s -m benchmark --cov=services
```

### Run Specific Benchmark Category

```bash
# Latency benchmarks only
pytest tests/performance/test_performance_benchmarks.py::TestServiceLatencyBenchmarks -v -s

# Throughput benchmarks only
pytest tests/performance/test_performance_benchmarks.py::TestThroughputBenchmarks -v -s

# Resource usage benchmarks only
pytest tests/performance/test_performance_benchmarks.py::TestResourceUsageBenchmarks -v -s

# Scalability benchmarks only
pytest tests/performance/test_performance_benchmarks.py::TestScalabilityBenchmarks -v -s
```

### Run Single Test

```bash
# Run specific test
pytest tests/performance/test_performance_benchmarks.py::TestServiceLatencyBenchmarks::test_health_check_latency -v -s
```

## Interpreting Results

### Latency Benchmarks

**Example Output**:
```
============================================================
BENCHMARK: Health Check Latency
============================================================
Requests:       100
Success Rate:   100.00%
Throughput:     250.00 req/s
Latency (ms):
  Min:          12.34
  Mean:         38.56
  Median:       36.78
  P95:          45.23
  P99:          48.91
  Max:          52.10
============================================================
```

**Interpretation**:
- ✅ **PASS**: Mean < 50ms target
- **P95 latency**: 95% of requests complete within 45.23ms
- **P99 latency**: 99% of requests complete within 48.91ms
- **Max latency**: Worst-case response time

### Throughput Benchmarks

**Example Output**:
```
Concurrency: 10
  Throughput:     250.00 req/s
  Success Rate:   100.00%
  Mean Latency:   40.00ms
  P95 Latency:    48.00ms

Concurrency: 50
  Throughput:     980.00 req/s
  Success Rate:   100.00%
  Mean Latency:   51.02ms
  P95 Latency:    65.00ms
```

**Interpretation**:
- Throughput scales well from 10 to 50 concurrent requests
- Latency increase is acceptable (< 30% increase)
- 100% success rate indicates no errors under load

### Resource Usage Benchmarks

**Example Output**:
```
System Resources:
  CPU Usage:      15.5%
  Memory Total:   16.00 GB
  Memory Used:    8.45 GB (52.8%)
  Memory Avail:   7.55 GB
  Disk Usage:     120.00 GB / 500.00 GB (24.0%)
```

**Interpretation**:
- ✅ Memory < 90%: Healthy
- ✅ Disk < 90%: Healthy
- Monitor if memory or disk exceed 80%

### Scalability Benchmarks

**Example Output**:
```
Scalability Analysis:
  Throughput Ratio: 8.50x
  Load Ratio:       10.00x
  Scalability:      85.00% (1.0 = perfect linear scaling)
  ✓ Good scalability
```

**Interpretation**:
- **85% scalability**: Near-linear scaling (very good)
- **> 80%**: Good scalability
- **50-80%**: Moderate scalability
- **< 50%**: Poor scalability (investigate bottlenecks)

## Performance Targets

| Metric | Target | Alert Threshold |
|--------|--------|----------------|
| Health check latency (mean) | < 50ms | > 100ms |
| LLM inference (P95) | < 1s | > 2s |
| Vision recognition (P95) | < 1s | > 2s |
| Alarm fusion (P95) | < 500ms | > 1s |
| Success rate | > 99% | < 95% |
| Memory usage | < 80% | > 90% |
| Disk usage | < 80% | > 90% |
| Scalability score | > 0.8 | < 0.5 |

## CI/CD Integration

### Add to GitHub Actions

```yaml
# .github/workflows/performance-tests.yml
name: Performance Tests

on:
  schedule:
    - cron: '0 2 * * *'  # Daily at 2 AM
  workflow_dispatch:

jobs:
  performance:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v3
      - name: Set up Python
        uses: actions/setup-python@v4
        with:
          python-version: '3.11'
      - name: Install dependencies
        run: |
          pip install -r requirements.txt
          pip install pytest pytest-asyncio httpx psutil
      - name: Start services
        run: docker-compose up -d
      - name: Wait for services
        run: sleep 30
      - name: Run performance tests
        run: pytest tests/performance/ -v -s -m benchmark
      - name: Upload results
        uses: actions/upload-artifact@v3
        with:
          name: performance-results
          path: test-results/
```

## Troubleshooting

### Tests Fail with Connection Errors

**Problem**: `ConnectionRefusedError` or `httpx.ConnectError`

**Solution**:
1. Verify services are running:
   ```bash
   docker ps | grep grid-autopilot
   ```
2. Check service health:
   ```bash
   curl http://localhost:8000/health/live
   ```
3. Check logs:
   ```bash
   docker logs isdp-llm-engine
   ```

### High Latency Results

**Problem**: Latencies exceed targets

**Possible Causes**:
1. **Resource contention**: Check CPU/memory usage
2. **Network issues**: Run tests on same host as services
3. **Cold start**: Run warmup requests before benchmarks
4. **Database load**: Check DB query performance

**Investigation Steps**:
```bash
# Check resource usage
docker stats

# Check service logs
docker logs isdp-llm-engine --tail 100

# Profile service
py-spy record -o profile.svg -- python -m uvicorn services.isdp.llm-engine.main:app
```

### Memory Leak Detected

**Problem**: Memory grows > 50% during test

**Investigation Steps**:
1. Check for resource leaks:
   ```python
   # Add to service code
   import tracemalloc
   tracemalloc.start()
   # ... run operations ...
   snapshot = tracemalloc.take_snapshot()
   top_stats = snapshot.statistics('lineno')
   for stat in top_stats[:10]:
       print(stat)
   ```

2. Use memory profiler:
   ```bash
   mprof run python -m pytest tests/performance/
   mprof plot
   ```

## Best Practices

1. **Run on dedicated hardware**: Avoid running other applications during benchmarks
2. **Warm up services**: Run 10-20 warmup requests before benchmarking
3. **Multiple runs**: Run benchmarks 3-5 times and take average
4. **Monitor system**: Check `top`/`htop` during tests for bottlenecks
5. **Baseline comparison**: Compare results against previous runs
6. **Document changes**: Record any configuration changes that affect performance

## Performance Optimization Tips

### Service-Level Optimizations

1. **Enable connection pooling**:
   ```python
   # In service code
   from sqlalchemy import create_engine
   engine = create_engine(
       DATABASE_URL,
       pool_size=20,
       max_overflow=0
   )
   ```

2. **Use async where possible**:
   ```python
   # Replace sync requests with async
   import httpx
   async with httpx.AsyncClient() as client:
       response = await client.get(url)
   ```

3. **Cache frequently accessed data**:
   ```python
   from functools import lru_cache

   @lru_cache(maxsize=128)
   def get_model_config(model_id: str):
       # Cached lookup
       pass
   ```

### Infrastructure-Level Optimizations

1. **Horizontal scaling**:
   ```bash
   kubectl scale deployment isdp-llm-engine --replicas=3
   ```

2. **Resource limits**:
   ```yaml
   resources:
     requests:
       memory: "2Gi"
       cpu: "1000m"
     limits:
       memory: "4Gi"
       cpu: "2000m"
   ```

3. **Load balancing**:
   ```yaml
   # In Kubernetes Service
   spec:
     sessionAffinity: ClientIP
   ```

## References

- [pytest-benchmark documentation](https://pytest-benchmark.readthedocs.io/)
- [httpx async client](https://www.python-httpx.org/async/)
- [psutil documentation](https://psutil.readthedocs.io/)
- [Python profiling guide](https://docs.python.org/3/library/profile.html)
