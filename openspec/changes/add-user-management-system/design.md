# Design Document: User Management and Authentication System

## Context

本设计文档详细说明了用户管理和登录系统的技术架构、数据模型、API设计和实现细节，以支持多租户用户管理和完整的认证授权体系。

## Architecture Overview

### System Components

```
┌─────────────────────────────────────────────────────────────────────┐
│                      Frontend (React)                          │
│  ┌──────────────┐  ┌──────────────┐  ┌──────────────┐ │
│  │ Login Page   │  │ User Mgmt UI │  │ Admin Panel  │ │
│  │ authStore    │  │              │  │              │ │
│  └──────────────┘  └──────────────┘  └──────────────┘ │
│         │                   │                   │          │
│         └───────────────────┼───────────────────┘          │
│                             │                             │
└─────────────────────────────┼─────────────────────────────────┘
                              │
                              ▼
┌─────────────────────────────────────────────────────────────────────┐
│                   API Gateway / Load Balancer               │
└─────────────────────────────────────────────────────────────────────┘
                              │
                    ┌─────────┼─────────┐
                    │         │         │
                    ▼         ▼         ▼
        ┌───────────────┐ ┌──────────────┐ ┌──────────────┐
        │ user-mgmt     │ │ GMCP         │ │ ISDP         │
        │ Service       │ │ Service      │ │ Service      │
        └───────────────┘ └──────────────┘ └──────────────┘
              │               │               │
              └───────────────┼───────────────┘
                              │
                              ▼
                  ┌───────────────────────┐
                  │ PostgreSQL +          │
                  │ TimescaleDB          │
                  │ (Multi-tenant DB)     │
                  └───────────────────────┘
```

### Key Decisions

#### 1. 独立微服务架构
**决策**：创建独立的 `user-management` 微服务

**理由**：
- 用户管理是独立业务域，边界清晰
- 便于独立扩展（认证频率高，需要独立扩容）
- 符合微服务架构原则（单一职责、松耦合）
- 其他服务通过REST API或gRPC调用，解耦

**权衡**：
- 增加服务间通信复杂度
- 需要额外的服务发现和负载均衡配置

**替代方案**：
- **共享模块**：代码在shared/，每个服务包含用户管理逻辑
  - 缺点：代码重复、难以维护、难以独立扩展
  - 优点：减少服务间通信

#### 2. Shared Database + Organization ID 隔离
**决策**：所有租户共享PostgreSQL数据库，通过organization_id隔离数据

**理由**：
- 简化运维（单一数据库实例，统一备份和监控）
- 适合中小规模租户（< 100个组织）
- 数据迁移和扩容更简单
- 成本更低（相比每租户独立数据库）

**权衡**：
- 数据库规模可能更大，需要更好的索引优化
- 单点故障风险（数据库故障影响所有租户）
- 需要严格的查询优化确保性能

**替代方案**：
- **每租户独立数据库**：
  - 优点：完全隔离，故障隔离，独立扩容
  - 缺点：运维复杂（100+数据库实例），资源浪费，备份困难
- **混合模式**（大租户独立DB，小租户共享）：
  - 优点：平衡成本和性能
  - 缺点：实现复杂度高

#### 3. RBAC + 组织隔离模型
**决策**：结合Role-Based Access Control (RBAC) 和组织数据隔离

**理由**：
- RBAC是成熟、易理解的权限模型
- 组织隔离满足多租户数据安全需求
- 灵活性：通过JSONB存储细粒度权限
- 符合企业级权限管理实践

**模型层次**：
```
Organization (组织)
    └── User (用户)
            └── Roles (角色)
                    └── Permissions (权限)
```

**权限粒度**：
- 资源：data, reports, users, roles, permissions, organizations, settings
- 操作：read, write, delete, export, import
- 组合：data:read, data:write, users:create, users:delete

**替代方案**：
- **ABAC (Attribute-Based Access Control)**：
  - 优点：更灵活，支持复杂规则
  - 缺点：实现复杂，性能开销大
