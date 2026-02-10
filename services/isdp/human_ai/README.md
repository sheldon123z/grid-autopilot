# Human-AI 人机协同服务

人机协同服务提供人类反馈收集和人机协作管理功能，支持 AI 决策的人工审批、反馈收集和任务升级。

## 功能特性

### 反馈收集
- 批准/拒绝反馈
- 修正建议收集
- 评分和评论
- 反馈统计分析

### 协同管理
- 人工审批流程
- 任务升级处理
- 操作员分配
- 协同状态跟踪

## API 端点

### 健康检查
- `GET /health` - 服务健康检查
- `GET /health/live` - 存活探针
- `GET /health/ready` - 就绪探针

### 反馈 API
- `POST /v1/feedback` - 提交反馈
- `GET /v1/feedback/{feedback_id}` - 获取反馈详情
- `GET /v1/feedback/decision/{decision_id}` - 获取决策的所有反馈
- `GET /v1/feedback/stats` - 获取反馈统计

### 协同 API
- `POST /v1/approval/request` - 请求人工审批
- `POST /v1/approval/{approval_id}/approve` - 批准任务
- `POST /v1/approval/{approval_id}/reject` - 拒绝任务
- `GET /v1/approval/task/{task_id}/status` - 获取任务审批状态
- `POST /v1/escalate` - 升级到人工处理
- `GET /v1/collaboration/stats` - 获取协同统计

## 快速开始

### 安装依赖

```bash
pip install -r requirements.txt
```

### 配置

通过环境变量或 `.env` 文件配置（所有配置项使用 `HUMAN_AI_` 前缀）：

```bash
HUMAN_AI_DEBUG=false
HUMAN_AI_HOST=0.0.0.0
HUMAN_AI_PORT=8112
HUMAN_AI_DATABASE_URL=postgresql+asyncpg://postgres:postgres@localhost:5432/human_ai
HUMAN_AI_REDIS_URL=redis://localhost:6379/4
```

### 运行服务

```bash
# 开发模式
python main.py

# 生产模式（使用 uvicorn）
uvicorn main:app --host 0.0.0.0 --port 8112
```

## 使用示例

### 提交反馈

```python
import requests

response = requests.post(
    "http://localhost:8112/v1/feedback",
    json={
        "decision_id": "dec-001",
        "feedback_type": "approval",
        "score": 5,
        "comments": "决策合理",
        "user_id": "user-001"
    }
)
print(response.json())
```

### 请求审批

```python
response = requests.post(
    "http://localhost:8112/v1/approval/request",
    json={
        "task_id": "task-001",
        "task_type": "high_risk_operation",
        "details": {"operation": "断路器合闸"},
        "priority": "high"
    }
)
print(response.json())
```

### 升级任务

```python
response = requests.post(
    "http://localhost:8112/v1/escalate",
    json={
        "agent_id": "autopilot-001",
        "reason": "low_confidence",
        "context": {"confidence": 0.3},
        "original_task_id": "task-001"
    }
)
print(response.json())
```

## 数据模型

### 反馈类型
- `approval` - 批准
- `rejection` - 拒绝
- `correction` - 修正
- `suggestion` - 建议
- `rating` - 评分

### 审批状态
- `pending` - 待审批
- `approved` - 已批准
- `rejected` - 已拒绝
- `timeout` - 超时
- `escalated` - 已升级

### 升级原因
- `low_confidence` - 置信度低
- `high_risk` - 高风险
- `policy_required` - 需要策略审批
- `user_requested` - 用户请求
- `system_error` - 系统错误

## 技术栈

- **框架**: FastAPI
- **验证**: Pydantic v2
- **数据库**: PostgreSQL (with asyncpg)
- **缓存**: Redis
- **遥测**: OpenTelemetry

## 开发

### 运行测试

```bash
# 单元测试
pytest tests/

# 代码覆盖率
pytest --cov=. tests/
```

### 代码检查

```bash
# 类型检查
mypy .

# 代码格式化
black .
ruff check .
```

## 许可证

本项目是 Grid AutoPilot 系统的一部分。
