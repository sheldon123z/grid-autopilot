# Multi-Agent System API

本文档描述多智能体系统的后端 API 接口。

## 概述

Multi-Agent System API 提供基于 LangGraph 的多智能体协同执行能力，支持:
- 同步/异步任务执行
- 实时 WebSocket 流式响应
- 人工干预请求和响应
- 会话状态管理

**Base Path**: `/api/v1/agent`

**Authentication**: 所有端点需要 JWT Bearer Token

## 端点

### POST /run

同步执行 Agent 任务，适用于简单查询。

**Request Body**:
```json
{
  "message": "分析主变T1的故障原因",
  "context": {
    "equipment_id": "T1",
    "fault_time": "2026-01-28T10:00:00Z"
  },
  "timeout": 120
}
```

**Response**:
```json
{
  "session_id": "sess_abc123",
  "status": "completed",
  "result": {
    "summary": "主变T1绝缘故障",
    "confidence": 0.85,
    "details": { ... }
  },
  "execution_time_ms": 5230
}
```

**Error Response (408 Timeout)**:
```json
{
  "error": "execution_timeout",
  "message": "Agent execution timed out after 120 seconds",
  "session_id": "sess_abc123"
}
```

---

### WebSocket /stream

实时流式执行，支持双向通信。

**Connection**: `wss://host/api/v1/agent/stream?token=<JWT>`

#### Server → Client Events

| 事件类型 | 说明 |
|---------|------|
| `connected` | 连接成功，包含 `session_id` |
| `text` | 文本消息，来自 Agent |
| `tool_call` | Agent 调用工具 |
| `tool_result` | 工具执行结果 |
| `ui` | Generative UI 组件 |
| `intervention` | 人工干预请求 |
| `intervention_resolved` | 干预已解决 |
| `progress` | 阶段更新 |
| `error` | 错误 |
| `done` | 执行完成 |
| `cancelled` | 执行已取消 |
| `heartbeat` | 心跳 |

**Event Format**:
```json
{
  "type": "text",
  "payload": {
    "content": "正在分析故障数据...",
    "agent": "deep_research"
  },
  "sequence": 5,
  "timestamp": "2026-01-28T10:00:05Z"
}
```

**Intervention Event**:
```json
{
  "type": "intervention",
  "payload": {
    "id": "int_xyz789",
    "reason": "关键操作需要确认",
    "options": ["approve", "modify", "reject"],
    "context": {
      "operation": "停电",
      "equipment": "主变T1"
    },
    "timeout": 300
  },
  "sequence": 12,
  "timestamp": "2026-01-28T10:00:12Z"
}
```

**UI Event**:
```json
{
  "type": "ui",
  "payload": {
    "component": "diagnosis_card",
    "props": {
      "id": "diag-001",
      "summary": "绝缘故障",
      "confidence": 0.85,
      "evidence": [ ... ]
    }
  },
  "sequence": 15,
  "timestamp": "2026-01-28T10:00:15Z"
}
```

#### Client → Server Messages

| 消息类型 | 说明 |
|---------|------|
| `user_message` | 发送用户消息 |
| `intervention_response` | 提交干预响应 |
| `cancel_request` | 取消执行 |
| `ping` | 心跳 |

**User Message**:
```json
{
  "type": "user_message",
  "payload": {
    "message": "分析主变T1的故障",
    "context": { ... }
  }
}
```

**Intervention Response**:
```json
{
  "type": "intervention_response",
  "payload": {
    "intervention_id": "int_xyz789",
    "selected_option": "approve",
    "comment": "已确认安全"
  }
}
```

---

### GET /state/{session_id}

查询会话状态。

**Response**:
```json
{
  "session_id": "sess_abc123",
  "phase": "executing",
  "created_at": "2026-01-28T10:00:00Z",
  "updated_at": "2026-01-28T10:05:00Z",
  "intervention": null,
  "todo_progress": {
    "completed": 3,
    "total": 5,
    "items": [
      { "id": "1", "subject": "收集数据", "status": "completed" },
      { "id": "2", "subject": "分析原因", "status": "completed" },
      { "id": "3", "subject": "查询规程", "status": "completed" },
      { "id": "4", "subject": "生成方案", "status": "in_progress" },
      { "id": "5", "subject": "验证结果", "status": "pending" }
    ]
  },
  "agent_executions": {
    "deep_research": { "status": "completed", "duration_ms": 3200 },
    "knowledge": { "status": "completed", "duration_ms": 1500 },
    "brainstorm": { "status": "running" }
  }
}
```