- **ACL (Access Control List)**：
  - 优点：细粒度控制
  - 缺点：管理复杂，难以维护

#### 4. JWT + Refresh Token
**决策**：使用JWT access token（短期） + Refresh token（长期）

**理由**：
- 无状态，便于水平扩展（无需服务器会话存储）
- 前端已有authInterceptor基础设施
- 适合微服务架构（跨服务验证token）
- Refresh Token提供良好安全性（access token短期，减少泄露风险）

**Token设计**：
```json
{
  "sub": "uuid-of-user",           // 用户ID
  "username": "john.doe",
  "email": "john@example.com",
  "roles": ["admin", "operator"],
  "permissions": ["read:*", "write:*"],
  "organization_id": 123,          // 多租户组织ID
  "type": "access",               // token类型: access | refresh
  "exp": 1705488000,              // 过期时间
  "iat": 1705484400               // 签发时间
}
```

**Token过期时间**：
- Access Token：30分钟（平衡安全性和用户体验）
- Refresh Token：7天（减少频繁登录）

**替代方案**：
- **Session-based认证**：
  - 优点：服务器可控，可立即失效
  - 缺点：有状态，扩展困难，占用服务器内存
- **Only Access Token（无Refresh）**：
  - 优点：简单
  - 缺点：频繁登录，用户体验差

## Database Design

### Schema Overview

