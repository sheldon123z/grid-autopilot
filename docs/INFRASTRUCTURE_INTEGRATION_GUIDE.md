# Infrastructure Integration Guide

This guide explains how to integrate the three core infrastructure modules (health checks, error handling, and distributed tracing) into Grid AutoPilot services.

## Prerequisites

All services must have access to the `shared/` module:

```python
import sys
from pathlib import Path

# Add shared module to Python path
sys.path.insert(0, str((Path(__file__).parents[3] / "shared").resolve()))
```

## Module Overview

| Module | Purpose | Location |
|--------|---------|----------|
| **Health Checks** | Kubernetes-compatible health probes | `shared/health/` |
| **Error Handling** | Global error handling, retry mechanisms, circuit breaker | `shared/errors/` |
| **Distributed Tracing** | OpenTelemetry integration for request tracking | `shared/telemetry/` |

## Integration Steps

### 1. Import Infrastructure Modules

```python
# Shared infrastructure modules
from errors import (
    GridAutopilotError,
    ServiceUnavailableError,
    NotFoundError,
    TimeoutError as GridTimeoutError,
    setup_fastapi_error_handlers,
)
from health import (
    HealthChecker,
    check_http_endpoint,
    check_port_listening,
)
from telemetry import (
    setup_tracing,
    setup_fastapi_tracing,
    trace_async_function,
    trace_function,
    add_span_attribute,
    add_span_event,
)
```

### 2. Add Global State for Health Checker

```python
# Global state
_config: ServiceConfig | None = None
_health_checker: HealthChecker | None = None
```

### 3. Initialize Tracing in Lifespan

```python
@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncGenerator[None, None]:
    global _config, _health_checker

    _config = get_config()

    # Initialize distributed tracing
    jaeger_endpoint = None  # Set from environment if needed
    if _config.environment == "production" and jaeger_endpoint:
        setup_tracing(
            service_name=_config.service_name,
            jaeger_endpoint=jaeger_endpoint,
            sampling_rate=0.1,  # 10% sampling in production
        )
    else:
        setup_tracing(
            service_name=_config.service_name,
            console_export=_config.debug,
            sampling_rate=1.0,  # 100% sampling in development
        )

    # ... rest of initialization ...
```

### 4. Initialize Health Checker

```python
    # Initialize health checker
    _health_checker = HealthChecker(
        service_name=_config.service_name,
        version=_config.service_version,
    )

    # Register health checks
    async def check_database() -> tuple[bool, str]:
        """Check database connection."""
        try:
            # Test database query
            await db.execute("SELECT 1")
            return True, "Database connection OK"
        except Exception as e:
            return False, f"Database error: {str(e)}"

    _health_checker.add_check(
        "database",
        check_database,
        timeout=5.0,
        required_for_readiness=True,
    )
```

### 5. Setup FastAPI Middleware

```python
# Create FastAPI application
app = FastAPI(
    title="Your Service Name",
    description="Service description",
    version="1.0.0",
    lifespan=lifespan,
)

# Setup global error handlers
setup_fastapi_error_handlers(app)

# Setup FastAPI instrumentation for tracing
setup_fastapi_tracing(app, service_name="your-service-name")
```

### 6. Add Health Endpoints

```python
@app.get("/health")
async def health_check() -> dict:
    """Detailed health check endpoint (Kubernetes-compatible)."""
    if _health_checker is None:
        raise ServiceUnavailableError("service-name", "Health checker not initialized")
    return _health_checker.health()


@app.get("/health/live")
async def liveness_check() -> dict:
    """Liveness probe endpoint (Kubernetes-compatible)."""
    if _health_checker is None:
        raise ServiceUnavailableError("service-name", "Health checker not initialized")
    return _health_checker.liveness()


@app.get("/health/ready")
async def readiness_check() -> dict:
    """Readiness probe endpoint (Kubernetes-compatible)."""
    if _health_checker is None:
        raise ServiceUnavailableError("service-name", "Health checker not initialized")
    return _health_checker.readiness()
```

### 7. Add Tracing to Endpoints

```python
@app.post("/api/v1/process")
@trace_async_function(span_name="process_request")
async def process_request(request: ProcessRequest) -> dict:
    """Process request with tracing."""
    # Add trace attributes
    add_span_attribute("request.id", request.id)
    add_span_attribute("request.type", request.type)

    try:
        result = await do_processing(request)

        # Add result metrics
        add_span_attribute("result.items", len(result))
        add_span_event("processing_completed", {"status": "success"})

        return result
    except Exception as e:
        add_span_event("processing_failed", {"error": str(e)})
        raise
```

