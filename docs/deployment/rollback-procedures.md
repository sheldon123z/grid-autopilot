# User Management System - 回滚流程文档

## 概述

本文档定义了用户管理系统的回滚流程，包括触发条件、回滚步骤、验证方法和联系人信息。

## 回滚触发条件

以下情况应触发回滚操作：

### 自动触发（推荐配置告警）

| 指标 | 阈值 | 检测周期 |
|------|------|---------|
| 错误率 | > 5% | 5分钟 |
| P99响应时间 | > 2秒 | 5分钟 |
| 服务不可用 | > 30秒 | 即时 |
| 数据库连接失败 | > 3次 | 1分钟 |

### 手动触发

- 发现严重安全漏洞
- 数据不一致或丢失
- 核心功能无法使用
- 用户投诉大量增加

## 回滚前准备

### 1. 备份当前状态

```bash
# 记录当前版本
git describe --tags --always > /tmp/current_version.txt

# 备份数据库
pg_dump -h localhost -U postgres user_management > backup_$(date +%Y%m%d_%H%M%S).sql

# 记录当前配置
cp .env .env.backup.$(date +%Y%m%d_%H%M%S)
```

### 2. 通知相关人员

- 通知运维团队
- 通知开发负责人
- 如影响范围大，通知业务方

### 3. 确认回滚目标版本

```bash
# 查看版本历史
git log --oneline -10

# 查看部署历史
kubectl rollout history deployment/user-management -n production
```

## 回滚步骤

### 方式一：使用回滚脚本（推荐）

```bash
# 完整回滚（数据库+服务+前端）
./scripts/rollback-user-mgmt.sh all

# 仅回滚服务
./scripts/rollback-user-mgmt.sh service v1.0.0

# 仅回滚数据库
./scripts/rollback-user-mgmt.sh database
```

### 方式二：Kubernetes回滚

```bash
# 查看历史版本
kubectl rollout history deployment/user-management -n production

# 回滚到上一版本
kubectl rollout undo deployment/user-management -n production

# 回滚到指定版本
kubectl rollout undo deployment/user-management -n production --to-revision=2

# 等待回滚完成
kubectl rollout status deployment/user-management -n production
```

### 方式三：手动回滚

#### 3.1 服务回滚

```bash
# 停止当前服务
kubectl scale deployment/user-management --replicas=0 -n production

# 更新镜像版本
kubectl set image deployment/user-management user-management=registry/user-management:v1.0.0 -n production

# 启动服务
kubectl scale deployment/user-management --replicas=3 -n production
```

#### 3.2 数据库回滚

```bash
# 使用Alembic回滚到指定版本
cd services/user_management
alembic downgrade -1  # 回滚一个版本
# 或
alembic downgrade 001  # 回滚到指定revision

# 或从备份恢复
psql -h localhost -U postgres -d user_management < backup_file.sql
```

#### 3.3 前端回滚

```bash
# 切换到之前的版本
cd frontend
git checkout v1.0.0

# 重新构建
npm ci && npm run build

# 部署
kubectl delete configmap frontend-config -n production
kubectl create configmap frontend-config --from-file=dist/ -n production
kubectl rollout restart deployment/frontend -n production
```

## 回滚验证

### 1. 服务健康检查

```bash
# 检查服务健康状态
curl http://localhost:8001/health

# 预期响应
# {"status":"healthy","service":"user-management","version":"x.x.x"}
```

### 2. 功能验证

```bash
# 测试登录功能
curl -X POST http://localhost:8001/api/v1/auth/login \
  -H "Content-Type: application/json" \
  -d '{"username":"admin","password":"Admin@123456"}'

# 测试用户列表
curl http://localhost:8001/api/v1/users \
  -H "Authorization: Bearer <token>"
```

### 3. 数据验证

```sql
-- 检查关键表数据
SELECT COUNT(*) FROM users;
SELECT COUNT(*) FROM organizations;
SELECT COUNT(*) FROM roles;

-- 检查最近审计日志
SELECT * FROM audit_logs ORDER BY created_at DESC LIMIT 10;
```

### 4. 监控验证

- 检查Grafana仪表板
- 确认错误率恢复正常
- 确认响应时间恢复正常
- 确认无新的告警

## 回滚后操作

### 1. 记录回滚事件

```bash
# 创建回滚记录
echo "回滚时间: $(date)" >> rollback_history.log
echo "回滚版本: $TARGET_VERSION" >> rollback_history.log
echo "回滚原因: $REASON" >> rollback_history.log
echo "执行人: $OPERATOR" >> rollback_history.log
```

### 2. 通知相关人员

- 确认回滚完成
- 说明影响范围
- 提供后续计划

### 3. 事后分析

- 分析回滚原因
- 记录经验教训
- 制定改进措施

## 紧急联系人

| 角色 | 姓名 | 联系方式 |
|------|------|---------|
| 运维负责人 | - | - |
| 开发负责人 | - | - |
| 数据库管理员 | - | - |

## 相关文档

- [部署文档](./deploy-user-management.md)
- [故障排除指南](./troubleshooting-auth.md)
- [用户管理指南](./user-management-guide.md)

---

*最后更新: 2026-01-23*