```sql
-- ==========================================
-- 组织/租户表
-- ==========================================
CREATE TABLE organizations (
    id SERIAL PRIMARY KEY,
    name VARCHAR(255) NOT NULL,
    slug VARCHAR(100) UNIQUE NOT NULL,  -- 用于子域名或路由（如 org1, org2）
    description TEXT,
    logo_url VARCHAR(500),
    settings JSONB DEFAULT '{}',  -- 组织级别的配置
    is_active BOOLEAN DEFAULT TRUE,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT NOW()
);

CREATE INDEX idx_organizations_slug ON organizations(slug);
CREATE INDEX idx_organizations_active ON organizations(is_active);

-- ==========================================
-- 用户表
-- ==========================================
CREATE TABLE users (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    username VARCHAR(100) NOT NULL,
    email VARCHAR(255) NOT NULL,
    full_name VARCHAR(255),
    phone VARCHAR(50),
    avatar_url VARCHAR(500),
    password_hash VARCHAR(255) NOT NULL,
    organization_id INTEGER NOT NULL REFERENCES organizations(id) ON DELETE CASCADE,
    is_active BOOLEAN DEFAULT TRUE,
    is_locked BOOLEAN DEFAULT FALSE,  -- 防暴力破解
    failed_login_attempts INTEGER DEFAULT 0,
    last_login_at TIMESTAMP WITH TIME ZONE,
    settings JSONB DEFAULT '{}',  -- 用户级别的配置（如语言、主题）
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT NOW()
);

CREATE UNIQUE INDEX idx_users_username ON users(username);
CREATE UNIQUE INDEX idx_users_email ON users(email);
CREATE INDEX idx_users_organization ON users(organization_id);
CREATE INDEX idx_users_active ON users(organization_id, is_active);

-- ==========================================
-- 角色表
-- ==========================================
CREATE TABLE roles (
    id SERIAL PRIMARY KEY,
    name VARCHAR(100) NOT NULL,
    slug VARCHAR(100) NOT NULL,  -- 如 'admin', 'operator', 'viewer'
    description TEXT,
    organization_id INTEGER NOT NULL REFERENCES organizations(id) ON DELETE CASCADE,
    is_system BOOLEAN DEFAULT FALSE,  -- 系统角色不可删除
    is_default BOOLEAN DEFAULT FALSE,  -- 新用户默认角色
    permissions JSONB DEFAULT '{}',  -- 权限列表（JSON数组）
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    CONSTRAINT roles_slug_org_unique UNIQUE (slug, organization_id)
);

CREATE INDEX idx_roles_organization ON roles(organization_id);
CREATE INDEX idx_roles_slug ON roles(slug);

-- ==========================================
-- 权限表（权限定义表）
-- ==========================================
CREATE TABLE permissions (
    id SERIAL PRIMARY KEY,
    resource VARCHAR(100) NOT NULL,  -- 如 'data', 'reports', 'users'
    action VARCHAR(100) NOT NULL,    -- 如 'read', 'write', 'delete'
    description TEXT,
    is_system BOOLEAN DEFAULT FALSE   -- 系统权限不可删除
);

CREATE UNIQUE INDEX idx_permissions_resource_action ON permissions(resource, action);

-- ==========================================
-- 角色-权限关联表
-- ==========================================
CREATE TABLE role_permissions (
    role_id INTEGER NOT NULL REFERENCES roles(id) ON DELETE CASCADE,
    permission_id INTEGER NOT NULL REFERENCES permissions(id) ON DELETE CASCADE,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    PRIMARY KEY (role_id, permission_id)
);

-- ==========================================
-- 用户-角色关联表（支持多角色）
-- ==========================================
CREATE TABLE user_roles (
    user_id UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    role_id INTEGER NOT NULL REFERENCES roles(id) ON DELETE CASCADE,
    organization_id INTEGER NOT NULL REFERENCES organizations(id) ON DELETE CASCADE,
    assigned_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    assigned_by UUID REFERENCES users(id),  -- 谁分配的角色
    PRIMARY KEY (user_id, role_id, organization_id)
);

CREATE INDEX idx_user_roles_user ON user_roles(user_id);
CREATE INDEX idx_user_roles_org ON user_roles(organization_id);

-- ==========================================
-- 审计日志表
-- ==========================================
CREATE TABLE audit_logs (
    id SERIAL PRIMARY KEY,
    user_id UUID REFERENCES users(id) ON DELETE SET NULL,
    organization_id INTEGER NOT NULL REFERENCES organizations(id) ON DELETE SET NULL,
    action VARCHAR(100) NOT NULL,  -- 如 'login', 'create_user', 'delete_user', 'update_role'
    resource_type VARCHAR(100),  -- 如 'user', 'role', 'permission', 'organization'
    resource_id VARCHAR(255),  -- 资源ID
    old_values JSONB,  -- 操作前的值（用于追踪变更）
    new_values JSONB,  -- 操作后的值
    ip_address INET,
    user_agent TEXT,
    status VARCHAR(50),  -- 'success', 'failure', 'pending'
    error_message TEXT,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW()
);

CREATE INDEX idx_audit_logs_user ON audit_logs(user_id);
CREATE INDEX idx_audit_logs_org ON audit_logs(organization_id);
CREATE INDEX idx_audit_logs_action ON audit_logs(action);
CREATE INDEX idx_audit_logs_created ON audit_logs(created_at DESC);
CREATE INDEX idx_audit_logs_resource ON audit_logs(resource_type, resource_id);

-- ==========================================
-- 密码重置令牌表（预留，Phase 2）
-- ==========================================
CREATE TABLE password_reset_tokens (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    token VARCHAR(255) UNIQUE NOT NULL,
    expires_at TIMESTAMP WITH TIME ZONE NOT NULL,
    used_at TIMESTAMP WITH TIME ZONE,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW()
);

CREATE INDEX idx_password_reset_tokens_user ON password_reset_tokens(user_id);
CREATE INDEX idx_password_reset_tokens_token ON password_reset_tokens(token);
```

### Multi-Tenant Data Isolation

**现有表添加organization_id**：
```sql
-- 示例：为业务表添加组织ID
ALTER TABLE time_series_data ADD COLUMN organization_id INTEGER REFERENCES organizations(id);
ALTER TABLE knowledge_entities ADD COLUMN organization_id INTEGER REFERENCES organizations(id);
ALTER TABLE tickets ADD COLUMN organization_id INTEGER REFERENCES organizations(id);
```

