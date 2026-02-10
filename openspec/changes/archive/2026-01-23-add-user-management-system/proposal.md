# Change: Add User Management and Authentication System

## Why
当前系统虽然拥有完整的JWT认证框架（shared/auth/），但用户数据存储在内存中（仅供demo使用），缺少：
1. **数据库持久化**：无法在生产环境真实存储用户数据
2. **前端登录界面**：用户无法进行身份验证，系统完全开放访问
3. **用户管理UI**：管理员无法创建、编辑、删除用户
4. **多租户支持**：无法支持多个独立组织的数据隔离
5. **角色权限管理界面**：权限配置硬编码在代码中，无法动态调整

这些限制导致系统无法在实际生产环境中使用，也无法满足企业级用户管理需求。随着业务发展，需要支持多个独立组织（如不同变电站、区域公司），每个组织有自己的用户、角色和权限。

## What Changes

### Phase 1: MVP - 核心用户管理（4-6周）

#### 1.1 数据库层
- 设计并实现用户、角色、权限、组织（多租户）表结构
- 创建Alembic数据库迁移脚本
- 添加索引优化查询性能
- 实现数据库Repository层（UserRepository, RoleRepository, OrganizationRepository）

#### 1.2 后端服务
- **新增独立微服务**：`services/user_management/`
  - 用户CRUD API（创建、查询、更新、删除、启用/禁用）
  - 角色管理API（创建、编辑、删除、分配权限）
  - 权限管理API（定义权限列表、查询）
  - 组织管理API（创建、编辑、删除、切换组织）
  - 认证API（登录、登出、修改密码、刷新token）
  - 多租户支持（基于组织的数据隔离）
  - 审计日志API（记录所有敏感操作）
- **增强共享模块**：
  - 修改 `shared/auth/jwt_auth.py`：在token中添加 `organization_id` claim
  - 修改 `shared/auth/fastapi_auth.py`：集成数据库用户验证，替换内存用户存储
- **其他服务集成**：
  - 为GMCP、ISDP、FCDS服务添加认证中间件
  - 从JWT中提取organization_id，实现多租户数据隔离

#### 1.3 前端UI
- **新增Store**：`frontend/src/stores/authStore.ts`
  - 认证状态管理（isAuthenticated, token, user, permissions）
  - 组织状态管理（currentOrganization, organizations）
  - Actions：login, logout, refreshToken, switchOrganization
- **新增页面**：
  - 登录/注册页面（`pages/auth/Login.tsx`, `pages/auth/Register.tsx`）
  - 用户管理界面（`pages/admin/UserManagement.tsx`）
  - 角色管理界面（`pages/admin/RoleManagement.tsx`）
  - 权限管理界面（`pages/admin/PermissionManagement.tsx`）
  - 组织管理界面（`pages/admin/OrganizationManagement.tsx`）
  - 个人资料页面（`pages/Profile.tsx`）
  - 审计日志页面（`pages/admin/AuditLogs.tsx`）
- **新增组件**：
  - LoginForm, RegisterForm, UserTable, UserForm, RoleForm, PermissionSelector, OrgForm, ProfilePanel, AuthGuard