### 8. Use Structured Errors

Replace manual HTTPException with GridAutopilotError subclasses:

**Before:**
```python
if not resource:
    raise HTTPException(status_code=404, detail=f"Resource {id} not found")
```

**After:**
```python
from errors import NotFoundError

if not resource:
    raise NotFoundError("resource", id)
```

Common error types:
- `ValidationError(message, details)` - 400
- `AuthenticationError(message)` - 401
- `AuthorizationError(message)` - 403
- `NotFoundError(resource, resource_id)` - 404
- `RateLimitError(message, retry_after)` - 429
- `ServiceUnavailableError(service, message)` - 503
- `TimeoutError(operation, timeout)` - 504

## Health Check Best Practices

### 1. Define Appropriate Checks

```python
# Database check
async def check_database() -> tuple[bool, str]:
    try:
        await db.execute("SELECT 1")
        return True, "Database OK"
    except Exception as e:
        return False, f"Database error: {str(e)}"

# External service check
async def check_external_api() -> tuple[bool, str]:
    try:
        async with httpx.AsyncClient() as client:
            response = await client.get(api_url, timeout=2.0)
            if response.status_code == 200:
                return True, "External API reachable"
            return False, f"External API returned {response.status_code}"
    except Exception as e:
        return False, f"External API unreachable: {str(e)}"

# Cache check (optional dependency)
async def check_cache() -> tuple[bool, str]:
    if not cache_enabled:
        return True, "Cache disabled"
    try:
        await redis.ping()
        return True, "Cache OK"
    except Exception as e:
        return False, f"Cache error: {str(e)}"
```

### 2. Configure Check Requirements

```python
# Critical dependency - required for readiness
_health_checker.add_check(
    "database",
    check_database,
    timeout=5.0,
    required_for_readiness=True,
    required_for_health=True,
)

# Optional dependency - not required for readiness
_health_checker.add_check(
    "cache",
    check_cache,
    timeout=3.0,
    required_for_readiness=False,  # Cache is optional
    required_for_health=True,
)
```

### 3. Health Check Response Format

**Liveness** (`/health/live`):
```json
{
  "service": "isdp-llm-engine",
  "status": "alive",
  "timestamp": "2024-01-16T10:00:00Z"
}
```

**Readiness** (`/health/ready`):
```json
{
  "service": "isdp-llm-engine",
  "status": "ready",
  "timestamp": "2024-01-16T10:00:00Z"
}
```

**Detailed Health** (`/health`):
```json
{
  "service": "isdp-llm-engine",
  "version": "1.0.0",
  "status": "HEALTHY",
  "timestamp": "2024-01-16T10:00:00Z",
  "uptime_seconds": 3600.5,
  "checks": [
    {
      "name": "inference_service",
      "status": "PASS",
      "message": "Model loaded and ready",
      "duration_ms": 10.5
    },
    {
      "name": "cache",
      "status": "WARN",
      "message": "Cache unavailable: Connection refused",
      "duration_ms": 2000.0
    }
  ]
}
```

## Tracing Best Practices

### 1. Trace Critical Operations

```python
@trace_async_function(span_name="database_query")
async def query_database(query: str):
    add_span_attribute("db.query", query)
    result = await db.execute(query)
    add_span_attribute("db.rows_returned", len(result))
    return result
```

### 2. Manual Span Creation

```python
from telemetry import create_span

async def complex_operation():
    with create_span("phase_1") as span:
        result1 = await phase_1()
        span.set_attribute("phase_1.items", len(result1))

    with create_span("phase_2") as span:
        result2 = await phase_2(result1)
        span.set_attribute("phase_2.items", len(result2))

    return result2
```

### 3. Add Contextual Attributes

```python
add_span_attribute("request.user_id", user_id)
add_span_attribute("request.model", model_name)
add_span_attribute("response.latency_ms", latency)
add_span_attribute("response.tokens", token_count)
```

### 4. Record Events

```python
add_span_event("model_loaded", {"model": model_name, "size_mb": size})
add_span_event("cache_miss", {"key": cache_key})
add_span_event("retry_attempt", {"attempt": 2, "max_retries": 3})
```

## Error Handling Best Practices

### 1. Use Retry Decorator for Transient Failures

```python
from errors import retry_with_backoff

@retry_with_backoff(
    max_retries=3,
    initial_delay=1.0,
    backoff_factor=2.0,
    exceptions=(httpx.HTTPError, ConnectionError),
)
async def call_external_api():
    response = await client.get(api_url)
    return response.json()
```

### 2. Use Circuit Breaker for Failing Services