**查询模式**：
```sql
-- 自动组织过滤
SELECT * FROM time_series_data
WHERE organization_id = ?  -- 从JWT token中提取
  AND timestamp >= ?
  AND timestamp < ?
ORDER BY timestamp DESC
LIMIT 100;
```

## API Design

### Authentication APIs

```typescript
// 登录
POST /api/v1/auth/login
Request:
{
  "username": "john.doe",
  "password": "SecurePassword123!",
  "organization_slug": "company1"  // 可选，如果用户属于多个组织
}
Response:
{
  "access_token": "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9...",
  "refresh_token": "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9...",
  "token_type": "bearer",
  "expires_in": 1800,  // seconds
  "user": {
    "id": "uuid-123",
    "username": "john.doe",
    "email": "john@example.com",
    "full_name": "John Doe",
    "roles": ["admin", "operator"],
    "permissions": ["read:*", "write:*"],
    "current_organization": {
      "id": 123,
      "name": "Company 1",
      "slug": "company1"
    },
    "organizations": [  // 用户所属的所有组织
      { "id": 123, "name": "Company 1", "slug": "company1" },
      { "id": 456, "name": "Company 2", "slug": "company2" }
    ]
  }
}

// 登出
POST /api/v1/auth/logout
Headers: Authorization: Bearer {access_token}
Response:
{
  "message": "Logged out successfully"
}

// 刷新Token
POST /api/v1/auth/refresh
Request:
{
  "refresh_token": "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9..."
}
Response:
{
  "access_token": "new-access-token...",
  "refresh_token": "new-refresh-token...",
  "token_type": "bearer",
  "expires_in": 1800
}

// 修改密码
POST /api/v1/auth/change-password
Headers: Authorization: Bearer {access_token}
Request:
{
  "old_password": "OldPassword123!",
  "new_password": "NewSecurePassword456!"
}
Response:
{
  "message": "Password changed successfully"
}
```

### User Management APIs

```typescript
// 获取用户列表（分页）
GET /api/v1/users?page=1&size=20&search=john&organization_id=123
Headers: Authorization: Bearer {access_token}
Response:
{
  "items": [
    {
      "id": "uuid-123",
      "username": "john.doe",
      "email": "john@example.com",
      "full_name": "John Doe",
      "avatar_url": "https://...",
      "is_active": true,
      "roles": ["admin"],
      "created_at": "2024-01-01T00:00:00Z",
      "last_login_at": "2024-01-17T10:30:00Z"
    }
  ],
  "total": 150,
  "page": 1,
  "size": 20,
  "total_pages": 8
}

// 创建用户
POST /api/v1/users
Headers: Authorization: Bearer {access_token}
Request:
{
  "username": "newuser",
  "email": "newuser@example.com",
  "full_name": "New User",
  "password": "SecurePassword123!",
  "organization_id": 123,
  "role_ids": [2]  // 分配角色
}
Response:
{
  "id": "uuid-456",
  "username": "newuser",
  "email": "newuser@example.com",
  "full_name": "New User",
  "roles": ["operator"],
  "created_at": "2024-01-17T12:00:00Z"
}

// 更新用户
PUT /api/v1/users/{user_id}
Headers: Authorization: Bearer {access_token}
Request:
{
  "email": "updated@example.com",
  "full_name": "Updated Name",
  "role_ids": [1, 2]  // 更新角色
}
Response:
{
  "id": "uuid-456",
  "email": "updated@example.com",
  "full_name": "Updated Name",
  "roles": ["admin", "operator"],
  "updated_at": "2024-01-17T12:30:00Z"
}

// 激活/禁用用户
PATCH /api/v1/users/{user_id}
Headers: Authorization: Bearer {access_token}
Request:
{
  "is_active": false
}
Response:
{
  "message": "User deactivated successfully"
}

// 删除用户
DELETE /api/v1/users/{user_id}
Headers: Authorization: Bearer {access_token}
Response:
{
  "message": "User deleted successfully"
}
```

