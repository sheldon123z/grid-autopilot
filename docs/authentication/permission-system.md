# Permission System Documentation

## Overview

Grid AutoPilot 实现了基于 RBAC (Role-Based Access Control) 的细粒度权限管理系统，支持角色、权限和用户的灵活组合。

## Architecture

### Core Components

```
┌─────────────────────────────────────────────────────────┐
│                    Permission System                     │
├─────────────────────────────────────────────────────────┤
│                                                         │
│  ┌──────────┐    ┌──────────┐    ┌────────────────┐    │
│  │   User   │───▶│   Role   │───▶│   Permission   │    │
│  └──────────┘    └──────────┘    └────────────────┘    │
│       │               │                   │             │
│       │               │                   │             │
│  user_roles      role_permissions   resource:action     │
│  (many-to-many)  (many-to-many)                        │
│                                                         │
└─────────────────────────────────────────────────────────┘
```

### Database Models

| Table | Description |
|-------|-------------|
| `permissions` | 权限定义 (resource:action 格式) |
| `roles` | 角色定义 (含 is_system, is_default 标识) |
| `role_permissions` | 角色-权限关联表 |
| `user_roles` | 用户-角色关联表 |

## Permission Format

权限采用 `resource:action` 格式：

```
users:read      # 读取用户
users:write     # 创建/修改用户
users:delete    # 删除用户
roles:read      # 读取角色
roles:write     # 创建/修改角色
roles:delete    # 删除角色
```

## Built-in Permissions

系统预置 23 个权限，覆盖所有核心资源：

### User Management
| Permission | Description |
|------------|-------------|
| `users:read` | 查看用户列表和详情 |
| `users:write` | 创建和修改用户 |
| `users:delete` | 删除用户 |

### Role Management
| Permission | Description |
|------------|-------------|
| `roles:read` | 查看角色列表和详情 |
| `roles:write` | 创建和修改角色 |
| `roles:delete` | 删除角色 |

### Organization Management
| Permission | Description |
|------------|-------------|
| `organizations:read` | 查看组织信息 |
| `organizations:write` | 修改组织设置 |

### Audit & System
| Permission | Description |
|------------|-------------|
| `audit:read` | 查看审计日志 |
| `system:admin` | 系统管理员权限 |

## Built-in Roles

### Admin (系统管理员)
- **Slug**: `admin`
- **Type**: System role (不可删除)
- **Permissions**: 所有权限

### Operator (操作员)
- **Slug**: `operator`
- **Type**: System role
- **Permissions**: 读写权限，无删除权限

### Viewer (只读用户)
- **Slug**: `viewer`
- **Type**: Default role (新用户默认分配)
- **Permissions**: 仅读取权限

## API Endpoints

### Permission APIs

```
GET  /api/v1/permissions              # 列出所有权限
```

### Role APIs

```
GET    /api/v1/roles                  # 列出所有角色
POST   /api/v1/roles                  # 创建角色
GET    /api/v1/roles/{id}             # 获取角色详情
PUT    /api/v1/roles/{id}             # 更新角色
DELETE /api/v1/roles/{id}             # 删除角色
POST   /api/v1/roles/{id}/permissions # 分配权限到角色
```

### User Role APIs

```
GET  /api/v1/users/{id}/roles         # 获取用户角色
POST /api/v1/users/{id}/roles         # 分配角色给用户
```

## Backend Integration

### Endpoint Protection

使用 `require_permission` 装饰器保护端点：

```python
from middleware.auth import require_permission, get_current_user

@router.get("/users")
@require_permission("users:read")
async def list_users(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    # current_user.permissions 包含用户所有权限
    # current_user.roles 包含用户所有角色
    ...
```

### Permission Check in Service Layer

```python
from services.role_service import RoleService

async def check_permission(user_id: str, permission: str, db: AsyncSession):
    role_service = RoleService(db)
    permissions = await role_service.get_user_permissions(user_id)
    return permission in permissions
```

## Frontend Integration

### Permission Hooks

```typescript
import { usePermission, useAnyPermission, useAllPermissions, useRole } from '@/hooks/usePermission';

// 单一权限检查
const canDelete = usePermission('users:delete');

// 任意权限检查 (OR)
const canModify = useAnyPermission(['users:write', 'users:delete']);

// 全部权限检查 (AND)
const canManage = useAllPermissions(['users:read', 'users:write', 'users:delete']);

// 角色检查
const isAdmin = useRole('admin');
```

### PermissionGate Component

```tsx
import { PermissionGate } from '@/components/auth/PermissionGate';

// 权限保护
<PermissionGate permissions={['users:delete']}>
  <DeleteButton />
</PermissionGate>

// 角色保护
<PermissionGate roles={['admin']}>
  <AdminPanel />
</PermissionGate>

// 全部权限要求
<PermissionGate allPermissions={['users:read', 'users:write']}>
  <UserEditor />
</PermissionGate>

// 带回退内容
<PermissionGate
  permissions={['reports:view']}
  fallback={<p>无权限查看</p>}
  showFallback
>
  <ReportsSection />
</PermissionGate>
```

### AuthGuard Route Protection

```tsx
import { AuthGuard } from '@/components/auth/AuthGuard';

// 路由级权限保护
<Route path="/admin/users" element={
  <AuthGuard requiredPermissions={['users:read']}>
    <UsersPage />
  </AuthGuard>
} />

// 角色保护
<Route path="/admin/settings" element={
  <AuthGuard requiredRoles={['admin']}>
    <SettingsPage />
  </AuthGuard>
} />
```

### Navigation Permission Filtering

```typescript
// appStore.ts 中的导航配置
const navigationItems: NavItem[] = [
  {
    id: "admin",
    label: "Administration",
    path: "/admin",
    requiredPermissions: ["users:read", "roles:read"], // 需要任一权限
    children: [
      {
        id: "admin-users",
        path: "/admin/users",
        requiredPermissions: ["users:read"],
      },
    ],
  },
];
```

## JWT Token Structure

用户登录后，JWT Token 包含权限信息：

```json
{
  "sub": "user-uuid",
  "exp": 1706000000,
  "user_id": "user-uuid",
  "organization_id": 1,
  "roles": ["admin", "operator"],
  "permissions": ["users:read", "users:write", "roles:read"]
}
```

## Permission Matrix

| Role | users:* | roles:* | organizations:* | audit:* | system:admin |
|------|---------|---------|-----------------|---------|--------------|
| admin | ✅ all | ✅ all | ✅ all | ✅ read | ✅ |
| operator | ✅ r/w | ✅ read | ✅ read | - | - |
| viewer | ✅ read | - | - | - | - |

## Best Practices

1. **最小权限原则**: 只分配必需的权限
2. **使用角色而非直接分配权限**: 通过角色管理权限便于维护
3. **系统角色不可删除**: admin/operator/viewer 为系统预置角色
4. **默认角色**: 新用户自动分配 viewer 角色
5. **审计日志**: 所有权限变更都记录在审计日志中

## Testing

### Backend Tests
- `tests/test_role_service.py` - 角色服务测试
- `tests/test_role_api.py` - 角色 API 测试
- `tests/test_auth_middleware.py` - 权限中间件测试

### Frontend Tests
- `hooks/__tests__/usePermission.test.ts` - 权限钩子测试
- `components/auth/__tests__/PermissionGate.test.tsx` - 权限组件测试
- `pages/admin/__tests__/RolesPage.test.tsx` - 角色页面测试
