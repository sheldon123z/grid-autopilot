# API 文档索引

本目录包含 Grid AutoPilot 系统的 API 文档。

## API 概览

Grid AutoPilot 提供 RESTful API 和 WebSocket API，支持电网多模态认知、智能调度决策和故障协同处置等功能。

### API 基础信息

| 属性 | 说明 |
|------|------|
| 基础路径 | `/api/v1` |
| 认证方式 | JWT Bearer Token |
| 数据格式 | JSON |
| 字符编码 | UTF-8 |

## API 分类

### GMCP - 电网多模态认知平台

| 服务 | 接口路径 | 说明 |
|------|---------|------|
| 数据接入 | `/api/v1/ingest/*` | 多源数据接入与预处理 |
| 拓扑服务 | `/api/v1/topology/*` | 电网拓扑查询与更新 |
| 图实校验 | `/api/v1/consistency/*` | 拓扑一致性校验 |
| 知识图谱 | `/api/v1/knowledge/*` | 知识图谱查询 |
| 数字孪生 | `/api/v1/digital-twin/*` | 数字孪生模型访问 |

### ISDP - 智能调度决策平台

| 服务 | 接口路径 | 说明 |
|------|---------|------|
| 调度大模型 | `/api/v1/dispatch/*` | 意图理解与计划生成 |
| 知识检索 | `/api/v1/retrieval/*` | RAG 知识检索 |
| 风险校核 | `/api/v1/risk-check/*` | 安全风险评估 |
| 票据生成 | `/api/v1/ticket/*` | 操作票生成与校验 |
| 票据验证 | `/api/v1/verification/*` | 规程与票据校核 |
| 自主巡航 | `/api/v1/autopilot/*` | 任务执行与监控 |
| 人机协同 | `/api/v1/human-ai/*` | 人机交互接口 |
| 反馈采集 | `/api/v1/feedback/*` | 评分、纠错与拒绝反馈 |

### FCDS - 故障协同处置系统

| 服务 | 接口路径 | 说明 |
|------|---------|------|
| 告警融合 | `/api/v1/alarms/*` | 告警查询与管理 |
| 态势感知 | `/api/v1/situation/*` | 电网态势分析 |
| 故障诊断 | `/api/v1/diagnosis/*` | 故障定位与诊断 |
| 处置决策 | `/api/v1/decision/*` | 处置方案生成 |
| 方案评估 | `/api/v1/evaluation/*` | 方案评估与比较 |
| 执行监控 | `/api/v1/execution/*` | 处置执行监控 |

### 公共服务

| 服务 | 接口路径 | 说明 |
|------|---------|------|
| 认证授权 | `/api/v1/auth/*` | 用户认证与授权 |
| 系统监控 | `/api/v1/system/*` | 系统健康与指标 |
| 配置管理 | `/api/v1/config/*` | 配置查询与更新 |

## 文档列表

| 文档 | 说明 |
|------|------|
| [API_SPECIFICATION.md](./API_SPECIFICATION.md) | 完整 API 规范文档 |
| [PHASE5_SERVICES.md](./PHASE5_SERVICES.md) | Phase 5 服务接口速览 |

> **注意**: 认证、错误码、WebSocket 文档待补充，当前可参考各服务的 OpenAPI 规范 (`/docs`)。

## 快速开始

### 1. 获取访问令牌

```bash
curl -X POST http://localhost:8000/api/v1/auth/login \
  -H "Content-Type: application/json" \
  -d '{"username": "admin", "password": "password"}'
```

响应:
```json
{
  "code": 0,
  "data": {
    "access_token": "eyJhbGciOiJIUzI1NiIs...",
    "token_type": "Bearer",
    "expires_in": 3600
  }
}
```

### 2. 调用 API

```bash
curl http://localhost:8000/api/v1/topology \
  -H "Authorization: Bearer <your_access_token>"
```

### 3. 使用 WebSocket

```javascript
const ws = new WebSocket('ws://localhost:8000/ws/v1/alarms');
ws.onmessage = (event) => {
  const alarm = JSON.parse(event.data);
  console.log('New alarm:', alarm);
};
```

## 响应格式

所有 API 使用统一的响应格式:

```json
{
  "code": 0,
  "message": "success",
  "data": { ... },
  "timestamp": "2025-01-01T00:00:00Z",
  "request_id": "uuid-string"
}
```

| 字段 | 类型 | 说明 |
|------|------|------|
| `code` | number | 业务状态码，0 表示成功 |
| `message` | string | 状态描述 |
| `data` | object | 响应数据 |
| `timestamp` | string | 响应时间 (ISO 8601) |
| `request_id` | string | 请求追踪 ID |

## 分页参数

列表 API 支持统一的分页参数:

| 参数 | 类型 | 默认值 | 说明 |
|------|------|--------|------|
| `page` | int | 1 | 页码 |
| `page_size` | int | 20 | 每页数量 (最大 100) |
| `sort_by` | string | - | 排序字段 |
| `sort_order` | string | `asc` | 排序方向 (`asc`/`desc`) |

分页响应:
```json
{
  "code": 0,
  "data": {
    "items": [...],
    "total": 100,
    "page": 1,
    "page_size": 20,
    "pages": 5
  }
}
```

## SDK 与工具

- **Python SDK**: `pip install grid-autopilot-sdk`
- **OpenAPI 规范**: `/api/v1/openapi.json`
- **Swagger UI**: `/docs`
- **ReDoc**: `/redoc`

## 变更日志

| 版本 | 日期 | 变更说明 |
|------|------|---------|
| v1.0.0 | 2025-01-01 | 初始版本 |

## 联系我们

如有 API 相关问题，请通过以下方式联系:

- GitHub Issues: https://github.com/your-org/grid-autopilot/issues
- 技术支持邮箱: support@example.com
