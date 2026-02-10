## Context

Grid AutoPilot 是一个包含 23 个微服务的电网自主巡航系统，分为 GMCP（感知认知层）、ISDP（决策层）和 FCDS（故障处置）三大平台。

**当前状态**：
- 数据库管理存在 4 种方式：Alembic（1个服务）、SQL脚本（2个服务）、Docker init.sql（全局）、无迁移（70%服务）
- 配置凭据不一致：docker-compose.yml 使用 `grid_user`，docker-compose.dev.yml 使用 `grid_autopilot`，alembic.ini 硬编码 `postgres:postgres`
- 服务完整性：65% 可部署，5个服务缺少入口点，3个服务缺少 requirements.txt
- 容器化：仅 26% 服务有 Dockerfile
- 共享代码采用率：telemetry 30%、error handling 40%

**约束**：
- 必须保持 Railway 生产环境的 user-management 服务正常运行
- 不能丢失现有的数据库迁移历史
- 需要支持本地开发和 Docker 两种运行模式

## Goals / Non-Goals

**Goals:**
- 立即修复本地 user-management 服务的 500 错误（P0）
- 统一所有服务的数据库配置方式为环境变量驱动（P0）
- 建立统一的 Alembic 迁移规范，所有需要数据库的服务遵循（P1）
- 确保所有 23 个服务都可部署（有 main.py、requirements.txt）（P1）
- 为所有服务提供标准化 Dockerfile（P1）
- 提升共享代码采用率到 100%（P2）

**Non-Goals:**
- 不在本次变更中启用 gRPC 或 Kafka（仅清理未使用代码）
- 不重构服务的业务逻辑
- 不迁移 Railway 生产数据库
- 不修改 API 接口定义

## Decisions

### Decision 1: 数据库配置方式

**选择**: 所有服务统一使用 `DATABASE_URL` 环境变量

**备选方案**:
| 方案 | 优点 | 缺点 |
|------|------|------|
| A. DATABASE_URL 环境变量 | 12-factor 标准、所有 PaaS 支持、简单 | 需要修改现有配置 |
| B. 独立配置字段 (host/port/user/pass) | 更细粒度控制 | 配置复杂、易出错 |
| C. 配置文件 (.yaml/.toml) | 结构化清晰 | 需要额外依赖、不适合容器 |

**理由**: DATABASE_URL 是 12-factor app 标准，Railway、Heroku、Vercel 等所有主流 PaaS 都原生支持，且 SQLAlchemy 可直接解析。

**实现**:
```python
# config.py 标准模式
DATABASE_URL: str = "postgresql+asyncpg://postgres:postgres@localhost:5432/grid_autopilot"

# 运行时自动转换驱动
if DATABASE_URL.startswith("postgres://"):
    DATABASE_URL = DATABASE_URL.replace("postgres://", "postgresql+asyncpg://", 1)
```

### Decision 2: 数据库迁移工具

**选择**: 统一使用 Alembic

**备选方案**:
| 方案 | 优点 | 缺点 |
|------|------|------|
| A. Alembic | Python 原生、SQLAlchemy 集成、支持回滚 | 学习曲线 |
| B. 纯 SQL 脚本 | 简单直接、DBA 友好 | 无版本控制、无回滚 |
| C. Flyway | 成熟稳定、支持多语言 | Java 依赖、非 Python 生态 |

**理由**: 项目已使用 SQLAlchemy，Alembic 是其官方迁移工具，user-management 已有成熟实现可复用。

**实现**:
- 复用 user-management 的 alembic 配置模板
- 修改 `alembic/env.py` 从环境变量读取 DATABASE_URL
- chat 和 digital-twin 的现有 SQL 脚本转换为 Alembic 迁移

### Decision 3: Alembic 环境变量支持方式

**选择**: 在 `alembic/env.py` 中动态设置 URL

**备选方案**:
| 方案 | 优点 | 缺点 |
|------|------|------|
| A. env.py 动态设置 | 灵活、支持预处理 | 需要修改 env.py |
| B. alembic.ini 插值 `%(ENV)s` | 配置清晰 | 不支持复杂转换 |
| C. 命令行参数 `-x` | 无需修改文件 | 每次运行都要传参 |

**理由**: 需要将 `postgres://` 转换为 `postgresql+asyncpg://`，方案 A 支持这种预处理。

**实现**:
```python
# alembic/env.py
import os
from config import settings

def get_url():
    return settings.DATABASE_URL  # 已在 config.py 中预处理

config.set_main_option("sqlalchemy.url", get_url())
```

### Decision 4: Docker 配置统一策略

**选择**: docker-compose.dev.yml 凭据与 docker-compose.yml 保持一致

**备选方案**:
| 方案 | 优点 | 缺点 |
|------|------|------|
| A. 统一凭据 | 开发/生产一致、减少配置错误 | 开发环境使用"生产风格"凭据 |
| B. 保持不同 | 隔离开发/生产 | 配置复杂、易出错 |
| C. 使用 .env 文件 | 灵活、可版本控制忽略 | 需要额外文件管理 |

