# Task List: Add User Management and Authentication System

## Phase 1: 数据库层 (Week 1-2)

### 1.1 数据库设计和迁移
- [ ] 1.1.1 设计数据库schema（users, roles, permissions, organizations, audit_logs等表）
- [ ] 1.1.2 创建Alembic迁移脚本 `alembic revision --autogenerate -m "add user management tables"`
- [ ] 1.1.3 编写数据库迁移测试（`services/user-management/tests/test_migrations.py`）
- [ ] 1.1.4 在测试环境执行迁移 `alembic upgrade head`
- [ ] 1.1.5 验证表结构和索引
- [ ] 1.1.6 创建回滚脚本 `alembic downgrade base`
- [ ] 1.1.7 为现有业务表添加organization_id字段（多租户隔离）
- [ ] 1.1.8 创建数据库备份和恢复脚本

### 1.2 Repository层实现
- [ ] 1.2.1 创建 `shared/db/repositories/base_repository.py` - Repository基类
- [ ] 1.2.2 创建 `services/user-management/repositories/user_repository.py` - UserRepository类
  - [ ] 1.2.2.1 实现 `create_user()` 方法
  - [ ] 1.2.2.2 实现 `get_user_by_id()` 方法
  - [ ] 1.2.2.3 实现 `get_user_by_username()` 方法
  - [ ] 1.2.2.4 实现 `get_users_paginated()` 方法
  - [ ] 1.2.2.5 实现 `update_user()` 方法
  - [ ] 1.2.2.6 实现 `delete_user()` 方法
  - [ ] 1.2.2.7 实现 `activate_user()` / `deactivate_user()` 方法
  - [ ] 1.2.2.8 实现 `verify_password()` 方法
- [ ] 1.2.3 创建 `services/user-management/repositories/role_repository.py` - RoleRepository类
  - [ ] 1.2.3.1 实现 CRUD操作方法
  - [ ] 1.2.3.2 实现 `assign_permission_to_role()` 方法
  - [ ] 1.2.3.3 实现 `remove_permission_from_role()` 方法
  - [ ] 1.2.3.4 实现 `get_roles_with_permissions()` 方法
- [ ] 1.2.4 创建 `services/user-management/repositories/org_repository.py` - OrganizationRepository类
  - [ ] 1.2.4.1 实现 CRUD操作方法
  - [ ] 1.2.4.2 实现 `get_user_organizations()` 方法
- [ ] 1.2.5 创建 `services/user-management/repositories/audit_repository.py` - AuditRepository类
  - [ ] 1.2.5.1 实现 `create_audit_log()` 方法
  - [ ] 1.2.5.2 实现 `get_audit_logs_paginated()` 方法
  - [ ] 1.2.5.3 实现高级搜索和过滤方法
- [ ] 1.2.6 编写Repository层单元测试（`services/user-management/tests/test_repositories.py`）

### 1.3 Pydantic模型定义
- [ ] 1.3.1 创建 `services/user-management/models/schemas.py`
  - [ ] 1.3.1.1 定义请求模型（LoginRequest, RegisterRequest, CreateUserRequest, etc.）
  - [ ] 1.3.1.2 定义响应模型（UserResponse, TokenResponse, RoleResponse, etc.）
  - [ ] 1.3.1.3 定义分页模型（PaginatedResponse）
- [ ] 1.3.2 创建 `services/user-management/models/database.py`
  - [ ] 1.3.2.1 定义ORM模型（User, Role, Permission, Organization, etc.）
  - [ ] 1.3.2.2 定义关联关系（relationships）

## Phase 2: 后端服务 (Week 3-4)

### 2.1 user-management微服务
- [ ] 2.1.1 创建 `services/user-management/main.py` - FastAPI应用入口
- [ ] 2.1.2 创建 `services/user-management/api/routes.py` - API路由注册
- [ ] 2.1.3 创建 `services/user-management/database/connection.py` - 数据库连接配置
- [ ] 2.1.4 创建 `services/user-management/config.py` - 服务配置

