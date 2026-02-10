# User Management System - Quick Start Guide

## 一分钟快速开始

```bash
# 1. 安装依赖和配置
./scripts/user_management_cli.sh setup

# 2. 编辑配置文件（设置数据库连接）
vi services/user_management/.env

# 3. 执行数据库迁移
./scripts/user_management_cli.sh migrate

# 4. 验证迁移结果
./scripts/user_management_cli.sh verify

# 完成！🎉
```

## CLI工具

项目提供了简化的CLI工具来管理用户管理系统:

```bash
# 显示帮助
./scripts/user_management_cli.sh help

# 可用命令
setup           # 首次安装（安装依赖、创建配置）
migrate         # 运行数据库迁移
rollback        # 回滚迁移
backup          # 创建备份
restore <file>  # 从备份恢复
verify          # 验证迁移状态
test            # 运行测试
status          # 查看当前状态
clean           # 清理旧数据
```

## 详细步骤

### 1. 首次安装

```bash
# 运行setup命令
./scripts/user_management_cli.sh setup
```

这会自动:
- ✅ 检查Python版本
- ✅ 安装所有依赖
- ✅ 创建.env配置文件
- ✅ 创建备份目录

### 2. 配置数据库连接

编辑 `services/user_management/.env`:

```bash
# 数据库配置
DATABASE_URL=postgresql+asyncpg://postgres:your_password@localhost:5432/grid_autopilot

# JWT密钥（生产环境务必修改）
JWT_SECRET_KEY=your-secret-key-min-32-bytes-change-in-production

# 其他配置（可选）
DEBUG=false
JWT_ACCESS_TOKEN_EXPIRE_MINUTES=30
JWT_REFRESH_TOKEN_EXPIRE_DAYS=7
```

### 3. 执行迁移

```bash
# 自动化迁移（推荐）
./scripts/user_management_cli.sh migrate
```

迁移过程:
1. 📦 创建数据库备份
2. 🚀 应用数据库迁移
3. ✅ 验证迁移结果
4. 📊 显示数据统计

### 4. 验证结果

```bash
# 查看迁移状态
./scripts/user_management_cli.sh status

# 详细验证
./scripts/user_management_cli.sh verify
```

## 数据库内容

迁移完成后，数据库包含:

### 8个表
- organizations (组织/租户)
- users (用户)
- roles (角色)
- permissions (权限定义)
- role_permissions (角色-权限关联)
- user_roles (用户-角色关联)
- audit_logs (审计日志)
- password_reset_tokens (密码重置令牌)

### 默认数据

#### 1个默认组织
```
Name: Default Organization
Slug: default
```

#### 3个系统角色
```
admin     - 管理员（完整权限）
operator  - 操作员（数据和报表权限）
viewer    - 查看者（只读权限，默认角色）
```

#### 23个系统权限
```
data:read, data:write, data:delete, data:export
reports:read, reports:write, reports:export
users:read, users:create, users:update, users:delete
roles:read, roles:create, roles:update, roles:delete
permissions:read
organizations:read, organizations:create, organizations:update, organizations:delete
settings:read, settings:write
audit:read
```

## 测试

```bash
# 运行所有测试
./scripts/user_management_cli.sh test

# 或手动运行
cd services/user_management
pytest tests/test_migrations.py -v
```

测试覆盖:
- ✅ 表结构验证
- ✅ 索引验证
- ✅ 约束验证
- ✅ 默认数据验证
- ✅ 级联删除测试
- ✅ 性能测试

## 常见任务

### 创建备份

```bash
# 创建完整备份
./scripts/user_management_cli.sh backup

# 备份位置: services/user_management/backups/
```

### 回滚迁移

```bash
# 交互式回滚
./scripts/user_management_cli.sh rollback

# 选项:
# 1. 回滚一个版本
# 2. 回滚到初始状态
# 3. 从备份恢复
```

### 从备份恢复

```bash
# 列出可用备份
ls -lh services/user_management/backups/

# 恢复指定备份
./scripts/user_management_cli.sh restore services/user_management/backups/backup_20260117_120000.sql.dump
```

### 清理旧数据

```bash
# 清理30天以上的备份和测试数据
./scripts/user_management_cli.sh clean
```

## 查看数据库

### 使用psql

```bash
# 连接数据库
psql -h localhost -U postgres -d grid_autopilot

# 查看所有表
\dt

# 查看默认组织
SELECT * FROM organizations WHERE slug = 'default';

# 查看系统角色
SELECT slug, name, is_system, is_default FROM roles WHERE is_system = TRUE;

# 查看权限统计
SELECT resource, COUNT(*) FROM permissions GROUP BY resource;

# 退出
\q
```

### 查看数据统计

