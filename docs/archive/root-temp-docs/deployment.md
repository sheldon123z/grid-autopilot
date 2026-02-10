# Grid AutoPilot - 部署指南

本文档详细说明了如何部署 Grid AutoPilot 用户管理系统到不同的环境。

## 目录

- [环境要求](#环境要求)
- [本地开发部署](#本地开发部署)
- [Docker 部署](#docker-部署)
- [Kubernetes 部署](#kubernetes-部署)
- [数据库迁移](#数据库迁移)
- [监控和日志](#监控和日志)
- [故障排查](#故障排查)

## 环境要求

### 最低要求

- **操作系统**: Linux (Ubuntu 20.04+), macOS 10.15+, or Windows 10+ with WSL2
- **CPU**: 2 cores
- **内存**: 4 GB RAM
- **磁盘**: 20 GB 可用空间

### 软件依赖

#### 本地开发
- Python 3.11+
- Node.js 18+
- PostgreSQL 15+
- Redis 7+
- Git

#### Docker 部署
- Docker 20.10+
- Docker Compose 2.0+

#### Kubernetes 部署
- Kubernetes 1.25+
- kubectl
- Helm 3.0+ (可选)

## 本地开发部署

### 1. 克隆仓库

```bash
git clone https://github.com/your-org/grid-autopilot.git
cd grid-autopilot
```

### 2. 配置环境变量

```bash
# 复制环境变量模板
cp .env.example .env

# 编辑环境变量
vim .env  # 或使用其他编辑器
```

**重要**: 修改以下关键配置：
- `JWT_SECRET_KEY`: 使用强随机密钥 (至少32字节)
- `POSTGRES_PASSWORD`: 数据库密码
- `REDIS_PASSWORD`: Redis 密码

### 3. 安装 PostgreSQL

#### Ubuntu/Debian
```bash
sudo apt-get update
sudo apt-get install postgresql-15 postgresql-contrib
sudo systemctl start postgresql
```

#### macOS
```bash
brew install postgresql@15
brew services start postgresql@15
```

#### 创建数据库
```bash
sudo -u postgres psql
```

在 PostgreSQL shell 中：
```sql
CREATE DATABASE grid_autopilot;
CREATE USER grid_user WITH PASSWORD 'your_password';
GRANT ALL PRIVILEGES ON DATABASE grid_autopilot TO grid_user;
\q
```

### 4. 安装 Redis

#### Ubuntu/Debian
```bash
sudo apt-get install redis-server
sudo systemctl start redis
```

#### macOS
```bash
brew install redis
brew services start redis
```

### 5. 后端服务部署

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
uvicorn main:app --host 0.0.0.0 --port 8000 --reload
```

服务将在 http://localhost:8000 启动

### 6. 前端部署

```bash
cd frontend

# 安装依赖
npm install

# 启动开发服务器
npm run dev
```

前端将在 http://localhost:5173 启动

### 7. 验证部署

访问以下 URL 验证服务：
- 后端 API 文档: http://localhost:8000/docs
- 前端应用: http://localhost:5173
- 健康检查: http://localhost:8000/health

## Docker 部署

### 1. 准备环境

```bash
# 确保 Docker 和 Docker Compose 已安装
docker --version
docker-compose --version

# 复制环境变量
cp .env.example .env
# 编辑 .env 文件，修改敏感信息
```

### 2. 构建和启动服务

```bash
# 构建所有服务
docker-compose build

# 启动所有服务
docker-compose up -d

# 查看服务状态
docker-compose ps

# 查看日志
docker-compose logs -f
```

### 3. 运行数据库迁移

```bash
# 进入 user-management 容器
docker-compose exec user-management sh

# 运行迁移
alembic upgrade head

# 退出容器
exit
```

### 4. 验证部署

```bash
# 检查服务健康状态
curl http://localhost:8001/health

# 访问 API 文档
open http://localhost:8001/docs

# 访问前端
open http://localhost:5173
```

### 5. 停止服务

```bash
# 停止所有服务
docker-compose down

# 停止并删除数据卷（警告：会删除所有数据！）
docker-compose down -v
```

## Kubernetes 部署

### 前置准备

确保你有：
1. 可访问的 Kubernetes 集群
2. 配置好的 kubectl
3. 容器镜像推送到容器仓库

### 1. 构建和推送镜像

```bash
# 构建后端镜像
cd services/user_management
docker build -t your-registry/user-management:v1.0.0 .
docker push your-registry/user-management:v1.0.0

# 构建前端镜像
cd ../../frontend
docker build --target production -t your-registry/frontend:v1.0.0 .
docker push your-registry/frontend:v1.0.0
```

### 2. 创建 Secrets

```bash
# 创建命名空间
kubectl apply -f infrastructure/k8s/namespace.yaml

# 创建 PostgreSQL 密码
kubectl create secret generic postgres-secret \
  --from-literal=POSTGRES_PASSWORD='your-strong-password' \
  -n grid-autopilot

# 创建 JWT 密钥
kubectl create secret generic user-management-secret \
  --from-literal=JWT_SECRET_KEY='your-jwt-secret-key' \
  --from-literal=DATABASE_URL='postgresql://grid_user:your-password@postgres:5432/grid_autopilot' \
  --from-literal=REDIS_URL='redis://:redis-password@redis:6379/0' \
  -n grid-autopilot

# 创建 Redis 密码
kubectl create secret generic redis-secret \
  --from-literal=REDIS_PASSWORD='your-redis-password' \
  -n grid-autopilot
```

### 3. 部署数据库和 Redis

```bash
# 部署 PostgreSQL
kubectl apply -f infrastructure/k8s/postgres-statefulset.yaml

# 等待 PostgreSQL 就绪
kubectl wait --for=condition=ready pod -l app=postgres -n grid-autopilot --timeout=300s

# 部署 Redis
kubectl apply -f infrastructure/k8s/redis-deployment.yaml

# 等待 Redis 就绪
kubectl wait --for=condition=ready pod -l app=redis -n grid-autopilot --timeout=120s
```

### 4. 部署应用服务

```bash
# 更新 deployment 文件中的镜像地址
# 编辑 infrastructure/k8s/user-management-deployment.yaml
# 将 your-registry 替换为实际的镜像仓库地址

# 部署用户管理服务
kubectl apply -f infrastructure/k8s/user-management-deployment.yaml

# 等待服务就绪
kubectl wait --for=condition=ready pod -l app=user-management -n grid-autopilot --timeout=300s

# 检查服务状态
kubectl get pods -n grid-autopilot
kubectl get svc -n grid-autopilot
```

### 5. 配置 Ingress

```bash
# 安装 ingress-nginx (如果未安装)
kubectl apply -f https://raw.githubusercontent.com/kubernetes/ingress-nginx/controller-v1.8.1/deploy/static/provider/cloud/deploy.yaml

# 部署 Ingress
kubectl apply -f infrastructure/k8s/user-management-ingress.yaml

# 获取 Ingress IP
kubectl get ingress -n grid-autopilot
```

### 6. 验证部署

```bash
# 检查所有 Pod 状态
kubectl get pods -n grid-autopilot

# 查看服务日志
kubectl logs -f deployment/user-management -n grid-autopilot

# 端口转发测试（可选）
kubectl port-forward svc/user-management 8000:8000 -n grid-autopilot
```

### 7. 扩容/缩容

```bash
# 手动扩容
kubectl scale deployment user-management --replicas=5 -n grid-autopilot

# HPA 会自动扩缩容（已在 deployment 中配置）
kubectl get hpa -n grid-autopilot
```

## 数据库迁移

### 创建新迁移

```bash
cd services/user_management

# 创建迁移
alembic revision --autogenerate -m "描述迁移内容"

# 查看迁移文件
ls alembic/versions/
```

### 应用迁移

```bash
# 查看当前版本
alembic current

# 升级到最新版本
alembic upgrade head

# 升级到特定版本
alembic upgrade <revision_id>

# 回滚一个版本
alembic downgrade -1

# 回滚到特定版本
alembic downgrade <revision_id>

# 查看迁移历史
alembic history
```

### Docker 环境中迁移

```bash
# 进入容器
docker-compose exec user-management sh

# 运行迁移
alembic upgrade head
```

### Kubernetes 环境中迁移

```bash
# 方法1: 使用 init container (已在 deployment 中配置)
# 每次 pod 启动时自动运行

# 方法2: 手动运行
kubectl exec -it deployment/user-management -n grid-autopilot -- alembic upgrade head
```

## 监控和日志

### 健康检查

```bash
# 后端健康检查
curl http://localhost:8000/health

# Kubernetes 健康检查
kubectl get pods -n grid-autopilot
kubectl describe pod <pod-name> -n grid-autopilot
```

### 日志查看

#### Docker
```bash
# 查看所有服务日志
docker-compose logs -f

# 查看特定服务日志
docker-compose logs -f user-management

# 查看最近100行日志
docker-compose logs --tail=100 user-management
```

#### Kubernetes
```bash
# 查看 Pod 日志
kubectl logs -f deployment/user-management -n grid-autopilot

# 查看特定容器日志
kubectl logs -f <pod-name> -c user-management -n grid-autopilot

# 查看之前的 Pod 日志
kubectl logs --previous <pod-name> -n grid-autopilot
```

### 性能监控

建议集成以下监控工具：

1. **Prometheus + Grafana**: 指标收集和可视化
2. **ELK Stack**: 日志聚合和分析
3. **Sentry**: 错误追踪
4. **Jaeger**: 分布式追踪

## 故障排查

### 常见问题

#### 1. 数据库连接失败

**症状**:
```
sqlalchemy.exc.OperationalError: could not connect to server
```

**解决方案**:
```bash
# 检查数据库服务状态
sudo systemctl status postgresql  # Linux
brew services list  # macOS

# 检查数据库连接
psql -h localhost -U grid_user -d grid_autopilot

# 检查环境变量
echo $DATABASE_URL
```

#### 2. Redis 连接失败

**症状**:
```
redis.exceptions.ConnectionError: Error connecting to Redis
```

**解决方案**:
```bash
# 检查 Redis 服务
redis-cli ping

# 检查 Redis 配置
redis-cli config get requirepass
```

#### 3. 迁移失败

**症状**:
```
alembic.util.exc.CommandError: Can't locate revision identified by 'xxx'
```

**解决方案**:
```bash
# 查看当前版本
alembic current

# 查看迁移历史
alembic history

# 标记当前数据库版本（仅在必要时）
alembic stamp head
```

#### 4. Docker 容器无法启动

**症状**:
```
Error response from daemon: container xxx is not running
```

**解决方案**:
```bash
# 查看容器日志
docker-compose logs user-management

# 检查容器状态
docker-compose ps

# 重新构建
docker-compose build --no-cache user-management
docker-compose up -d user-management
```

#### 5. Kubernetes Pod 崩溃

**症状**:
```
CrashLoopBackOff
```

**解决方案**:
```bash
# 查看 Pod 详情
kubectl describe pod <pod-name> -n grid-autopilot

# 查看日志
kubectl logs <pod-name> -n grid-autopilot

# 查看事件
kubectl get events -n grid-autopilot --sort-by='.lastTimestamp'
```

#### 6. 端口冲突

**症状**:
```
Error starting userland proxy: listen tcp 0.0.0.0:8000: bind: address already in use
```

**解决方案**:
```bash
# 查找占用端口的进程
sudo lsof -i :8000  # Linux/macOS
netstat -ano | findstr :8000  # Windows

# 终止进程
kill -9 <PID>  # Linux/macOS
taskkill /PID <PID> /F  # Windows
```

### 获取帮助

如果问题无法解决，请：

1. 查看完整日志
2. 检查环境变量配置
3. 提交 Issue，包含：
   - 错误信息
   - 系统环境
   - 重现步骤
   - 相关日志

## 生产环境最佳实践

### 安全

1. **使用强密码**: 所有密码至少16字符，包含大小写字母、数字和特殊字符
2. **启用 HTTPS**: 使用 Let's Encrypt 或其他 SSL 证书
3. **限制网络访问**: 使用防火墙和安全组
4. **定期更新**: 保持依赖包和系统更新
5. **备份**: 每日自动备份数据库

### 性能

1. **数据库优化**: 创建适当的索引，定期 VACUUM
2. **连接池**: 合理配置数据库连接池大小
3. **缓存**: 使用 Redis 缓存频繁访问的数据
4. **CDN**: 静态资源使用 CDN
5. **负载均衡**: 使用多个实例和负载均衡器

### 可靠性

1. **高可用**: 多实例部署，避免单点故障
2. **健康检查**: 配置 liveness 和 readiness 探针
3. **自动重启**: 配置 Pod 自动重启策略
4. **优雅关闭**: 处理 SIGTERM 信号，优雅关闭连接
5. **监控告警**: 设置关键指标告警

## 附录

### 环境变量完整列表

参见 `.env.example` 文件

### 端口使用

- **8000**: 后端 API (本地)
- **8001**: 后端 API (Docker)
- **5173**: 前端开发服务器
- **5432**: PostgreSQL
- **6379**: Redis
- **80/443**: Nginx/Ingress

### 资源要求

#### 开发环境
- CPU: 2 cores
- Memory: 4 GB

#### 生产环境（单实例）
- CPU: 4 cores
- Memory: 8 GB
- Storage: 50 GB

#### 生产环境（高可用，3个实例）
- CPU: 12 cores
- Memory: 24 GB
- Storage: 200 GB