### 2.2 认证API实现
- [ ] 2.2.1 创建 `services/user-management/services/auth_service.py`
  - [ ] 2.2.1.1 实现 `login()` 方法 - 验证密码，返回JWT token对
  - [ ] 2.2.1.2 实现 `logout()` 方法 - 记录审计日志
  - [ ] 2.2.1.3 实现 `refresh_token()` 方法 - 验证refresh token，生成新token对
  - [ ] 2.2.1.4 实现 `change_password()` 方法 - 验证旧密码，更新新密码
  - [ ] 2.2.1.5 实现 `validate_password_strength()` 方法 - 密码复杂度验证
- [ ] 2.2.2 创建认证API路由 (`services/user-management/api/auth_routes.py`)
  - [ ] 2.2.2.1 实现 `POST /api/v1/auth/login` 端点
  - [ ] 2.2.2.2 实现 `POST /api/v1/auth/logout` 端点
  - [ ] 2.2.2.3 实现 `POST /api/v1/auth/refresh` 端点
  - [ ] 2.2.2.4 实现 `POST /api/v1/auth/change-password` 端点
  - [ ] 2.2.2.5 实现登录限流中间件（5次/分钟）
  - [ ] 2.2.2.6 实现账户锁定逻辑（5次失败后锁定30分钟）

### 2.3 用户管理API实现
- [ ] 2.3.1 创建 `services/user-management/services/user_service.py`
  - [ ] 2.3.1.1 实现 `create_user()` - 创建用户，分配角色
  - [ ] 2.3.1.2 实现 `get_users()` - 分页查询用户
  - [ ] 2.3.1.3 实现 `get_user_by_id()` - 获取用户详情
  - [ ] 2.3.1.4 实现 `update_user()` - 更新用户信息
  - [ ] 2.3.1.5 实现 `delete_user()` - 删除用户（软删除）
  - [ ] 2.3.1.6 实现 `activate_user()` / `deactivate_user()` - 启用/禁用用户
  - [ ] 2.3.1.7 实现 `assign_roles_to_user()` - 分配角色到用户
  - [ ] 2.3.1.8 实现 `remove_role_from_user()` - 移除用户角色
  - [ ] 2.3.1.9 实现审计日志记录（所有操作）
- [ ] 2.3.2 创建用户API路由 (`services/user-management/api/user_routes.py`)
  - [ ] 2.3.2.1 实现 `GET /api/v1/users` - 获取用户列表（分页、搜索、过滤）
  - [ ] 2.3.2.2 实现 `POST /api/v1/users` - 创建用户
  - [ ] 2.3.2.3 实现 `GET /api/v1/users/{id}` - 获取用户详情
  - [ ] 2.3.2.4 实现 `PUT /api/v1/users/{id}` - 更新用户
  - [ ] 2.3.2.5 实现 `DELETE /api/v1/users/{id}` - 删除用户
  - [ ] 2.3.2.6 实现 `PATCH /api/v1/users/{id}/activate` - 激活用户
  - [ ] 2.3.2.7 实现 `PATCH /api/v1/users/{id}/deactivate` - 禁用用户
  - [ ] 2.3.2.8 实现 `POST /api/v1/users/{id}/roles` - 分配角色
  - [ ] 2.3.2.9 实现权限检查中间件（需要admin或user:write权限）

### 2.4 角色和权限管理API实现
- [ ] 2.4.1 创建 `services/user-management/services/role_service.py`
  - [ ] 2.4.1.1 实现 `create_role()` - 创建角色
  - [ ] 2.4.1.2 实现 `get_roles()` - 获取角色列表
  - [ ] 2.4.1.3 实现 `get_role_by_id()` - 获取角色详情
  - [ ] 2.4.1.4 实现 `update_role()` - 更新角色
  - [ ] 2.4.1.5 实现 `delete_role()` - 删除角色（系统角色不可删除）
  - [ ] 2.4.1.6 实现 `assign_permissions_to_role()` - 分配权限
  - [ ] 2.4.1.7 实现 `remove_permission_from_role()` - 移除权限
  - [ ] 2.4.1.8 实现审计日志记录
