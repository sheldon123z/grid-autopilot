## Context

Grid AutoPilot 是电网自主巡航系统，当前 Chat 服务支持与 LLM 对话，但缺乏知识库能力。用户无法上传领域文档（操作规程、设备手册）进行 RAG 检索增强。

**现有架构**:
```
前端 Chat UI → Chat Service (8110) → LLM Engine (8101) → Ollama
                    ↓
              ISDP Retrieval (8102) [Milvus, 框架已建]
```

**目标架构**:
```
前端 Chat UI → Chat Service (8110) → RAGFlow API Proxy → RAGFlow (独立部署)
                    ↓                        ↓
              LLM Engine (8101)        知识库检索结果
                    ↓
                 Ollama
```

**前端稳定性现状**:
- WebSocket 断线无自动重连
- 长消息列表滚动卡顿
- 状态刷新后丢失
- 无错误监控和性能指标

## Goals / Non-Goals

**Goals:**
- 集成 RAGFlow 实现知识库管理和检索增强
- 前端 UI 与现有 Grid 设计系统统一
- 实现网络弹性（重试、离线队列、自动重连）
- 优化大消息列表性能（虚拟滚动）
- 建立前端监控可观测性基础

**Non-Goals:**
- 不修改 RAGFlow 源码，仅使用其 API
- 不替换现有 ISDP Retrieval 服务，两者并存
- 不实现多租户隔离（当前单用户场景）
- 不实现完整 APM，仅基础指标采集

## Decisions

### D1: RAGFlow 集成方式

**决策**: 后端 API 代理模式

**备选方案**:
| 方案 | 优点 | 缺点 |
|------|------|------|
| A. 后端 API 代理 | 统一认证、隐藏凭据、便于监控 | 增加一跳延迟 |
| B. 前端直连 | 延迟低 | 暴露 API Key、跨域问题 |
| C. 嵌入式组件 | 功能完整 | 样式不统一、升级困难 |

**理由**: 方案 A 符合现有架构模式，Chat Service 已作为 API 网关，新增代理路由自然。

**实现**:
```python
# services/isdp/chat/api/v1/ragflow_routes.py
@router.post("/knowledge-bases")
async def create_knowledge_base(request: CreateKBRequest):
    async with httpx.AsyncClient() as client:
        resp = await client.post(
            f"{settings.RAGFLOW_API_URL}/api/v1/datasets",
            headers={"Authorization": f"Bearer {settings.RAGFLOW_API_KEY}"},
            json=request.dict()
        )
    return resp.json()
```

### D2: 知识库 UI 组件架构

**决策**: 独立面板 + 聊天输入集成

**组件结构**:
```
ChatWorkspace
├── KnowledgeBasePanel (侧边栏)
│   ├── KnowledgeBaseList
│   ├── DocumentUploader
│   └── DocumentStatusList
├── ChatMessageList
└── ChatInput
    └── KnowledgeBaseSelector (下拉选择器)
```

**理由**: 侧边栏放置管理功能，聊天输入区快速选择，符合现有布局模式。

### D3: 网络弹性策略

**决策**: 分层重试 + 离线队列

**层级**:
```typescript
// 1. HTTP 请求层 - 指数退避重试
const retryConfig = {
  maxRetries: 3,
  baseDelay: 1000,
  maxDelay: 10000,
  retryOn: [408, 429, 500, 502, 503, 504]
};

// 2. WebSocket 层 - 心跳 + 自动重连
const wsConfig = {
  heartbeatInterval: 30000,
  reconnectMaxRetries: 5,
  reconnectBaseDelay: 1000
};

// 3. 离线层 - IndexedDB 队列
const offlineQueue = new OfflineMessageQueue({
  storage: 'indexeddb',
  maxSize: 100,
  flushOnOnline: true
});
```

### D4: 消息列表虚拟滚动

**决策**: 使用 @tanstack/react-virtual

**备选方案**:
| 方案 | 优点 | 缺点 |
|------|------|------|
| react-virtuoso | 动态高度支持好 | 包体积大 (40KB) |
| @tanstack/react-virtual | 轻量 (5KB)、可控性强 | 需手动处理动态高度 |
| 原生 IntersectionObserver | 无依赖 | 实现复杂 |

