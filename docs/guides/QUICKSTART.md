# Grid AutoPilot 快速开始指南

欢迎使用 Grid AutoPilot - 基于AI大模型的电网智能调度系统。本指南将帮助您在 10-15 分钟内搭建好本地开发环境并运行第一个示例。

## 学习目标

完成本指南后,您将能够:

- 安装和配置 Grid AutoPilot 开发环境
- 启动所有依赖服务(数据库、消息队列等)
- 运行一个完整的数据接入示例
- 验证系统各组件正常工作

## 前置条件

### 系统要求

| 组件 | 最低版本 | 推荐版本 | 用途 |
|------|---------|---------|------|
| Python | 3.11 | 3.11+ | 主要开发语言 |
| Docker | 20.10 | 24.0+ | 容器运行环境 |
| Docker Compose | 2.0 | 2.20+ | 多容器编排 |
| Git | 2.30 | 2.40+ | 版本控制 |
| 内存 | 8GB | 16GB+ | 运行多个服务 |
| 磁盘空间 | 10GB | 20GB+ | 存储镜像和数据 |

### 检查环境

在开始之前,请确认您的环境满足要求:

```bash
# 检查 Python 版本
python --version  # 应显示 Python 3.11.x 或更高

# 检查 Docker 版本
docker --version  # 应显示 Docker version 20.10.x 或更高

# 检查 Docker Compose 版本
docker-compose --version  # 应显示 version 2.x.x 或更高

# 检查 Git 版本
git --version  # 应显示 git version 2.30.x 或更高
```

如果任何命令失败或版本过低,请先安装或升级相应软件。

## 第一步:获取代码

### 克隆仓库

```bash
# 克隆项目仓库
git clone https://github.com/your-org/grid-autopilot.git

# 进入项目目录
cd grid-autopilot

# 查看项目结构
ls -l
```

预期输出:
```
drwxr-xr-x  configs/           # 配置文件
drwxr-xr-x  data/              # 数据目录
drwxr-xr-x  docs/              # 文档
drwxr-xr-x  infrastructure/    # 基础设施配置
drwxr-xr-x  scripts/           # 脚本工具
drwxr-xr-x  services/          # 微服务代码
drwxr-xr-x  shared/            # 共享代码
drwxr-xr-x  tests/             # 测试代码
-rw-r--r--  Makefile           # Make 命令
-rw-r--r--  pyproject.toml     # Python 项目配置
```

## 第二步:安装依赖

### 创建虚拟环境

我们强烈建议使用虚拟环境来隔离项目依赖:

```bash
# 创建虚拟环境
python -m venv .venv

# 激活虚拟环境 (macOS/Linux)
source .venv/bin/activate

# 激活虚拟环境 (Windows)
.venv\Scripts\activate
```

激活后,您的命令行提示符应该显示 `(.venv)` 前缀。

### 安装项目依赖

```bash
# 安装所有依赖(包括开发工具、ML库、LLM库、数据库客户端)
make install

# 或者手动安装
pip install -e ".[all]"
```

这个命令会:
- 安装项目核心依赖 (FastAPI, Pydantic 等)
- 安装开发工具 (pytest, black, ruff 等)
- 安装机器学习库 (PyTorch, Transformers 等)
- 安装 LLM 相关库 (LangChain, LangGraph 等)
- 安装数据库客户端 (PostgreSQL, Redis, Neo4j, Milvus)
- 配置 pre-commit hooks

安装过程可能需要 5-10 分钟,请耐心等待。

### 验证安装

```bash
# 验证核心库已安装
python -c "import fastapi; import torch; import langchain; print('All dependencies installed successfully!')"
```

如果没有错误输出,说明安装成功!

## 第三步:启动依赖服务

Grid AutoPilot 依赖多个后端服务。我们使用 Docker Compose 来管理这些服务。

### 启动所有服务

```bash
# 启动开发环境的所有依赖服务
make dev

# 或者手动启动
docker-compose -f infrastructure/docker/docker-compose.dev.yml up -d
```