- [ ] 2.4.2 创建角色API路由 (`services/user-management/api/role_routes.py`)
  - [ ] 2.4.2.1 实现 `GET /api/v1/roles` - 获取角色列表
  - [ ] 2.4.2.2 实现 `POST /api/v1/roles` - 创建角色
  - [ ] 2.4.2.3 实现 `GET /api/v1/roles/{id}` - 获取角色详情
  - [ ] 2.4.2.4 实现 `PUT /api/v1/roles/{id}` - 更新角色
  - [ ] 2.4.2.5 实现 `DELETE /api/v1/roles/{id}` - 删除角色
  - [ ] 2.4.2.6 实现 `GET /api/v1/permissions` - 获取权限列表
  - [ ] 2.4.2.7 实现 `POST /api/v1/roles/{id}/permissions` - 分配权限

### 2.5 组织管理API实现
- [ ] 2.5.1 创建 `services/user-management/services/org_service.py`
  - [ ] 2.5.1.1 实现 `create_organization()` - 创建组织
  - [ ] 2.5.1.2 实现 `get_organizations()` - 获取组织列表
  - [ ] 2.5.1.3 实现 `get_organization_by_id()` - 获取组织详情
  - [ ] 2.5.1.4 实现 `update_organization()` - 更新组织
  - [ ] 2.5.1.5 实现 `delete_organization()` - 删除组织
  - [ ] 2.5.1.6 实现 `get_user_organizations()` - 获取用户所属的所有组织
  - [ ] 2.5.1.7 实现审计日志记录
- [ ] 2.5.2 创建组织API路由 (`services/user-management/api/org_routes.py`)
  - [ ] 2.5.2.1 实现 `GET /api/v1/organizations` - 获取组织列表
  - [ ] 2.5.2.2 实现 `POST /api/v1/organizations` - 创建组织
  - [ ] 2.5.2.3 实现 `GET /api/v1/organizations/{id}` - 获取组织详情
  - [ ] 2.5.2.4 实现 `PUT /api/v1/organizations/{id}` - 更新组织
  - [ ] 2.5.2.5 实现 `DELETE /api/v1/organizations/{id}` - 删除组织

### 2.6 审计日志API实现
- [ ] 2.6.1 创建 `services/user-management/services/audit_service.py`
  - [ ] 2.6.1.1 实现 `create_audit_log()` - 创建审计日志
  - [ ] 2.6.1.2 实现 `get_audit_logs()` - 分页查询审计日志
  - [ ] 2.6.1.3 实现高级搜索和过滤（按用户、操作、资源、时间）
  - [ ] 2.6.1.4 实现 `export_audit_logs()` - 导出审计日志（CSV）
- [ ] 2.6.2 创建审计日志API路由 (`services/user-management/api/audit_routes.py`)
  - [ ] 2.6.2.1 实现 `GET /api/v1/audit/logs` - 获取审计日志
  - [ ] 2.6.2.2 实现 `GET /api/v1/audit/logs/export` - 导出审计日志
  - [ ] 2.6.2.3 实现权限检查（需要admin或audit:read权限）

### 2.7 增强shared/auth
- [ ] 2.7.1 修改 `shared/auth/jwt_auth.py`
  - [ ] 2.7.1.1 在TokenData模型中添加 `organization_id` 字段
  - [ ] 2.7.1.2 在 `create_access_token()` 方法中添加 `organization_id` claim
  - [ ] 2.7.1.3 更新JWT token payload结构
- [ ] 2.7.2 修改 `shared/auth/fastapi_auth.py`
  - [ ] 2.7.2.1 替换内存用户存储为数据库查询
  - [ ] 2.7.2.2 集成UserRepository验证用户
  - [ ] 2.7.2.3 更新登录流程以支持organization_id
  - [ ] 2.7.2.4 添加多组织支持（用户可属于多个组织）

