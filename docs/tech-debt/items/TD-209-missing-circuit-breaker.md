---
id: TD-209
title: 缺乏熔断器机制
status: pending
priority: P2
category: reliability
created: 2026-01-27
updated: 2026-01-28
assignee:
estimate: 8h
location: services/*/
related: [TD-208]
tags: [circuit-breaker, resilience, fault-tolerance, pybreaker]
source: docs/reviews/COMPREHENSIVE_REVIEW_2026-01-27.md
---

# TD-209: 缺乏熔断器机制

## 问题描述

服务间调用无熔断保护，当下游服务故障时，请求会持续失败并可能导致级联故障：
- 请求堆积
- 资源耗尽
- 整体系统不可用

## 影响范围

- **功能影响**: 故障时可能级联失败
- **安全影响**: 无
- **性能影响**: 故障期间响应变慢

## 当前实现

```python
# 直接调用，无保护
async def call_llm_service(prompt: str):
    async with httpx.AsyncClient() as client:
        response = await client.post(
            f"{LLM_SERVICE_URL}/generate",
            json={"prompt": prompt},
            timeout=30.0,
        )
        return response.json()
```

## 修复方案

### 方案描述

集成 Circuit Breaker 模式（如 pybreaker），当下游服务故障率超过阈值时自动熔断，快速失败而不是等待超时。

### 修改文件

- `shared/resilience/circuit_breaker.py`: 新增熔断器封装
- `requirements.txt`: 添加 pybreaker 依赖
- 各服务的远程调用代码

### 代码示例

```python
# shared/resilience/circuit_breaker.py
import pybreaker
from functools import wraps
from typing import Callable, Any

class ServiceCircuitBreaker:
    """Circuit breaker for service calls."""

    def __init__(
        self,
        name: str,
        fail_max: int = 5,
        reset_timeout: int = 30,
    ):
        self.breaker = pybreaker.CircuitBreaker(
            name=name,
            fail_max=fail_max,
            reset_timeout=reset_timeout,
            state_storage=pybreaker.CircuitMemoryStorage(
                state=pybreaker.STATE_CLOSED
            ),
        )

    def __call__(self, func: Callable) -> Callable:
        @wraps(func)
        async def wrapper(*args, **kwargs) -> Any:
            return await self.breaker.call_async(func, *args, **kwargs)
        return wrapper

# 使用示例
llm_breaker = ServiceCircuitBreaker(
    name="llm-engine",
    fail_max=5,
    reset_timeout=30,
)

@llm_breaker
async def call_llm_service(prompt: str):
    async with httpx.AsyncClient() as client:
        response = await client.post(
            f"{LLM_SERVICE_URL}/generate",
            json={"prompt": prompt},
            timeout=30.0,
        )
        response.raise_for_status()
        return response.json()
```

```python
# 错误处理
from pybreaker import CircuitBreakerError

try:
    result = await call_llm_service(prompt)
except CircuitBreakerError:
    # 熔断器开启，快速失败
    logger.warning("LLM service circuit breaker is open")
    return fallback_response()
except httpx.HTTPError as e:
    # 正常的 HTTP 错误
    logger.error(f"LLM service error: {e}")
    raise
```

### 监控集成

```python
# Prometheus 指标
from prometheus_client import Counter, Gauge

circuit_breaker_state = Gauge(
    "circuit_breaker_state",
    "Circuit breaker state (0=closed, 1=open, 2=half-open)",
    ["service"],
)

circuit_breaker_failures = Counter(
    "circuit_breaker_failures_total",
    "Total circuit breaker failures",
    ["service"],
)
```

## 验证步骤

1. [ ] pybreaker 依赖安装
2. [ ] 关键服务调用添加熔断器
3. [ ] 模拟下游故障，验证熔断触发
4. [ ] 验证熔断后快速失败
5. [ ] 验证半开状态下的恢复探测
6. [ ] Prometheus 指标正确暴露

## 进度日志

| 日期 | 状态 | 说明 | 提交 |
|------|------|------|------|
| 2026-01-27 | created | 从综合审查报告创建 | - |
| 2026-01-28 | pending | 迁移到技术债务系统 | - |

---

## 参考资料

- [Circuit Breaker Pattern](https://martinfowler.com/bliki/CircuitBreaker.html)
- [pybreaker Documentation](https://github.com/danielfm/pybreaker)
- [Resilience Patterns](https://docs.microsoft.com/en-us/azure/architecture/patterns/circuit-breaker)
