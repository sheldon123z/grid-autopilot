# RAGFlow Proxy API 文档

本文档描述 Grid AutoPilot 系统中 RAGFlow 知识库代理 API 的使用方法。

## 概述

RAGFlow Proxy API 提供了对 RAGFlow 知识库服务的统一访问接口，所有请求通过 Chat Service 代理转发到 RAGFlow 服务。

**Base URL**: `/api/v1/ragflow`

## 认证

所有 API 请求需要携带有效的 JWT Token：

```
Authorization: Bearer <token>
```

## 健康检查

### GET /health

检查 RAGFlow 服务的健康状态。

**响应示例**:
```json
{
  "success": true,
  "data": {
    "status": "healthy",
    "latency_ms": 45,
    "circuit_state": "closed",
    "configured": true,
    "message": "RAGFlow service is healthy"
  }
}
```

**状态说明**:
- `healthy`: 服务正常
- `degraded`: 服务降级（高延迟或部分功能不可用）
- `unhealthy`: 服务不可用

## 知识库管理 (Datasets)

### POST /datasets

创建新的知识库。

**请求体**:
```json
{
  "name": "电网规程知识库",
  "description": "包含电网调度规程和操作手册",
  "embedding_model": "BAAI/bge-base-zh-v1.5",
  "chunk_method": "naive",
  "parser_config": {
    "chunk_token_num": 512,
    "layout_recognize": true,
    "raptor": { "use_raptor": true }
  },
  "permission": "team"
}
```

**参数说明**:
| 参数 | 类型 | 必填 | 说明 |
|------|------|------|------|
| name | string | 是 | 知识库名称 |
| description | string | 否 | 知识库描述 |
| embedding_model | string | 否 | 嵌入模型，默认 BAAI/bge-base-zh-v1.5 |
| chunk_method | string | 否 | 分块方法：naive, manual, qa, table, paper, book, laws, presentation, picture, one |
| parser_config | object | 否 | 解析配置 |
| permission | string | 否 | 权限：me（私有）, team（团队） |

**响应示例**:
```json
{
  "success": true,
  "code": 0,
  "data": {
    "id": "ds_abc123",
    "name": "电网规程知识库",
    "description": "包含电网调度规程和操作手册",
    "chunk_method": "naive",
    "chunk_count": 0,
    "document_count": 0,
    "embedding_model": "BAAI/bge-base-zh-v1.5",
    "permission": "team",
    "create_date": "2026-01-30T10:00:00Z",
    "update_date": "2026-01-30T10:00:00Z"
  }
}
```

### GET /datasets

获取知识库列表。

**查询参数**:
| 参数 | 类型 | 说明 |
|------|------|------|
| page | int | 页码，默认 1 |
| page_size | int | 每页数量，默认 20 |
| name | string | 按名称搜索 |

**响应示例**:
```json
{
  "success": true,
  "data": [
    {
      "id": "ds_abc123",
      "name": "电网规程知识库",
      "chunk_count": 1520,
      "document_count": 45
    }
  ]
}
```

### GET /datasets/{dataset_id}

获取指定知识库详情。

### PUT /datasets/{dataset_id}

更新知识库信息。

### DELETE /datasets/{dataset_id}

删除知识库。

## 文档管理 (Documents)

### POST /datasets/{dataset_id}/documents

上传文档到知识库。

**请求类型**: `multipart/form-data`

**表单字段**:
| 字段 | 类型 | 说明 |
|------|------|------|
| file | file | 文档文件 |

**支持的文件格式**:
- PDF (`.pdf`)
- Word (`.docx`, `.doc`)
- Excel (`.xlsx`, `.xls`)
- PowerPoint (`.pptx`, `.ppt`)
- 文本 (`.txt`, `.md`)
- 图片 (`.png`, `.jpg`, `.jpeg`)

**响应示例**:
```json
{
  "success": true,
  "data": {
    "id": "doc_xyz789",
    "name": "调度规程2024.pdf",
    "size": 2048576,
    "chunk_count": 0,
    "status": "UNSTART",
    "progress": 0
  }
}
```

### GET /datasets/{dataset_id}/documents

获取文档列表。

**查询参数**:
| 参数 | 类型 | 说明 |
|------|------|------|
| page | int | 页码 |
| page_size | int | 每页数量 |
| keywords | string | 关键词搜索 |

### DELETE /datasets/{dataset_id}/documents/{document_id}

删除文档。

## 文档解析 (Parsing)

### POST /datasets/{dataset_id}/parse

触发文档解析。

**请求体**:
```json
{
  "document_ids": ["doc_xyz789", "doc_abc123"]
}
```

如果不指定 `document_ids`，则解析所有未解析的文档。

### DELETE /datasets/{dataset_id}/parse

停止文档解析。

## 文档块管理 (Chunks)

### GET /datasets/{dataset_id}/documents/{document_id}/chunks

获取文档块列表。

**查询参数**:
| 参数 | 类型 | 说明 |
|------|------|------|
| page | int | 页码 |
| page_size | int | 每页数量 |
| keywords | string | 关键词搜索 |

**响应示例**:
```json
{
  "success": true,
  "data": {
    "chunks": [
      {
        "id": "chunk_001",
        "content": "电力调度是保障电网安全稳定运行的核心环节...",
        "available": true,
        "document_id": "doc_xyz789",
        "important_keywords": ["电力调度", "电网安全", "稳定运行"]
      }
    ],
    "total": 152
  }
}
```