### 2.8 后端集成测试
- [ ] 2.8.1 编写认证API单元测试（`services/user-management/tests/test_auth_api.py`）
- [ ] 2.8.2 编写用户管理API单元测试（`services/user-management/tests/test_user_api.py`）
- [ ] 2.8.3 编写角色权限API单元测试（`services/user-management/tests/test_role_api.py`）
- [ ] 2.8.4 编写组织管理API单元测试（`services/user-management/tests/test_org_api.py`）
- [ ] 2.8.5 编写审计日志API单元测试（`services/user-management/tests/test_audit_api.py`）
- [ ] 2.8.6 编写集成测试（`services/user-management/tests/test_integration.py`）
- [ ] 2.8.7 运行所有测试并确保覆盖率 > 90%
- [ ] 2.8.8 生成API文档（Swagger UI）

### 2.9 其他服务集成
- [ ] 2.9.1 为GMCP服务添加认证中间件（`services/gmcp/main.py`）
  - [ ] 2.9.1.1 添加 `get_current_user_with_org()` 依赖
  - [ ] 2.9.1.2 实现多租户数据过滤（在Repository层添加organization_id）
  - [ ] 2.9.1.3 添加权限检查装饰器
- [ ] 2.9.2 为ISDP服务添加认证中间件（`services/isdp/main.py`）
  - [ ] 2.9.2.1 添加认证中间件
  - [ ] 2.9.2.2 实现多租户数据过滤
  - [ ] 2.9.2.3 添加权限检查
- [ ] 2.9.3 为FCDS服务添加认证中间件（`services/fcds/main.py`）
  - [ ] 2.9.3.1 添加认证中间件
  - [ ] 2.9.3.2 实现多租户数据过滤
  - [ ] 2.9.3.3 添加权限检查
- [ ] 2.9.4 测试各服务的认证集成
- [ ] 2.9.5 测试多租户数据隔离（验证跨组织无法访问数据）

## Phase 3: 前端UI (Week 5-6)

### 3.1 认证状态管理
- [ ] 3.1.1 创建 `frontend/src/stores/authStore.ts`
  - [ ] 3.1.1.1 定义AuthState接口（isAuthenticated, user, token, refreshToken, currentOrganization, organizations, permissions）
  - [ ] 3.1.1.2 实现login action
  - [ ] 3.1.1.3 实现logout action
  - [ ] 3.1.1.4 实现refreshToken action
  - [ ] 3.1.1.5 实现switchOrganization action
  - [ ] 3.1.1.6 实现updateProfile action
  - [ ] 3.1.1.7 添加zustand persist中间件（存储token到localStorage）
- [ ] 3.1.2 编写authStore单元测试

### 3.2 API客户端
- [ ] 3.2.1 创建 `frontend/src/api/authApi.ts`
  - [ ] 3.2.1.1 实现login() API调用
  - [ ] 3.2.1.2 实现logout() API调用
  - [ ] 3.2.1.3 实现refreshToken() API调用
  - [ ] 3.2.1.4 实现changePassword() API调用
- [ ] 3.2.2 创建 `frontend/src/api/userApi.ts`
  - [ ] 3.2.2.1 实现用户CRUD API调用
  - [ ] 3.2.2.2 实现角色分配API调用
  - [ ] 3.2.2.3 实现组织切换API调用
- [ ] 3.2.3 创建 `frontend/src/api/roleApi.ts`
  - [ ] 3.2.3.1 实现角色CRUD API调用
  - [ ] 3.2.3.2 实现权限分配API调用
- [ ] 3.2.4 创建 `frontend/src/api/orgApi.ts`
  - [ ] 3.2.4.1 实现组织CRUD API调用
- [ ] 3.2.5 创建 `frontend/src/api/auditApi.ts`
  - [ ] 3.2.5.1 实现审计日志查询API调用
  - [ ] 3.2.5.2 实现审计日志导出API调用
- [ ] 3.2.6 修改 `frontend/src/core/http/interceptors/authInterceptor.ts`
  - [ ] 3.2.6.1 添加organization_id到请求头（从authStore获取）
  - [ ] 3.2.6.2 实现自动token刷新（401时调用refreshToken）

