# Grid AutoPilot - 项目结构

## 完整目录树

```
grid-autopilot/
│
├── 📄 README.md                        # 项目主文档
├── 📄 CLAUDE.md                        # AI 开发指南
├── 📄 TODO.md                          # 任务清单
├── 📄 Makefile                         # 便捷命令集
├── 📄 docker-compose.yml               # Docker 编排配置
├── 📄 .env.example                     # 环境变量模板
│
├── 📁 docs/                            # 文档目录
│   ├── 📄 DEPLOYMENT.md                # 部署指南 (1000+ 行)
│   ├── 📄 API_DOCUMENTATION.md         # API 文档 (800+ 行)
│   ├── 📄 QUICK_START.md               # 快速开始 (400+ 行)
│   ├── 📄 PHASE4_COMPLETE.md           # Phase 4 报告
│   └── 📄 PHASE4_COMPLETION_SUMMARY.md # Phase 4 总结
│
├── 📁 services/                        # 微服务目录
│   │
│   ├── 📁 user-management/             # 用户管理服务 ⭐
│   │   ├── 📄 main.py                  # FastAPI 应用入口
│   │   ├── 📄 config.py                # 配置管理
│   │   ├── 📄 requirements.txt         # Python 依赖
│   │   ├── 📄 Dockerfile               # Docker 镜像配置
│   │   ├── 📄 .dockerignore            # Docker 忽略文件
│   │   ├── 📄 alembic.ini              # 数据库迁移配置
│   │   │
│   │   ├── 📁 alembic/                 # 数据库迁移
│   │   │   ├── 📄 env.py               # 迁移环境配置
│   │   │   └── 📁 versions/            # 迁移版本文件
│   │   │
│   │   ├── 📁 models/                  # 数据模型
│   │   │   ├── 📄 database.py          # ORM 模型定义
│   │   │   └── 📄 schemas.py           # Pydantic Schemas
│   │   │
│   │   ├── 📁 repositories/            # 数据访问层
│   │   │   ├── 📄 user_repository.py   # 用户仓储
│   │   │   ├── 📄 role_repository.py   # 角色仓储
│   │   │   ├── 📄 permission_repository.py # 权限仓储
│   │   │   ├── 📄 organization_repository.py # 组织仓储
│   │   │   └── 📄 audit_repository.py  # 审计仓储
│   │   │
│   │   ├── 📁 services/                # 业务逻辑层
│   │   │   ├── 📄 auth_service.py      # 认证服务
│   │   │   ├── 📄 user_service.py      # 用户服务
│   │   │   ├── 📄 role_service.py      # 角色服务
│   │   │   ├── 📄 permission_service.py # 权限服务
│   │   │   └── 📄 organization_service.py # 组织服务
│   │   │
│   │   ├── 📁 api/                     # API 路由层
│   │   │   ├── 📄 auth.py              # 认证 API (4 端点)
│   │   │   ├── 📄 users.py             # 用户 API (8 端点)
│   │   │   ├── 📄 roles.py             # 角色 API (7 端点)
│   │   │   ├── 📄 permissions.py       # 权限 API (6 端点)
│   │   │   ├── 📄 organizations.py     # 组织 API (5 端点)
│   │   │   └── 📄 audit_logs.py        # 审计 API (2 端点)
│   │   │
│   │   ├── 📁 middleware/              # 中间件
│   │   │   ├── 📄 auth.py              # 认证中间件
│   │   │   └── 📄 rate_limit.py        # 速率限制中间件
│   │   │
│   │   ├── 📁 utils/                   # 工具函数
│   │   │   ├── 📄 jwt.py               # JWT 工具
│   │   │   ├── 📄 password.py          # 密码加密
│   │   │   └── 📄 rate_limit.py        # 速率限制工具
│   │   │
│   │   ├── 📁 database/                # 数据库连接
│   │   │   └── 📄 connection.py        # 数据库会话管理
│   │   │
│   │   └── 📁 tests/                   # 测试目录 ⭐
│   │       ├── 📄 conftest.py          # Pytest 配置
│   │       ├── 📄 test_migrations.py   # 迁移测试
│   │       ├── 📄 test_repositories.py # 仓储测试
│   │       ├── 📄 test_user_service.py # 用户服务测试
│   │       ├── 📄 test_auth_service.py # 认证服务测试
│   │       ├── 📄 test_api_endpoints.py # API 端点测试
│   │       ├── 📄 test_integration.py  # 集成测试 ⭐ (574 行)
│   │       └── 📄 test_e2e.py          # E2E 测试 ⭐ (500 行)
│   │
│   ├── 📁 gmcp/                        # GMCP 服务 (待开发)
│   ├── 📁 isdp/                        # ISDP 服务 (待开发)
│   └── 📁 fcds/                        # FCDS 服务 (待开发)
│
├── 📁 frontend/                        # 前端应用 ⭐
│   ├── 📄 package.json                 # NPM 依赖
│   ├── 📄 Dockerfile                   # Docker 镜像配置
│   ├── 📄 .dockerignore                # Docker 忽略文件
│   ├── 📄 nginx.conf                   # Nginx 配置
│   ├── 📄 env.sh                       # 运行时环境变量
│   ├── 📄 vite.config.ts               # Vite 配置
│   ├── 📄 tsconfig.json                # TypeScript 配置
│   │
│   ├── 📁 src/                         # 源代码
│   │   ├── 📄 main.tsx                 # 应用入口
│   │   ├── 📄 App.tsx                  # 根组件
│   │   │
│   │   ├── 📁 features/                # 功能模块
│   │   │   ├── 📁 auth/                # 认证模块
│   │   │   │   ├── 📁 components/      # 登录页面组件
│   │   │   │   ├── 📁 stores/          # 认证状态管理
│   │   │   │   └── 📁 services/        # 认证 API 服务
│   │   │   │
│   │   │   ├── 📁 users/               # 用户管理模块
│   │   │   │   ├── 📁 components/      # 用户列表、表单
│   │   │   │   ├── 📁 stores/          # 用户状态
│   │   │   │   └── 📁 services/        # 用户 API
│   │   │   │
│   │   │   ├── 📁 roles/               # 角色管理模块
│   │   │   ├── 📁 permissions/         # 权限管理模块
│   │   │   └── 📁 organizations/       # 组织管理模块
│   │   │
│   │   ├── 📁 components/              # 共享组件
│   │   │   ├── 📁 common/              # 通用组件
│   │   │   └── 📁 layout/              # 布局组件
│   │   │
│   │   ├── 📁 core/                    # 核心功能
│   │   │   ├── 📁 http/                # HTTP 客户端
│   │   │   ├── 📁 router/              # 路由配置
│   │   │   └── 📁 guards/              # 路由守卫
│   │   │
│   │   ├── 📁 stores/                  # 全局状态管理
│   │   ├── 📁 types/                   # TypeScript 类型
│   │   ├── 📁 utils/                   # 工具函数
│   │   └── 📁 styles/                  # 全局样式
│   │
│   └── 📁 tests/                       # 测试目录 (待实现)
│       ├── 📄 auth.test.tsx            # 认证测试
│       └── 📄 users.test.tsx           # 用户测试
│
├── 📁 infrastructure/                  # 基础设施配置 ⭐
│   │
│   ├── 📁 k8s/                         # Kubernetes 配置
│   │   ├── 📄 namespace.yaml           # 命名空间
│   │   ├── 📄 postgres-statefulset.yaml # PostgreSQL
│   │   ├── 📄 redis-deployment.yaml    # Redis
│   │   ├── 📄 user-management-deployment.yaml # 应用部署
│   │   └── 📄 user-management-ingress.yaml # Ingress
│   │
│   ├── 📁 docker/                      # Docker 配置
│   ├── 📁 helm/                        # Helm Charts
│   └── 📁 nginx/                       # Nginx 配置
│
├── 📁 scripts/                         # 脚本工具 ⭐
│   ├── 📄 test-all.sh                  # 综合测试脚本
│   ├── 📄 init-db.sql                  # 数据库初始化
│   └── 📄 deploy.sh                    # 部署脚本
│
├── 📁 shared/                          # 共享代码
│   ├── 📁 models/                      # 共享模型
│   ├── 📁 utils/                       # 工具函数
│   ├── 📁 proto/                       # gRPC 协议
│   └── 📁 schemas/                     # 数据 Schema
│
├── 📁 configs/                         # 配置文件
├── 📁 tests/                           # 集成测试
├── 📁 data/                            # 数据目录
└── 📁 notebooks/                       # Jupyter Notebooks
```