### Role & Permission Management APIs

```typescript
// 获取角色列表
GET /api/v1/roles?organization_id=123
Headers: Authorization: Bearer {access_token}
Response:
{
  "items": [
    {
      "id": 1,
      "name": "Administrator",
      "slug": "admin",
      "description": "Full system access",
      "is_system": true,
      "is_default": false,
      "permissions": ["read:*", "write:*", "delete:*"],
      "user_count": 5
    }
  ]
}

// 创建角色
POST /api/v1/roles
Request:
{
  "name": "Custom Role",
  "slug": "custom-role",
  "description": "Limited data access",
  "organization_id": 123,
  "permissions": ["read:data", "write:data"]
}
Response:
{
  "id": 4,
  "name": "Custom Role",
  "slug": "custom-role",
  "created_at": "2024-01-17T12:00:00Z"
}

// 分配权限到角色
POST /api/v1/roles/{role_id}/permissions
Request:
{
  "permission_ids": [1, 2, 3, 4]
}
Response:
{
  "message": "Permissions assigned successfully"
}

// 获取权限列表
GET /api/v1/permissions
Response:
{
  "items": [
    { "id": 1, "resource": "data", "action": "read", "description": "Read data" },
    { "id": 2, "resource": "data", "action": "write", "description": "Write data" },
    { "id": 3, "resource": "data", "action": "delete", "description": "Delete data" },
    { "id": 4, "resource": "users", "action": "read", "description": "Read users" },
    { "id": 5, "resource": "users", "action": "create", "description": "Create users" },
    { "id": 6, "resource": "users", "action": "update", "description": "Update users" },
    { "id": 7, "resource": "users", "action": "delete", "description": "Delete users" },
    { "id": 8, "resource": "roles", "action": "read", "description": "Read roles" },
    { "id": 9, "resource": "roles", "action": "create", "description": "Create roles" },
    { "id": 10, "resource": "reports", "action": "read", "description": "Read reports" },
    { "id": 11, "resource": "reports", "action": "export", "description": "Export reports" }
  ]
}
```

### Organization Management APIs

```typescript
// 获取组织列表
GET /api/v1/organizations
Headers: Authorization: Bearer {access_token}
Response:
{
  "items": [
    {
      "id": 123,
      "name": "Company 1",
      "slug": "company1",
      "description": "Main organization",
      "is_active": true,
      "user_count": 25,
      "created_at": "2024-01-01T00:00:00Z"
    }
  ]
}

// 创建组织
POST /api/v1/organizations
Headers: Authorization: Bearer {access_token}
Request:
{
  "name": "New Organization",
  "slug": "new-org",
  "description": "New organization description"
}
Response:
{
  "id": 456,
  "name": "New Organization",
  "slug": "new-org",
  "created_at": "2024-01-17T12:00:00Z"
}

// 更新组织
PUT /api/v1/organizations/{org_id}
Request:
{
  "name": "Updated Name",
  "description": "Updated description"
}
Response:
{
  "id": 456,
  "name": "Updated Name",
  "updated_at": "2024-01-17T12:30:00Z"
}
```

### Audit Log APIs

```typescript
// 获取审计日志（分页、过滤）
GET /api/v1/audit/logs?page=1&size=20&user_id=uuid-123&action=login&start_date=2024-01-01&end_date=2024-01-31
Headers: Authorization: Bearer {access_token}
Response:
{
  "items": [
    {
      "id": 1,
      "user_id": "uuid-123",
      "user_name": "john.doe",
      "organization_id": 123,
      "organization_name": "Company 1",
      "action": "login",
      "resource_type": null,
      "resource_id": null,
      "ip_address": "192.168.1.100",
      "user_agent": "Mozilla/5.0...",
      "status": "success",
      "created_at": "2024-01-17T10:30:00Z"
    },
    {
      "id": 2,
      "user_id": "uuid-123",
      "user_name": "john.doe",
      "organization_id": 123,
      "organization_name": "Company 1",
      "action": "create_user",
      "resource_type": "user",
      "resource_id": "uuid-456",
      "old_values": null,
      "new_values": {
        "username": "newuser",
        "email": "newuser@example.com"
      },
      "ip_address": "192.168.1.100",
      "status": "success",
      "created_at": "2024-01-17T11:00:00Z"
    }
  ],
  "total": 1250,
  "page": 1,
  "size": 20,
  "total_pages": 63
}
```