### 3.3 登录和注册页面
- [ ] 3.3.1 创建 `frontend/src/pages/auth/Login.tsx`
  - [ ] 3.3.1.1 实现登录表单（用户名、密码、组织选择）
  - [ ] 3.3.1.2 实现表单验证（必填、格式）
  - [ ] 3.3.1.3 实现登录逻辑（调用authApi.login）
  - [ ] 3.3.1.4 处理登录成功（存储token，重定向到首页）
  - [ ] 3.3.1.5 处理登录失败（显示错误消息）
  - [ ] 3.3.1.6 实现记住我功能（可选）
- [ ] 3.3.2 创建 `frontend/src/pages/auth/Register.tsx`
  - [ ] 3.3.2.1 实现注册表单（用户名、邮箱、密码、确认密码）
  - [ ] 3.3.2.2 实现表单验证（用户名唯一性、邮箱格式、密码复杂度）
  - [ ] 3.3.2.3 实现注册逻辑（调用authApi.register）
  - [ ] 3.3.2.4 处理注册成功（自动登录或跳转到登录页）
- [ ] 3.3.3 创建 `frontend/src/components/auth/LoginForm.tsx`
  - [ ] 3.3.3.1 实现表单布局和样式
  - [ ] 3.3.3.2 实现输入验证
  - [ ] 3.3.3.3 实现错误显示
  - [ ] 3.3.3.4 添加加载状态
- [ ] 3.3.4 创建 `frontend/src/components/auth/RegisterForm.tsx`
  - [ ] 3.3.4.1 实现表单布局和样式
  - [ ] 3.3.4.2 实现输入验证和密码强度指示
  - [ ] 3.3.4.3 添加加载状态

### 3.4 用户管理页面
- [ ] 3.4.1 创建 `frontend/src/pages/admin/UserManagement.tsx`
  - [ ] 3.4.1.1 实现用户列表（Table组件）
  - [ ] 3.4.1.2 实现分页和搜索
  - [ ] 3.4.1.3 实现创建用户按钮（打开UserForm对话框）
  - [ ] 3.4.1.4 实现编辑用户按钮
  - [ ] 3.4.1.5 实现删除用户按钮（带确认对话框）
  - [ ] 3.4.1.6 实现启用/禁用用户开关
- [ ] 3.4.2 创建 `frontend/src/components/auth/UserTable.tsx`
  - [ ] 3.4.2.1 实现表格组件
  - [ ] 3.4.2.2 实现列配置（用户名、邮箱、角色、状态、最后登录时间、操作）
  - [ ] 3.4.2.3 实现排序和过滤
  - [ ] 3.4.2.4 添加操作按钮（编辑、删除、启用/禁用）
- [ ] 3.4.3 创建 `frontend/src/components/auth/UserForm.tsx`
  - [ ] 3.4.3.1 实现用户创建/编辑表单
  - [ ] 3.4.3.2 实现字段（用户名、邮箱、全名、密码、角色选择、组织选择）
  - [ ] 3.4.3.3 实现表单验证
  - [ ] 3.4.3.4 实现角色选择器（支持多角色）
  - [ ] 3.4.3.5 实现密码复杂度验证

### 3.5 角色和权限管理页面
- [ ] 3.5.1 创建 `frontend/src/pages/admin/RoleManagement.tsx`
  - [ ] 3.5.1.1 实现角色列表（Table组件）
  - [ ] 3.5.1.2 实现创建角色按钮（打开RoleForm对话框）
  - [ ] 3.5.1.3 实现编辑角色按钮
  - [ ] 3.5.1.4 实现删除角色按钮（系统角色不可删除）
  - [ ] 3.5.1.5 实现权限分配界面（打开权限选择器）
- [ ] 3.5.2 创建 `frontend/src/pages/admin/PermissionManagement.tsx`
  - [ ] 3.5.2.1 实现权限列表（Table组件）
  - [ ] 3.5.2.2 实现权限分组（按资源）
  - [ ] 3.5.2.3 实现权限创建/编辑功能（预留，Phase 2）
