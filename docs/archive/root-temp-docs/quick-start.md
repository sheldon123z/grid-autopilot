# Grid AutoPilot - 快速开始指南

本指南将帮助您在 5 分钟内启动 Grid AutoPilot 用户管理系统。

## 前提条件

确保您已安装以下软件：

- Docker 20.10+ 和 Docker Compose 2.0+
- **或者** Python 3.11+ 和 Node.js 18+

## 方式一：使用 Docker（推荐）

这是最简单、最快速的启动方式。

### 1. 克隆项目

```bash
git clone https://github.com/your-org/grid-autopilot.git
cd grid-autopilot
```

### 2. 配置环境变量

```bash
# 复制环境变量模板
cp .env.example .env

# 编辑环境变量（可选，使用默认值即可启动）
vim .env
```

**重要提示**: 生产环境必须修改以下配置：
- `JWT_SECRET_KEY`: JWT 密钥
- `POSTGRES_PASSWORD`: 数据库密码
- `REDIS_PASSWORD`: Redis 密码

### 3. 启动服务

```bash
# 构建并启动所有服务
docker-compose up -d

# 查看服务状态
docker-compose ps

# 查看日志
docker-compose logs -f
```

### 4. 访问应用

- **前端应用**: http://localhost:5173
- **后端 API**: http://localhost:8001
- **API 文档**: http://localhost:8001/docs

### 5. 创建第一个用户

使用 API 文档创建管理员用户：

1. 访问 http://localhost:8001/docs
2. 找到 `POST /api/v1/users` 接口
3. 点击 "Try it out"
4. 输入以下数据：

```json
{
  "username": "admin",
  "email": "admin@example.com",
  "password": "Admin123!",
  "full_name": "System Administrator",
  "organization_id": "需要先创建组织"
}
```

### 6. 登录系统

使用刚创建的账户登录：

```bash
curl -X POST http://localhost:8001/api/v1/auth/login \
  -H "Content-Type: application/json" \
  -d '{
    "username": "admin",
    "password": "Admin123!"
  }'
```

### 停止服务

```bash
# 停止所有容器
docker-compose down

# 停止并删除数据卷（警告：会删除所有数据！）
docker-compose down -v
```

## 方式二：本地开发环境

适合需要修改代码的开发者。

### 1. 安装依赖

#### macOS

```bash
# 安装 Homebrew（如未安装）
/bin/bash -c "$(curl -fsSL https://raw.githubusercontent.com/Homebrew/install/HEAD/install.sh)"

# 安装依赖
brew install python@3.11 node@18 postgresql@15 redis

# 启动服务
brew services start postgresql@15
brew services start redis
```

#### Ubuntu/Debian

```bash
# 更新包列表
sudo apt-get update

# 安装依赖
sudo apt-get install -y python3.11 python3.11-venv nodejs npm postgresql-15 redis-server

# 启动服务
sudo systemctl start postgresql
sudo systemctl start redis
```

### 2. 设置数据库

```bash
# 切换到 postgres 用户
sudo -u postgres psql

# 在 PostgreSQL shell 中执行
CREATE DATABASE grid_autopilot;
CREATE USER grid_user WITH PASSWORD 'your_password';
GRANT ALL PRIVILEGES ON DATABASE grid_autopilot TO grid_user;
\q
```

### 3. 配置环境变量

```bash
cp .env.example .env
# 编辑 .env，更新数据库连接信息
```

### 4. 安装和启动后端

```bash
cd services/user_management

# 创建虚拟环境
python3 -m venv venv
source venv/bin/activate  # Windows: venv\Scripts\activate

# 安装依赖
pip install -r requirements.txt

# 运行数据库迁移
alembic upgrade head

# 启动服务
uvicorn main:app --reload --host 0.0.0.0 --port 8000
```

后端服务将在 http://localhost:8000 启动

### 5. 安装和启动前端

在新的终端窗口中：

```bash
cd frontend

# 安装依赖
npm install

# 启动开发服务器
npm run dev
```