**理由**: 统一凭据减少认知负担，开发环境使用相同的变量名和格式，只是值不同。

**实现**:
```yaml
# 统一格式
environment:
  POSTGRES_USER: grid_user
  POSTGRES_PASSWORD: ${POSTGRES_PASSWORD:-grid_password_dev}
  POSTGRES_DB: grid_autopilot
```

### Decision 5: 服务化包装策略

**选择**: 为纯库代码创建轻量级 FastAPI 包装

**备选方案**:
| 方案 | 优点 | 缺点 |
|------|------|------|
| A. FastAPI 包装 | 统一技术栈、简单 | 增加一层抽象 |
| B. 保持为库 | 无额外开销 | 无法独立部署 |
| C. gRPC 服务 | 高性能、强类型 | 增加复杂度 |

**理由**: 项目已全面使用 FastAPI，保持一致性。纯库代码可通过简单的 HTTP 端点暴露功能。

**实现**:
```python
# main.py 模板
from fastapi import FastAPI
from .service import FusionService

app = FastAPI(title="GMCP Fusion Service")
service = FusionService()

@app.post("/api/v1/fuse")
async def fuse_data(request: FuseRequest):
    return await service.fuse(request)
```

### Decision 6: Dockerfile 标准化

**选择**: 统一多阶段构建模板

**实现**:
```dockerfile
FROM python:3.11-slim as builder
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

FROM python:3.11-slim
WORKDIR /app
COPY --from=builder /usr/local/lib/python3.11/site-packages /usr/local/lib/python3.11/site-packages
COPY . .
RUN useradd -m appuser && chown -R appuser:appuser /app
USER appuser
EXPOSE 8000
HEALTHCHECK --interval=30s --timeout=10s CMD curl -f http://localhost:8000/health || exit 1
CMD ["uvicorn", "main:app", "--host", "0.0.0.0", "--port", "8000"]
```

## Risks / Trade-offs

### Risk 1: 数据库迁移失败
**风险**: Alembic 迁移在已有数据的数据库上失败
**缓解**:
- 先在开发环境验证
- 提供 `alembic downgrade` 回滚路径
- 备份数据库后再迁移

### Risk 2: 凭据变更导致服务中断
**风险**: docker-compose 凭据变更后，正在运行的服务连接失败
**缓解**:
- 分阶段变更：先更新配置，再重启服务
- 在维护窗口执行
- 保留旧凭据作为 fallback

### Risk 3: 服务化包装引入 Bug
**风险**: 为纯库代码添加 HTTP 包装可能引入错误
**缓解**:
- 保持包装层极简，只做路由转发
- 添加集成测试验证
- 逐个服务上线，而非一次性

### Risk 4: Dockerfile 构建失败
**风险**: 统一模板可能不适用于所有服务（特殊依赖）
**缓解**:
- 允许服务级别的 Dockerfile 覆盖
- 记录特殊依赖的处理方式
- CI 验证所有 Dockerfile 可构建

### Trade-off: 配置简单性 vs 灵活性
**取舍**: 选择 DATABASE_URL 单变量方式，牺牲了细粒度控制（如单独设置连接池大小）
**接受原因**: 大多数配置可通过 URL 参数传递，额外需求可通过代码设置

### Trade-off: 统一性 vs 迁移成本
**取舍**: 要求所有服务迁移到 Alembic，增加一次性工作量
**接受原因**: 长期维护收益大于短期迁移成本，且只有 2 个服务需要迁移

## Migration Plan

### Phase 1: 紧急修复 (Day 1)
1. 创建 `services/user_management/.env`
2. 修改 `alembic/env.py` 使用环境变量
3. 运行 `alembic upgrade head`
4. 验证本地服务正常

### Phase 2: 配置统一 (Day 2-3)
1. 统一 docker-compose.dev.yml 凭据
2. 更新所有服务的 config.py 使用 DATABASE_URL
3. 重新启动 Docker 服务验证

### Phase 3: 服务补全 (Day 4-7)
1. 为 5 个不完整服务添加入口点
2. 为 3 个服务添加 requirements.txt
3. 逐个服务本地测试

### Phase 4: 容器化 (Day 8-10)
1. 创建 Dockerfile 模板
2. 为 17 个服务添加 Dockerfile
3. CI 验证所有镜像可构建

### Rollback Strategy
- Phase 1: 删除 .env，还原 alembic/env.py
- Phase 2: 还原 docker-compose.dev.yml
- Phase 3: 删除新增的 main.py/config.py
- Phase 4: 删除 Dockerfile

## Open Questions

1. **chat 服务独立数据库**: chat 服务使用独立的 `gmcp` 数据库，是否合并到主库 `grid_autopilot`？
   - 倾向: 保持独立，但统一配置方式

2. **gRPC 技术债务处理**: 4 个 proto 文件完全未使用，是删除还是启用？
   - 倾向: 本次仅清理，后续专项处理

3. **Kafka 集成策略**: 事件驱动架构是否在本次启用？
   - 倾向: 本次不启用，仅清理禁用代码
