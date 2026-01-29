# Permission Administration Guide

本指南帮助管理员配置和管理 Grid AutoPilot 的权限系统。

## Quick Start

### 1. 访问角色管理页面

登录后导航到 **系统管理 > 角色权限** (`/admin/roles`)

### 2. 查看现有角色

页面显示所有角色，包括：
- **角色名称**: 显示名称
- **Slug**: 唯一标识符
- **类型**: 系统角色 / 自定义角色
- **权限数量**: 分配的权限数
- **用户数量**: 使用该角色的用户数

### 3. 创建新角色

1. 点击 **创建角色** 按钮
2. 填写角色信息：
   - **名称**: 角色显示名称（如"运维人员"）
   - **Slug**: 唯一标识符（如"operator"）
   - **描述**: 角色用途说明
3. 选择权限：
   - 使用搜索框快速筛选权限
   - 按资源分组查看权限
   - 勾选需要的权限
4. 点击 **创建** 保存

### 4. 编辑角色

1. 在角色列表中点击编辑按钮
2. 修改角色信息或权限
3. 点击 **保存** 确认修改

> **注意**: 系统角色（admin, operator, viewer）的名称和 slug 不可修改

### 5. 删除角色

1. 点击删除按钮
2. 确认删除操作

> **注意**: 系统角色不可删除；删除角色前需先移除所有用户的该角色

## User Role Assignment

### 分配角色给用户

1. 导航到 **系统管理 > 用户管理** (`/admin/users`)
2. 点击用户行的编辑按钮
3. 在 **角色** 区域选择要分配的角色
4. 保存修改

### 批量分配

通过 API 批量分配角色：

```bash
curl -X POST /api/v1/users/{user_id}/roles \
  -H "Authorization: Bearer {token}" \
  -H "Content-Type: application/json" \
  -d '{"role_ids": [1, 2, 3]}'
```

## Permission Reference

### 用户管理权限

| 权限 | 操作 | 说明 |
|------|------|------|
| `users:read` | GET /users | 查看用户列表和详情 |
| `users:write` | POST/PUT /users | 创建和修改用户 |
| `users:delete` | DELETE /users | 删除用户 |

### 角色管理权限

| 权限 | 操作 | 说明 |
|------|------|------|
| `roles:read` | GET /roles | 查看角色列表和详情 |
| `roles:write` | POST/PUT /roles | 创建和修改角色 |
| `roles:delete` | DELETE /roles | 删除角色 |

### 组织管理权限

| 权限 | 操作 | 说明 |
|------|------|------|
| `organizations:read` | GET /organizations | 查看组织信息 |
| `organizations:write` | PUT /organizations | 修改组织设置 |

### 审计权限

| 权限 | 操作 | 说明 |
|------|------|------|
| `audit:read` | GET /audit-logs | 查看审计日志 |

### 系统权限

| 权限 | 操作 | 说明 |
|------|------|------|
| `system:admin` | - | 系统管理员权限 |

## Role Templates

### 推荐角色配置

#### 超级管理员
```json
{
  "name": "超级管理员",
  "slug": "super-admin",
  "permissions": ["*"]
}
```

#### 安全审计员
```json
{
  "name": "安全审计员",
  "slug": "security-auditor",
  "permissions": [
    "audit:read",
    "users:read",
    "roles:read",
    "organizations:read"
  ]
}
```

#### 用户管理员
```json
{
  "name": "用户管理员",
  "slug": "user-admin",
  "permissions": [
    "users:read",
    "users:write",
    "users:delete",
    "roles:read"
  ]
}
```

#### 只读访客
```json
{
  "name": "只读访客",
  "slug": "readonly-guest",
  "permissions": [
    "users:read",
    "organizations:read"
  ]
}
```

## Troubleshooting

### 用户无法访问页面

1. **检查用户角色**: 确认用户已分配正确的角色
2. **检查角色权限**: 确认角色包含所需权限
3. **清除缓存**: 用户重新登录以刷新权限
4. **检查审计日志**: 查看是否有权限拒绝记录

### 角色权限不生效

1. **JWT Token 过期**: 用户需重新登录
2. **权限未正确分配**: 检查 `role_permissions` 表
3. **缓存问题**: 清除 Redis 缓存（如已启用）

### API 返回 403 Forbidden

```json
{
  "detail": "Permission denied: users:delete required"
}
```

解决方案：
1. 确认当前用户角色
2. 检查角色是否包含所需权限
3. 如需访问，联系管理员分配权限

## Security Best Practices

### 最小权限原则

- 只分配必需的权限
- 定期审计用户权限
- 及时移除不需要的权限

### 角色分离

- 避免将所有权限赋予单一角色
- 使用多个角色组合权限
- 区分读写权限

### 审计追踪

- 启用审计日志
- 定期查看权限变更记录
- 设置异常操作告警

### 定期审计

- 每月审查用户权限分配
- 检查是否有过期账户
- 验证角色权限配置合理性

## API Reference

### 获取所有权限

```bash
GET /api/v1/permissions
Authorization: Bearer {token}
```

### 获取所有角色

```bash
GET /api/v1/roles
Authorization: Bearer {token}
```

### 创建角色

```bash
POST /api/v1/roles
Authorization: Bearer {token}
Content-Type: application/json

{
  "name": "Custom Role",
  "slug": "custom-role",
  "description": "A custom role",
  "permission_ids": [1, 2, 3]
}
```

### 分配权限到角色

```bash
POST /api/v1/roles/{role_id}/permissions
Authorization: Bearer {token}
Content-Type: application/json

{
  "permission_ids": [1, 2, 3, 4]
}
```

### 分配角色到用户

```bash
POST /api/v1/users/{user_id}/roles
Authorization: Bearer {token}
Content-Type: application/json

{
  "role_ids": [1, 2]
}
```

## FAQ

**Q: 如何判断用户是否有某权限？**

A: 用户的权限是其所有角色权限的并集。可通过 `/api/v1/users/me/profile` 查看当前用户的所有权限。

**Q: 可以直接给用户分配权限吗？**

A: 不可以。权限必须通过角色分配。这确保了权限管理的一致性和可审计性。

**Q: 系统角色和自定义角色有什么区别？**

A: 系统角色（admin, operator, viewer）不可删除，其名称和 slug 不可修改。自定义角色可以完全自定义。

**Q: 新用户默认有什么权限？**

A: 新用户自动分配 `viewer` 角色，拥有基本的只读权限。
