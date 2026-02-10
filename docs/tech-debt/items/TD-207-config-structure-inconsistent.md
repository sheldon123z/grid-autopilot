---
id: TD-207
title: 服务配置结构不一致
status: pending
priority: P2
category: architecture
created: 2026-01-27
updated: 2026-01-28
assignee:
estimate: 8h
location: services/*/config.py
related: []
tags: [config, pydantic, settings, standardization]
source: docs/reviews/COMPREHENSIVE_REVIEW_2026-01-27.md
---

# TD-207: 服务配置结构不一致

## 问题描述

不同服务使用不同的配置类名和获取函数：
- `Settings` vs `ServiceSettings` vs `AppConfig`
- `get_settings()` vs `get_config()` vs 直接导入

这增加了代码维护难度和新服务开发的认知负担。

## 影响范围

- **功能影响**: 无
- **安全影响**: 无
- **性能影响**: 无

## 当前实现

```python
# services/user_management/config.py
class Settings(BaseSettings):
    ...

# services/isdp/chat/config.py
class ServiceSettings(BaseSettings):
    ...

# services/gmcp/vision/config.py
class VisionSettings(BaseSettings):
    ...
```

## 修复方案

### 方案描述

统一所有服务的配置结构：
- 类名统一为 `ServiceSettings`
- 获取函数统一为 `get_settings()`
- 使用相同的 lru_cache 模式

### 修改文件

- 所有 23 个服务的 `config.py`
- 相应的导入语句

### 代码示例

```python
# services/{platform}/{service}/config.py (统一模板)
from functools import lru_cache
from pydantic_settings import BaseSettings
from typing import Optional

class ServiceSettings(BaseSettings):
    """Service configuration."""

    # 通用字段
    DEBUG: bool = False
    LOG_LEVEL: str = "INFO"

    # 数据库
    DATABASE_URL: Optional[str] = None

    # JWT (如需要)
    JWT_SECRET_KEY: str = "CHANGE_THIS_IN_PRODUCTION"

    # 服务特定字段
    # ...

    class Config:
        env_file = ".env"
        env_file_encoding = "utf-8"
        extra = "ignore"

@lru_cache()
def get_settings() -> ServiceSettings:
    """Get cached settings instance."""
    return ServiceSettings()

# 使用方式
# from .config import get_settings
# settings = get_settings()
```

## 验证步骤

1. [ ] 所有服务使用统一的 `ServiceSettings` 类名
2. [ ] 所有服务使用 `get_settings()` 函数
3. [ ] 服务正常启动
4. [ ] 环境变量正确加载
5. [ ] 测试正常通过

## 进度日志

| 日期 | 状态 | 说明 | 提交 |
|------|------|------|------|
| 2026-01-27 | created | 从综合审查报告创建 | - |
| 2026-01-28 | pending | 迁移到技术债务系统 | - |

---

## 参考资料

- [Pydantic Settings 最佳实践](https://docs.pydantic.dev/latest/concepts/pydantic_settings/)
- [12-Factor App: Config](https://12factor.net/config)
