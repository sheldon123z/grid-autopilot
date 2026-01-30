## Why

当前用户管理系统缺少用户资料页面和细粒度的权限管理功能。用户无法查看和编辑自己的个人信息，管理员也无法灵活地为不同用户配置不同的访问权限。随着系统功能的扩展，需要一个可配置的权限系统来支持多角色、多资源的访问控制。

## What Changes

### 新增功能
- **用户资料页面**: 用户可以查看和编辑个人信息（用户名、邮箱、头像、联系方式等）
- **密码修改**: 用户可以安全地修改自己的登录密码
- **细粒度权限系统**: 基于 RBAC (Role-Based Access Control) 的权限模型
  - 支持资源级别的权限定义（如 `users:read`, `users:write`, `reports:export`）
  - 支持角色与权限的灵活绑定
  - 支持用户与角色的多对多关系
- **权限管理后台**: 管理员可以通过前端界面配置
  - 创建/编辑/删除角色
  - 为角色分配权限
  - 为用户分配角色
  - 查看权限继承关系

### 修改功能
- **现有路由守卫**: 需要集成新的权限检查逻辑
- **API 中间件**: 需要支持细粒度的权限验证

## Capabilities

### New Capabilities
- `user-profile`: 用户资料查看与编辑功能，包括个人信息管理和密码修改
- `permission-system`: 细粒度权限系统核心，包括权限定义、角色管理、权限分配
- `permission-admin-ui`: 权限管理前端界面，支持可视化配置角色和权限

### Modified Capabilities
<!-- 无现有 spec 需要修改，这是新功能 -->

## Impact

### 后端影响
- **user-management 服务**: 新增用户资料 API、角色管理 API、权限管理 API
- **数据库**: 新增 `roles`, `permissions`, `role_permissions`, `user_roles` 表
- **认证中间件**: 增强 JWT payload 以包含角色和权限信息
- **API 路由**: 所有受保护的端点需要添加权限检查装饰器

### 前端影响
- **新增页面**:
  - `/admin/profile` - 用户资料页
  - `/admin/roles` - 角色管理页
  - `/admin/permissions` - 权限管理页
- **路由守卫**: 增强 `ProtectedRoute` 组件支持权限检查
- **状态管理**: 扩展 `authStore` 以包含权限信息

### 依赖
- 后端: 无新增依赖
- 前端: 无新增依赖（使用现有的 React + Zustand 技术栈）