这个命令会启动以下服务:

| 服务 | 端口 | 用途 | 访问地址 |
|------|------|------|---------|
| PostgreSQL | 5432 | 主数据库 | localhost:5432 |
| TimescaleDB | 5433 | 时序数据库 | localhost:5433 |
| Redis | 6379 | 缓存 | localhost:6379 |
| Neo4j | 7474/7687 | 图数据库 | http://localhost:7474 |
| Milvus | 19530 | 向量数据库 | localhost:19530 |
| MinIO | 9000/9001 | 对象存储 | http://localhost:9001 |
| Kafka | 9092 | 消息队列 | localhost:9092 |
| Zookeeper | 2181 | Kafka 依赖 | localhost:2181 |

### 检查服务状态

```bash
# 查看所有容器状态
docker-compose -f infrastructure/docker/docker-compose.dev.yml ps

# 预期所有服务的 State 都应该是 "Up"
```

### 等待服务就绪

首次启动时,某些服务需要时间初始化。等待约 1-2 分钟,然后检查健康状态:

```bash
# 检查 PostgreSQL
docker exec grid-autopilot-postgres pg_isready -U grid_autopilot

# 检查 Redis
docker exec grid-autopilot-redis redis-cli ping

# 应该返回 "PONG"
```

### 访问 Web 界面

某些服务提供了 Web 管理界面:

1. **Neo4j Browser** - http://localhost:7474
   - 用户名: `neo4j`
   - 密码: `dev_password`

2. **MinIO Console** - http://localhost:9001
   - 用户名: `minioadmin`
   - 密码: `minioadmin`

## 第四步:运行第一个示例

现在让我们运行一个完整的数据接入示例,模拟从 SCADA 系统获取数据并处理。

### 创建测试数据

```bash
# 创建示例数据目录
mkdir -p data/samples

# 生成测试数据
python -m scripts.generate_sample_data \
  --type scada \
  --count 1000 \
  --output data/samples/scada_data.json
```

这会生成 1000 条模拟的 SCADA 遥测数据。

### 启动数据接入服务

```bash
# 设置环境变量
export PYTHONPATH="${PYTHONPATH}:${PWD}"
export KAFKA_BOOTSTRAP_SERVERS="localhost:9092"
export POSTGRES_DSN="postgresql://grid_autopilot:dev_password@localhost:5432/grid_autopilot_dev"

# 启动数据接入服务
python -m services.gmcp.data_ingestion.main
```

您应该看到类似的输出:
```
INFO:     Started server process [12345]
INFO:     Waiting for application startup.
INFO:     Application startup complete.
INFO:     Uvicorn running on http://0.0.0.0:8001
```

**保持这个终端运行**,打开一个新终端继续。

### 发送测试数据

在新终端中:

```bash
# 激活虚拟环境
source .venv/bin/activate

# 发送数据到接入服务
python examples/send_scada_data.py \
  --file data/samples/scada_data.json \
  --endpoint http://localhost:8001/api/v1/ingest/scada
```

### 验证数据处理

```bash
# 查询 API 健康状态
curl http://localhost:8001/health

# 预期返回: {"status": "healthy"}

# 查询接入统计
curl http://localhost:8001/api/v1/metrics/stats

# 预期返回: {"total_records": 1000, "quality_score": 0.98, ...}
```

### 检查 Kafka 消息

```bash
# 查看 Kafka Topic 列表
docker exec grid-autopilot-kafka kafka-topics --bootstrap-server localhost:9092 --list

# 应该看到 "scada.raw" topic

# 消费消息查看内容
docker exec grid-autopilot-kafka kafka-console-consumer \
  --bootstrap-server localhost:9092 \
  --topic scada.raw \
  --from-beginning \
  --max-messages 5
```

如果您看到 JSON 格式的 SCADA 数据流,恭喜您!系统正常工作了!

## 第五步:运行测试

验证核心功能是否正常:

```bash
# 运行单元测试
make test

# 运行单元测试并查看覆盖率
make test-cov

# 查看覆盖率报告
open htmlcov/index.html  # macOS
xdg-open htmlcov/index.html  # Linux
```

