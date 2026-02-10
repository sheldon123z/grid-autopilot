# User Management Database Migration Guide

## 概述

本指南详细说明了用户管理系统的数据库设计和迁移流程。系统采用多租户架构，支持基于角色的访问控制(RBAC)。

## 数据库架构

### 多租户设计

采用 **Shared Database + Organization ID隔离** 模式:

- 所有租户共享同一个PostgreSQL数据库
- 通过 `organization_id` 字段隔离不同组织的数据
- 适合中小规模租户（< 100个组织）
- 简化运维，降低成本

### 核心表结构

#### 1. organizations - 组织/租户表
```sql
id              SERIAL PRIMARY KEY
name            VARCHAR(255) NOT NULL
slug            VARCHAR(100) UNIQUE NOT NULL  -- 用于路由标识
description     TEXT
logo_url        VARCHAR(500)
settings        JSONB DEFAULT '{}'            -- 组织级配置
is_active       BOOLEAN DEFAULT TRUE
created_at      TIMESTAMP WITH TIME ZONE
updated_at      TIMESTAMP WITH TIME ZONE
```

**索引**:
- `idx_organizations_slug` (slug)
- `idx_organizations_active` (is_active)

#### 2. users - 用户表
```sql
id                      UUID PRIMARY KEY DEFAULT gen_random_uuid()
username                VARCHAR(100) UNIQUE NOT NULL
email                   VARCHAR(255) UNIQUE NOT NULL
full_name               VARCHAR(255)
phone                   VARCHAR(50)
avatar_url              VARCHAR(500)
password_hash           VARCHAR(255) NOT NULL          -- bcrypt加密
organization_id         INTEGER NOT NULL REFERENCES organizations(id)
is_active               BOOLEAN DEFAULT TRUE
is_locked               BOOLEAN DEFAULT FALSE          -- 防暴力破解
failed_login_attempts   INTEGER DEFAULT 0
last_login_at           TIMESTAMP WITH TIME ZONE
settings                JSONB DEFAULT '{}'             -- 用户级配置
created_at              TIMESTAMP WITH TIME ZONE
updated_at              TIMESTAMP WITH TIME ZONE
```

**索引**:
- `idx_users_username` (username) UNIQUE
- `idx_users_email` (email) UNIQUE
- `idx_users_organization` (organization_id)
- `idx_users_active` (organization_id, is_active) - 复合索引，优化多租户查询

#### 3. roles - 角色表
```sql
id              SERIAL PRIMARY KEY
name            VARCHAR(100) NOT NULL
slug            VARCHAR(100) NOT NULL
description     TEXT
organization_id INTEGER NOT NULL REFERENCES organizations(id)
is_system       BOOLEAN DEFAULT FALSE          -- 系统角色不可删除
is_default      BOOLEAN DEFAULT FALSE          -- 新用户默认角色
permissions     JSONB DEFAULT '{}'             -- 权限列表
created_at      TIMESTAMP WITH TIME ZONE
updated_at      TIMESTAMP WITH TIME ZONE

UNIQUE (slug, organization_id)                 -- 同一组织内slug唯一
```

**索引**:
- `idx_roles_organization` (organization_id)
- `idx_roles_slug` (slug)

#### 4. permissions - 权限定义表
```sql
id              SERIAL PRIMARY KEY
resource        VARCHAR(100) NOT NULL          -- 如 'data', 'users', 'reports'
action          VARCHAR(100) NOT NULL          -- 如 'read', 'write', 'delete'
description     TEXT
is_system       BOOLEAN DEFAULT FALSE

UNIQUE (resource, action)
```

**权限格式**: `resource:action`

示例:
- `data:read` - 读取数据
- `users:create` - 创建用户
- `reports:export` - 导出报表

#### 5. role_permissions - 角色权限关联表
```sql
role_id         INTEGER NOT NULL REFERENCES roles(id)
permission_id   INTEGER NOT NULL REFERENCES permissions(id)
created_at      TIMESTAMP WITH TIME ZONE

PRIMARY KEY (role_id, permission_id)
```