- [ ] 3.5.3 创建 `frontend/src/components/auth/RoleForm.tsx`
  - [ ] 3.5.3.1 实现角色创建/编辑表单
  - [ ] 3.5.3.2 实现字段（名称、描述、权限选择器）
  - [ ] 3.5.3.3 实现权限选择器（按资源分组显示）
- [ ] 3.5.4 创建 `frontend/src/components/auth/PermissionSelector.tsx`
  - [ ] 3.5.4.1 实现权限树形选择器
  - [ ] 3.5.4.2 实现权限搜索
  - [ ] 3.5.4.3 实现全选/取消全选

### 3.6 组织管理页面
- [ ] 3.6.1 创建 `frontend/src/pages/admin/OrganizationManagement.tsx`
  - [ ] 3.6.1.1 实现组织列表（Table组件）
  - [ ] 3.6.1.2 实现创建组织按钮（打开OrgForm对话框）
  - [ ] 3.6.1.3 实现编辑组织按钮
  - [ ] 3.6.1.4 实现删除组织按钮（带确认对话框）
- [ ] 3.6.2 创建 `frontend/src/components/auth/OrgForm.tsx`
  - [ ] 3.6.2.1 实现组织创建/编辑表单
  - [ ] 3.6.2.2 实现字段（名称、slug、描述、logo上传）
- [ ] 3.6.3 创建 `frontend/src/components/auth/OrgSwitcher.tsx`
  - [ ] 3.6.3.1 实现组织切换器组件（显示在头部）
  - [ ] 3.6.3.2 显示当前组织和下拉列表
  - [ ] 3.6.3.3 实现切换组织逻辑
  - [ ] 3.6.3.4 实现切换后自动刷新数据

### 3.7 个人资料页面
- [ ] 3.7.1 创建 `frontend/src/pages/Profile.tsx`
  - [ ] 3.7.1.1 显示当前用户信息（头像、用户名、邮箱、全名、角色、组织）
  - [ ] 3.7.1.2 实现编辑个人资料表单
  - [ ] 3.7.1.3 实现修改密码功能
  - [ ] 3.7.1.4 实现用户设置（语言、主题等）
- [ ] 3.7.2 创建 `frontend/src/components/auth/ProfilePanel.tsx`
  - [ ] 3.7.2.1 实现个人资料显示面板
  - [ ] 3.7.2.2 实现头像上传组件
  - [ ] 3.7.2.3 实现表单验证

### 3.8 审计日志页面
- [ ] 3.8.1 创建 `frontend/src/pages/admin/AuditLogs.tsx`
  - [ ] 3.8.1.1 实现审计日志列表（Table组件）
  - [ ] 3.8.1.2 实现高级过滤（用户、操作、资源、时间范围）
  - [ ] 3.8.1.3 实现分页
  - [ ] 3.8.1.4 实现导出功能（CSV、Excel）
  - [ ] 3.8.1.5 实现日志详情查看（点击展开）
- [ ] 3.8.2 创建 `frontend/src/components/auth/AuditLogTable.tsx`
  - [ ] 3.8.2.1 实现表格组件
  - [ ] 3.8.2.2 实现列配置（时间、用户、操作、资源、状态、IP）
  - [ ] 3.8.2.3 实现操作标签着色（登录、创建、更新、删除）

### 3.9 路由守卫和认证组件
- [ ] 3.9.1 创建 `frontend/src/components/auth/AuthGuard.tsx`
  - [ ] 3.9.1.1 实现认证检查（未登录重定向到登录页）
  - [ ] 3.9.1.2 实现角色检查（requiredRoles参数）
  - [ ] 3.9.1.3 实现权限检查（requiredPermissions参数）
  - [ ] 3.9.1.4 实现组织检查（用户属于组织）
- [ ] 3.9.2 创建 `frontend/src/components/auth/PublicRoute.tsx`
  - [ ] 3.9.2.1 公开路由包装器（登录页、注册页）
