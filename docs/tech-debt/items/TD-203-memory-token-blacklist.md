---
id: TD-203
title: 内存 Token 黑名单
status: pending
priority: P2
category: reliability
created: 2026-01-27
updated: 2026-01-28
assignee:
estimate: 4h
location: services/user_management/utils/token_blacklist.py
related: []
tags: [redis, token, session, stateless]
source: docs/reviews/COMPREHENSIVE_REVIEW_2026-01-27.md
---

# TD-203: 内存 Token 黑名单

## 问题描述

当前 Token 黑名单存储在进程内存中，服务重启后黑名单丢失，已登出用户的 token 仍有效直到自然过期。

## 影响范围

- **功能影响**: 服务重启后登出状态丢失
- **安全影响**: 低（token 会自然过期）
- **性能影响**: 无

## 当前实现

```python
# services/user_management/utils/token_blacklist.py
class TokenBlacklist:
    def __init__(self):
        self._blacklist: dict[str, float] = {}  # 内存存储
```

## 修复方案

### 方案描述

使用 Redis 存储黑名单，确保跨实例和重启后的持久性。

### 前置条件

- 需要 Redis 基础设施
- 需要配置 `REDIS_URL` 环境变量

### 修改文件

- `services/user_management/utils/token_blacklist.py`: Redis 实现
- `services/user_management/config.py`: 添加 Redis 配置
- `services/user_management/main.py`: Redis 连接初始化

### 代码示例

```python
# services/user_management/utils/token_blacklist.py
import redis.asyncio as redis
from typing import Optional

class RedisTokenBlacklist:
    def __init__(self, redis_client: redis.Redis):
        self._redis = redis_client
        self._prefix = "token_blacklist:"

    async def add(self, jti: str, expires_at: float) -> None:
        """Add token to blacklist with TTL."""
        ttl = int(expires_at - time.time())
        if ttl > 0:
            await self._redis.setex(
                f"{self._prefix}{jti}",
                ttl,
                "1"
            )

    async def is_blacklisted(self, jti: str) -> bool:
        """Check if token is blacklisted."""
        return await self._redis.exists(f"{self._prefix}{jti}") > 0

# 兼容层：无 Redis 时回退到内存
class TokenBlacklist:
    def __init__(self, redis_url: Optional[str] = None):
        if redis_url:
            self._impl = RedisTokenBlacklist(redis.from_url(redis_url))
        else:
            self._impl = MemoryTokenBlacklist()
            logger.warning("Using in-memory token blacklist (not recommended for production)")
```

```python
# services/user_management/config.py
class Settings(BaseSettings):
    REDIS_URL: Optional[str] = None

    @property
    def is_production(self) -> bool:
        return not self.DEBUG

    def validate_production_config(self) -> None:
        if self.is_production and not self.REDIS_URL:
            logger.warning(
                "Production without Redis: token blacklist will not persist across restarts"
            )
```

## 验证步骤

1. [ ] 配置 Redis 连接
2. [ ] 登出后 token 加入 Redis 黑名单
3. [ ] 服务重启后黑名单仍有效
4. [ ] Token 过期后自动从 Redis 删除
5. [ ] 无 Redis 时正确回退到内存实现

## 进度日志

| 日期 | 状态 | 说明 | 提交 |
|------|------|------|------|
| 2026-01-27 | created | 从综合审查报告创建 | - |
| 2026-01-28 | pending | 迁移到技术债务系统 | - |

---

## 参考资料

- [Redis TTL 最佳实践](https://redis.io/commands/expire/)
- [JWT 黑名单模式](https://auth0.com/blog/denylist-json-web-token-api-keys/)
