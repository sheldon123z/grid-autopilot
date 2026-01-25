# 前端用户管理系统架构文档

**版本**: 1.0
**日期**: 2026-01-17
**状态**: 已实现 ✅

---

## 目录

1. [系统概述](#系统概述)
2. [架构图](#架构图)
3. [技术栈](#技术栈)
4. [目录结构](#目录结构)
5. [数据流](#数据流)
6. [核心模块](#核心模块)
7. [API设计](#api设计)
8. [安全机制](#安全机制)
9. [性能优化](#性能优化)

---

## 系统概述

前端用户管理系统是Grid AutoPilot项目的认证和权限管理子系统，提供完整的用户、角色、组织管理功能，以及基于RBAC的权限控制。

### 核心功能

- 用户认证（登录/登出/Token刷新）
- 用户管理（CRUD、激活/停用、角色分配）
- 角色管理（CRUD、权限分配）
- 组织管理（CRUD、激活/停用）
- 审计日志（查询、过滤、导出）
- 个人资料（信息修改、密码修改）
- 权限控制（路由级、组件级）

---

## 架构图

### 整体架构

```
┌─────────────────────────────────────────────────────────────┐
│                      Browser (React App)                    │
├─────────────────────────────────────────────────────────────┤
│                                                               │
│  ┌─────────────────────────────────────────────────────┐   │
│  │              Page Components Layer                   │   │
│  │  ┌────────┐ ┌────────┐ ┌────────┐ ┌────────┐       │   │
│  │  │Login   │ │Users   │ │Roles   │ │Orgs    │ ...   │   │
│  │  │Page    │ │Page    │ │Page    │ │Page    │       │   │
│  │  └────────┘ └────────┘ └────────┘ └────────┘       │   │
│  └─────────────────────────────────────────────────────┘   │
│                          ↕ ↕ ↕ ↕                            │
│  ┌─────────────────────────────────────────────────────┐   │
│  │            State Management Layer                    │   │
│  │  ┌────────────────────────────────────────────┐    │   │
│  │  │  authStore (Zustand + Persist)             │    │   │
│  │  │  • user, tokens, organizations             │    │   │
│  │  │  • login(), logout(), refresh()            │    │   │
│  │  │  • hasPermission(), hasRole()              │    │   │
│  │  └────────────────────────────────────────────┘    │   │
│  └─────────────────────────────────────────────────────┘   │
│                          ↕ ↕ ↕ ↕                            │
│  ┌─────────────────────────────────────────────────────┐   │
│  │              API Client Layer                        │   │
│  │  ┌────────┐ ┌────────┐ ┌────────┐ ┌────────┐       │   │
│  │  │authApi │ │userApi │ │roleApi │ │orgApi  │ ...   │   │
│  │  └────────┘ └────────┘ └────────┘ └────────┘       │   │
│  └─────────────────────────────────────────────────────┘   │
│                          ↕ ↕ ↕ ↕                            │
│  ┌─────────────────────────────────────────────────────┐   │
│  │            HTTP Client + Interceptors                │   │
│  │  ┌──────────────┐  ┌──────────────┐                │   │
│  │  │ Auth         │  │ Error        │                 │   │
│  │  │ Interceptor  │  │ Interceptor  │                 │   │
│  │  │ • Add Token  │  │ • 401→Retry  │                 │   │
│  │  │ • Add OrgID  │  │ • Format Err │                 │   │
│  │  └──────────────┘  └──────────────┘                 │   │
│  └─────────────────────────────────────────────────────┘   │
│                                                              │
└──────────────────────────┬───────────────────────────────────┘
                          │ HTTPS
                          ↓
┌─────────────────────────────────────────────────────────────┐
│                    Backend API Server                        │
│                   (FastAPI / Spring Boot)                    │
└─────────────────────────────────────────────────────────────┘
```

### 路由架构

```
/
├── /login (Public)
│   └── LoginPage
│
├── / (Protected)
│   └── Dashboard
│
├── /profile (Protected)
│   └── ProfilePage
│
└── /admin (Protected + Permissions)
    ├── /users (users:read)
    │   └── UsersPage
    ├── /roles (roles:read)
    │   └── RolesPage
    ├── /organizations (organizations:read)
    │   └── OrganizationsPage
    └── /audit-logs (audit:read)
        └── AuditLogsPage
```

### 组件层次

```
App
 ├── BrowserRouter
 ├── ChatProvider
 ├── PlatformChatProvider
 │   └── Routes
 │       ├── /login → PublicRoute
 │       │   └── LoginPage
 │       │
 │       └── / → Layout
 │           ├── Sidebar
 │           ├── Header
 │           └── Outlet
 │               ├── / → AuthGuard
 │               │   └── Dashboard
 │               │
 │               ├── /profile → AuthGuard
 │               │   └── ProfilePage
 │               │
 │               └── /admin/* → AuthGuard(permissions)
 │                   ├── UsersPage
 │                   ├── RolesPage
 │                   ├── OrganizationsPage
 │                   └── AuditLogsPage
 │
 ├── GlobalChatSidebar
 └── ChatToggleButton
```

---

## 技术栈

### 核心框架

| 技术 | 版本 | 用途 |
|------|------|------|
| React | 18.3+ | UI框架 |
| TypeScript | 5.5+ | 类型系统 |
| Vite | 5.4+ | 构建工具 |
| React Router | 6.x | 路由管理 |

### 状态管理

| 技术 | 用途 |
|------|------|
| Zustand | 轻量级状态管理 |
| zustand/middleware/persist | 状态持久化 |

### UI组件

| 技术 | 用途 |
|------|------|
| Tailwind CSS | 样式框架 |
| Lucide React | 图标库 |
| 自定义组件 | Modal, DataTable, FormInput等 |

### HTTP通信

| 技术 | 用途 |
|------|------|
| Axios | HTTP客户端（内部封装） |
| 自定义HttpClient | 统一API调用接口 |
| 拦截器 | 认证、错误处理、重试 |

### 开发工具

| 技术 | 用途 |
|------|------|
| ESLint | 代码检查 |
| Prettier | 代码格式化 |
| TypeScript Compiler | 类型检查 |

---

## 目录结构

```
frontend/src/
├── api/                          # API客户端层
│   ├── authApi.ts               # 认证API
│   ├── userApi.ts               # 用户管理API
│   ├── roleApi.ts               # 角色管理API
│   ├── orgApi.ts                # 组织管理API
│   └── auditApi.ts              # 审计日志API
│
├── stores/                       # 状态管理
│   └── authStore.ts             # 认证状态Store
│
├── types/                        # TypeScript类型定义
│   └── auth.ts                  # 用户管理相关类型
│
├── core/                         # 核心基础设施
│   └── http/                    # HTTP客户端
│       ├── HttpClient.ts        # HTTP客户端类
│       ├── index.ts             # 导出配置
│       ├── types.ts             # HTTP类型
│       └── interceptors/        # 拦截器
│           ├── authInterceptor.ts    # 认证拦截器
│           ├── errorInterceptor.ts   # 错误拦截器
│           └── retryInterceptor.ts   # 重试拦截器
│
├── pages/                        # 页面组件
│   ├── auth/                    # 认证页面
│   │   └── LoginPage.tsx
│   ├── admin/                   # 管理页面
│   │   ├── UsersPage.tsx
│   │   ├── RolesPage.tsx
│   │   ├── OrganizationsPage.tsx
│   │   └── AuditLogsPage.tsx
│   └── profile/                 # 个人资料
│       └── ProfilePage.tsx
│
├── components/                   # 通用组件
│   ├── auth/                    # 认证组件
│   │   ├── AuthGuard.tsx        # 路由守卫
│   │   ├── PasswordStrength.tsx # 密码强度
│   │   └── PermissionCheckbox.tsx # 权限选择
│   ├── ui/                      # UI组件
│   │   ├── Modal.tsx
│   │   ├── DataTable.tsx
│   │   ├── FormInput.tsx
│   │   └── ...
│   └── layout/                  # 布局组件
│       ├── Layout.tsx
│       ├── Sidebar.tsx
│       └── Header.tsx
│
├── App.tsx                       # 应用根组件
└── main.tsx                      # 应用入口
```

---

## 数据流

### 1. 登录流程

```mermaid
sequenceDiagram
    participant User
    participant LoginPage
    participant authStore
    participant authApi
    participant Backend
    participant localStorage

    User->>LoginPage: 输入凭据
    LoginPage->>authStore: login(credentials)
    authStore->>authApi: login(credentials)
    authApi->>Backend: POST /api/v1/auth/login
    Backend-->>authApi: {access_token, refresh_token, user}
    authApi-->>authStore: TokenResponse
    authStore->>localStorage: 存储tokens
    authStore->>authStore: 更新状态
    authStore->>authStore: 设置刷新定时器
    authStore-->>LoginPage: 登录成功
    LoginPage->>User: 跳转到首页
```

### 2. Token刷新流程

```mermaid
sequenceDiagram
    participant Timer
    participant authStore
    participant authApi
    participant Backend
    participant localStorage

    Note over Timer: Token过期前5分钟
    Timer->>authStore: refreshAccessToken()
    authStore->>authApi: refreshToken(refresh_token)
    authApi->>Backend: POST /api/v1/auth/refresh
    Backend-->>authApi: {new_access_token, new_refresh_token}
    authApi-->>authStore: TokenResponse
    authStore->>localStorage: 更新tokens
    authStore->>authStore: 重设定时器
```

### 3. API请求流程（带认证）

```mermaid
sequenceDiagram
    participant Component
    participant userApi
    participant httpClient
    participant authInterceptor
    participant Backend
    participant authStore

    Component->>userApi: getUsers()
    userApi->>httpClient: GET /api/v1/users
    httpClient->>authInterceptor: 请求拦截
    authInterceptor->>authStore: 获取token & org_id
    authStore-->>authInterceptor: token, org_id
    authInterceptor->>authInterceptor: 添加headers
    authInterceptor->>Backend: 发送请求
    Backend-->>httpClient: 响应
    httpClient-->>userApi: 数据
    userApi-->>Component: PaginatedResponse<User>
```

### 4. 401错误自动恢复流程

```mermaid
sequenceDiagram
    participant Component
    participant httpClient
    participant errorInterceptor
    participant authStore
    participant Backend

    Component->>httpClient: API请求
    httpClient->>Backend: 发送请求
    Backend-->>httpClient: 401 Unauthorized
    httpClient->>errorInterceptor: 响应拦截
    errorInterceptor->>authStore: refreshAccessToken()
    authStore->>Backend: POST /api/v1/auth/refresh

    alt 刷新成功
        Backend-->>authStore: 新tokens
        authStore-->>errorInterceptor: 成功
        errorInterceptor->>httpClient: 重试原请求
        httpClient->>Backend: 重新发送（新token）
        Backend-->>httpClient: 200 OK
        httpClient-->>Component: 数据
    else 刷新失败
        Backend-->>authStore: 401
        authStore->>authStore: logout()
        authStore->>Component: 跳转登录页
    end
```

---

## 核心模块

### 1. authStore（认证状态管理）

**文件**: `stores/authStore.ts`

**职责**:
- 管理用户认证状态
- 存储和管理tokens
- 提供权限检查方法
- 处理组织切换

**核心API**:

```typescript
interface AuthState {
  // 状态
  user: UserResponse | null
  accessToken: string | null
  refreshToken: string | null
  isAuthenticated: boolean
  currentOrganization: Organization | null
  organizations: Organization[]

  // Actions
  login(credentials: LoginRequest): Promise<void>
  logout(): Promise<void>
  refreshAccessToken(): Promise<void>
  switchOrganization(orgId: number): Promise<void>

  // 权限检查
  hasPermission(permission: string): boolean
  hasAnyPermission(permissions: string[]): boolean
  hasAllPermissions(permissions: string[]): boolean
  hasRole(role: string): boolean
}
```

**特性**:
- ✅ 持久化存储（Zustand persist）
- ✅ 自动token刷新（定时器）
- ✅ 通配符权限支持（`*`, `resource:*`）
- ✅ 多组织支持

### 2. HTTP Client（HTTP通信）

**文件**: `core/http/index.ts`, `core/http/HttpClient.ts`

**职责**:
- 封装HTTP请求
- 管理拦截器
- 统一错误处理

**配置**:

```typescript
const httpClient = new HttpClient({
  baseURL: import.meta.env.VITE_API_BASE_URL || "/api",
  timeout: 30000,
  interceptors: {
    request: [authInterceptor],
    response: [retryInterceptor, errorInterceptor]
  }
})
```

**拦截器**:

1. **authInterceptor** (请求)
   - 添加 `Authorization: Bearer {token}`
   - 添加 `X-Organization-ID: {org_id}`

2. **errorInterceptor** (响应)
   - 401错误: 尝试刷新token并重试
   - 其他错误: 格式化错误信息

3. **retryInterceptor** (响应)
   - 网络错误: 自动重试（最多3次）

### 3. AuthGuard（路由守卫）

**文件**: `components/auth/AuthGuard.tsx`

**职责**:
- 保护路由免受未认证访问
- 检查用户权限
- 显示403页面

**用法**:

```typescript
// 仅认证检查
<AuthGuard>
  <ProfilePage />
</AuthGuard>

// 权限检查（任意一个）
<AuthGuard requiredPermissions={['users:read', 'users:write']}>
  <UsersPage />
</AuthGuard>

// 权限检查（全部）
<AuthGuard requiredAllPermissions={['users:read', 'users:write']}>
  <UsersPage />
</AuthGuard>

// 角色检查
<AuthGuard requiredRoles={['admin']}>
  <AdminPanel />
</AuthGuard>
```

### 4. API Clients（API客户端）

**文件**: `api/*.ts`

**职责**:
- 封装后端API调用
- 类型安全的请求/响应
- 统一错误处理

**API列表**:

| API客户端 | 端点前缀 | 功能 |
|----------|---------|------|
| authApi | `/api/v1/auth` | 登录、登出、刷新、修改密码 |
| userApi | `/api/v1/users` | 用户CRUD、激活、角色分配 |
| roleApi | `/api/v1/roles` | 角色CRUD、权限分配 |
| orgApi | `/api/v1/organizations` | 组织CRUD、激活 |
| auditApi | `/api/v1/audit/logs` | 审计日志查询、导出 |

---

## API设计

### RESTful规范

所有API遵循RESTful设计原则:

```
GET    /api/v1/users        # 列表
GET    /api/v1/users/:id    # 详情
POST   /api/v1/users        # 创建
PUT    /api/v1/users/:id    # 更新
DELETE /api/v1/users/:id    # 删除
PATCH  /api/v1/users/:id/activate # 激活
```

### 请求格式

#### Headers
```http
Authorization: Bearer {access_token}
X-Organization-ID: {organization_id}
Content-Type: application/json
```

#### Body (JSON)
```json
{
  "username": "admin",
  "email": "admin@example.com",
  "full_name": "System Admin"
}
```

### 响应格式

#### 成功响应
```json
{
  "id": "uuid",
  "username": "admin",
  "email": "admin@example.com",
  "created_at": "2026-01-17T10:00:00Z"
}
```

#### 分页响应
```json
{
  "items": [...],
  "total": 100,
  "page": 1,
  "size": 20,
  "total_pages": 5
}
```

#### 错误响应
```json
{
  "detail": "Invalid credentials",
  "status_code": 401
}
```

---

## 安全机制

### 1. 认证安全

| 机制 | 实现 |
|------|------|
| Token-based认证 | JWT tokens (access + refresh) |
| Token存储 | localStorage + 内存双重存储 |
| Token过期 | 自动刷新（过期前5分钟） |
| Token失效 | 自动登出并清理 |
| HTTPS传输 | 生产环境强制HTTPS |

### 2. 权限控制

| 层级 | 实现 |
|------|------|
| 路由级 | AuthGuard组件检查 |
| 组件级 | hasPermission方法检查 |
| API级 | 后端验证（前端仅作UI控制） |
| 通配符 | 支持 `*` 和 `resource:*` |

### 3. 安全最佳实践

- ✅ 密码不在前端存储
- ✅ 敏感操作需二次确认（删除用户等）
- ✅ XSS防护（React默认转义）
- ✅ CSRF防护（Token-based，无需CSRF token）
- ✅ 输入验证（前端+后端双重验证）

---

## 性能优化

### 1. 代码分割（Code Splitting）

所有页面组件使用懒加载:

```typescript
const UsersPage = lazy(() => import("./pages/admin/UsersPage"))
const RolesPage = lazy(() => import("./pages/admin/RolesPage"))
// ...
```

**效果**:
- 首次加载仅加载必要代码
- 按需加载页面代码
- 减少初始bundle大小

### 2. Bundle优化

| Bundle | 未压缩 | Gzip | 优化措施 |
|--------|--------|------|---------|
| 主应用 | 429 KB | 128 KB | 代码分割、Tree-shaking |
| CSS | 353 KB | 37 KB | PurgeCSS、压缩 |
| Three.js | 2.4 MB | 715 KB | 懒加载、仅Digital Twin页 |
| Charts | 1.5 MB | 468 KB | 懒加载、仅图表页面 |

### 3. 路由预加载

```typescript
const ROUTE_PRELOADS = [
  { importFn: () => import("./pages/gmcp/AIAssistant"), key: "gmcp-ai" },
  { importFn: () => import("./pages/isdp/LLMAssistant"), key: "isdp-llm" },
]
```

**策略**:
- 首屏渲染后3秒开始预加载
- 预加载高频访问页面
- 利用浏览器空闲时间

### 4. 状态管理优化

- 使用Zustand（轻量级，性能优于Redux）
- 仅持久化必要状态（tokens, user）
- 选择性订阅（避免不必要re-render）

### 5. HTTP优化

- 请求去重（避免重复请求）
- 失败自动重试（网络不稳定）
- 响应缓存（考虑实现）

---

## 部署配置

### 环境变量

```bash
# .env.development
VITE_API_BASE_URL=http://localhost:8000/api

# .env.production
VITE_API_BASE_URL=https://api.gridautopilot.com/api
```

### 构建命令

```bash
# 开发环境
npm run dev

# 生产构建
npm run build

# 预览构建
npm run preview
```

### Docker部署

```dockerfile
# Dockerfile
FROM node:20-alpine AS builder
WORKDIR /app
COPY package*.json ./
RUN npm ci
COPY . .
RUN npm run build

FROM nginx:alpine
COPY --from=builder /app/dist /usr/share/nginx/html
COPY nginx.conf /etc/nginx/nginx.conf
EXPOSE 80
CMD ["nginx", "-g", "daemon off;"]
```

---

## 维护指南

### 添加新页面

1. 创建页面组件: `pages/NewPage.tsx`
2. 在 `App.tsx` 中添加懒加载:
   ```typescript
   const NewPage = lazy(() => import("./pages/NewPage"))
   ```
3. 添加路由:
   ```tsx
   <Route path="new" element={<LazyRoute element={<NewPage />} />} />
   ```
4. 如需权限，使用AuthGuard包裹

### 添加新API

1. 定义类型: `types/newResource.ts`
2. 创建API客户端: `api/newApi.ts`
3. 在组件中使用:
   ```typescript
   import { newApi } from '../api/newApi'
   const data = await newApi.getItems()
   ```

### 添加新权限

1. 后端定义权限
2. 前端使用:
   ```tsx
   <AuthGuard requiredPermissions={['new-resource:read']}>
     <NewPage />
   </AuthGuard>
   ```

---

## 联系方式

如有问题，请联系:
- 项目负责人: [待填写]
- 技术支持: [待填写]
- Issue追踪: [待填写]

---

**文档版本**: 1.0
**最后更新**: 2026-01-17
**维护人**: Claude Code
