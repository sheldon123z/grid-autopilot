# FCDS Execution Service

执行监控服务 - 监控和控制故障处置决策的执行过程。

## 功能概述

1. **执行状态跟踪** - 跟踪方案执行的整体状态和进度
2. **步骤完成确认** - 确认每个执行步骤的完成情况
3. **异常检测和告警** - 检测执行过程中的异常情况
4. **回滚操作** - 支持执行失败后的回滚操作
5. **执行日志记录** - 记录完整的执行日志

## 状态机设计

```
PENDING → RUNNING → COMPLETED
           ↓           ↓
        PAUSED     FAILED
           ↓
        ROLLBACK → CANCELLED
```

### 执行状态 (ExecutionStatus)

- `PENDING` - 等待开始
- `RUNNING` - 正在执行
- `PAUSED` - 已暂停
- `COMPLETED` - 执行成功
- `FAILED` - 执行失败
- `ROLLBACK` - 回滚中
- `CANCELLED` - 已取消

### 步骤状态 (StepStatus)

- `PENDING` - 未开始
- `RUNNING` - 执行中
- `COMPLETED` - 已完成
- `FAILED` - 执行失败
- `SKIPPED` - 已跳过
- `ROLLED_BACK` - 已回滚

## API 端点

### 健康检查

- `GET /health` - 详细健康检查
- `GET /health/live` - 存活探测
- `GET /health/ready` - 就绪探测

### 执行控制

#### 开始执行
```http
POST /v1/execution/start
```

请求体:
```json
{
  "decision_id": "DEC_FAULT001_000001",
  "fault_id": "FAULT001",
  "operator_id": "user123",
  "auto_confirm_steps": false
}
```

响应:
```json
{
  "execution_id": "EXEC_DEC_FAULT001_000001_000001",
  "decision_id": "DEC_FAULT001_000001",
  "status": "pending",
  "progress": 0.0,
  "current_step": null,
  "message": "Execution created with 5 steps"
}
```

#### 暂停执行
```http
POST /v1/execution/{execution_id}/pause
```

#### 恢复执行
```http
POST /v1/execution/{execution_id}/resume
```

#### 取消执行
```http
POST /v1/execution/{execution_id}/cancel
```

#### 确认步骤完成
```http
POST /v1/execution/{execution_id}/steps/{step_id}/confirm
```

请求体:
```json
{
  "step_id": "EXEC_xxx_STEP_001",
  "result": {
    "status": "success",
    "actions_completed": 1
  },
  "notes": "Step completed successfully"
}
```

### 执行监控

#### 获取执行状态
```http
GET /v1/execution/{execution_id}/status
```

响应:
```json
{
  "execution_id": "EXEC_xxx",
  "decision_id": "DEC_xxx",
  "fault_id": "FAULT001",
  "status": "running",
  "progress": 0.6,
  "total_steps": 5,
  "completed_steps": 3,
  "failed_steps": 0,
  "current_step_number": 4,
  "created_at": "2026-01-25T10:00:00Z",
  "started_at": "2026-01-25T10:01:00Z",
  "completed_at": null,
  "duration_seconds": 120.5,
  "current_step": {
    "step_id": "EXEC_xxx_STEP_004",
    "step_number": 4,
    "name": "Transfer load to backup line",
    "status": "running",
    "start_time": "2026-01-25T10:02:00Z"
  }
}
```

#### 获取执行日志
```http
GET /v1/execution/{execution_id}/logs?level=INFO&limit=100
```

参数:
- `level` - 日志级别过滤 (INFO, WARNING, ERROR)
- `step_id` - 按步骤ID过滤
- `limit` - 最大返回数量 (默认1000)

响应:
```json
{
  "execution_id": "EXEC_xxx",
  "logs": [
    {
      "timestamp": "2026-01-25T10:01:00Z",
      "level": "INFO",
      "message": "Execution started",
      "step_id": null,
      "metadata": {}
    },
    {
      "timestamp": "2026-01-25T10:01:05Z",
      "level": "INFO",
      "message": "Step 1 completed",
      "step_id": "EXEC_xxx_STEP_001",
      "metadata": {"duration": 5.2}
    }
  ],
  "total_count": 12
}
```

#### 检测异常
```http
GET /v1/execution/{execution_id}/anomalies
```

响应:
```json
{
  "execution_id": "EXEC_xxx",
  "anomaly_count": 2,
  "anomalies": [
    {
      "type": "step_timeout_warning",
      "severity": "warning",
      "step_id": "EXEC_xxx_STEP_003",
      "message": "Step 3 has been running for 320 seconds",
      "detected_at": "2026-01-25T10:05:00Z"
    },
    {
      "type": "multiple_failures",
      "severity": "critical",
      "message": "2 steps have failed",
      "failed_steps": ["EXEC_xxx_STEP_001", "EXEC_xxx_STEP_002"],
      "detected_at": "2026-01-25T10:06:00Z"
    }
  ]
}
```

### 回滚操作

#### 执行回滚
```http
POST /v1/execution/{execution_id}/rollback
```

请求体:
```json
{
  "execution_id": "EXEC_xxx",
  "rollback_to_step": 2,
  "reason": "Step 3 failed, rolling back to safe state"
}
```

参数:
- `rollback_to_step` - 回滚到指定步骤 (null = 回滚全部)
- `reason` - 回滚原因

响应:
```json
{
  "execution_id": "EXEC_xxx",
  "rollback_status": "success",
  "steps_rolled_back": 3,
  "message": "Rolled back 3/3 steps",
  "errors": []
}
```

## 配置选项