- [ ] 3.9.3 修改 `frontend/src/router/index.ts`
  - [ ] 3.9.3.1 添加 /login 路由（公开）
  - [ ] 3.9.3.2 添加 /register 路由（公开）
  - [ ] 3.9.3.3 添加 /admin/* 路由（需要admin角色）
  - [ ] 3.9.3.4 添加 /profile 路由（需要认证）
  - [ ] 3.9.3.5 为所有现有路由添加AuthGuard包装
  - [ ] 3.9.3.6 实现路由加载时自动token刷新

### 3.10 前端集成测试
- [ ] 3.10.1 编写authStore单元测试
- [ ] 3.10.2 编写API客户端单元测试（mock authInterceptor）
- [ ] 3.10.3 编写登录页面组件测试（`frontend/src/pages/auth/__tests__/Login.test.tsx`）
- [ ] 3.10.4 编写用户管理页面测试（`frontend/src/pages/admin/__tests__/UserManagement.test.tsx`）
- [ ] 3.10.5 编写角色管理页面测试
- [ ] 3.10.6 编写组织管理页面测试
- [ ] 3.10.7 编写AuthGuard组件测试
- [ ] 3.10.8 编写集成测试（完整登录流程）
- [ ] 3.10.9 运行所有测试并确保覆盖率 > 85%

## Phase 4: 联调和部署 (Week 7-8)

### 4.1 端到端测试
- [ ] 4.1.1 创建E2E测试配置（`frontend/e2e/auth-flows.spec.ts`）
- [ ] 4.1.2 编写用户登录流程E2E测试
  - [ ] 4.1.2.1 测试登录成功
  - [ ] 4.1.2.2 测试登录失败（错误密码）
  - [ ] 4.1.2.3 测试账号锁定（5次失败）
  - [ ] 4.1.2.4 测试token自动刷新
  - [ ] 4.1.2.5 测试登出
- [ ] 4.1.3 编写用户管理流程E2E测试
  - [ ] 4.1.3.1 测试创建用户
  - [ ] 4.1.3.2 测试编辑用户
  - [ ] 4.1.3.3 测试删除用户
  - [ ] 4.1.3.4 测试分配角色
- [ ] 4.1.4 编写多租户流程E2E测试
  - [ ] 4.1.4.1 测试切换组织
  - [ ] 4.1.4.2 测试跨组织数据隔离
  - [ ] 4.1.4.3 测试无权限访问其他组织数据
- [ ] 4.1.5 运行所有E2E测试并修复问题

### 4.2 性能测试
- [ ] 4.2.1 创建性能测试脚本（`scripts/performance-test.py`）
- [ ] 4.2.2 测试登录性能（并发100用户登录）
  - [ ] 4.2.2.1 验证平均响应时间 < 500ms
  - [ ] 4.2.2.2 验证P99响应时间 < 1s
- [ ] 4.2.3 测试用户列表查询性能（1000用户）
  - [ ] 4.2.3.1 验证查询时间 < 200ms
  - [ ] 4.2.3.2 验证数据库索引生效
- [ ] 4.2.4 测试角色权限加载性能
  - [ ] 4.2.4.1 验证加载时间 < 100ms
- [ ] 4.2.5 测试多租户查询性能（带organization_id过滤）
  - [ ] 4.2.5.1 验证查询时间不显著增加
- [ ] 4.2.6 使用Profiling工具优化慢查询

### 4.3 安全审计
- [ ] 4.3.1 运行SQL注入测试（使用sqlmap或手动测试）
- [ ] 4.3.2 运行XSS测试（前端输入验证）
- [ ] 4.3.3 运行CSRF测试（确保token保护）
- [ ] 4.3.4 运行暴力破解测试（验证限流和锁定）
- [ ] 4.3.5 运行JWT token安全测试
  - [ ] 4.3.5.1 测试token过期
  - [ ] 4.3.5.2 测试token伪造
  - [ ] 4.3.5.3 测试token重放
- [ ] 4.3.6 运行跨租户访问测试
  - [ ] 4.3.6.1 测试无权限访问其他组织数据
  - [ ] 4.3.6.2 测试SQL参数污染
- [ ] 4.3.7 修复发现的安全问题

### 4.4 数据迁移
- [ ] 4.4.1 创建数据迁移脚本（`scripts/migrate-demo-users.py`）
- [ ] 4.4.2 导出现有demo users（admin, operator, viewer）
- [ ] 4.4.3 转换数据为新schema格式
- [ ] 4.4.4 导入到生产数据库
- [ ] 4.4.5 验证数据完整性
- [ ] 4.4.6 创建初始管理员账户（如果demo users不可用）

### 4.5 文档编写
- [ ] 4.5.1 编写API文档（Swagger UI自动生成）
  - [ ] 4.5.1.1 添加端点描述
  - [ ] 4.5.1.2 添加请求/响应示例
  - [ ] 4.5.1.3 添加认证说明
- [ ] 4.5.2 编写部署文档（`docs/deploy-user-management.md`）
  - [ ] 4.5.2.1 数据库配置说明
  - [ ] 4.5.2.2 user-management服务部署说明
  - [ ] 4.5.2.3 前端部署说明
  - [ ] 4.5.2.4 环境变量配置说明
- [ ] 4.5.3 编写用户管理使用文档（`docs/user-management-guide.md`）
  - [ ] 4.5.3.1 用户创建和管理指南
  - [ ] 4.5.3.2 角色和权限配置指南
  - [ ] 4.5.3.3 组织管理和切换指南
  - [ ] 4.5.3.4 审计日志查看和导出指南
- [ ] 4.5.4 编写故障排除文档（`docs/troubleshooting-auth.md`）

### 4.6 生产部署
- [ ] 4.6.1 配置生产数据库
  - [ ] 4.6.1.1 设置数据库连接字符串
  - [ ] 4.6.1.2 配置连接池
  - [ ] 4.6.1.3 配置数据库备份
- [ ] 4.6.2 部署user-management服务
  - [ ] 4.6.2.1 构建Docker镜像
  - [ ] 4.6.2.2 推送到Harbor registry
  - [ ] 4.6.2.3 更新Kubernetes部署配置
  - [ ] 4.6.2.4 部署到K8s集群
  - [ ] 4.6.2.5 配置负载均衡和服务发现
- [ ] 4.6.3 部署前端
  - [ ] 4.6.3.1 构建前端资源
  - [ ] 4.6.3.2 部署到静态服务器/CDN
  - [ ] 4.6.3.3 配置Nginx
- [ ] 4.6.4 验证部署
  - [ ] 4.6.4.1 执行smoke测试（登录、用户管理）
  - [ ] 4.6.4.2 检查服务健康状态
  - [ ] 4.6.4.3 验证数据库连接
  - [ ] 4.6.4.4 验证日志输出
- [ ] 4.6.5 配置监控和告警
  - [ ] 4.6.5.1 配置Prometheus metrics
  - [ ] 4.6.5.2 配置Grafana dashboard
  - [ ] 4.6.5.3 配置告警规则（错误率、响应时间）
- [ ] 4.6.6 执行灰度发布
  - [ ] 4.6.6.1 部署到staging环境
  - [ ] 4.6.6.2 10%流量切换到新版本
  - [ ] 4.6.6.3 监控错误率和性能
  - [ ] 4.6.6.4 逐步扩大灰度（50% → 100%）
  - [ ] 4.6.6.5 全量发布后监控24小时

### 4.7 回滚准备
- [ ] 4.7.1 创建回滚脚本（`scripts/rollback-user-mgmt.sh`）
- [ ] 4.7.2 备份生产数据库
- [ ] 4.7.3 记录当前服务版本
- [ ] 4.7.4 准备回滚步骤（数据库、服务、前端）
- [ ] 4.7.5 定义回滚触发条件（错误率 > 5%, 响应时间 > 2s）
