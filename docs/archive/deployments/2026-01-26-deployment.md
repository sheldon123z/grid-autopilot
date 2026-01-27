# 部署总结 - 2026年1月26日

## 概述

本次部署成功将 Grid AutoPilot 系统的后端（user-management 服务）和前端部署到生产环境：
- **后端**: Railway 平台
- **前端**: Vercel 平台

## 部署结果

### 🚀 后端服务 (Railway)

| 项目 | 配置 |
|------|------|
| **平台** | Railway |
| **服务名称** | grid-autopilot-api |
| **生产 URL** | https://grid-autopilot-api-production-e516.up.railway.app |
| **健康检查** | https://grid-autopilot-api-production-e516.up.railway.app/health |
| **数据库** | PostgreSQL (Railway 提供) |
| **运行时** | Python 3.11 |
| **框架** | FastAPI + uvicorn |
| **状态** | ✅ 运行正常 |

**健康检查响应**:
```json
{
  "status": "healthy",
  "service": "user-management",
  "version": "0.1.0"
}
```

### 🌐 前端应用 (Vercel)

| 项目 | 配置 |
|------|------|
| **平台** | Vercel |
| **项目名称** | frontend |
| **生产 URL** | https://frontend-iota-black-43.vercel.app |
| **框架** | Vite + React 18 + TypeScript |
| **状态** | ✅ 部署成功 |
| **API 代理** | ✅ 已配置并工作正常 |

**API 代理规则**:
- 前端 `/api/*` → 后端 `/api/*`
- 示例：`https://frontend-iota-black-43.vercel.app/api/v1/permissions`

## 部署过程

### 阶段 1: 后端部署到 Railway

#### 1.1 初始设置
- 安装 Railway CLI
- 登录 Railway 账户
- 创建新项目并链接 GitHub 仓库

#### 1.2 遇到的问题及解决方案

##### 问题 1: PORT 环境变量未解析
**错误**:
```
Invalid value for '--port': '$PORT' is not a valid integer
```

**原因**: `railway.json` 中的 `startCommand` 没有使用 shell 包裹，导致 `$PORT` 被当作字面字符串。

**解决方案**:
```json
{
  "startCommand": "sh -c 'uvicorn main:app --host 0.0.0.0 --port ${PORT:-8000}'"
}
```

##### 问题 2: Docker 权限错误
**错误**:
```
sh: 1: alembic: Permission denied
```

**原因**: Python 依赖安装到 `/root/.local`，但容器以非 root 用户 `appuser` 运行。

**解决方案**: 修改 Dockerfile，将依赖安装到系统路径 `/usr/local`
```dockerfile
# Builder stage
RUN pip install --no-cache-dir --prefix=/install -r requirements.txt

# Production stage
COPY --from=builder /install /usr/local
```

##### 问题 3: 数据库迁移索引错误
**错误**:
```
column "organization_id" does not exist
```

**原因**: Alembic 迁移文件尝试在 `permissions` 表上创建索引，但该表没有 `organization_id` 字段。

**解决方案**: 移除迁移文件 `002_add_organization_indexes.py` 中的无效索引创建代码（第 57-60 行和第 103 行）。

##### 问题 4: 缺少共享模块
**错误**:
```
ModuleNotFoundError: No module named 'shared'
```

**原因**: Docker 构建上下文仅包含 `services/user-management`，不包含项目根目录的 `shared/` 目录。

**解决方案**:
- 创建本地 `repositories/base.py`，复制 `BaseRepository` 代码
- 更新所有 repository 文件的导入：
  ```python
  # 旧的导入
  from shared.db.repositories import BaseRepository

  # 新的导入
  from .base import BaseRepository
  ```

##### 问题 5: CORS_ORIGINS 环境变量解析错误
**错误**:
```
pydantic_settings.sources.SettingsError: error parsing value for field "CORS_ORIGINS"
```