#### 6. user_roles - 用户角色关联表
```sql
user_id         UUID NOT NULL REFERENCES users(id)
role_id         INTEGER NOT NULL REFERENCES roles(id)
organization_id INTEGER NOT NULL REFERENCES organizations(id)
assigned_at     TIMESTAMP WITH TIME ZONE
assigned_by     UUID REFERENCES users(id)     -- 谁分配的角色

PRIMARY KEY (user_id, role_id, organization_id)
```

**索引**:
- `idx_user_roles_user` (user_id)
- `idx_user_roles_org` (organization_id)

#### 7. audit_logs - 审计日志表
```sql
id              SERIAL PRIMARY KEY
user_id         UUID REFERENCES users(id) ON DELETE SET NULL
organization_id INTEGER REFERENCES organizations(id) ON DELETE SET NULL
action          VARCHAR(100) NOT NULL          -- 如 'login', 'create_user'
resource_type   VARCHAR(100)                   -- 如 'user', 'role'
resource_id     VARCHAR(255)
old_values      JSONB                          -- 操作前的值
new_values      JSONB                          -- 操作后的值
ip_address      INET
user_agent      TEXT
status          VARCHAR(50)                    -- 'success', 'failure'
error_message   TEXT
created_at      TIMESTAMP WITH TIME ZONE
```

**索引**:
- `idx_audit_logs_user` (user_id)
- `idx_audit_logs_org` (organization_id)
- `idx_audit_logs_action` (action)
- `idx_audit_logs_created` (created_at DESC)
- `idx_audit_logs_resource` (resource_type, resource_id)

#### 8. password_reset_tokens - 密码重置令牌表
```sql
id              UUID PRIMARY KEY DEFAULT gen_random_uuid()
user_id         UUID NOT NULL REFERENCES users(id)
token           VARCHAR(255) UNIQUE NOT NULL
expires_at      TIMESTAMP WITH TIME ZONE NOT NULL
used_at         TIMESTAMP WITH TIME ZONE
created_at      TIMESTAMP WITH TIME ZONE
```

**索引**:
- `idx_password_reset_tokens_user` (user_id)
- `idx_password_reset_tokens_token` (token) UNIQUE

## 默认数据

### 默认组织
```
Name: Default Organization
Slug: default
Description: Default organization for existing data
```

### 系统角色

#### 1. Administrator (admin)
- 完整系统访问权限
- 权限: `["read:*", "write:*", "delete:*", "export:*", "create:*", "update:*"]`
- 是否系统角色: YES
- 是否默认角色: NO

#### 2. Operator (operator)
- 数据和报表操作权限
- 权限: `["data:read", "data:write", "reports:read", "reports:write", "reports:export"]`
- 是否系统角色: YES
- 是否默认角色: NO

#### 3. Viewer (viewer)
- 只读访问权限
- 权限: `["data:read", "reports:read"]`
- 是否系统角色: YES
- 是否默认角色: YES (新用户默认角色)

### 系统权限 (23个)

| Resource       | Action   | Description           |
|----------------|----------|-----------------------|
| data           | read     | Read data             |
| data           | write    | Write data            |
| data           | delete   | Delete data           |
| data           | export   | Export data           |
| reports        | read     | Read reports          |
| reports        | write    | Write reports         |
| reports        | export   | Export reports        |
| users          | read     | Read users            |
| users          | create   | Create users          |
| users          | update   | Update users          |
| users          | delete   | Delete users          |
| roles          | read     | Read roles            |
| roles          | create   | Create roles          |
| roles          | update   | Update roles          |
| roles          | delete   | Delete roles          |
| permissions    | read     | Read permissions      |
| organizations  | read     | Read organizations    |
| organizations  | create   | Create organizations  |
| organizations  | update   | Update organizations  |
| organizations  | delete   | Delete organizations  |
| settings       | read     | Read settings         |
| settings       | write    | Write settings        |
| audit          | read     | Read audit logs       |