前端将在 http://localhost:5173 启动

## 方式三：使用 Makefile（推荐开发者）

项目提供了 Makefile 简化常用操作。

### 查看所有命令

```bash
make help
```

### 快速启动

```bash
# 安装所有依赖
make install

# 创建数据库
make db-create

# 运行数据库迁移
make db-migrate

# 启动开发服务器（需要两个终端）
# 终端 1: 启动后端
make dev-backend

# 终端 2: 启动前端
make dev-frontend
```

### 运行测试

```bash
# 运行所有测试
make test

# 只运行后端测试
make test-backend

# 只运行前端测试
make test-frontend
```

### Docker 操作

```bash
# 构建镜像
make docker-build

# 启动容器
make docker-up

# 查看日志
make docker-logs

# 停止容器
make docker-down
```

## 验证安装

### 1. 检查服务健康

```bash
# 检查后端
curl http://localhost:8000/health

# 预期响应
{"status": "healthy"}
```

### 2. 访问 API 文档

浏览器打开：
- Swagger UI: http://localhost:8000/docs
- ReDoc: http://localhost:8000/redoc

### 3. 测试前端

浏览器访问: http://localhost:5173

应该看到登录页面。

## 常见问题

### Q: 端口被占用

**错误**: `Error starting userland proxy: listen tcp 0.0.0.0:8000: bind: address already in use`

**解决**:
```bash
# 查找占用端口的进程
lsof -i :8000  # macOS/Linux
netstat -ano | findstr :8000  # Windows

# 终止进程或更改 docker-compose.yml 中的端口映射
```

### Q: 数据库连接失败

**错误**: `sqlalchemy.exc.OperationalError: could not connect to server`

**解决**:
```bash
# 检查 PostgreSQL 是否运行
sudo systemctl status postgresql  # Linux
brew services list  # macOS

# 检查连接
psql -h localhost -U grid_user -d grid_autopilot
```

### Q: Docker 容器无法启动

**解决**:
```bash
# 查看详细日志
docker-compose logs user-management

# 重新构建
docker-compose build --no-cache
docker-compose up -d
```

### Q: 前端无法连接后端

**解决**:

1. 检查 `frontend/.env` 文件中的 `VITE_API_BASE_URL`
2. 确保后端服务正在运行
3. 检查 CORS 配置（`services/user_management/config.py`）

### Q: 迁移失败

**解决**:
```bash
cd services/user_management
source venv/bin/activate

# 查看当前版本
alembic current

# 查看迁移历史
alembic history

# 标记当前版本（仅在必要时）
alembic stamp head
```

## 下一步

- 📖 阅读 [完整部署指南](DEPLOYMENT.md)
- 📚 查看 [API 文档](API_DOCUMENTATION.md)
- 🔧 了解 [开发规范](CLAUDE.md)
- 🐛 报告问题：提交 GitHub Issue

## 快速命令参考

### Docker 方式

```bash
# 启动
docker-compose up -d

# 停止
docker-compose down

# 查看日志
docker-compose logs -f

# 重启服务
docker-compose restart user-management

# 进入容器
docker-compose exec user-management sh
```

### 本地开发方式

```bash
# 后端
cd services/user_management
source venv/bin/activate
uvicorn main:app --reload

# 前端
cd frontend
npm run dev

# 数据库迁移
cd services/user_management
alembic upgrade head

# 运行测试
cd services/user_management
pytest tests/ -v
```

### Makefile 方式

```bash
make install          # 安装依赖
make db-migrate       # 数据库迁移
make dev-backend      # 启动后端
make dev-frontend     # 启动前端
make test            # 运行测试
make docker-up       # 启动 Docker
make help            # 查看所有命令
```

## 获取帮助

如有问题：

1. 查看日志文件
2. 检查环境变量配置
3. 阅读完整文档
4. 提交 GitHub Issue

---

**恭喜！您已成功启动 Grid AutoPilot 系统！** 🎉