**原因**: Railway 设置的环境变量是逗号分隔字符串（`https://...,http://...`），但 pydantic_settings 先尝试 JSON 解析，失败后才会调用验证器。

**解决方案**: 在 `config.py` 中添加模块级预处理函数
```python
def _preprocess_env_vars():
    """在 pydantic_settings 解析之前预处理环境变量"""
    list_fields = ["CORS_ORIGINS", "RATE_LIMIT_TRUSTED_IPS", "READ_REPLICA_URLS"]

    for field in list_fields:
        env_value = os.environ.get(field)
        if env_value and not env_value.strip().startswith("["):
            # 转换逗号分隔字符串为 JSON 数组
            items = [item.strip() for item in env_value.split(",") if item.strip()]
            os.environ[field] = str(items).replace("'", '"')

# 必须在 Settings 类实例化前调用
_preprocess_env_vars()
```

##### 问题 6: DATABASE_URL 驱动不兼容
**错误**:
```
sqlalchemy.exc.InvalidRequestError: The asyncio extension requires an async driver to be used.
The loaded 'psycopg2' is not async.
```

**原因**: Railway 提供的 `DATABASE_URL` 使用 `postgresql://` 前缀（psycopg2 同步驱动），但代码使用 `create_async_engine()` 需要 asyncpg 驱动。

**解决方案**: 扩展 `_preprocess_env_vars()` 函数自动转换 URL 格式
```python
def _preprocess_env_vars():
    # ... (上面的代码) ...

    # 转换 DATABASE_URL 使用 asyncpg 驱动
    db_url = os.environ.get("DATABASE_URL")
    if db_url:
        if db_url.startswith("postgresql://"):
            os.environ["DATABASE_URL"] = db_url.replace("postgresql://", "postgresql+asyncpg://", 1)
        elif db_url.startswith("postgres://"):
            os.environ["DATABASE_URL"] = db_url.replace("postgres://", "postgresql+asyncpg://", 1)
```

### 阶段 2: 前端部署到 Vercel

#### 2.1 初始设置
- 安装 Vercel CLI
- 链接到 Vercel 项目

#### 2.2 遇到的问题及解决方案

##### 问题 1: Vercel rewrites 不支持环境变量
**尝试的配置**（失败）:
```json
{
  "rewrites": [
    {
      "source": "/api/:path*",
      "destination": "${BACKEND_URL}/api/:path*"
    }
  ]
}
```

**原因**: Vercel 的 `rewrites` 配置不支持 `${VAR}` 语法进行环境变量替换。

**解决方案**: 使用硬编码的后端 URL
```json
{
  "rewrites": [
    {
      "source": "/api/:path*",
      "destination": "https://grid-autopilot-api-production-e516.up.railway.app/api/:path*"
    }
  ]
}
```

##### 问题 2: GitHub Actions 计费问题
**错误**:
```
The job was not started because recent account payments have failed or
your spending limit needs to be increased.
```

**解决方案**: 使用本地 Vercel CLI 手动部署
```bash
cd frontend
vercel --prod --yes
```

## 最终配置

### Railway 配置

**文件**: `/services/user-management/railway.json`
```json
{
  "$schema": "https://railway.app/railway.schema.json",
  "build": {
    "builder": "DOCKERFILE",
    "dockerfilePath": "services/user-management/Dockerfile",
    "dockerContext": "services/user-management"
  },
  "deploy": {
    "numReplicas": 1,
    "startCommand": "sh -c 'uvicorn main:app --host 0.0.0.0 --port ${PORT:-8000}'",
    "healthcheckPath": "/health",
    "healthcheckTimeout": 30,
    "restartPolicyType": "ON_FAILURE",
    "restartPolicyMaxRetries": 3
  }
}
```

**环境变量**:
| 变量名 | 说明 | 来源 |
|--------|------|------|
| `DATABASE_URL` | PostgreSQL 连接字符串 | Railway 自动生成 |
| `PORT` | 服务端口 | Railway 自动分配 |
| `JWT_SECRET_KEY` | JWT 签名密钥 | 手动配置 |
| `CORS_ORIGINS` | 允许的跨域源 | 手动配置 |