## 迁移流程

### Phase 1: 准备阶段

1. **备份数据库**
   ```bash
   bash scripts/backup_database.sh
   ```

2. **检查当前状态**
   ```bash
   cd services/user_management
   alembic current
   ```

### Phase 2: 执行迁移

**选项 A: 自动化迁移（推荐）**
```bash
bash scripts/migrate_database.sh
```

自动执行:
- 创建备份
- 应用迁移
- 验证结果
- 提供回滚指导

**选项 B: 手动迁移**
```bash
cd services/user_management
alembic upgrade head
```

### Phase 3: 验证迁移

```bash
bash scripts/verify_migration.sh
```

验证内容:
- ✓ 所有表已创建
- ✓ 索引已创建
- ✓ 外键约束已设置
- ✓ 默认组织已创建
- ✓ 系统角色已创建 (3个)
- ✓ 系统权限已创建 (23个)
- ✓ 查询性能测试

### Phase 4: 数据迁移（如有现有数据）

#### 4.1 为现有业务表添加 organization_id

```sql
-- 示例: 为时序数据表添加组织ID
ALTER TABLE time_series_data
ADD COLUMN organization_id INTEGER REFERENCES organizations(id);

-- 创建索引
CREATE INDEX idx_time_series_data_org
ON time_series_data(organization_id);

-- 将现有数据关联到默认组织
UPDATE time_series_data
SET organization_id = (SELECT id FROM organizations WHERE slug = 'default')
WHERE organization_id IS NULL;

-- 设置为非空约束
ALTER TABLE time_series_data
ALTER COLUMN organization_id SET NOT NULL;
```

#### 4.2 创建数据映射脚本

创建脚本: `scripts/migrate_existing_data.sql`

```sql
-- 将所有现有用户迁移到默认组织
-- (假设系统有旧的用户表需要迁移)

-- 示例:
INSERT INTO users (username, email, password_hash, organization_id, is_active)
SELECT username, email, password_hash,
       (SELECT id FROM organizations WHERE slug = 'default'),
       is_active
FROM old_users_table;

-- 分配默认角色
INSERT INTO user_roles (user_id, role_id, organization_id)
SELECT u.id, r.id, u.organization_id
FROM users u
CROSS JOIN roles r
WHERE r.slug = 'viewer' AND r.is_default = TRUE;
```

执行:
```bash
psql -h localhost -U postgres -d grid_autopilot -f scripts/migrate_existing_data.sql
```

## 回滚策略

### 触发条件

- 迁移执行失败
- 数据验证失败（约束冲突、数据不一致）
- 性能测试不达标（查询时间增加 > 50%）
- 用户反馈严重问题

### 回滚方法

#### 方法 1: 回滚一个迁移（推荐，快速修复）
```bash
cd services/user_management
alembic downgrade -1
```

#### 方法 2: 回滚到初始状态（移除所有用户管理表）
```bash
alembic downgrade base
```

#### 方法 3: 从备份恢复（完整恢复）
```bash
# 列出可用备份
ls -lh backups/

# 恢复指定备份
bash scripts/restore_database.sh backups/backup_grid_autopilot_20260117_120000.sql.dump
```

#### 方法 4: 交互式回滚（推荐）
```bash
bash scripts/rollback_migration.sh
```

## 性能优化

### 索引策略

已创建的关键索引用于优化多租户查询:

```sql
-- 用户查询优化
CREATE INDEX idx_users_active ON users(organization_id, is_active);
CREATE INDEX idx_users_username ON users(username);
CREATE INDEX idx_users_email ON users(email);

-- 审计日志查询优化（时间倒序）
CREATE INDEX idx_audit_logs_created ON audit_logs(created_at DESC);
CREATE INDEX idx_audit_logs_org_action ON audit_logs(organization_id, action, created_at DESC);
```