**理由**: 项目已使用 TanStack Query，保持生态一致性。动态高度通过预估 + 测量后校正解决。

### D5: 状态持久化策略

**决策**: Zustand persist middleware + IndexedDB

**实现**:
```typescript
import { persist, createJSONStorage } from 'zustand/middleware';
import { get, set, del } from 'idb-keyval';

const idbStorage = {
  getItem: async (name) => await get(name),
  setItem: async (name, value) => await set(name, value),
  removeItem: async (name) => await del(name),
};

export const useChatStore = create(
  persist(
    (set, get) => ({ /* state */ }),
    {
      name: 'chat-storage',
      storage: createJSONStorage(() => idbStorage),
      partialize: (state) => ({
        sessions: state.sessions,
        currentSessionId: state.currentSessionId,
        knowledgeBases: state.knowledgeBases,
      }),
    }
  )
);
```

### D6: 前端监控方案

**决策**: 轻量级自建 + 可选 Sentry

**指标**:
| 类别 | 指标 | 采集方式 |
|------|------|---------|
| 错误 | JS 异常、Promise rejection | window.onerror, unhandledrejection |
| 性能 | LCP, FID, CLS | web-vitals 库 |
| 业务 | 消息发送耗时、API 错误率 | 自定义埋点 |

**上报**:
```typescript
// 批量上报，降低请求频率
const metricsCollector = new MetricsCollector({
  batchSize: 10,
  flushInterval: 60000,
  endpoint: '/api/v1/metrics/frontend'
});
```

## Risks / Trade-offs

### R1: RAGFlow 服务可用性
**风险**: RAGFlow 宕机导致知识库功能不可用
**缓解**:
- 熔断机制：连续 5 次失败后降级为纯 LLM 模式
- 健康检查：定期 ping RAGFlow API
- UI 提示：明确显示知识库不可用状态

### R2: 大文档上传超时
**风险**: 上传大 PDF（>50MB）可能超时
**缓解**:
- 分片上传（如 RAGFlow 支持）
- 前端进度显示
- 后台异步处理 + 轮询状态

### R3: 虚拟滚动与动态高度
**风险**: Markdown 渲染后高度变化导致滚动跳跃
**缓解**:
- 使用 ResizeObserver 监听高度变化
- 缓存已测量高度
- 预估高度接近真实值

### R4: 状态持久化数据膨胀
**风险**: IndexedDB 存储过多历史消息
**缓解**:
- 仅持久化最近 N 条消息（默认 100）
- 定期清理过期数据
- 压缩存储（可选）

## Migration Plan

### Phase 1: RAGFlow 部署 (Day 1-2)
1. Docker Compose 部署 RAGFlow
2. 配置环境变量 `RAGFLOW_API_URL`, `RAGFLOW_API_KEY`
3. 验证 API 连通性

### Phase 2: 后端代理层 (Day 3-4)
1. 实现 `ragflow_routes.py`
2. 添加熔断和超时配置
3. 单元测试

### Phase 3: 前端知识库 UI (Day 5-7)
1. KnowledgeBasePanel 组件
2. DocumentUploader 组件
3. ChatInput 集成

### Phase 4: 稳定性优化 (Day 8-12)
1. 网络弹性层
2. 虚拟滚动优化
3. 状态持久化
4. 监控埋点

### Rollback Strategy
- 后端: 删除 ragflow_routes，恢复原有路由
- 前端: Feature Flag 控制知识库 UI 显示
- 配置: 移除 RAGFLOW_* 环境变量

## Open Questions

1. **Q: RAGFlow 是否支持流式返回检索结果？**
   - 需要测试其 `/retrieval` API
   - 影响用户体验设计

2. **Q: 是否需要与现有 ISDP Retrieval (Milvus) 打通？**
   - 当前设计为独立运行
   - 未来可考虑统一检索网关

3. **Q: 前端监控数据存储方案？**
   - 可选 1: 复用现有 PostgreSQL
   - 可选 2: 接入 ClickHouse
   - 可选 3: 仅 Sentry，不自建存储