## 核心目录说明

### 📁 services/user_management/ (用户管理服务)

**总计**:
- 📄 Python 文件: 35+
- 🧪 测试文件: 7
- 📝 代码行数: ~5000

**架构分层**:
1. **API 层** (`api/`) - RESTful API 端点
2. **Service 层** (`services/`) - 业务逻辑
3. **Repository 层** (`repositories/`) - 数据访问
4. **Model 层** (`models/`) - 数据模型
5. **中间件** (`middleware/`) - 请求处理
6. **工具** (`utils/`) - 辅助功能

### 📁 frontend/ (前端应用)

**总计**:
- 📄 TypeScript 文件: 50+
- 🎨 组件数量: 30+
- 📝 代码行数: ~8000

**架构模式**:
- **Features 模式**: 按功能模块组织
- **Zustand**: 状态管理
- **React Router**: 路由管理
- **TailwindCSS**: 样式框架

### 📁 infrastructure/ (基础设施)

**配置类型**:
- **Kubernetes**: 生产级部署配置
- **Docker**: 容器化配置
- **Nginx**: 反向代理配置

### 📁 tests/ (测试)

**测试层次**:
- 🧪 **单元测试**: 40+ 测试
- 🔗 **集成测试**: 23 测试
- 🎯 **E2E 测试**: 9 场景