### 查询模式

**正确**: 使用 organization_id 过滤
```sql
SELECT * FROM users
WHERE organization_id = ? AND is_active = TRUE
LIMIT 20;
```

**错误**: 缺少 organization_id 过滤
```sql
SELECT * FROM users
WHERE is_active = TRUE  -- 缺少组织隔离!
LIMIT 20;
```

### 性能基准

- 用户登录查询: < 50ms
- 用户列表查询(50条): < 100ms
- 角色权限加载: < 50ms
- 审计日志查询(100条): < 200ms

## 安全考虑

### 密码安全
- 加密算法: bcrypt (cost >= 12)
- 密码复杂度: 8+字符，包含大小写、数字、特殊字符
- 账户锁定: 5次失败后锁定30分钟

### 多租户隔离
- 所有查询强制添加 `organization_id` 过滤
- 禁止跨组织数据访问
- 审计日志记录所有敏感操作

### JWT Token
- Access Token: 30分钟
- Refresh Token: 7天
- 签名算法: HS256
- 密钥长度: >= 32字节

## 故障排除

### 问题: pg_dump 权限不足

```bash
# 授予备份权限
GRANT USAGE ON SCHEMA public TO postgres;
GRANT SELECT ON ALL TABLES IN SCHEMA public TO postgres;
```

### 问题: Alembic 找不到模型

```python
# 确保 alembic/env.py 导入了所有模型
from models import database  # 导入所有模型
```

### 问题: 索引未生效

```sql
-- 检查索引使用情况
EXPLAIN ANALYZE
SELECT * FROM users WHERE organization_id = 1 AND is_active = TRUE;

-- 重建索引
REINDEX INDEX idx_users_active;
```

### 问题: 查询性能下降

```sql
-- 更新统计信息
ANALYZE users;
ANALYZE roles;
ANALYZE audit_logs;

-- 检查慢查询
SELECT query, mean_exec_time, calls
FROM pg_stat_statements
ORDER BY mean_exec_time DESC
LIMIT 10;
```

## 监控和维护

### 日常检查

```bash
# 1. 检查表大小
psql -d grid_autopilot -c "\dt+"

# 2. 检查索引使用
psql -d grid_autopilot -c "
SELECT schemaname, tablename, indexname, idx_scan, idx_tup_read, idx_tup_fetch
FROM pg_stat_user_indexes
WHERE schemaname = 'public'
ORDER BY idx_scan DESC;
"

# 3. 检查数据库连接
psql -d grid_autopilot -c "
SELECT count(*), state
FROM pg_stat_activity
WHERE datname = 'grid_autopilot'
GROUP BY state;
"

# 4. 检查死锁
psql -d grid_autopilot -c "
SELECT * FROM pg_stat_database_conflicts
WHERE datname = 'grid_autopilot';
"
```

### 定期维护

```bash
# 每周: VACUUM 分析
psql -d grid_autopilot -c "VACUUM ANALYZE;"

# 每月: 重建索引
psql -d grid_autopilot -c "REINDEX DATABASE grid_autopilot;"

# 每季度: 备份清理（保留90天）
find backups/ -name "*.sql.dump" -mtime +90 -delete
```

## 下一步

1. ✅ 数据库设计和迁移 (已完成)
2. ⏳ Repository层实现 (Phase 1.2)
3. ⏳ Service层实现 (Phase 2)
4. ⏳ API层实现 (Phase 2)
5. ⏳ 前端集成 (Phase 3)
6. ⏳ 测试和部署 (Phase 4)

## 相关文档

- [README.md](./README.md) - 服务使用指南
- [Design Document](../../openspec/changes/add-user-management-system/design.md) - 详细设计文档
- [Task List](../../openspec/changes/add-user-management-system/tasks.md) - 完整任务清单

---

更新时间: 2026-01-17
版本: 1.0.0