## Security Considerations

### Authentication Security

**密码安全**：
- 加密算法：bcrypt (cost >= 12)
- 密码复杂度要求：
  - 最小长度：8字符
  - 包含大小写字母、数字、特殊字符
- 密码历史：不允许重复最近5个密码
- 密码过期：90天后强制修改

**Token安全**：
- Access Token过期：30分钟
- Refresh Token过期：7天
- Token签名：HS256 (HMAC SHA-256)
- 密钥长度：>= 32字节
- Token轮换：每次刷新生成新refresh token

**防暴力破解**：
- 登录限流：5次/分钟/IP
- 账户锁定：5次失败后锁定30分钟
- IP黑名单：暴力破解IP永久封禁

### Authorization Security

**权限检查**：
- 每次API调用检查token有效性
- 检查用户是否属于当前组织
- 检查用户角色和权限
- 敏感操作需要二次确认（如删除用户）

**多租户数据隔离**：
- 所有查询强制添加organization_id过滤
- 禁止跨组织数据访问
- 组织切换后重新加载所有数据

### Audit & Logging

**审计日志**：
- 记录所有敏感操作：
  - 登录/登出
  - 用户CRUD
  - 角色CRUD
  - 权限变更
  - 组织CRUD
  - 数据导出
- 记录内容：
  - 操作用户
  - 操作类型
  - 资源类型和ID
  - 操作前后值（用于追踪变更）
  - IP地址和User-Agent
  - 操作状态（成功/失败）
  - 时间戳
- 日志保留：90天
- 日志归档：超过90天的日志归档到冷存储

## Performance Optimization

### Database Optimization

**索引策略**：
```sql
-- 用户查询优化
CREATE INDEX idx_users_username_org ON users(organization_id, username);
CREATE INDEX idx_users_email_org ON users(organization_id, email);

-- 角色查询优化
CREATE INDEX idx_roles_slug_org ON roles(organization_id, slug);

-- 审计日志查询优化
CREATE INDEX idx_audit_logs_user_created ON audit_logs(user_id, created_at DESC);
CREATE INDEX idx_audit_logs_org_action ON audit_logs(organization_id, action, created_at DESC);

-- 多租户数据查询优化
CREATE INDEX idx_data_org_time ON business_table(organization_id, timestamp DESC);
```

**连接池配置**：
- 最小连接：5
- 最大连接：20
- 连接超时：30秒
- 查询超时：10秒

**查询优化**：
- 使用EXPLAIN ANALYZE分析慢查询
- 避免N+1查询，使用JOIN
- 使用分页限制返回数据量
- 使用物化视图缓存复杂查询结果

### Caching Strategy

**Token缓存**：
- 缓存已验证的token（Redis）
- 缓存时间：30分钟
- 减少数据库查询

**权限缓存**：
- 缓存用户权限（Redis）
- 缓存时间：10分钟
- 组织切换时清除缓存

**组织信息缓存**：
- 缓存组织列表（Redis）
- 缓存时间：1小时
- 组织变更时清除缓存

### API Rate Limiting

**限流策略**：
- 认证API：100请求/分钟/IP
- 用户管理API：500请求/分钟/用户
- 数据查询API：1000请求/分钟/组织
- 超限返回429 Too Many Requests

## Migration Strategy

### Phase 1: Database Migration (Week 1)

**步骤**：
1. 备份现有数据库
2. 创建迁移脚本

### Phase 2: Service Migration (Week 2-3)

### Phase 3: Frontend Migration (Week 4-5)