---

### POST /intervention/{session_id}/resolve

提交人工干预响应（HTTP 方式，可替代 WebSocket）。

**Request Body**:
```json
{
  "intervention_id": "int_xyz789",
  "selected_option": "approve",
  "comment": "已确认安全措施到位"
}
```

**Response**:
```json
{
  "success": true,
  "message": "Intervention resolved",
  "session_id": "sess_abc123"
}
```

---

### POST /cancel/{session_id}

取消正在执行的会话。

**Response**:
```json
{
  "success": true,
  "message": "Session cancelled",
  "session_id": "sess_abc123"
}
```

---

### GET /history/{session_id}

查询执行历史（审计日志）。

**Query Parameters**:
- `limit` (int, default: 50): 返回记录数
- `offset` (int, default: 0): 偏移量
- `trace_id` (string, optional): 按 trace ID 过滤

**Response**:
```json
{
  "total": 15,
  "items": [
    {
      "id": "log_001",
      "agent_name": "supervisor",
      "action": "dispatch",
      "input_summary": "分析主变T1故障",
      "output_summary": "已分派给 deep_research",
      "duration_ms": 120,
      "created_at": "2026-01-28T10:00:01Z"
    },
    ...
  ]
}
```

---

### GET /todo/{session_id}

查询 TodoList 进度。

**Response**:
```json
{
  "session_id": "sess_abc123",
  "list_id": "todo_001",
  "created_at": "2026-01-28T10:00:00Z",
  "completed": 3,
  "total": 5,
  "items": [
    {
      "id": "item_1",
      "subject": "收集故障数据",
      "description": "从 SCADA 和 PMS 系统获取历史数据",
      "status": "completed",
      "completed_at": "2026-01-28T10:00:30Z"
    },
    ...
  ]
}
```

---

### GET /config/{config_key}

查询 Agent 配置。

**Response**:
```json
{
  "key": "supervisor",
  "version": 3,
  "config": {
    "max_iterations": 10,
    "timeout_seconds": 120,
    "agents": ["deep_research", "knowledge", "brainstorm"]
  },
  "updated_at": "2026-01-28T09:00:00Z"
}
```

---

### PUT /config/{config_key}

更新 Agent 配置（需要 admin 权限）。

**Request Body**:
```json
{
  "config": {
    "max_iterations": 15,
    "timeout_seconds": 180
  }
}
```

---

### GET /health

健康检查。

**Response**:
```json
{
  "status": "healthy",
  "database": "connected",
  "agents_available": ["supervisor", "deep_research", "knowledge", "brainstorm"],
  "timestamp": "2026-01-28T10:00:00Z"
}
```

---

## Supervisor Phases

会话执行阶段:

| 阶段 | 说明 |
|-----|------|
| `idle` | 空闲，等待用户输入 |
| `analyzing` | 分析用户请求 |
| `dispatching` | 分派任务到子 Agent |
| `executing` | 子 Agent 执行中 |
| `waiting_human` | 等待人工干预 |
| `aggregating` | 聚合结果 |
| `completed` | 执行完成 |
| `failed` | 执行失败 |
| `cancelled` | 用户取消 |

---

## 错误码

| HTTP Code | Error Code | 说明 |
|-----------|-----------|------|
| 400 | `invalid_request` | 请求参数无效 |
| 401 | `unauthorized` | 未认证 |
| 403 | `forbidden` | 无权限 |
| 404 | `session_not_found` | 会话不存在 |
| 404 | `intervention_not_found` | 干预请求不存在 |
| 408 | `execution_timeout` | 执行超时 |
| 409 | `intervention_already_resolved` | 干预已解决 |
| 500 | `internal_error` | 内部错误 |

---

## 相关文档

- [前端 Agent 集成指南](../guides/frontend-agent-integration.md)
- [WebSocket 通知 API](./websocket-notifications-api.md)