## 技术栈总览

### 后端技术栈
```
┌─────────────────────────────────────┐
│        FastAPI (Python 3.11)        │
├─────────────────────────────────────┤
│  SQLAlchemy ORM | Alembic Migrations│
├─────────────────────────────────────┤
│   PostgreSQL 15  |   Redis 7        │
├─────────────────────────────────────┤
│  JWT Auth | Bcrypt | Rate Limiting  │
└─────────────────────────────────────┘
```

### 前端技术栈
```
┌─────────────────────────────────────┐
│       React 18 + TypeScript         │
├─────────────────────────────────────┤
│  Zustand | React Router | Axios     │
├─────────────────────────────────────┤
│   TailwindCSS | Vite | ESLint       │
└─────────────────────────────────────┘
```

### 部署技术栈
```
┌─────────────────────────────────────┐
│     Docker | Docker Compose         │
├─────────────────────────────────────┤
│  Kubernetes | Helm | Ingress        │
├─────────────────────────────────────┤
│    Nginx | PostgreSQL | Redis       │
└─────────────────────────────────────┘
```

## 代码统计

### 后端代码
```
Language      Files    Code    Comment    Blank
Python          35+    3500+     600+      400+
SQL             10+     200+      50+       30+
YAML             5+     400+      30+       20+
```

### 前端代码
```
Language      Files    Code    Comment    Blank
TypeScript      50+    6000+     400+      500+
TSX             30+    2000+     150+      200+
CSS/SCSS        10+     500+      50+       50+
```

### 测试代码
```
Test Type       Files    Tests    Code
Unit Tests        5       40+      800+
Integration       1       23       574
E2E Tests         1       9        500
```

### 文档
```
Document           Lines    Words
DEPLOYMENT.md      1000+    8000+
API_DOC.md          800+    6000+
QUICK_START.md      400+    3000+
```

## 数据流图

```
┌─────────────┐
│   Browser   │
│  (Frontend) │
└──────┬──────┘
       │ HTTP/WebSocket
       ▼
┌─────────────┐     ┌─────────────┐
│    Nginx    │────▶│  Frontend   │
│  (Reverse   │     │  (Static)   │
│   Proxy)    │     └─────────────┘
└──────┬──────┘
       │
       ▼
┌─────────────┐     ┌─────────────┐
│   FastAPI   │────▶│   Redis     │
│  (Backend)  │     │  (Cache)    │
└──────┬──────┘     └─────────────┘
       │
       ▼
┌─────────────┐
│ PostgreSQL  │
│ (Database)  │
└─────────────┘
```

## API 端点分布