配置命令：
```bash
railway variables set JWT_SECRET_KEY="your-secret-key"
railway variables set CORS_ORIGINS="https://frontend-iota-black-43.vercel.app,http://localhost:5173"
```

### Vercel 配置

**文件**: `/frontend/vercel.json`
```json
{
  "$schema": "https://openapi.vercel.sh/vercel.json",
  "framework": "vite",
  "buildCommand": "npm run build",
  "outputDirectory": "dist",
  "installCommand": "npm ci",
  "devCommand": "npm run dev",
  "rewrites": [
    {
      "source": "/api/:path*",
      "destination": "https://grid-autopilot-api-production-e516.up.railway.app/api/:path*"
    },
    {
      "source": "/((?!assets|favicon).*)",
      "destination": "/index.html"
    }
  ],
  "headers": [
    {
      "source": "/assets/(.*)",
      "headers": [
        {
          "key": "Cache-Control",
          "value": "public, max-age=31536000, immutable"
        }
      ]
    },
    {
      "source": "/(.*)",
      "headers": [
        {
          "key": "X-Content-Type-Options",
          "value": "nosniff"
        },
        {
          "key": "X-Frame-Options",
          "value": "DENY"
        },
        {
          "key": "X-XSS-Protection",
          "value": "1; mode=block"
        }
      ]
    }
  ]
}
```

**环境变量** (可选，当前未使用):
| 变量名 | 说明 | 环境 |
|--------|------|------|
| `BACKEND_URL` | 后端 API URL | Production/Preview/Development |

配置命令：
```bash
cd frontend
echo "https://grid-autopilot-api-production-e516.up.railway.app" | vercel env add BACKEND_URL production
```

## 验证测试

### 后端测试

```bash
# 健康检查
curl https://grid-autopilot-api-production-e516.up.railway.app/health
# 响应: {"status":"healthy","service":"user-management","version":"0.1.0"}

# API 文档
open https://grid-autopilot-api-production-e516.up.railway.app/docs

# 测试 API（需要认证）
curl https://grid-autopilot-api-production-e516.up.railway.app/api/v1/permissions
# 响应: {"detail":"Not authenticated"}  ✅ 符合预期
```

### 前端测试

```bash
# 访问前端
open https://frontend-iota-black-43.vercel.app

# 测试 API 代理
curl https://frontend-iota-black-43.vercel.app/api/v1/permissions
# 响应: {"detail":"Not authenticated"}  ✅ 代理工作正常
```

### 前后端集成测试

1. 访问前端登录页面：`https://frontend-iota-black-43.vercel.app`
2. 注册新用户
3. 登录系统
4. 验证所有 API 调用通过前端代理到达后端

## 部署命令速查

### Railway 部署

```bash
# 安装 Railway CLI
npm install -g @railway/cli

# 登录
railway login

# 链接项目
railway link

# 查看服务状态
railway status

# 查看日志
railway logs

# 设置环境变量
railway variables set KEY=VALUE

# 重新部署（自动触发）
git push origin main
```

### Vercel 部署

```bash
# 安装 Vercel CLI
npm install -g vercel

# 链接项目
cd frontend
vercel link

# 部署到生产环境
vercel --prod

# 查看环境变量
vercel env ls

# 添加环境变量
echo "value" | vercel env add VAR_NAME production

# 查看部署列表
vercel ls
```

## 故障排查

### 后端问题

#### 服务无法启动
1. 检查 Railway 日志：`railway logs`
2. 验证环境变量是否正确设置
3. 检查数据库连接：`railway variables | grep DATABASE_URL`

#### 数据库连接失败
```bash
# 检查 DATABASE_URL 格式
railway variables | grep DATABASE_URL

# 应该包含 postgresql+asyncpg:// 前缀
# 如果不是，检查 config.py 的 _preprocess_env_vars() 函数
```