```python
from errors import CircuitBreaker

# Create circuit breaker instance
external_api_breaker = CircuitBreaker(
    failure_threshold=5,
    timeout=60.0,
    expected_exception=httpx.HTTPError,
)

@external_api_breaker.call
async def call_external_api():
    response = await client.get(api_url)
    return response.json()
```

### 3. Structured Error Responses

All errors automatically return structured responses:

```json
{
  "error": {
    "type": "NotFoundError",
    "category": "not_found_error",
    "message": "Resource not found: resource-123",
    "status_code": 404,
    "details": {
      "resource": "resource",
      "resource_id": "resource-123"
    }
  }
}
```

## Kubernetes Integration

### Deployment Configuration

```yaml
apiVersion: apps/v1
kind: Deployment
metadata:
  name: isdp-llm-engine
spec:
  template:
    spec:
      containers:
      - name: isdp-llm-engine
        image: isdp-llm-engine:1.0.0
        ports:
        - containerPort: 8101
          name: http

        # Liveness probe - is service running?
        livenessProbe:
          httpGet:
            path: /health/live
            port: http
          initialDelaySeconds: 30
          periodSeconds: 10
          timeoutSeconds: 5
          failureThreshold: 3

        # Readiness probe - is service ready for traffic?
        readinessProbe:
          httpGet:
            path: /health/ready
            port: http
          initialDelaySeconds: 10
          periodSeconds: 5
          timeoutSeconds: 5
          failureThreshold: 3

        env:
        - name: LLM_ENGINE_ENVIRONMENT
          value: "production"
        - name: JAEGER_ENDPOINT
          value: "http://jaeger-collector:14268/api/traces"
```

## Testing

### 1. Test Health Endpoints

```bash
# Liveness probe
curl http://localhost:8101/health/live

# Readiness probe
curl http://localhost:8101/health/ready

# Detailed health
curl http://localhost:8101/health
```

### 2. Test Tracing

```bash
# Make request
curl -X POST http://localhost:8101/v1/chat/completions \
  -H "Content-Type: application/json" \
  -d '{
    "model": "default",
    "messages": [{"role": "user", "content": "Hello"}]
  }'

# View traces in Jaeger UI
open http://localhost:16686
```

### 3. Test Error Handling

```python
import pytest
from fastapi.testclient import TestClient

def test_not_found_error(client: TestClient):
    response = client.get("/api/v1/resource/nonexistent")
    assert response.status_code == 404
    data = response.json()
    assert data["error"]["type"] == "NotFoundError"
    assert data["error"]["category"] == "not_found_error"
```

## Environment Variables

```bash
# Service configuration
LLM_ENGINE_SERVICE_NAME=isdp-llm-engine
LLM_ENGINE_SERVICE_VERSION=1.0.0
LLM_ENGINE_ENVIRONMENT=production

# Tracing configuration
JAEGER_ENDPOINT=http://jaeger-collector:14268/api/traces
OTEL_SAMPLING_RATE=0.1  # 10% sampling in production

# Health check configuration
HEALTH_CHECK_TIMEOUT=5.0
HEALTH_CHECK_CACHE_TTL=10.0
```

## Common Issues and Solutions

### Issue 1: Health checks timing out

**Solution:** Increase timeout or fix slow checks
```python
_health_checker.add_check(
    "slow_check",
    check_slow_service,
    timeout=10.0,  # Increase timeout
)
```

### Issue 2: Traces not appearing in Jaeger

**Solution:** Check Jaeger endpoint configuration
```python
# Verify endpoint is correct
setup_tracing(
    service_name="service-name",
    jaeger_endpoint="http://jaeger-collector:14268/api/traces",
    console_export=True,  # Enable console logging for debugging
)
```

### Issue 3: Circuit breaker stuck in OPEN state

**Solution:** Manually reset or check failure threshold
```python
# Reset circuit breaker
breaker.reset()

# Or adjust failure threshold
breaker = CircuitBreaker(
    failure_threshold=10,  # Increase threshold
    timeout=30.0,  # Decrease recovery timeout
)
```

## Next Steps

1. **Integrate into remaining services**: Follow this guide for all ISDP, GMCP, and FCDS services
2. **Configure Kubernetes probes**: Update deployment manifests with health check endpoints
3. **Set up Jaeger**: Deploy Jaeger for distributed tracing visualization
4. **Monitor metrics**: Track health check failures and circuit breaker states

## Reference

- [Health Check Module](../shared/health/health_check.py)
- [Error Handling Module](../shared/errors/error_handler.py)
- [Tracing Module](../shared/telemetry/tracing.py)
- [Example Integration](../services/isdp/llm-engine/main.py)
