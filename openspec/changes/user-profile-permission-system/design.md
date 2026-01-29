## Context

Grid AutoPilot 用户管理系统目前提供基础的用户认证功能（登录、注册、JWT Token），但缺少：
1. 用户自服务的资料管理页面
2. 细粒度的权限控制机制
3. 管理员可配置的权限管理界面

**现有架构**:
- 后端: FastAPI + PostgreSQL + JWT 认证
- 前端: React + TypeScript + Zustand + TailwindCSS
- 已有表: `users`, `organizations`
- 已有 API: `/api/v1/auth/*`, `/api/v1/users/*`

**约束**:
- 必须兼容现有的 JWT 认证机制
- 不能破坏现有的用户登录流程
- 权限检查不能显著影响 API 响应时间

## Goals / Non-Goals

**Goals:**
- 实现用户资料的自服务管理（查看、编辑、密码修改）
- 实现基于 RBAC 的细粒度权限系统
- 提供直观的权限管理后台界面
- 所有权限检查响应时间 < 10ms
- 支持权限的热更新（无需重启服务）

**Non-Goals:**
- 不实现 ABAC (Attribute-Based Access Control)
- 不实现跨组织的权限共享
- 不实现审计日志的可视化（已有审计日志 API）
- 不实现 OAuth/OIDC 等第三方认证

## Decisions

### D1: 权限模型选择 - RBAC

**决定**: 采用经典的 RBAC (Role-Based Access Control) 模型

**理由**:
- RBAC 模型简单直观，易于理解和管理
- 符合大多数企业的组织架构
- 可以通过角色继承扩展为层级 RBAC
- 与现有的 JWT 认证机制兼容

**替代方案**:
- ABAC: 更灵活但复杂度高，当前需求不需要
- ACL: 管理成本高，不适合大量用户场景

### D2: 权限格式 - 资源:动作

**决定**: 权限采用 `resource:action` 格式

```
users:read      - 读取用户信息
users:write     - 创建/修改用户
users:delete    - 删除用户
roles:manage    - 管理角色
reports:export  - 导出报告
*               - 超级管理员权限
```

**理由**:
- 格式清晰，易于理解
- 支持通配符 (`users:*`, `*`)
- 与业界标准一致 (AWS IAM, Google Cloud IAM)

### D3: 权限存储 - JWT + 数据库

**决定**:
- JWT Token 中存储用户的角色列表和权限列表
- 数据库存储权限的完整定义和角色关系
- 权限变更后需要刷新 Token

**理由**:
- JWT 中携带权限可以减少数据库查询
- 关键操作可以强制重新验证数据库中的权限
- Token 刷新机制已存在，可以复用

**替代方案**:
- 只在数据库存储: 每次请求都需要查询，性能差
- 使用 Redis 缓存: 增加基础设施复杂度

### D4: 数据库设计

**决定**: 新增以下表

```sql
-- 权限定义表
CREATE TABLE permissions (
    id SERIAL PRIMARY KEY,
    code VARCHAR(100) UNIQUE NOT NULL,  -- e.g., 'users:read'
    name VARCHAR(200) NOT NULL,          -- 显示名称
    description TEXT,
    resource VARCHAR(50) NOT NULL,       -- e.g., 'users'
    action VARCHAR(50) NOT NULL,         -- e.g., 'read'
    created_at TIMESTAMP DEFAULT NOW()
);

-- 角色表
CREATE TABLE roles (
    id SERIAL PRIMARY KEY,
    name VARCHAR(100) UNIQUE NOT NULL,
    display_name VARCHAR(200) NOT NULL,
    description TEXT,
    is_system BOOLEAN DEFAULT FALSE,     -- 系统内置角色不可删除
    created_at TIMESTAMP DEFAULT NOW(),
    updated_at TIMESTAMP DEFAULT NOW()
);

-- 角色-权限关联表
CREATE TABLE role_permissions (
    role_id INTEGER REFERENCES roles(id) ON DELETE CASCADE,
    permission_id INTEGER REFERENCES permissions(id) ON DELETE CASCADE,
    PRIMARY KEY (role_id, permission_id)
);

-- 用户-角色关联表
CREATE TABLE user_roles (
    user_id UUID REFERENCES users(id) ON DELETE CASCADE,
    role_id INTEGER REFERENCES roles(id) ON DELETE CASCADE,
    assigned_at TIMESTAMP DEFAULT NOW(),
    assigned_by UUID REFERENCES users(id),
    PRIMARY KEY (user_id, role_id)
);
```

### D5: 前端路由权限控制

**决定**: 增强 ProtectedRoute 组件

```tsx
<ProtectedRoute
  requiredPermissions={['users:read']}
  requireAll={false}  // false=任一权限, true=全部权限
>
  <UserListPage />
</ProtectedRoute>
```

**理由**:
- 声明式配置，代码清晰
- 支持组合权限检查
- 与现有的路由守卫机制一致

### D6: API 权限装饰器

**决定**: 实现 `@require_permissions` 装饰器

```python
@router.get("/users")
@require_permissions(["users:read"])
async def list_users(current_user: CurrentUser = Depends(get_current_user)):
    ...
```

**理由**:
- 装饰器模式，不侵入业务逻辑
- 支持多权限检查
- 便于代码审计

## Risks / Trade-offs

### R1: JWT Token 大小增加
**风险**: 权限列表可能使 Token 变大
**缓解**:
- 只存储权限代码，不存储描述
- 限制单用户最多 10 个角色
- 监控 Token 大小，必要时压缩

### R2: 权限变更延迟生效
**风险**: 用户权限变更后，旧 Token 仍有效
**缓解**:
- Access Token 有效期设为 30 分钟
- 关键操作强制刷新 Token 验证
- 提供立即撤销 Token 的管理接口

### R3: 权限配置错误
**风险**: 管理员误操作导致权限混乱
**缓解**:
- 系统内置角色 (admin, viewer) 不可删除
- 所有权限变更记录审计日志
- 提供权限预览功能

### R4: 前后端权限不同步
**风险**: 前端显示了用户无权访问的功能
**缓解**:
- 前端权限检查仅用于 UI 显示
- 后端 API 强制校验权限
- 无权限时返回统一的 403 错误

## Migration Plan

### Phase 1: 数据库迁移
1. 创建新表 (permissions, roles, role_permissions, user_roles)
2. 初始化系统内置权限和角色
3. 为现有用户分配默认角色 (viewer)

### Phase 2: 后端 API
1. 实现权限检查中间件
2. 新增角色管理 API
3. 新增权限管理 API
4. 更新用户 API 返回权限信息

### Phase 3: 前端页面
1. 实现用户资料页
2. 实现权限管理页
3. 增强路由守卫

### Rollback Strategy
- 数据库迁移提供 down migration
- API 添加 feature flag 可关闭权限检查
- 前端路由守卫可降级为仅检查认证状态

## Open Questions

1. **Q: 是否需要支持权限的有效期？**
   - 暂不支持，后续可扩展

2. **Q: 是否需要支持临时权限提升？**
   - 暂不支持，可通过角色切换实现

3. **Q: 权限变更是否需要二次确认？**
   - 删除角色和批量修改时需要确认