### 执行配置 (ExecutionConfig)

```python
max_concurrent_executions: int = 10    # 最大并发执行数
step_timeout_seconds: int = 300        # 步骤超时时间（秒）
enable_auto_rollback: bool = True      # 启用自动回滚
max_retry_attempts: int = 3            # 最大重试次数
```

### 通知配置 (NotificationConfig)

```python
notify_on_failure: bool = True         # 失败时发送通知
notify_on_completion: bool = False     # 完成时发送通知
notification_webhook: str | None       # 通知Webhook URL
```

## 使用示例

### 1. 启动执行

```python
import httpx

# 创建执行
response = httpx.post(
    "http://localhost:8114/v1/execution/start",
    json={
        "decision_id": "DEC_FAULT001_000001",
        "fault_id": "FAULT001",
        "auto_confirm_steps": True
    },
    headers={"Authorization": "Bearer <token>"}
)

execution = response.json()
execution_id = execution["execution_id"]
```

### 2. 监控执行进度

```python
# 获取执行状态
status = httpx.get(
    f"http://localhost:8114/v1/execution/{execution_id}/status",
    headers={"Authorization": "Bearer <token>"}
).json()

print(f"Progress: {status['progress'] * 100:.1f}%")
print(f"Current step: {status['current_step_number']}/{status['total_steps']}")
```

### 3. 检测异常

```python
# 检测异常
anomalies = httpx.get(
    f"http://localhost:8114/v1/execution/{execution_id}/anomalies",
    headers={"Authorization": "Bearer <token>"}
).json()

if anomalies["anomaly_count"] > 0:
    print(f"Warning: {anomalies['anomaly_count']} anomalies detected!")
    for anomaly in anomalies["anomalies"]:
        print(f"- [{anomaly['severity']}] {anomaly['message']}")
```

### 4. 执行回滚

```python
# 回滚执行
rollback_result = httpx.post(
    f"http://localhost:8114/v1/execution/{execution_id}/rollback",
    json={
        "execution_id": execution_id,
        "rollback_to_step": None,  # 回滚全部
        "reason": "Execution failed, rolling back all changes"
    },
    headers={"Authorization": "Bearer <token>"}
).json()

print(f"Rollback status: {rollback_result['rollback_status']}")
print(f"Steps rolled back: {rollback_result['steps_rolled_back']}")
```

## 运行服务

### 开发模式

```bash
cd services/fcds/execution
pip install -r requirements.txt
python -m main
```

服务将在 `http://localhost:8114` 启动。

### Docker 部署

```bash
docker build -t fcds-execution:latest .
docker run -p 8114:8114 fcds-execution:latest
```

### 环境变量

```bash
# JWT密钥
export JWT_SECRET_KEY="your-secret-key"

# 服务配置
export EXECUTION_HOST="0.0.0.0"
export EXECUTION_PORT=8114
export EXECUTION_DEBUG=false

# 执行配置
export EXECUTION_MAX_CONCURRENT_EXECUTIONS=10
export EXECUTION_STEP_TIMEOUT_SECONDS=300
export EXECUTION_ENABLE_AUTO_ROLLBACK=true

# 通知配置
export EXECUTION_NOTIFY_ON_FAILURE=true
export EXECUTION_NOTIFICATION_WEBHOOK="https://webhook.example.com"
```

## 架构设计

### 组件关系

```
┌─────────────────┐
│   FastAPI App   │
└────────┬────────┘
         │
    ┌────┴────┐
    │         │
┌───▼───┐ ┌──▼──────┐ ┌───────────┐
│Executor│ │Monitor  │ │Rollback   │
│Engine  │ │         │ │Manager    │
└────────┘ └─────────┘ └───────────┘
    │         │            │
    └─────────┴────────────┘
              │
    ┌─────────▼─────────┐
    │ Execution Records │
    └───────────────────┘
```

### 核心类

1. **ExecutionEngine** - 执行引擎
   - 管理执行生命周期
   - 控制步骤执行
   - 处理暂停/恢复/取消

2. **ExecutionMonitor** - 执行监控器
   - 跟踪执行状态
   - 记录执行日志
   - 检测异常情况

3. **RollbackManager** - 回滚管理器
   - 检查回滚可行性
   - 执行回滚操作
   - 记录回滚历史

## 测试

```bash
# 运行测试
pytest tests/fcds/execution/

# 测试覆盖率
pytest --cov=services/fcds/execution tests/fcds/execution/
```

## 监控指标

服务提供以下监控指标：

- `execution_total` - 总执行数
- `execution_active` - 活动执行数
- `execution_completed` - 完成执行数
- `execution_failed` - 失败执行数
- `rollback_total` - 总回滚数
- `anomaly_detections` - 异常检测数

## 故障排查

### 执行卡住不动

检查异常检测端点，查看是否有超时告警：
```bash
curl http://localhost:8114/v1/execution/{execution_id}/anomalies
```

### 回滚失败

查看执行日志，确认失败原因：
```bash
curl http://localhost:8114/v1/execution/{execution_id}/logs?level=ERROR
```

### 服务不可用

检查健康状态：
```bash
curl http://localhost:8114/health
```

## 相关服务

- **decision** - 决策生成服务 (端口 8080)
- **evaluation** - 方案评估服务 (端口 8113)
- **explanation** - 方案解释服务 (端口未定)

## 开发规范

- 遵循 PEP 8 代码风格
- 使用 Pydantic v2 进行数据验证
- 所有端点需要 JWT 认证
- 使用分布式追踪记录请求

## 许可证

内部项目，版权所有。
