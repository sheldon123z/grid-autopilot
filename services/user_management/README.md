# User Management Service

用户管理和认证服务，支持多租户架构和基于角色的访问控制(RBAC)。

## 目录结构

```
user-management/
├── alembic/                    # 数据库迁移
│   ├── versions/               # 迁移脚本
│   └── env.py                  # Alembic环境配置
├── models/                     # 数据模型
│   ├── database.py             # SQLAlchemy ORM模型
│   └── schemas.py              # Pydantic验证模型
├── repositories/               # 数据访问层
├── services/                   # 业务逻辑层
├── api/                        # API路由
├── database/                   # 数据库连接
│   └── connection.py           # 数据库配置
├── tests/                      # 测试代码
├── alembic.ini                 # Alembic配置
├── config.py                   # 服务配置
├── main.py                     # 应用入口
└── requirements.txt            # Python依赖
```

## 快速开始

### 1. 安装依赖

```bash
cd services/user_management
pip install -r requirements.txt
```

### 2. 配置环境变量

创建 `.env` 文件:

```bash
# Database
DATABASE_URL=postgresql+asyncpg://postgres:postgres@localhost:5432/grid_autopilot

# JWT Secret (生产环境必须修改)
JWT_SECRET_KEY=your-secret-key-change-this-in-production

# Debug
DEBUG=false
```

### 3. 数据库迁移

#### 使用自动化脚本（推荐）

```bash
# 完整迁移流程（备份 + 迁移 + 验证）
bash ../../scripts/migrate_database.sh
```

#### 手动迁移

```bash
# 1. 备份数据库
bash ../../scripts/backup_database.sh

# 2. 查看当前迁移状态
alembic current

# 3. 查看待应用的迁移
alembic history

# 4. 应用所有迁移
alembic upgrade head

# 5. 验证迁移
psql -h localhost -U postgres -d grid_autopilot -c "\dt"
```

### 4. 回滚迁移

```bash
# 使用交互式回滚脚本（推荐）
bash ../../scripts/rollback_migration.sh

# 或手动回滚
alembic downgrade -1        # 回滚一个版本
alembic downgrade base      # 回滚到初始状态
```

### 5. 运行测试

```bash
# 运行所有测试
pytest

# 运行迁移测试
pytest tests/test_migrations.py -v

# 生成覆盖率报告
pytest --cov=. --cov-report=html
```

## 数据库Schema

### 核心表

- **organizations**: 组织/租户表
- **users**: 用户表
- **roles**: 角色表
- **permissions**: 权限定义表
- **role_permissions**: 角色-权限关联表
- **user_roles**: 用户-角色关联表
- **audit_logs**: 审计日志表
- **password_reset_tokens**: 密码重置令牌表

### 默认数据

迁移会自动创建:

1. **默认组织**: `slug = 'default'`
2. **系统角色**:
   - `admin`: 管理员，拥有所有权限
   - `operator`: 操作员，数据读写和报表权限
   - `viewer`: 查看者，只读权限
3. **系统权限**: 20+个预定义权限

## 迁移脚本说明

### `migrate_database.sh`

完整的迁移流程脚本:

1. 创建数据库备份
2. 检查当前迁移状态
3. 应用所有待处理的迁移
4. 验证迁移结果（检查表、默认数据等）
5. 显示回滚方法

**使用场景**: 生产环境部署、首次安装

### `backup_database.sh`

数据库备份脚本:

- 创建 Custom 格式备份（用于 pg_restore）
- 创建 Plain SQL 备份（用于检查）
- 导出关键表为 CSV（额外安全）

**备份位置**: `./backups/`

**环境变量**:
```bash
DB_HOST=localhost
DB_PORT=5432
DB_NAME=grid_autopilot
DB_USER=postgres
BACKUP_DIR=./backups
```

### `restore_database.sh`

数据库恢复脚本:

```bash
# 从 Custom 格式恢复
bash scripts/restore_database.sh ./backups/backup_grid_autopilot_20260117_120000.sql.dump

# 从 Plain SQL 恢复
bash scripts/restore_database.sh ./backups/backup_grid_autopilot_20260117_120000.sql
```

### `rollback_migration.sh`

交互式回滚脚本，提供三种回滚方式:

1. **回滚一个迁移**: 适合发现小问题，快速回退
2. **回滚到初始状态**: 完全移除用户管理表
3. **从备份恢复**: 恢复到迁移前的完整状态

## 安全注意事项

### 密码安全

- 使用 bcrypt 加密，cost >= 12
- 密码复杂度要求:
  - 最小长度: 8字符
  - 包含大小写字母、数字、特殊字符
- 账户锁定: 5次失败后锁定30分钟

### JWT Token

- Access Token: 30分钟过期
- Refresh Token: 7天过期
- 密钥长度: >= 32字节
- 生产环境必须修改 `JWT_SECRET_KEY`

### 多租户隔离

- 所有查询强制添加 `organization_id` 过滤
- 禁止跨组织数据访问
- 审计日志记录所有敏感操作

## 性能优化

### 索引策略

已创建的关键索引:

```sql
-- 用户查询优化
idx_users_username
idx_users_email
idx_users_organization
idx_users_active (organization_id, is_active)

-- 角色查询优化
idx_roles_organization
idx_roles_slug

-- 审计日志查询优化
idx_audit_logs_user
idx_audit_logs_org
idx_audit_logs_action
idx_audit_logs_created
idx_audit_logs_resource
```

### 连接池配置

```python
DB_POOL_SIZE=20          # 最小连接数
DB_MAX_OVERFLOW=10       # 最大溢出连接
DB_POOL_RECYCLE=3600     # 连接回收时间(秒)
```

### 查询限制

- 分页查询: 默认 page_size=20, max=100
- 大表查询: 强制使用 LIMIT
- 使用 covering indexes 优化常用查询

## 故障排除

### 问题: 迁移失败 "table already exists"

**原因**: 表已经存在（部分迁移或手动创建）

**解决**:
```bash
# 选项1: 标记为已应用（如果表结构正确）
alembic stamp head

# 选项2: 删除冲突表后重新迁移
alembic downgrade base
alembic upgrade head
```

### 问题: 权限不足 "permission denied"

**原因**: 数据库用户权限不足

**解决**:
```sql
-- 授予权限
GRANT ALL PRIVILEGES ON DATABASE grid_autopilot TO postgres;
GRANT ALL PRIVILEGES ON ALL TABLES IN SCHEMA public TO postgres;
GRANT ALL PRIVILEGES ON ALL SEQUENCES IN SCHEMA public TO postgres;
```

### 问题: 连接超时

**原因**: 数据库配置或网络问题

**解决**:
```bash
# 检查数据库连接
psql -h localhost -U postgres -d grid_autopilot -c "SELECT version();"

# 检查配置
echo $DATABASE_URL

# 增加超时时间
export PGCONNECT_TIMEOUT=30
```

### 问题: 测试数据库不存在

**原因**: 测试数据库未创建

**解决**:
```bash
# 创建测试数据库
createdb -h localhost -U postgres grid_autopilot_test

# 或使用SQL
psql -h localhost -U postgres -c "CREATE DATABASE grid_autopilot_test;"
```

## 开发指南

### 创建新迁移

```bash
# 自动生成迁移（基于模型变更）
alembic revision --autogenerate -m "add new column to users"

# 手动创建空白迁移
alembic revision -m "add custom data"

# 编辑生成的迁移文件
vim alembic/versions/xxx_add_new_column_to_users.py
```

### 迁移最佳实践

1. **总是备份**: 迁移前创建完整备份
2. **先测试**: 在测试环境验证迁移
3. **可回滚**: 实现完整的 `downgrade()` 方法
4. **小步快跑**: 避免一次迁移太多变更
5. **验证数据**: 迁移后验证数据完整性
6. **监控性能**: 检查迁移对查询性能的影响

### 添加新模型

1. 在 `models/database.py` 中定义 ORM 模型
2. 在 `models/schemas.py` 中定义 Pydantic 模型
3. 生成迁移: `alembic revision --autogenerate -m "add new model"`
4. 审查迁移脚本
5. 运行测试
6. 应用迁移

## 相关文档

- [Design Document](../../openspec/changes/add-user-management-system/design.md)
- [Task List](../../openspec/changes/add-user-management-system/tasks.md)
- [API Documentation](../../docs/api/user-management.md) (待创建)
- [Deployment Guide](../../docs/deploy-user-management.md) (待创建)

## 支持

如有问题请联系项目负责人或提交 Issue。