### Enterprise SSO Strategy (Phase 2+ Optional)

## Data Migration Strategy

**Decision**: 使用分阶段迁移策略（推荐）

**Rationale**: 更简单可控，回滚风险低，适合多租户首次引入

**Phase 1: Add Fields (Day 1-3)**
- 为所有业务表添加 `organization_id` 字段
- 设置默认值（NULL或创建一个默认组织）
- 创建数据库迁移脚本

**Phase 2: Data Mapping (Day 4-7)**
- **For New Systems**: 设置 `organization_id = NULL` (所有数据属于"默认组织")
- **For Upgrades**: 创建"默认组织"，将所有现有数据关联到它

**Phase 3: Verification & Rollback (Day 8)**
- 数据验证和完整性检查
- 回滚脚本

**Default Organization Creation**:
```sql
-- 在数据库迁移脚本中创建默认组织
INSERT INTO organizations (name, slug, description, is_active) 
VALUES ('Default Organization', 'default', 'Default organization for migrated data', TRUE);
```

**Data Mapping (For Upgrades)**:
```sql
-- 将所有现有数据关联到默认组织
UPDATE users SET organization_id = (SELECT id FROM organizations WHERE slug = 'default') WHERE organization_id IS NULL;
UPDATE time_series_data SET organization_id = (SELECT id FROM organizations WHERE slug = 'default') WHERE organization_id IS NULL;
-- ... 对所有其他业务表
```

**Rollback Triggers**:
- 迁移脚本执行失败
- 数据验证失败（约束冲突、数据不一致）
- 性能测试不达标（查询时间增加>50%）
- 用户反馈严重问题

**Rollback Steps**:
```bash
# scripts/rollback-org-migration.sh

# 方式1：从备份恢复（如果有）
psql -h localhost -U user -d grid_autopilot < backup_before_migration.sql

# 方式2：回滚迁移（如果无备份）
alembic downgrade base

# 方式3：删除新添加的organization_id字段（DROP COLUMN）
```

**Backup Strategy**:
```
迁移前:
1. 完整数据库备份（pg_dump）
  2. 导出关键表数据（CSV格式）
  3. 备份配置文件

迁移中:
1. 持续备份（WAL归档，更快速）
  2. 在新表创建时立即备份旧表
  3. 记录当前服务版本

迁移后:
1. 保留备份至少30天
  2. 验证备份可恢复
  3. 记录当前服务版本
```

**Verification**:
```bash
# 验证数据完整性
psql -h localhost -U user -d grid_autopilot -c "SELECT COUNT(*) FROM organizations;"
psql -h localhost -U user -d grid_autopilot -c "SELECT COUNT(*) FROM users WHERE organization_id IS NULL;"
```

## Enterprise SSO Strategy (Phase 2+ Optional)
   ```bash
   alembic revision --autogenerate -m "add user management tables"
   ```
3. 审查生成的迁移脚本
4. 在测试环境执行迁移
5. 验证数据完整性
6. 回滚测试

### Phase 2: Service Migration (Week 2-3)

**步骤**：
1. 部署user-management服务（独立端口）
2. 配置服务发现和负载均衡
3. 修改GMCP、ISDP、FCDS添加认证中间件
4. 灰度发布（10%流量）
5. 监控错误率和性能
6. 逐步扩大灰度（50% → 100%）

### Phase 3: Frontend Migration (Week 4-5)

**步骤**：
1. 部署前端v2（包含登录页）
2. 保留前端v1运行（兼容模式）
3. 引导用户登录（首次）
4. 验证认证流程
5. 下线前端v1

### Phase 4: Rollback Plan

**触发条件**：
- 错误率 > 5%
- API响应时间 > 2秒
- 数据库性能下降 > 50%

**回滚步骤**：
1. 立即切换流量回前端v1
2. 暂停user-management服务
3. 恢复数据库到迁移前状态
4. 分析失败原因
5. 修复问题后重新灰度
