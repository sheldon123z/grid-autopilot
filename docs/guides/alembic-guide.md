# Alembic 迁移使用指南

本指南介绍 Grid AutoPilot 项目的 Alembic 数据库迁移标准和最佳实践。

## 概述

Grid AutoPilot 使用 Alembic 管理数据库版本控制，支持：
- 自动模式迁移生成
- 升级和回滚操作
- 异步数据库连接 (asyncpg)
- 多服务独立迁移

## 快速开始

### 1. 初始化新服务的 Alembic

```bash
cd services/your-service

# 初始化 Alembic
alembic init alembic

# 复制共享模板
cp ../../shared/alembic/env_template.py alembic/env.py
cp ../../shared/alembic/script.py.mako alembic/script.py.mako
```

### 2. 配置 alembic.ini

编辑 `alembic.ini`：

```ini
[alembic]
# URL 占位符 - 实际值从环境变量读取
sqlalchemy.url = driver://user:pass@localhost/dbname

script_location = alembic
prepend_sys_path = .

[loggers]
keys = root,sqlalchemy,alembic
```

### 3. 配置 env.py

编辑 `alembic/env.py` 以导入你的模型：

```python
# 导入你的模型基类
from models.base import Base
from config import settings

# 设置 target_metadata
target_metadata = Base.metadata

def get_url():
    return settings.database_url_async
```

## 常用命令

### 创建迁移

```bash
# 设置 DATABASE_URL
export DATABASE_URL=postgresql+asyncpg://grid_user:grid_password_change_me@localhost:5432/grid_autopilot

# 自动生成迁移 (比较模型和数据库)
alembic revision --autogenerate -m "add user table"

# 手动创建空迁移
alembic revision -m "custom migration"
```

### 应用迁移

```bash
# 升级到最新版本
alembic upgrade head

# 升级到特定版本
alembic upgrade abc123

# 升级一个版本
alembic upgrade +1
```

### 回滚迁移

```bash
# 回滚一个版本
alembic downgrade -1

# 回滚到特定版本
alembic downgrade abc123

# 回滚所有迁移
alembic downgrade base
```

### 查看状态

```bash
# 当前版本
alembic current

# 历史记录
alembic history

# 详细历史
alembic history --verbose

# 待应用的迁移
alembic heads
```

## 迁移文件规范

### 文件命名

迁移文件自动命名为：`{revision}_{slug}.py`

推荐的描述格式：
- `add_user_table` - 添加表
- `add_email_index_to_users` - 添加索引
- `alter_user_add_phone` - 修改列
- `drop_legacy_table` - 删除表

### 迁移文件结构

```python
"""Add user table

Revision ID: abc123
Revises: def456
Create Date: 2026-01-27 10:00:00.000000
"""
from typing import Sequence, Union
from alembic import op
import sqlalchemy as sa

# revision identifiers
revision: str = 'abc123'
down_revision: Union[str, None] = 'def456'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """升级操作 - 必须实现"""
    op.create_table(
        'users',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('email', sa.String(255), nullable=False),
        sa.Column('created_at', sa.DateTime(), server_default=sa.text('now()')),
        sa.PrimaryKeyConstraint('id'),
        sa.UniqueConstraint('email')
    )
    op.create_index('ix_users_email', 'users', ['email'])


def downgrade() -> None:
    """回滚操作 - 必须实现"""
    op.drop_index('ix_users_email', 'users')
    op.drop_table('users')
```

## 最佳实践

### 1. 总是包含 downgrade()

每个迁移必须是可回滚的：

```python
def upgrade() -> None:
    op.add_column('users', sa.Column('phone', sa.String(20)))

def downgrade() -> None:
    op.drop_column('users', 'phone')
```

### 2. 保持迁移原子性

每个迁移只做一件事：

```python
# 好 - 一个迁移只做一件事
# 001_add_users_table.py
# 002_add_email_index.py
# 003_add_phone_column.py

# 不好 - 一个迁移做太多事
# 001_setup_all_tables_and_indexes.py
```

### 3. 使用描述性名称

```bash
# 好
alembic revision -m "add_audit_log_table"
alembic revision -m "add_created_at_to_organizations"

# 不好
alembic revision -m "changes"
alembic revision -m "fix"
```

### 4. 数据迁移分离

数据迁移和结构迁移分开：

```python
# 001_add_status_column.py
def upgrade():
    op.add_column('users', sa.Column('status', sa.String(20)))

# 002_migrate_status_data.py
def upgrade():
    op.execute("UPDATE users SET status = 'active' WHERE status IS NULL")
```

### 5. 永不修改已应用的迁移

如果迁移已经应用到其他环境，创建新迁移来修复问题：

```python
# 不要修改已存在的迁移文件
# 创建新迁移来修复

# 003_fix_users_table.py
def upgrade():
    op.alter_column('users', 'email', type_=sa.String(320))
```

## 异步支持

### env.py 异步配置

```python
import asyncio
from sqlalchemy.ext.asyncio import create_async_engine

def run_migrations_online() -> None:
    """Run migrations in 'online' mode with async support."""
    connectable = create_async_engine(
        get_url(),
        poolclass=pool.NullPool,
    )

    async def run_async_migrations():
        async with connectable.connect() as connection:
            await connection.run_sync(do_run_migrations)
        await connectable.dispose()

    asyncio.run(run_async_migrations())
```

## 故障排查

### 版本冲突

如果出现 "Target database is not up to date" 错误：

```bash
# 查看当前状态
alembic current

# 标记为最新（谨慎使用）
alembic stamp head
```

### 迁移文件丢失

如果数据库版本指向不存在的迁移：

```bash
# 查看数据库版本
alembic current

# 手动设置版本
alembic stamp <existing_revision>
```

### 自动生成问题

如果 `--autogenerate` 不检测变化：

1. 确保模型正确导入到 `env.py`
2. 检查 `target_metadata` 设置
3. 验证数据库连接正确

## 现有服务迁移

### user-management

```bash
cd services/user-management
alembic upgrade head  # 创建 10 张表
```

### 其他服务

chat 和 digital-twin 服务目前使用 SQL 脚本，可参考 `shared/alembic/` 模板逐步迁移。

## 相关文档

- [数据库配置指南](./database-configuration.md)
- [开发环境设置](./development.md)
- [shared/alembic/README.md](../../shared/alembic/README.md)
