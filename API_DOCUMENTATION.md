# Grid AutoPilot - API 文档

完整的用户管理系统 API 接口文档。

## 目录

- [基本信息](#基本信息)
- [认证](#认证)
- [用户管理](#用户管理)
- [角色管理](#角色管理)
- [权限管理](#权限管理)
- [组织管理](#组织管理)
- [审计日志](#审计日志)
- [错误代码](#错误代码)

## 基本信息

### Base URL

- **开发环境**: `http://localhost:8000/api/v1`
- **生产环境**: `https://api.gridautopilot.example.com/api/v1`

### 请求格式

- **Content-Type**: `application/json`
- **字符编码**: UTF-8

### 认证方式

使用 JWT Bearer Token:

```
Authorization: Bearer <access_token>
```

### 通用响应格式

#### 成功响应
```json
{
  "data": {},
  "message": "Success",
  "timestamp": "2025-01-17T10:00:00Z"
}
```

#### 错误响应
```json
{
  "detail": "Error message",
  "error_code": "ERROR_CODE",
  "timestamp": "2025-01-17T10:00:00Z"
}
```

## 认证

### 登录

**POST** `/auth/login`

用户登录并获取访问令牌。

#### 请求体

```json
{
  "username": "string",
  "password": "string",
  "remember_me": false
}
```

#### 响应

```json
{
  "access_token": "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9...",
  "refresh_token": "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9...",
  "token_type": "bearer",
  "expires_in": 1800,
  "user": {
    "id": "uuid",
    "username": "string",
    "email": "string",
    "full_name": "string",
    "organization_id": "uuid"
  }
}
```

#### 示例

```bash
curl -X POST http://localhost:8000/api/v1/auth/login \
  -H "Content-Type: application/json" \
  -d '{
    "username": "admin",
    "password": "Admin123!"
  }'
```

### 刷新令牌

**POST** `/auth/refresh`

使用刷新令牌获取新的访问令牌。

#### 请求体

```json
{
  "refresh_token": "string"
}
```

#### 响应

```json
{
  "access_token": "string",
  "refresh_token": "string",
  "token_type": "bearer",
  "expires_in": 1800
}
```

### 登出

**POST** `/auth/logout`

注销当前会话。

#### Headers

```
Authorization: Bearer <access_token>
```

#### 响应

```json
{
  "message": "Successfully logged out"
}
```

### 请求密码重置

**POST** `/auth/request-password-reset`

请求密码重置链接。

#### 请求体

```json
{
  "email": "user@example.com"
}
```

#### 响应

```json
{
  "message": "Password reset email sent"
}
```

## 用户管理

### 获取用户列表

**GET** `/users`

获取用户列表（分页）。

#### 查询参数

- `page` (integer): 页码，默认 1
- `page_size` (integer): 每页数量，默认 20
- `search` (string): 搜索关键词（用户名、邮箱、姓名）
- `organization_id` (uuid): 组织ID过滤
- `is_active` (boolean): 激活状态过滤
- `sort_by` (string): 排序字段，默认 created_at
- `sort_order` (string): 排序方向，asc/desc

#### 响应

```json
{
  "items": [
    {
      "id": "uuid",
      "username": "string",
      "email": "string",
      "full_name": "string",
      "organization_id": "uuid",
      "organization_name": "string",
      "is_active": true,
      "is_locked": false,
      "last_login": "2025-01-17T10:00:00Z",
      "created_at": "2025-01-17T10:00:00Z"
    }
  ],
  "total": 100,
  "page": 1,
  "page_size": 20,
  "total_pages": 5
}
```

#### 示例

```bash
curl -X GET 'http://localhost:8000/api/v1/users?page=1&page_size=20&search=admin' \
  -H "Authorization: Bearer <access_token>"
```

### 创建用户

**POST** `/users`

创建新用户。

#### 请求体

```json
{
  "username": "string",
  "email": "user@example.com",
  "password": "String123!",
  "full_name": "string",
  "organization_id": "uuid",
  "phone": "string",
  "is_active": true
}
```

#### 验证规则

- `username`: 3-50字符，字母数字和下划线
- `email`: 有效的邮箱地址
- `password`: 至少8字符，包含大小写字母、数字和特殊字符
- `full_name`: 最多100字符

#### 响应

```json
{
  "id": "uuid",
  "username": "string",
  "email": "user@example.com",
  "full_name": "string",
  "organization_id": "uuid",
  "is_active": true,
  "created_at": "2025-01-17T10:00:00Z"
}
```

#### 示例

```bash
curl -X POST http://localhost:8000/api/v1/users \
  -H "Authorization: Bearer <access_token>" \
  -H "Content-Type: application/json" \
  -d '{
    "username": "newuser",
    "email": "newuser@example.com",
    "password": "SecurePass123!",
    "full_name": "New User",
    "organization_id": "org-uuid"
  }'
```

### 获取用户详情

**GET** `/users/{user_id}`

获取指定用户的详细信息。

#### 路径参数

- `user_id` (uuid): 用户ID

#### 响应

```json
{
  "id": "uuid",
  "username": "string",
  "email": "user@example.com",
  "full_name": "string",
  "phone": "string",
  "organization_id": "uuid",
  "organization_name": "string",
  "is_active": true,
  "is_locked": false,
  "failed_login_attempts": 0,
  "last_login": "2025-01-17T10:00:00Z",
  "password_changed_at": "2025-01-17T10:00:00Z",
  "created_at": "2025-01-17T10:00:00Z",
  "updated_at": "2025-01-17T10:00:00Z",
  "roles": [
    {
      "id": "uuid",
      "name": "string",
      "slug": "string"
    }
  ]
}
```

### 更新用户

**PUT** `/users/{user_id}`

更新用户信息。

#### 请求体

```json
{
  "email": "newemail@example.com",
  "full_name": "Updated Name",
  "phone": "1234567890",
  "is_active": true
}
```

#### 响应

```json
{
  "id": "uuid",
  "username": "string",
  "email": "newemail@example.com",
  "full_name": "Updated Name",
  "updated_at": "2025-01-17T10:00:00Z"
}
```

### 删除用户

**DELETE** `/users/{user_id}`

删除用户（软删除）。

#### 响应

```
HTTP 204 No Content
```

### 修改密码

**POST** `/users/{user_id}/change-password`

修改用户密码。

#### 请求体

```json
{
  "old_password": "OldPassword123!",
  "new_password": "NewPassword123!"
}
```

#### 响应

```json
{
  "message": "Password changed successfully"
}
```

### 重置密码

**POST** `/users/{user_id}/reset-password`

管理员重置用户密码。

#### 请求体

```json
{
  "new_password": "ResetPassword123!"
}
```

#### 响应

```json
{
  "message": "Password reset successfully"
}
```

### 解锁账户

**POST** `/users/{user_id}/unlock`

解锁被锁定的用户账户。

#### 响应

```json
{
  "message": "Account unlocked successfully"
}
```

## 角色管理

### 获取角色列表

**GET** `/roles`

获取角色列表。

#### 查询参数

- `page` (integer): 页码
- `page_size` (integer): 每页数量
- `organization_id` (uuid): 组织ID过滤
- `is_system` (boolean): 是否为系统角色

#### 响应

```json
{
  "items": [
    {
      "id": "uuid",
      "name": "string",
      "slug": "string",
      "description": "string",
      "organization_id": "uuid",
      "is_system": false,
      "is_default": false,
      "created_at": "2025-01-17T10:00:00Z"
    }
  ],
  "total": 10,
  "page": 1,
  "page_size": 20
}
```

### 创建角色

**POST** `/roles`

创建新角色。

#### 请求体

```json
{
  "name": "Editor",
  "slug": "editor",
  "description": "Can edit content",
  "organization_id": "uuid",
  "is_default": false
}
```

#### 响应

```json
{
  "id": "uuid",
  "name": "Editor",
  "slug": "editor",
  "description": "Can edit content",
  "organization_id": "uuid",
  "created_at": "2025-01-17T10:00:00Z"
}
```

### 获取角色详情

**GET** `/roles/{role_id}`

获取角色详细信息，包括权限列表。

#### 响应

```json
{
  "id": "uuid",
  "name": "Editor",
  "slug": "editor",
  "description": "Can edit content",
  "organization_id": "uuid",
  "is_system": false,
  "permissions": [
    {
      "id": "uuid",
      "resource": "content",
      "action": "read",
      "description": "Can read content"
    }
  ],
  "user_count": 5,
  "created_at": "2025-01-17T10:00:00Z"
}
```

### 更新角色

**PUT** `/roles/{role_id}`

更新角色信息。

#### 请求体

```json
{
  "name": "Updated Role Name",
  "description": "Updated description"
}
```

### 删除角色

**DELETE** `/roles/{role_id}`

删除角色。

#### 响应

```
HTTP 204 No Content
```

### 分配角色给用户

**POST** `/users/{user_id}/roles/{role_id}`

将角色分配给用户。

#### 响应

```json
{
  "message": "Role assigned successfully"
}
```

### 移除用户角色

**DELETE** `/users/{user_id}/roles/{role_id}`

移除用户的角色。

#### 响应

```json
{
  "message": "Role removed successfully"
}
```

### 获取用户角色

**GET** `/users/{user_id}/roles`

获取用户的所有角色。

#### 响应

```json
[
  {
    "id": "uuid",
    "name": "Editor",
    "slug": "editor",
    "assigned_at": "2025-01-17T10:00:00Z"
  }
]
```

## 权限管理

### 获取权限列表

**GET** `/permissions`

获取所有权限列表。

#### 查询参数

- `resource` (string): 资源类型过滤
- `action` (string): 操作类型过滤

#### 响应

```json
{
  "items": [
    {
      "id": "uuid",
      "resource": "content",
      "action": "read",
      "description": "Can read content",
      "is_system": true,
      "created_at": "2025-01-17T10:00:00Z"
    }
  ],
  "total": 50
}
```

### 创建权限

**POST** `/permissions`

创建新权限。

#### 请求体

```json
{
  "resource": "reports",
  "action": "export",
  "description": "Can export reports"
}
```

#### 响应

```json
{
  "id": "uuid",
  "resource": "reports",
  "action": "export",
  "description": "Can export reports",
  "created_at": "2025-01-17T10:00:00Z"
}
```

### 分配权限给角色

**POST** `/roles/{role_id}/permissions/{permission_id}`

将权限分配给角色。

#### 响应

```json
{
  "message": "Permission assigned successfully"
}
```

### 移除角色权限

**DELETE** `/roles/{role_id}/permissions/{permission_id}`

移除角色的权限。

#### 响应

```json
{
  "message": "Permission removed successfully"
}
```

### 获取用户权限

**GET** `/users/{user_id}/permissions`

获取用户的所有权限（通过角色继承）。

#### 响应

```json
[
  {
    "id": "uuid",
    "resource": "content",
    "action": "read",
    "description": "Can read content",
    "source_role": "Editor"
  }
]
```

### 检查用户权限

**GET** `/users/{user_id}/check-permission`

检查用户是否拥有特定权限。

#### 查询参数

- `resource` (string): 资源类型
- `action` (string): 操作类型

#### 响应

```json
{
  "has_permission": true,
  "resource": "content",
  "action": "read"
}
```

## 组织管理

### 获取组织列表

**GET** `/organizations`

获取组织列表。

#### 查询参数

- `page` (integer): 页码
- `page_size` (integer): 每页数量
- `is_active` (boolean): 激活状态过滤

#### 响应

```json
{
  "items": [
    {
      "id": "uuid",
      "name": "string",
      "slug": "string",
      "description": "string",
      "is_active": true,
      "user_count": 10,
      "created_at": "2025-01-17T10:00:00Z"
    }
  ],
  "total": 5,
  "page": 1,
  "page_size": 20
}
```

### 创建组织

**POST** `/organizations`

创建新组织。

#### 请求体

```json
{
  "name": "New Organization",
  "slug": "new-org",
  "description": "Organization description",
  "is_active": true
}
```

#### 响应

```json
{
  "id": "uuid",
  "name": "New Organization",
  "slug": "new-org",
  "description": "Organization description",
  "is_active": true,
  "created_at": "2025-01-17T10:00:00Z"
}
```

### 获取组织详情

**GET** `/organizations/{org_id}`

获取组织详细信息。

#### 响应

```json
{
  "id": "uuid",
  "name": "Organization Name",
  "slug": "org-slug",
  "description": "Description",
  "is_active": true,
  "user_count": 10,
  "role_count": 5,
  "created_at": "2025-01-17T10:00:00Z",
  "updated_at": "2025-01-17T10:00:00Z"
}
```

### 更新组织

**PUT** `/organizations/{org_id}`

更新组织信息。

#### 请求体

```json
{
  "name": "Updated Name",
  "description": "Updated description",
  "is_active": true
}
```

### 删除组织

**DELETE** `/organizations/{org_id}`

删除组织。

#### 响应

```
HTTP 204 No Content
```

## 审计日志

### 获取审计日志

**GET** `/audit-logs`

获取审计日志列表。

#### 查询参数

- `page` (integer): 页码
- `page_size` (integer): 每页数量
- `user_id` (uuid): 用户ID过滤
- `action` (string): 操作类型过滤
- `resource_type` (string): 资源类型过滤
- `start_date` (datetime): 开始日期
- `end_date` (datetime): 结束日期

#### 响应

```json
{
  "items": [
    {
      "id": "uuid",
      "user_id": "uuid",
      "username": "string",
      "action": "user.login",
      "resource_type": "user",
      "resource_id": "uuid",
      "ip_address": "192.168.1.1",
      "user_agent": "Mozilla/5.0...",
      "details": {},
      "timestamp": "2025-01-17T10:00:00Z"
    }
  ],
  "total": 1000,
  "page": 1,
  "page_size": 20
}
```

### 获取审计日志详情

**GET** `/audit-logs/{log_id}`

获取审计日志详细信息。

#### 响应

```json
{
  "id": "uuid",
  "user_id": "uuid",
  "username": "string",
  "action": "user.update",
  "resource_type": "user",
  "resource_id": "uuid",
  "ip_address": "192.168.1.1",
  "user_agent": "Mozilla/5.0...",
  "details": {
    "changes": {
      "email": {
        "old": "old@example.com",
        "new": "new@example.com"
      }
    }
  },
  "timestamp": "2025-01-17T10:00:00Z"
}
```

## 错误代码

### HTTP 状态码

- `200 OK`: 请求成功
- `201 Created`: 资源创建成功
- `204 No Content`: 请求成功，无返回内容
- `400 Bad Request`: 请求参数错误
- `401 Unauthorized`: 未认证或令牌无效
- `403 Forbidden`: 无权限访问
- `404 Not Found`: 资源不存在
- `409 Conflict`: 资源冲突（如用户名已存在）
- `422 Unprocessable Entity`: 验证失败
- `429 Too Many Requests`: 请求频率超限
- `500 Internal Server Error`: 服务器内部错误

### 业务错误码

#### 认证错误 (AUTH_*)

- `AUTH_INVALID_CREDENTIALS`: 用户名或密码错误
- `AUTH_ACCOUNT_LOCKED`: 账户已锁定
- `AUTH_ACCOUNT_INACTIVE`: 账户未激活
- `AUTH_TOKEN_EXPIRED`: 令牌已过期
- `AUTH_TOKEN_INVALID`: 令牌无效
- `AUTH_REFRESH_TOKEN_INVALID`: 刷新令牌无效

#### 用户错误 (USER_*)

- `USER_NOT_FOUND`: 用户不存在
- `USER_ALREADY_EXISTS`: 用户已存在
- `USER_EMAIL_EXISTS`: 邮箱已被使用
- `USER_INVALID_PASSWORD`: 密码不符合要求
- `USER_OLD_PASSWORD_INCORRECT`: 旧密码错误

#### 角色错误 (ROLE_*)

- `ROLE_NOT_FOUND`: 角色不存在
- `ROLE_ALREADY_EXISTS`: 角色已存在
- `ROLE_IN_USE`: 角色正在使用中，无法删除
- `ROLE_SYSTEM_PROTECTED`: 系统角色无法修改

#### 权限错误 (PERMISSION_*)

- `PERMISSION_NOT_FOUND`: 权限不存在
- `PERMISSION_ALREADY_EXISTS`: 权限已存在
- `PERMISSION_DENIED`: 权限不足

#### 组织错误 (ORG_*)

- `ORG_NOT_FOUND`: 组织不存在
- `ORG_ALREADY_EXISTS`: 组织已存在
- `ORG_HAS_USERS`: 组织下有用户，无法删除

#### 验证错误 (VALIDATION_*)

- `VALIDATION_ERROR`: 数据验证失败
- `VALIDATION_EMAIL_INVALID`: 邮箱格式无效
- `VALIDATION_PASSWORD_WEAK`: 密码强度不足

### 错误响应示例

```json
{
  "detail": "用户名或密码错误",
  "error_code": "AUTH_INVALID_CREDENTIALS",
  "timestamp": "2025-01-17T10:00:00Z",
  "path": "/api/v1/auth/login",
  "request_id": "req_1234567890"
}
```

## 速率限制

### 限制规则

- **一般 API**: 100 请求/分钟
- **登录接口**: 5 请求/分钟
- **密码重置**: 3 请求/小时

### 响应头

```
X-RateLimit-Limit: 100
X-RateLimit-Remaining: 95
X-RateLimit-Reset: 1642425600
```

### 超限响应

```json
{
  "detail": "Rate limit exceeded. Try again in 30 seconds.",
  "error_code": "RATE_LIMIT_EXCEEDED",
  "retry_after": 30
}
```

## 分页

### 请求参数

- `page`: 页码，从 1 开始
- `page_size`: 每页数量，默认 20，最大 100

### 响应格式

```json
{
  "items": [],
  "total": 100,
  "page": 1,
  "page_size": 20,
  "total_pages": 5,
  "has_next": true,
  "has_prev": false
}
```

## 测试工具

### Postman Collection

导入 Postman Collection 进行 API 测试：

```bash
# 导出环境变量
export API_BASE_URL=http://localhost:8000/api/v1
export ACCESS_TOKEN=your_access_token

# 使用 curl 测试
curl -X GET "${API_BASE_URL}/users" \
  -H "Authorization: Bearer ${ACCESS_TOKEN}"
```

### 交互式 API 文档

访问以下 URL 进行交互式测试：

- **Swagger UI**: http://localhost:8000/docs
- **ReDoc**: http://localhost:8000/redoc

## 更新日志

### v1.0.0 (2025-01-17)

- 初始版本发布
- 完整的用户管理 API
- 角色和权限管理
- 组织管理
- 审计日志功能
