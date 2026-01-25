# FCDS Execution Service - Quick Start Guide

## 快速开始

### 1. 安装依赖

```bash
cd services/fcds/execution
pip install -r requirements.txt
```

### 2. 启动服务

```bash
python -m main
```

服务将在 `http://localhost:8114` 启动。

### 3. 验证服务

```bash
# 健康检查
curl http://localhost:8114/health

# 就绪检查
curl http://localhost:8114/health/ready
```

### 4. 测试API (需要JWT Token)

#### 获取Token (示例)
```bash
# 在实际环境中，从认证服务获取token
export TOKEN="your-jwt-token-here"
```

#### 创建执行
```bash
curl -X POST http://localhost:8114/v1/execution/start \
  -H "Authorization: Bearer $TOKEN" \
  -H "Content-Type: application/json" \
  -d '{
    "decision_id": "DEC_TEST_001",
    "fault_id": "FAULT_TEST_001",
    "auto_confirm_steps": false
  }'
```

响应示例:
```json
{
  "execution_id": "EXEC_DEC_TEST_001_000001",
  "decision_id": "DEC_TEST_001",
  "status": "pending",
  "progress": 0.0,
  "current_step": null,
  "message": "Execution created with 5 steps"
}
```

#### 获取执行状态
```bash
export EXEC_ID="EXEC_DEC_TEST_001_000001"

curl http://localhost:8114/v1/execution/$EXEC_ID/status \
  -H "Authorization: Bearer $TOKEN"
```

#### 暂停执行
```bash
curl -X POST http://localhost:8114/v1/execution/$EXEC_ID/pause \
  -H "Authorization: Bearer $TOKEN"
```

#### 恢复执行
```bash
curl -X POST http://localhost:8114/v1/execution/$EXEC_ID/resume \
  -H "Authorization: Bearer $TOKEN"
```

#### 获取执行日志
```bash
curl "http://localhost:8114/v1/execution/$EXEC_ID/logs?limit=50" \
  -H "Authorization: Bearer $TOKEN"
```

#### 检测异常
```bash
curl http://localhost:8114/v1/execution/$EXEC_ID/anomalies \
  -H "Authorization: Bearer $TOKEN"
```

#### 执行回滚
```bash
curl -X POST http://localhost:8114/v1/execution/$EXEC_ID/rollback \
  -H "Authorization: Bearer $TOKEN" \
  -H "Content-Type: application/json" \
  -d '{
    "execution_id": "EXEC_DEC_TEST_001_000001",
    "rollback_to_step": null,
    "reason": "Testing rollback functionality"
  }'
```

### 5. 运行测试

```bash
# 安装测试依赖
pip install pytest pytest-asyncio

# 运行测试
pytest test_basic.py -v

# 运行测试并查看覆盖率
pytest test_basic.py -v --cov=. --cov-report=html
```

### 6. Docker部署

```bash
# 构建镜像
docker build -t fcds-execution:latest .

# 运行容器
docker run -d \
  -p 8114:8114 \
  -e JWT_SECRET_KEY="your-secret-key" \
  --name fcds-execution \
  fcds-execution:latest

# 查看日志
docker logs -f fcds-execution

# 停止容器
docker stop fcds-execution
```

### 7. 配置环境变量

创建 `.env` 文件:
```bash
# 服务配置
EXECUTION_HOST=0.0.0.0
EXECUTION_PORT=8114
EXECUTION_DEBUG=false
EXECUTION_LOG_LEVEL=INFO

# JWT认证
JWT_SECRET_KEY=your-secret-key-change-in-production

# 执行配置
EXECUTION_MAX_CONCURRENT_EXECUTIONS=10
EXECUTION_STEP_TIMEOUT_SECONDS=300
EXECUTION_ENABLE_AUTO_ROLLBACK=true
EXECUTION_MAX_RETRY_ATTEMPTS=3

# 通知配置
EXECUTION_NOTIFY_ON_FAILURE=true
EXECUTION_NOTIFICATION_WEBHOOK=https://webhook.example.com
```

加载环境变量:
```bash
export $(cat .env | xargs)
python -m main
```

## 常见问题

### Q: 服务启动失败
A: 检查端口8114是否被占用:
```bash
lsof -i :8114
```

### Q: 认证失败
A: 确保JWT_SECRET_KEY配置正确，且token有效

### Q: 执行卡住
A: 检查异常检测端点，查看是否有超时告警

### Q: 如何查看详细日志
A: 设置环境变量 `EXECUTION_LOG_LEVEL=DEBUG`

## 下一步

- 阅读 [README.md](./README.md) 了解完整API文档
- 阅读 [ARCHITECTURE.md](./ARCHITECTURE.md) 了解系统架构
- 查看 [决策服务](../decision/README.md) 了解上游集成

## 技术支持

如有问题，请查看项目文档或联系开发团队。
