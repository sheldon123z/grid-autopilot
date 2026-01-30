# Permission System Specification

细粒度权限系统核心，包括权限定义、角色管理、权限分配。

## ADDED Requirements

### Requirement: System supports resource-action permission format
系统 SHALL 使用 `resource:action` 格式定义权限，支持通配符。

#### Scenario: Standard permission format
- **WHEN** 系统定义权限 `users:read`
- **THEN** 表示对 `users` 资源的 `read` 操作权限

#### Scenario: Wildcard action permission
- **WHEN** 系统定义权限 `users:*`
- **THEN** 表示对 `users` 资源的所有操作权限

#### Scenario: Super admin permission
- **WHEN** 系统定义权限 `*`
- **THEN** 表示对所有资源的所有操作权限

---

### Requirement: System provides built-in permissions
系统 SHALL 提供预定义的核心权限集，覆盖主要功能模块。

#### Scenario: User management permissions
- **WHEN** 系统初始化
- **THEN** 创建以下权限：`users:read`, `users:write`, `users:delete`

#### Scenario: Role management permissions
- **WHEN** 系统初始化
- **THEN** 创建以下权限：`roles:read`, `roles:write`, `roles:delete`

#### Scenario: Report permissions
- **WHEN** 系统初始化
- **THEN** 创建以下权限：`reports:read`, `reports:export`

#### Scenario: System permissions
- **WHEN** 系统初始化
- **THEN** 创建以下权限：`system:settings`, `system:audit`

---

### Requirement: System supports role-based access control
系统 SHALL 支持基于角色的访问控制（RBAC），用户通过角色获得权限。

#### Scenario: Create new role
- **WHEN** 管理员创建名为 "editor" 的角色并分配 `reports:read`, `reports:export` 权限
- **THEN** 系统创建角色并关联这些权限

#### Scenario: Assign role to user
- **WHEN** 管理员将 "editor" 角色分配给用户 "user1"
- **THEN** 用户 "user1" 获得 `reports:read`, `reports:export` 权限

#### Scenario: Multiple roles for user
- **WHEN** 用户同时拥有 "editor" 和 "viewer" 角色
- **THEN** 用户权限为两个角色权限的并集

---

### Requirement: System provides built-in roles
系统 SHALL 提供预定义的系统角色，不可删除。

#### Scenario: Admin role
- **WHEN** 系统初始化
- **THEN** 创建 "admin" 角色，拥有 `*` 权限，标记为系统角色

#### Scenario: Viewer role
- **WHEN** 系统初始化
- **THEN** 创建 "viewer" 角色，拥有 `reports:read`, `data:read` 权限，标记为系统角色

#### Scenario: Prevent system role deletion
- **WHEN** 管理员尝试删除 "admin" 系统角色
- **THEN** 系统拒绝操作并返回错误 "系统角色不可删除"

---

### Requirement: API enforces permission checks
系统 SHALL 在所有受保护的 API 端点强制执行权限检查。

#### Scenario: Successful authorization
- **WHEN** 拥有 `users:read` 权限的用户请求 GET /api/v1/users
- **THEN** 系统允许请求并返回用户列表

#### Scenario: Insufficient permissions
- **WHEN** 只有 `reports:read` 权限的用户请求 GET /api/v1/users
- **THEN** 系统返回 403 Forbidden 错误

#### Scenario: Super admin bypass
- **WHEN** 拥有 `*` 权限的用户请求任何 API
- **THEN** 系统允许所有请求

---

### Requirement: JWT token includes permissions
系统 SHALL 在 JWT Access Token 中包含用户的角色和权限信息。

#### Scenario: Token contains roles
- **WHEN** 用户登录成功
- **THEN** 返回的 Access Token 的 payload 包含 `roles` 字段（角色名称数组）

#### Scenario: Token contains permissions
- **WHEN** 用户登录成功
- **THEN** 返回的 Access Token 的 payload 包含 `permissions` 字段（权限代码数组）

#### Scenario: Token refresh updates permissions
- **WHEN** 用户的权限被修改后，用户刷新 Token
- **THEN** 新 Token 包含更新后的权限信息

---

### Requirement: Permission changes are audited
系统 SHALL 记录所有权限相关的变更操作到审计日志。

#### Scenario: Role creation audit
- **WHEN** 管理员创建新角色 "editor"
- **THEN** 系统记录审计日志：操作人、操作类型（CREATE_ROLE）、角色名称、时间戳

#### Scenario: Permission assignment audit
- **WHEN** 管理员为角色添加权限
- **THEN** 系统记录审计日志：操作人、操作类型（ASSIGN_PERMISSION）、角色、权限、时间戳

#### Scenario: User role change audit
- **WHEN** 管理员修改用户的角色
- **THEN** 系统记录审计日志：操作人、操作类型（CHANGE_USER_ROLE）、目标用户、原角色、新角色、时间戳
