# FCDS Execution Service Architecture

## 系统架构图

```mermaid
graph TB
    subgraph "API Layer"
        API[FastAPI Application]
    end

    subgraph "Core Components"
        Engine[Execution Engine]
        Monitor[Execution Monitor]
        Rollback[Rollback Manager]
    end

    subgraph "Data Models"
        Record[Execution Record]
        Step[Execution Step]
        Action[Rollback Action]
    end

    subgraph "External Services"
        Decision[Decision Service]
        Control[Control Systems]
        Notify[Notification Service]
    end

    API --> Engine
    API --> Monitor
    API --> Rollback

    Engine --> Record
    Engine --> Step
    Monitor --> Record
    Rollback --> Action

    Engine --> Control
    Monitor --> Notify

    Decision -->|Decision Plan| API
```

## 执行流程图

```mermaid
sequenceDiagram
    participant Client
    participant API
    participant Engine
    participant Monitor
    participant Control as Control Systems

    Client->>API: POST /v1/execution/start
    API->>Engine: start_execution()
    Engine->>Monitor: log_event("Execution created")
    Engine-->>API: ExecutionRecord
    API-->>Client: 201 Created

    loop For each step
        Engine->>Monitor: log_event("Executing step N")
        Engine->>Control: Execute actions
        Control-->>Engine: Result
        Engine->>Monitor: log_event("Step N completed")

        opt Anomaly detected
            Monitor->>Monitor: detect_anomalies()
            Monitor->>Notify: Send alert
        end

        opt Failure
            Engine->>Rollback: execute_rollback()
            Rollback->>Control: Rollback actions
        end
    end

    Engine->>Monitor: log_event("Execution completed")
    Engine-->>API: Updated ExecutionRecord
```

## 状态机图

```mermaid
stateDiagram-v2
    [*] --> PENDING: Create execution

    PENDING --> RUNNING: Start execution

    RUNNING --> PAUSED: Pause request
    RUNNING --> COMPLETED: All steps done
    RUNNING --> FAILED: Step fails
    RUNNING --> CANCELLED: Cancel request

    PAUSED --> RUNNING: Resume request
    PAUSED --> CANCELLED: Cancel request

    FAILED --> ROLLBACK: Auto-rollback enabled
    CANCELLED --> ROLLBACK: Rollback requested

    ROLLBACK --> [*]
    COMPLETED --> [*]
```

## 核心组件说明

### 1. Execution Engine

**职责:**
- 管理执行生命周期
- 协调步骤执行
- 处理暂停/恢复/取消操作

**关键方法:**
```python
def start_execution(request, steps) -> ExecutionRecord
async def execute_step(execution_id, step_id) -> dict
async def execute_all_steps(execution_id) -> ExecutionRecord
def pause_execution(execution_id) -> ExecutionRecord
def resume_execution(execution_id) -> ExecutionRecord
def cancel_execution(execution_id) -> ExecutionRecord
def confirm_step(execution_id, step_id, result) -> ExecutionStep
```

### 2. Execution Monitor

**职责:**
- 跟踪执行状态和进度
- 记录执行日志
- 检测异常情况

**关键方法:**
```python
def get_execution_status(execution) -> ExecutionStatusResponse
def get_step_progress(execution) -> dict
def detect_anomalies(execution) -> list[dict]
def log_event(execution_id, level, message, **kwargs) -> None
def get_execution_logs(execution_id, **filters) -> list[ExecutionLogEntry]
```

**异常检测类型:**
- 步骤超时告警 (step_timeout_warning)
- 多步骤失败 (multiple_failures)
- 执行超时告警 (execution_timeout_warning)
- 步骤卡住 (stuck_step)

### 3. Rollback Manager

**职责:**
- 检查回滚可行性
- 执行回滚操作
- 记录回滚历史

**关键方法:**
```python
def can_rollback(execution) -> tuple[bool, str]
async def execute_rollback(execution, rollback_to_step) -> dict
async def _rollback_step(execution_id, step_id) -> dict
def get_rollback_actions(execution_id) -> list[RollbackAction]
def get_rollback_history(execution_id) -> dict
```

## 数据模型

