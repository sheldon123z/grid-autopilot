# 数据库配置指南

本指南介绍 Grid AutoPilot 项目的数据库配置标准和最佳实践。

## 概述

Grid AutoPilot 使用统一的数据库配置方式，遵循 12-factor 应用原则，通过环境变量管理所有数据库连接。

## 环境变量标准

### DATABASE_URL

所有服务必须支持 `DATABASE_URL` 环境变量：

```bash
# 标准格式 (异步驱动)
DATABASE_URL=postgresql+asyncpg://user:password@host:port/database

# 简化格式 (会自动转换)
DATABASE_URL=postgres://user:password@host:port/database
DATABASE_URL=postgresql://user:password@host:port/database
```

### 开发环境默认值

```bash
# 统一开发凭据
POSTGRES_USER=grid_user
POSTGRES_PASSWORD=grid_password_change_me
POSTGRES_DB=grid_autopilot

# 完整 DATABASE_URL
DATABASE_URL=postgresql+asyncpg://grid_user:grid_password_change_me@localhost:5432/grid_autopilot
```

## 配置模板

### 使用 shared/database/config.py

```python
from shared.database.config import DatabaseSettings, convert_database_url

# 方式 1: 使用 DatabaseSettings 类
settings = DatabaseSettings()
url = settings.get_async_url()

# 方式 2: URL 转换函数
url = convert_database_url(
    "postgres://user:pass@localhost/db",
    async_driver=True
)
# 输出: postgresql+asyncpg://user:pass@localhost/db
```

### 服务配置示例

```python
# services/your-service/config.py
import os
from pydantic_settings import BaseSettings

class Settings(BaseSettings):
    DATABASE_URL: str = "postgresql+asyncpg://grid_user:grid_password_change_me@localhost:5432/grid_autopilot"

    @property
    def database_url_async(self) -> str:
        """确保返回异步驱动 URL"""
        url = self.DATABASE_URL
        if url.startswith("postgres://"):
            return url.replace("postgres://", "postgresql+asyncpg://", 1)
        if url.startswith("postgresql://"):
            return url.replace("postgresql://", "postgresql+asyncpg://", 1)
        return url

    class Config:
        env_file = ".env"
        extra = "ignore"

settings = Settings()
```

## .env 文件模板

每个服务目录下创建 `.env.example`：

```bash
# services/your-service/.env.example

# 数据库配置
DATABASE_URL=postgresql+asyncpg://grid_user:grid_password_change_me@localhost:5432/grid_autopilot

# 调试模式
DEBUG=true

# JWT 配置 (如果需要)
JWT_SECRET_KEY=your-secret-key-minimum-32-characters

# CORS (JSON 数组格式)
CORS_ORIGINS=["http://localhost:3000", "http://localhost:5173"]
```

## Docker Compose 配置

### docker-compose.dev.yml

```yaml
services:
  postgres:
    image: postgres:15
    environment:
      POSTGRES_USER: grid_user
      POSTGRES_PASSWORD: ${POSTGRES_PASSWORD:-grid_password_change_me}
      POSTGRES_DB: grid_autopilot
    healthcheck:
      test: ["CMD-SHELL", "pg_isready -U grid_user -d grid_autopilot"]
      interval: 5s
      timeout: 5s
      retries: 5

  your-service:
    build: ./services/your-service
    environment:
      DATABASE_URL: postgresql+asyncpg://grid_user:${POSTGRES_PASSWORD:-grid_password_change_me}@postgres:5432/grid_autopilot
    depends_on:
      postgres:
        condition: service_healthy
```

## Alembic 迁移配置

### 1. 使用共享模板

```bash
# 复制模板文件
cp shared/alembic/env_template.py services/your-service/alembic/env.py
cp shared/alembic/script.py.mako services/your-service/alembic/script.py.mako
```

### 2. 修改 alembic.ini

```ini
# services/your-service/alembic.ini
[alembic]
# URL 由 env.py 从环境变量读取
sqlalchemy.url = driver://user:pass@localhost/dbname

script_location = alembic
```

### 3. 运行迁移

```bash
# 设置环境变量
export DATABASE_URL=postgresql+asyncpg://grid_user:grid_password_change_me@localhost:5432/grid_autopilot

# 或使用 .env 文件
source .env

# 升级到最新
alembic upgrade head

# 回滚一个版本
alembic downgrade -1

# 查看当前版本
alembic current

# 查看历史
alembic history
```

## 连接池配置

推荐的连接池参数：

```python
class DatabaseSettings(BaseSettings):
    DB_POOL_SIZE: int = 20
    DB_MAX_OVERFLOW: int = 10
    DB_POOL_TIMEOUT: int = 30
    DB_POOL_RECYCLE: int = 1800
    DB_ECHO: bool = False
```

## 健康检查

使用 `shared/health/` 模块添加数据库健康检查：

```python
from shared.health import HealthChecker

health_checker = HealthChecker("your-service", "1.0.0")

async def check_database() -> tuple[bool, str]:
    try:
        async with engine.connect() as conn:
            await conn.execute(text("SELECT 1"))
        return True, "Database connection OK"
    except Exception as e:
        return False, f"Database error: {e}"

health_checker.add_check("database", check_database)
```

## 故障排查

### 连接失败

1. 检查 Docker 容器状态：
   ```bash
   docker-compose -f docker-compose.dev.yml ps
   ```

2. 验证凭据：
   ```bash
   docker exec grid-autopilot-postgres psql -U grid_user -d grid_autopilot -c "SELECT 1"
   ```

3. 检查环境变量：
   ```bash
   echo $DATABASE_URL
   ```

### 迁移失败

1. 查看 Alembic 版本：
   ```bash
   alembic current
   ```

2. 检查迁移历史：
   ```bash
   alembic history --verbose
   ```

3. 手动修复版本：
   ```bash
   alembic stamp head
   ```

## 相关文档

- [Alembic 迁移指南](./alembic-guide.md)
- [开发环境设置](./development.md)
- [部署指南](./deployment.md)