- **路由配置**：
  - 添加认证路由守卫
  - 未登录用户重定向到登录页
  - 根据角色保护路由（如/admin/* 仅admin角色）

### Phase 2: 企业级增强（后续迭代，6-8周）

#### 2.1 高级审计
- 用户操作详细追踪
- 敏感操作二次确认（删除用户、修改角色等）
- 导出审计日志（CSV、Excel）
- 审计日志高级搜索（按时间、用户、操作、资源过滤）

#### 2.2 用户活动统计
- 用户登录频率统计
- 功能使用热力图
- 活跃用户分析
- 用户生命周期管理（活跃、休眠、停用）

#### 2.3 批量操作
- 批量导入用户（CSV、Excel）
- 批量导出用户
- 批量角色分配
- 批量组织迁移

#### 2.4 用户组管理
- 用户组创建和管理
- 批量权限分配（通过组）
- 组继承和嵌套

### Non-Goals（不包含）
- 第三方登录（SSO、OAuth、SAML、LDAP）
- 多因素认证（MFA）
- 用户自助密码重置（需要邮件服务）
- 社交登录（微信、钉钉等）

## Impact

### Affected Specs
- **新增** `user-management` 规范 - 用户、角色、权限、组织管理
- **修改** `frontend-pages` 规范 - 添加登录和用户管理页面
- **修改** `authentication` 规范（如果存在） - 增强多租户支持

### Affected Code

**后端 (Python)**:
- `shared/auth/jwt_auth.py` - 修改以支持多租户（添加organization_id claim）
- `shared/auth/fastapi_auth.py` - 修改以集成数据库用户验证
- `shared/models/` - 新增用户、角色、权限、组织模型
- `shared/db/` - 新增数据库迁移和Repository基类
- `services/user_management/` - **新增**完整的用户管理微服务
- `services/gmcp/main.py` - 添加认证中间件
- `services/isdp/main.py` - 添加认证中间件
- `services/fcds/main.py` - 添加认证中间件

**前端 (TypeScript/React)**:
- `frontend/src/stores/authStore.ts` - **新增**认证状态管理
- `frontend/src/stores/appStore.ts` - 修改以集成认证状态
- `frontend/src/pages/auth/` - **新增**登录、注册页面
- `frontend/src/pages/admin/` - **新增**用户、角色、权限、组织管理页面
- `frontend/src/pages/Profile.tsx` - **新增**个人资料页面
- `frontend/src/components/auth/` - **新增**认证相关组件
- `frontend/src/api/` - **新增**authApi.ts, userApi.ts, roleApi.ts等
- `frontend/src/router/` - 修改路由配置，添加认证路由守卫
- `frontend/src/core/http/` - 修改authInterceptor以支持多租户（添加organization_id header）

**数据库**:
- 新增表：organizations, users, roles, permissions, role_permissions, user_roles, audit_logs
- 修改表：为现有业务表添加 organization_id 字段（多租户数据隔离）

### Architecture Impact

**微服务架构调整**：
```
新增：services/user_management/ (独立微服务)
职责：用户、角色、权限、组织、审计日志管理
通信：REST API (内部服务) + gRPC (未来扩展）

共享：shared/auth/ (增强)
职责：JWT token生成/验证，认证中间件
变更：支持多租户，集成数据库验证

集成：其他服务（GMCP、ISDP、FCDS）
变更：添加认证中间件，从JWT提取organization_id实现数据隔离
```

**认证流程**：
```
用户 → 前端登录页 → POST /api/v1/auth/login (user-management)
  → 返回JWT token (包含 user_id, username, roles, permissions, organization_id)
  → 前端存储token到localStorage和authStore
  → 后续API请求携带token
  → 各服务验证token并从数据库获取用户信息
  → 所有数据查询自动添加 WHERE organization_id = ? (多租户隔离)
```

**多租户数据隔离策略**：
- **数据库层面**：所有业务表添加 `organization_id` 字段
- **应用层面**：Repository自动添加组织过滤条件
- **API层面**：从JWT提取organization_id并传递给Repository
- **切换组织**：用户在前端切换组织 → 更新authStore.currentOrganization → 重新加载数据

### Breaking Changes

**潜在影响**：
- 现有的内存demo用户（admin, operator, viewer）将被替换为数据库用户
- 前端首次部署后必须实现认证流程（所有页面需要登录）
- 现有公开API将需要添加认证（除非明确标记为公开）
- 数据库需要执行迁移脚本（创建新表）

### Migration Plan

**Phase 1: 数据迁移**
1. 导出现有demo users到临时文件
2. 创建数据库迁移脚本（创建新表）
3. 执行迁移：`alembic upgrade head`
4. 导入demo users到数据库（作为初始数据）
5. 验证数据完整性

**Phase 2: 服务迁移**
1. 新增user-management服务，部署到独立端口
2. 修改shared/auth集成数据库验证
3. 为GMCP、ISDP、FCDS服务添加认证中间件
4. 逐步启用各服务的认证（可配置开关）

**Phase 3: 前端迁移**
1. 实现登录页和authStore
2. 实现路由守卫
3. 部署新前端版本
4. 引导用户首次登录

**Phase 4: 回滚方案**
- 保留原有的内存用户代码作为fallback（配置开关）
- 数据库迁移前备份现有数据
- 提供回滚脚本
- 灰度发布策略（先小范围测试）

## Success Metrics

### 技术指标
- **性能**：
  - 登录响应时间 < 500ms
  - 用户列表查询（1000用户）< 200ms
  - 角色权限加载 < 100ms
  - 支持并发登录 100+ 用户/秒
  - 数据库查询优化（索引覆盖率 > 90%）
- **质量**：
  - 后端API测试覆盖率 > 90%
  - 前端组件测试覆盖率 > 85%
  - E2E测试覆盖关键流程 100%
  - 代码重复率 < 5%

### 功能指标
- **多租户**：
  - 支持多组织租户（初始支持10+组织）
  - 组织切换响应时间 < 1s
  - 数据隔离正确率 100%（无跨组织数据泄漏）
- **用户管理**：
  - 支持灵活的角色权限配置（细粒度到资源+操作）
  - 完整的审计日志记录（敏感操作100%记录）
  - 用户CRUD操作成功率 > 99%
- **用户体验**：
  - 登录成功率 > 95%
  - 用户管理界面友好度 > 4.5/5
  - 权限配置直观易懂

### 安全指标
- **认证安全**：
  - 密码复杂度验证（长度、字符类型）
  - 密码加密强度（bcrypt，cost >= 12）
  - JWT token安全签名（HS256，密钥长度 >= 32字节）
  - Token过期时间 <= 30分钟
  - Refresh Token过期时间 <= 7天
- **访问控制**：
  - 所有API受认证保护（除公开端点）
  - 敏感操作审计率 100%
  - 防暴力破解（登录限流：5次/分钟）
  - 跨组织访问检查（禁止无权限访问其他组织数据）
- **审计安全**：
  - 审计日志不可篡改（写入后只读）
  - 敏感操作二次确认
  - 日志保留时间 >= 90天