### ExecutionRecord
```python
{
    "execution_id": "EXEC_DEC_xxx_xxxxxx",
    "decision_id": "DEC_xxx",
    "fault_id": "FAULT_xxx",
    "status": "running",
    "steps": [ExecutionStep...],
    "current_step_index": 2,
    "created_at": "2026-01-25T10:00:00Z",
    "started_at": "2026-01-25T10:01:00Z",
    "operator_id": "user123",
    "organization_id": "org456"
}
```

### ExecutionStep
```python
{
    "step_id": "EXEC_xxx_STEP_001",
    "step_number": 1,
    "name": "Isolate faulty line",
    "status": "completed",
    "start_time": "2026-01-25T10:01:00Z",
    "end_time": "2026-01-25T10:01:05Z",
    "duration_seconds": 5.2,
    "result": {"status": "success"},
    "retry_count": 0,
    "max_retries": 3
}
```

### RollbackAction
```python
{
    "action_id": "ROLLBACK_xxx_xxxxxx",
    "step_id": "EXEC_xxx_STEP_001",
    "rollback_command": "ROLLBACK_STEP:EXEC_xxx_STEP_001",
    "executed": true,
    "execution_time": "2026-01-25T10:05:00Z",
    "result": {"status": "success"}
}
```

## 配置管理

### 环境变量
```bash
# 服务配置
EXECUTION_HOST=0.0.0.0
EXECUTION_PORT=8114
EXECUTION_DEBUG=false
EXECUTION_LOG_LEVEL=INFO

# JWT认证
JWT_SECRET_KEY=your-secret-key

# 执行配置
EXECUTION_MAX_CONCURRENT_EXECUTIONS=10
EXECUTION_STEP_TIMEOUT_SECONDS=300
EXECUTION_ENABLE_AUTO_ROLLBACK=true
EXECUTION_MAX_RETRY_ATTEMPTS=3

# 通知配置
EXECUTION_NOTIFY_ON_FAILURE=true
EXECUTION_NOTIFY_ON_COMPLETION=false
EXECUTION_NOTIFICATION_WEBHOOK=https://webhook.example.com

# 存储配置
EXECUTION_ENABLE_PERSISTENCE=true
EXECUTION_MAX_HISTORY_DAYS=30
```

## 性能考虑

### 并发控制
- 最大并发执行数: 10 (可配置)
- 使用异步I/O处理多个执行
- 避免阻塞操作

### 超时处理
- 步骤超时: 300秒 (可配置)
- 执行总超时: 1800秒
- 超时后自动标记为失败

### 资源管理
- 定期清理历史记录 (默认30天)
- 限制内存中的执行记录数量
- 日志轮转防止磁盘溢出

## 安全考虑

### 认证授权
- 所有API端点需要JWT认证
- 基于组织ID的资源隔离
- 操作审计日志

### 回滚安全
- 回滚操作需要明确授权
- 记录回滚原因和操作者
- 防止级联回滚

## 监控指标

### 关键指标
```
execution_total{status="completed|failed|cancelled"}
execution_active_count
execution_duration_seconds{quantile="0.5|0.9|0.99"}
step_duration_seconds{quantile="0.5|0.9|0.99"}
rollback_total{status="success|partial|failed"}
anomaly_detection_count{type="timeout|stuck|multiple_failures"}
```

### 健康检查
- Liveness: 服务进程是否存活
- Readiness: 所有组件是否就绪
- Health: 详细健康状态

## 集成接口

### 上游服务
- **Decision Service** - 接收决策方案
- **Evaluation Service** - 获取评估结果

### 下游服务
- **Control Systems** - 执行实际控制操作
- **Notification Service** - 发送告警通知

### 数据存储
- **PostgreSQL** - 执行记录持久化 (可选)
- **Redis** - 缓存和会话管理 (可选)

## 扩展性设计

### 水平扩展
- 无状态设计，易于水平扩展
- 通过负载均衡器分发请求
- 共享存储或分布式缓存

### 插件化
- 可扩展的回滚策略
- 可定制的异常检测规则
- 可配置的通知渠道

## 未来改进

1. **持久化存储** - 集成PostgreSQL/MongoDB
2. **分布式锁** - 使用Redis实现分布式锁
3. **事件驱动** - 集成Kafka发布执行事件
4. **工作流引擎** - 支持复杂的执行流程
5. **机器学习** - 智能异常检测和预测