```bash
psql -h localhost -U postgres -d grid_autopilot << EOF
SELECT
    'organizations' as table_name, COUNT(*) as count FROM organizations
UNION ALL SELECT 'users', COUNT(*) FROM users
UNION ALL SELECT 'roles', COUNT(*) FROM roles
UNION ALL SELECT 'permissions', COUNT(*) FROM permissions
UNION ALL SELECT 'audit_logs', COUNT(*) FROM audit_logs;
EOF
```

## 故障排除

### 问题: 数据库连接失败

```bash
# 检查PostgreSQL是否运行
pg_isready -h localhost -p 5432

# 检查数据库是否存在
psql -h localhost -U postgres -c "\l" | grep grid_autopilot

# 如果不存在，创建数据库
createdb -h localhost -U postgres grid_autopilot
```

### 问题: 权限不足

```bash
# 授予权限
psql -h localhost -U postgres -d grid_autopilot << EOF
GRANT ALL PRIVILEGES ON DATABASE grid_autopilot TO postgres;
GRANT ALL PRIVILEGES ON ALL TABLES IN SCHEMA public TO postgres;
GRANT ALL PRIVILEGES ON ALL SEQUENCES IN SCHEMA public TO postgres;
EOF
```

### 问题: 迁移已存在

```bash
# 如果表已经存在但Alembic不知道
cd services/user_management
alembic stamp head  # 标记为已迁移

# 如果需要重新迁移
alembic downgrade base
alembic upgrade head
```

### 问题: 测试数据库不存在

```bash
# 创建测试数据库
createdb -h localhost -U postgres grid_autopilot_test
```

## 性能监控

### 检查表大小

```bash
psql -h localhost -U postgres -d grid_autopilot -c "
SELECT
    schemaname,
    tablename,
    pg_size_pretty(pg_total_relation_size(schemaname||'.'||tablename)) AS size
FROM pg_tables
WHERE schemaname = 'public'
ORDER BY pg_total_relation_size(schemaname||'.'||tablename) DESC;
"
```

### 检查索引使用情况

```bash
psql -h localhost -U postgres -d grid_autopilot -c "
SELECT
    schemaname,
    tablename,
    indexname,
    idx_scan,
    idx_tup_read
FROM pg_stat_user_indexes
WHERE schemaname = 'public'
ORDER BY idx_scan DESC
LIMIT 20;
"
```

### 检查慢查询

```bash
psql -h localhost -U postgres -d grid_autopilot -c "
SELECT
    query,
    calls,
    mean_exec_time,
    max_exec_time
FROM pg_stat_statements
ORDER BY mean_exec_time DESC
LIMIT 10;
"
```

## 安全检查清单

### 部署前检查

- [ ] 修改 `JWT_SECRET_KEY` 为随机32+字节字符串
- [ ] 设置 `DEBUG=false`
- [ ] 配置适当的 `CORS_ORIGINS`
- [ ] 使用强密码连接数据库
- [ ] 启用SSL数据库连接（生产环境）
- [ ] 配置防火墙规则
- [ ] 定期备份数据库
- [ ] 配置审计日志监控

### 生成安全密钥

```bash
# 生成随机JWT密钥
python3 -c "import secrets; print(secrets.token_urlsafe(32))"

# 或使用openssl
openssl rand -base64 32
```

## 下一步

### Phase 1.2: Repository层
```bash
# 查看任务清单
cat openspec/changes/add-user-management-system/tasks.md | grep "1.2"
```

### Phase 2: Service和API层
```bash
# 查看任务清单
cat openspec/changes/add-user-management-system/tasks.md | grep "Phase 2"
```

## 相关文档

- **服务README**: `services/user_management/README.md`
- **迁移指南**: `services/user_management/MIGRATION_GUIDE.md`
- **实现总结**: `services/user_management/IMPLEMENTATION_SUMMARY.md`
- **设计文档**: `openspec/changes/add-user-management-system/design.md`
- **任务清单**: `openspec/changes/add-user-management-system/tasks.md`

## 获取帮助

```bash
# 显示CLI帮助
./scripts/user_management_cli.sh help

# 查看详细文档
cat services/user_management/README.md
cat services/user_management/MIGRATION_GUIDE.md

# 查看测试
cat services/user_management/tests/test_migrations.py
```

## 更新日志

### 2026-01-17 - Phase 1.1 完成
- ✅ 数据库Schema设计
- ✅ 迁移脚本实现
- ✅ 测试代码编写
- ✅ CLI工具开发
- ✅ 文档完善

---

**快速参考**:
```bash
# 一键操作
setup    → migrate → verify → test → status

# 维护操作
backup → rollback/restore → verify

# 清理操作
clean
```