#### CORS 错误
```bash
# 检查 CORS_ORIGINS 配置
railway variables | grep CORS_ORIGINS

# 应该包含前端域名
railway variables set CORS_ORIGINS="https://frontend-iota-black-43.vercel.app,http://localhost:5173"
```

### 前端问题

#### API 调用失败
1. 检查浏览器控制台的网络请求
2. 验证 `vercel.json` 中的 rewrites 配置
3. 测试后端 URL 是否可直接访问：
   ```bash
   curl https://grid-autopilot-api-production-e516.up.railway.app/health
   ```

#### 构建失败
```bash
# 本地测试构建
cd frontend
npm ci
npm run build

# 检查构建日志
vercel --prod --debug
```

#### 环境变量未生效
```bash
# 拉取环境变量到本地
vercel env pull .env.production --environment=production

# 检查变量值
cat .env.production
```

## 安全建议

1. **更改默认密钥**: Railway 上的 `JWT_SECRET_KEY` 应该使用强随机密钥
   ```bash
   # 生成安全密钥
   python -c "import secrets; print(secrets.token_urlsafe(64))"

   # 设置到 Railway
   railway variables set JWT_SECRET_KEY="生成的密钥"
   ```

2. **启用 HTTPS**: 两个平台都默认启用 HTTPS，无需额外配置

3. **限制 CORS**: 仅允许前端域名访问后端
   ```bash
   railway variables set CORS_ORIGINS="https://frontend-iota-black-43.vercel.app"
   ```

4. **环境隔离**: 为开发/测试/生产使用不同的环境
   - 开发：本地运行
   - 测试：Railway staging 环境
   - 生产：Railway production 环境

## 性能优化

### 后端优化
- ✅ 使用连接池（已配置）
- ✅ 异步 I/O（FastAPI + asyncpg）
- ⚠️ 建议添加 Redis 缓存
- ⚠️ 建议配置 CDN（CloudFlare）

### 前端优化
- ✅ 代码分割（Vite 自动）
- ✅ 资源压缩（gzip）
- ✅ 静态资源缓存（1年）
- ⚠️ 建议启用 Vercel Analytics

## 监控与日志

### Railway 监控
- 访问 Railway 控制台查看：
  - CPU/内存使用率
  - 请求数量和延迟
  - 错误日志

### Vercel 监控
- 访问 Vercel 控制台查看：
  - 部署历史
  - 构建日志
  - 访问统计

### 建议集成
- **错误追踪**: Sentry
- **性能监控**: New Relic / Datadog
- **日志聚合**: Logtail / Papertrail

## 后续改进

### 短期（1-2周）
- [ ] 配置自定义域名
- [ ] 启用 Vercel Analytics
- [ ] 设置监控告警
- [ ] 编写 E2E 测试

### 中期（1个月）
- [ ] 配置 Redis 缓存层
- [ ] 实现 CI/CD 自动化
- [ ] 添加性能监控
- [ ] 配置备份策略

### 长期（3个月）
- [ ] 实施蓝绿部署
- [ ] 配置 CDN 加速
- [ ] 优化数据库查询
- [ ] 实现分布式追踪

## 参考文档

- [Railway 部署文档](https://docs.railway.app/)
- [Vercel 部署文档](https://vercel.com/docs)
- [FastAPI 部署指南](https://fastapi.tiangolo.com/deployment/)
- [Vite 生产构建](https://vitejs.dev/guide/build.html)

## 变更历史

| 日期 | 变更内容 | 负责人 |
|------|---------|--------|
| 2026-01-26 | 初始部署到 Railway 和 Vercel | Claude Code |
| 2026-01-26 | 修复所有环境变量和配置问题 | Claude Code |
| 2026-01-26 | 验证前后端集成 | Claude Code |

---

**文档版本**: 1.0
**最后更新**: 2026-01-26
**维护者**: Claude Code / xiaodongzheng