### PUT /datasets/{dataset_id}/documents/{document_id}/chunks/{chunk_id}

更新文档块。

**请求体**:
```json
{
  "content": "更新后的内容...",
  "available": true
}
```

### DELETE /datasets/{dataset_id}/documents/{document_id}/chunks/{chunk_id}

删除文档块。

## 检索 (Retrieval)

### POST /retrieval

执行知识检索。

**请求体**:
```json
{
  "question": "变压器故障如何处理？",
  "dataset_ids": ["ds_abc123"],
  "top_k": 5,
  "similarity_threshold": 0.6,
  "vector_similarity_weight": 0.7,
  "keyword": true,
  "highlight": true,
  "metadata_condition": {
    "conditions": [
      {
        "name": "department",
        "comparison_operator": "==",
        "value": "调度中心"
      }
    ]
  }
}
```

**参数说明**:
| 参数 | 类型 | 说明 |
|------|------|------|
| question | string | 检索问题 |
| dataset_ids | array | 知识库 ID 列表 |
| document_ids | array | 文档 ID 列表（可选） |
| top_k | int | 返回结果数量，默认 5 |
| similarity_threshold | float | 相似度阈值，默认 0.0 |
| vector_similarity_weight | float | 向量相似度权重，默认 0.7 |
| keyword | bool | 是否启用关键词搜索 |
| highlight | bool | 是否高亮匹配内容 |
| metadata_condition | object | 元数据过滤条件 |

**响应示例**:
```json
{
  "success": true,
  "data": {
    "chunks": [
      {
        "id": "chunk_042",
        "content": "变压器故障处理步骤：1. 立即隔离故障变压器...",
        "score": 0.89,
        "document_id": "doc_xyz789",
        "document_name": "变压器运维手册.pdf",
        "highlight": "变压器<em>故障</em>处理步骤...",
        "important_keywords": ["变压器", "故障", "隔离"]
      }
    ],
    "total": 12
  }
}
```

## GraphRAG (知识图谱)

### POST /datasets/{dataset_id}/graphrag

触发知识图谱构建。

### GET /datasets/{dataset_id}/graphrag/status

获取知识图谱构建状态。

**响应示例**:
```json
{
  "success": true,
  "data": {
    "status": "running",
    "progress": 0.65
  }
}
```

### GET /datasets/{dataset_id}/knowledge-graph

获取知识图谱数据。

**响应示例**:
```json
{
  "success": true,
  "data": {
    "graph": {
      "nodes": [
        {
          "id": "node_001",
          "entity_name": "主变压器",
          "entity_type": "equipment",
          "description": "电力系统核心设备",
          "pagerank": 0.85
        }
      ],
      "edges": [
        {
          "source": "node_001",
          "target": "node_002",
          "description": "连接",
          "weight": 0.9
        }
      ],
      "directed": true
    }
  }
}
```

## Chat 助手

### POST /chats

创建 Chat 助手。

**请求体**:
```json
{
  "name": "调度助手",
  "dataset_ids": ["ds_abc123"],
  "llm_model": "qwen2.5-72b",
  "prompt": "你是一个专业的电网调度助手..."
}
```

### GET /chats

获取 Chat 助手列表。

### DELETE /chats/{chat_id}

删除 Chat 助手。

## 错误码

| 错误码 | 说明 |
|--------|------|
| 400 | 请求参数错误 |
| 401 | 未认证 |
| 403 | 权限不足 |
| 404 | 资源不存在 |
| 500 | 服务器错误 |
| 503 | RAGFlow 服务不可用（熔断开启） |

## 熔断器

API 代理层实现了熔断器模式，在 RAGFlow 服务出现故障时自动降级：

- **闭合状态 (closed)**: 正常转发请求
- **开启状态 (open)**: 直接返回 503 错误
- **半开状态 (half-open)**: 尝试恢复，允许部分请求通过

熔断器配置：
- 失败阈值：5 次
- 恢复时间：30 秒
- 超时时间：30 秒（普通请求）/ 120 秒（上传请求）

## 使用示例

### JavaScript/TypeScript

```typescript
import { ragflowApi } from '@/services/ragflowApi';

// 创建知识库
const dataset = await ragflowApi.createDataset({
  name: '电网规程知识库',
  description: '包含电网调度规程',
  chunk_method: 'naive',
});

// 上传文档
const document = await ragflowApi.uploadDocument(
  dataset.id,
  file,
  (progress) => console.log(`上传进度: ${progress}%`)
);

// 触发解析
await ragflowApi.parseDocuments(dataset.id, [document.id]);

// 检索
const results = await ragflowApi.retrieve(
  [dataset.id],
  '变压器故障如何处理？',
  { top_k: 5 }
);
```

### cURL

```bash
# 创建知识库
curl -X POST /api/v1/ragflow/datasets \
  -H "Authorization: Bearer $TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"name": "测试知识库"}'

# 上传文档
curl -X POST /api/v1/ragflow/datasets/ds_abc123/documents \
  -H "Authorization: Bearer $TOKEN" \
  -F "file=@document.pdf"

# 检索
curl -X POST /api/v1/ragflow/retrieval \
  -H "Authorization: Bearer $TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"question": "变压器故障", "dataset_ids": ["ds_abc123"]}'
```

## 相关文档

- [RAGFlow 官方文档](https://ragflow.io/docs/)
- [知识库使用指南](../guides/knowledge-base-guide.md)
- [WebSocket 通知 API](./websocket-notifications-api.md)