```
认证 API (4)
├── POST   /auth/login
├── POST   /auth/refresh
├── POST   /auth/logout
└── POST   /auth/request-password-reset

用户 API (8)
├── GET    /users
├── POST   /users
├── GET    /users/{id}
├── PUT    /users/{id}
├── DELETE /users/{id}
├── POST   /users/{id}/change-password
├── POST   /users/{id}/reset-password
└── POST   /users/{id}/unlock

角色 API (7)
├── GET    /roles
├── POST   /roles
├── GET    /roles/{id}
├── PUT    /roles/{id}
├── DELETE /roles/{id}
├── POST   /users/{uid}/roles/{rid}
└── DELETE /users/{uid}/roles/{rid}

权限 API (6)
├── GET    /permissions
├── POST   /permissions
├── GET    /users/{id}/permissions
├── GET    /users/{id}/check-permission
├── POST   /roles/{rid}/permissions/{pid}
└── DELETE /roles/{rid}/permissions/{pid}

组织 API (5)
├── GET    /organizations
├── POST   /organizations
├── GET    /organizations/{id}
├── PUT    /organizations/{id}
└── DELETE /organizations/{id}

审计 API (2)
├── GET    /audit-logs
└── GET    /audit-logs/{id}

总计: 32+ API 端点
```

## 部署架构

### Docker Compose 部署
```
┌─────────────────────────────────────┐
│         Docker Network              │
│  ┌──────────┐  ┌──────────┐        │
│  │PostgreSQL│  │  Redis   │        │
│  └────┬─────┘  └────┬─────┘        │
│       │             │               │
│  ┌────▼─────────────▼─────┐        │
│  │  User Management Service│        │
│  └────────────┬────────────┘        │
│               │                     │
│  ┌────────────▼────────────┐        │
│  │      Frontend (Dev)     │        │
│  └─────────────────────────┘        │
└─────────────────────────────────────┘
```

### Kubernetes 部署
```
┌─────────────────────────────────────┐
│      Kubernetes Cluster             │
│  ┌──────────────────────────────┐   │
│  │        Ingress               │   │
│  └────────────┬─────────────────┘   │
│               │                     │
│  ┌────────────▼─────────────────┐   │
│  │  User Management Service     │   │
│  │  (Deployment + HPA)          │   │
│  │  Replicas: 3-10              │   │
│  └────┬─────────────────┬───────┘   │
│       │                 │           │
│  ┌────▼─────┐     ┌─────▼──────┐   │
│  │PostgreSQL│     │   Redis    │   │
│  │(StatefulSet)   │(Deployment)│   │
│  └──────────┘     └────────────┘   │
└─────────────────────────────────────┘
```

## 安全架构

```
┌─────────────────────────────────────┐
│         Security Layers             │
├─────────────────────────────────────┤
│ 1. Rate Limiting (API Gateway)      │
├─────────────────────────────────────┤
│ 2. JWT Authentication               │
├─────────────────────────────────────┤
│ 3. RBAC Authorization               │
├─────────────────────────────────────┤
│ 4. Multi-tenant Isolation           │
├─────────────────────────────────────┤
│ 5. Input Validation (Pydantic)      │
├─────────────────────────────────────┤
│ 6. SQL Injection Prevention (ORM)   │
├─────────────────────────────────────┤
│ 7. XSS Protection (Content Policy)  │
├─────────────────────────────────────┤
│ 8. Audit Logging                    │
└─────────────────────────────────────┘
```

## 快速导航

### 开发
- 🚀 [快速开始](QUICK_START.md)
- 📖 [开发规范](CLAUDE.md)
- 🔧 [配置说明](services/user_management/.env.example)

### 部署
- 🐳 [Docker 部署](DEPLOYMENT.md#docker-部署)
- ☸️ [Kubernetes 部署](DEPLOYMENT.md#kubernetes-部署)
- 📦 [本地部署](DEPLOYMENT.md#本地开发部署)

### API
- 📚 [API 文档](API_DOCUMENTATION.md)
- 🔐 [认证说明](API_DOCUMENTATION.md#认证)
- 🔗 [端点列表](API_DOCUMENTATION.md#用户管理)

### 测试
- 🧪 [测试指南](services/user_management/tests/)
- 📊 [覆盖率报告](services/user_management/htmlcov/)

---

**最后更新**: 2025-01-17
**维护者**: Grid AutoPilot Team