预期结果:
- 测试通过率: 100%
- 代码覆盖率: >= 80%

## 常见问题解答

### Q1: Docker 容器启动失败怎么办?

**症状**: `docker-compose up` 报错或容器异常退出

**解决方案**:
```bash
# 查看容器日志
docker-compose -f infrastructure/docker/docker-compose.dev.yml logs <service_name>

# 常见原因:
# 1. 端口被占用 - 修改 docker-compose.dev.yml 中的端口映射
# 2. 内存不足 - 关闭其他应用,或增加 Docker 内存限制
# 3. 磁盘空间不足 - 清理 Docker 镜像: docker system prune -a
```

### Q2: Python 依赖安装失败

**症状**: `make install` 或 `pip install` 报错

**解决方案**:
```bash
# 升级 pip
pip install --upgrade pip setuptools wheel

# 清除缓存重新安装
pip cache purge
pip install -e ".[all]" --no-cache-dir

# 如果是特定包失败,可以先跳过
pip install -e ".[dev,db]"  # 只安装部分依赖
```

### Q3: 无法连接到数据库服务

**症状**: 连接 PostgreSQL/Redis 等服务超时

**解决方案**:
```bash
# 检查容器是否运行
docker ps | grep grid-autopilot

# 检查端口是否监听
netstat -an | grep 5432

# 重启服务
docker-compose -f infrastructure/docker/docker-compose.dev.yml restart postgres

# 查看详细日志
docker logs grid-autopilot-postgres
```

### Q4: 导入模块报错 "ModuleNotFoundError"

**症状**: 运行 Python 代码时找不到模块

**解决方案**:
```bash
# 确保设置了 PYTHONPATH
export PYTHONPATH="${PYTHONPATH}:${PWD}"

# 或者在项目根目录下运行
cd /path/to/grid-autopilot
python -m services.gmcp.data_ingestion.main

# 确保虚拟环境已激活
source .venv/bin/activate
```

### Q5: Kafka 消费不到消息

**症状**: Kafka topic 存在但没有消息

**解决方案**:
```bash
# 检查 Kafka 是否正常
docker logs grid-autopilot-kafka

# 检查 topic 配置
docker exec grid-autopilot-kafka kafka-topics \
  --bootstrap-server localhost:9092 \
  --describe \
  --topic scada.raw

# 重新创建 topic
docker exec grid-autopilot-kafka kafka-topics \
  --bootstrap-server localhost:9092 \
  --delete \
  --topic scada.raw

docker exec grid-autopilot-kafka kafka-topics \
  --bootstrap-server localhost:9092 \
  --create \
  --topic scada.raw \
  --partitions 3 \
  --replication-factor 1
```

## 下一步

恭喜您完成了快速开始!现在您可以:

1. **深入学习开发** - 阅读 [开发指南](./DEVELOPMENT.md) 了解如何开发新功能
2. **探索架构设计** - 查看 [架构文档](../architecture/) 理解系统设计
3. **查看 API 文档** - 访问 [API 文档](../api/) 了解接口规范
4. **运行更多示例** - 查看 `examples/` 目录下的其他示例代码
5. **参与开发** - 阅读 [贡献指南](../../CONTRIBUTING.md) 参与项目开发

## 清理环境

如果您想清理开发环境:

```bash
# 停止所有容器
docker-compose -f infrastructure/docker/docker-compose.dev.yml down

# 删除数据卷(注意:会清空所有数据)
docker-compose -f infrastructure/docker/docker-compose.dev.yml down -v

# 清理 Python 缓存
make clean

# 退出虚拟环境
deactivate
```

## 获取帮助

如果您遇到问题:

- 查看 [FAQ 文档](../FAQ.md)
- 搜索 [GitHub Issues](https://github.com/your-org/grid-autopilot/issues)
- 在 [Discussion](https://github.com/your-org/grid-autopilot/discussions) 提问
- 联系项目维护者

祝您使用愉快!
