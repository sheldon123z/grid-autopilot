# Grid AutoPilot - 前后端集成分析报告

## 1. 执行摘要

本报告针对 Grid AutoPilot 项目进行全栈集成分析，评估现有前端与14个后端服务的集成状态，并提供完整的集成方案建议。

### 关键发现

| 维度 | 现状 | 评估 |
|------|------|------|
| 前端组件数量 | Chat系统: 14个组件 + 8种卡片类型 | ✅ 完整 |
| 后端服务数量 | 14个完善服务 | 功能丰富 |
| API集成状态 | Chat系统已集成LLM/反馈API | ✅ 部分集成 |
| WebSocket支持 | 后端已实现 | ⚠️ 部分集成(Chat已支持) |
| API网关 | 未实现 | 需要新增 |

**更新说明** (2026-01-16):
- Chat 智能对话系统已完整实现,包含14个核心组件和8种业务卡片
- 已集成多 LLM 提供商(ollama, vLLM, OpenAI, Anthropic, DeepSeek, Kimi 等)
- 实现完整的 RLHF 反馈系统(评分、修正、拒绝)
- 支持浮动聊天窗口、光标助手、文本选择快捷操作

---

## 2. 现有前端架构分析

### 2.1 技术栈

```
前端位置: /services/isdp/human-ai/frontend

技术栈:
- React 18.2 + TypeScript 5.3
- Vite 5.0 (构建工具)
- Tailwind CSS 3.4 (样式)
- Framer Motion 11.0 (动画)
- Zustand 4.5 (状态管理)
- Recharts 2.10 (图表)
- Radix UI (UI组件库)
- Lucide React (图标)
```

### 2.2 现有组件结构

```
frontend/src/
├── App.tsx                      # 应用入口
├── main.tsx                     # 渲染入口
├── styles/globals.css           # 全局样式
├── types/index.ts               # 类型定义
└── components/
    ├── Dashboard.tsx            # 主仪表板 (包含Header、导航、指标卡)
    ├── TaskQueue.tsx            # 调度任务队列
    ├── FaultPanel.tsx           # 故障诊断面板
    ├── AgentMonitor.tsx         # Agent监控
    ├── DecisionExplainer.tsx    # 决策解释器
    ├── Chat/                    # ✅ 完整的智能对话系统 (新增)
    │   ├── ChatProvider.tsx             # 全局状态管理
    │   ├── GlobalChatSidebar.tsx        # 全局侧边栏
    │   ├── ChatHeader.tsx               # 侧边栏头部
    │   ├── ChatInput.tsx                # 消息输入(支持后台执行)
    │   ├── ChatMessageList.tsx          # 消息列表
    │   ├── ChatSessionList.tsx          # 会话历史
    │   ├── FloatingChatCard.tsx         # 浮动聊天窗口(可拖拽/缩放)
    │   ├── PlatformChatProvider.tsx     # 平台特定聊天
    │   ├── CursorAssistant.tsx          # 光标位置AI助手
    │   ├── TextSelectionPopover.tsx     # 文本选择快捷操作
    │   ├── QuickChatDialog.tsx          # 快捷对话框
    │   ├── FeedbackWidget.tsx           # RLHF反馈系统
    │   ├── ChatToggleButton.tsx         # 聊天开关按钮
    │   └── cards/                       # 业务卡片组件
    │       ├── CardRegistry.tsx         # 卡片注册系统
    │       ├── TaskCard.tsx             # 任务卡片
    │       ├── PlanCard.tsx             # 计划卡片
    │       ├── ExecutionLogCard.tsx     # 执行日志卡片
    │       ├── AlarmClusterCard.tsx     # 告警聚类卡片
    │       ├── TopologyLocateCard.tsx   # 拓扑定位卡片
    │       ├── TicketDraftCard.tsx      # 票据草稿卡片
    │       ├── RiskAssessmentCard.tsx   # 风险评估卡片
    │       └── CruiseReportCard.tsx     # 巡航报告卡片
    └── index.ts                 # 组件导出
```

### 2.3 当前集成状态评估

| 组件 | 对应后端服务 | 集成状态 | 说明 |
|------|-------------|----------|------|
| Dashboard | 多服务聚合 | 未集成 | 使用mockMetrics |
| TaskQueue | scheduling | 未集成 | 使用mockTasks |
| FaultPanel | diagnosis | 未集成 | 使用mockFaults |
| AgentMonitor | - | 未集成 | 使用mockAgents |
| DecisionExplainer | decision | 未集成 | 使用mockExplanation |
| **Chat System** | **llm-engine / autopilot** | **✅ 已集成** | **支持8+ LLM提供商** |
| FloatingChatCard | llm-engine | ✅ 已集成 | 流式响应、模型切换、配置持久化 |
| FeedbackWidget | autopilot feedback API | ✅ 已集成 | 评分、修正、拒绝反馈 |
| CardRegistry | autopilot cards API | ✅ 已集成 | 8种业务卡片类型 |

### 2.4 Vite代理配置

```typescript
// 当前配置 (vite.config.ts)
proxy: {
  "/api": {
    target: "http://localhost:8000",  // 单一目标
    changeOrigin: true,
  },
}
```

**问题**: 只配置了单一代理目标，无法支持多服务架构。

---

## 3. 后端服务API清单

### 3.1 GMCP平台服务 (电网多模态认知平台)

#### 3.1.1 data-ingestion (数据接入服务)
```
端口: 可配置
基础路径: /api/v1

端点:
GET  /health              # 健康检查
GET  /ready               # 就绪检查
GET  /metrics             # 服务指标
GET  /api/v1/sources      # 列出数据源
GET  /api/v1/sources/{id} # 获取数据源状态
POST /api/v1/sources/{id}/start  # 启动数据源
POST /api/v1/sources/{id}/stop   # 停止数据源
```

#### 3.1.2 time-series (时序分析服务)
```
端口: 可配置
基础路径: /api/v1

端点:
GET  /health                # 健康检查
GET  /ready                 # 就绪检查
POST /api/v1/analyze        # 综合时序分析
POST /api/v1/features       # 特征提取
POST /api/v1/anomalies      # 异常检测
GET  /api/v1/config         # 获取配置
```

#### 3.1.3 topology (拓扑建模服务)
```
端口: 可配置
基础路径: /api/v1

端点:
GET  /health                 # 健康检查
GET  /ready                  # 就绪检查
POST /api/v1/analyze         # 拓扑分析
POST /api/v1/embeddings      # 计算嵌入
POST /api/v1/predict-links   # 链路预测
GET  /api/v1/node-types      # 获取节点类型
GET  /api/v1/config          # 获取配置
```

#### 3.1.4 knowledge (知识图谱服务)
```
端口: 可配置
基础路径: /api/v1

端点:
GET    /health                     # 健康检查
GET    /ready                      # 就绪检查
POST   /api/v1/entities            # 创建实体
GET    /api/v1/entities/{id}       # 获取实体
DELETE /api/v1/entities/{id}       # 删除实体
POST   /api/v1/relations           # 创建关系
POST   /api/v1/query               # 执行查询
POST   /api/v1/reason              # 执行推理
GET    /api/v1/ontology            # 获取本体
GET    /api/v1/stats               # 获取统计
GET    /api/v1/config              # 获取配置
```

#### 3.1.5 consistency (图实校验服务)
```
端口: 可配置
基础路径: /api/v1

端点:
GET  /health                    # 健康检查
GET  /ready                     # 就绪检查
POST /api/v1/validate           # 一致性校验
POST /api/v1/correct            # 应用修正
GET  /api/v1/discrepancy-types  # 获取差异类型
GET  /api/v1/config             # 获取配置
```

### 3.2 ISDP平台服务 (智能调度决策平台)

#### 3.2.1 llm-engine (LLM推理服务)
```
端口: 可配置
基础路径: /v1, /api/v1

端点:
GET  /health                          # 健康检查
GET  /ready                           # 就绪检查
GET  /metrics                         # 服务指标
POST /v1/completions                  # 文本补全 (OpenAI兼容)
POST /v1/chat/completions             # 聊天补全 (OpenAI兼容)
GET  /v1/models                       # 列出模型
GET  /api/v1/templates                # 列出模板
GET  /api/v1/templates/{name}         # 获取模板详情
POST /api/v1/templates/render         # 渲染模板
POST /api/v1/templates/{name}/generate # 基于模板生成
POST /api/v1/parse/json               # 解析JSON响应
POST /api/v1/parse/actions            # 解析动作
POST /api/v1/parse/schedule           # 解析调度
POST /api/v1/parse/ticket             # 解析票据
POST /api/v1/parse/diagnosis          # 解析诊断
GET  /api/v1/config                   # 获取配置
```

#### 3.2.2 scheduling (调度计划服务)
```
端口: 可配置
基础路径: /v1

端点:
GET    /health                        # 健康检查
GET    /ready                         # 就绪检查
POST   /v1/schedule                   # 创建调度计划
POST   /v1/validate                   # 验证计划
GET    /v1/plans                      # 列出计划
GET    /v1/plans/{id}                 # 获取计划详情
DELETE /v1/plans/{id}                 # 删除计划
GET    /v1/operations                 # 列出操作类型
GET    /v1/constraints                # 列出约束
GET    /v1/agent/sessions/{id}        # 获取Agent会话
```

#### 3.2.3 retrieval (RAG检索服务)
```
端口: 可配置
基础路径: /v1, /api/v1

端点:
GET  /health                          # 健康检查
GET  /ready                           # 就绪检查
POST /v1/index                        # 索引文档
POST /v1/index/file                   # 索引文件
GET  /v1/collections/{name}/stats     # 获取集合统计
POST /v1/search                       # 搜索文档
POST /v1/rag                          # RAG查询
GET  /api/v1/config                   # 获取配置
```

#### 3.2.4 risk-check (风险校核服务)
```
端口: 可配置
基础路径: /v1

端点:
GET  /health                # 健康检查
GET  /ready                 # 就绪检查
GET  /metrics               # 服务指标
POST /v1/power-flow         # 潮流计算
POST /v1/contingency        # N-1分析
POST /v1/risk-assessment    # 风险评估
POST /v1/safety-check       # 安全检查
GET  /v1/config             # 获取配置
GET  /v1/safety-rules       # 列出安全规则
```

#### 3.2.5 ticket-gen (票据生成服务)
```
端口: 可配置
基础路径: /v1

端点:
GET  /health                  # 健康检查
GET  /ready                   # 就绪检查
GET  /v1/templates            # 列出模板
GET  /v1/templates/{type}     # 获取模板详情
POST /v1/generate             # 生成票据
POST /v1/render               # 渲染票据
POST /v1/validate             # 验证票据
POST /v1/validate/data        # 验证数据
GET  /v1/validation/rules     # 列出验证规则
```

### 3.3 FCDS平台服务 (故障协同处置系统)

#### 3.3.1 alarm-fusion (告警汇聚服务)
```
端口: 可配置
基础路径: /v1

端点:
GET  /health                  # 健康检查
GET  /ready                   # 就绪检查
GET  /metrics                 # 服务指标
POST /v1/alarms               # 接收告警
POST /v1/alarms/batch         # 批量告警
POST /v1/correlate            # 告警关联
GET  /v1/aggregated           # 获取聚合告警
GET  /v1/aggregated/{id}      # 获取告警组详情
GET  /v1/cep/patterns         # 获取CEP模式
GET  /v1/cep/matches          # 获取CEP匹配

WebSocket:
WS   /ws/alarms               # 实时告警流
```

#### 3.3.2 diagnosis (故障诊断服务)
```
端口: 可配置
基础路径: /v1

端点:
GET  /health                  # 健康检查
POST /v1/diagnose             # 执行诊断
POST /v1/locate               # 故障定位
GET  /v1/history              # 诊断历史
GET  /v1/statistics           # 诊断统计
POST /v1/history/{id}/outcome # 更新结果
```

#### 3.3.3 situation (态势感知服务)
```
端口: 可配置
基础路径: /v1

端点:
GET  /health                  # 健康检查
POST /v1/evaluate             # 评估态势
GET  /v1/status               # 获取状态
POST /v1/predict              # 风险预测
```

#### 3.3.4 decision (处置决策服务)
```
端口: 可配置
基础路径: /v1

端点:
GET  /health                  # 健康检查
POST /v1/decide               # 生成决策
POST /v1/validate             # 验证决策
POST /v1/explain              # 解释决策
```

---

## 4. 集成方案设计

### 4.1 架构设计

```
                              ┌─────────────────────────────────────┐
                              │         前端应用 (React)             │
                              │  http://localhost:3000              │
                              └──────────────┬──────────────────────┘
                                             │
                    ┌────────────────────────┼────────────────────────┐
                    │                        │                        │
                    ▼                        ▼                        ▼
           ┌────────────────┐      ┌────────────────┐      ┌────────────────┐
           │   REST API     │      │  WebSocket     │      │   GraphQL      │
           │   Gateway      │      │   Gateway      │      │  (可选)        │
           │  :8080/api/*   │      │  :8080/ws/*    │      │  :8080/graphql │
           └───────┬────────┘      └───────┬────────┘      └────────────────┘
                   │                       │
    ┌──────────────┼───────────────────────┼───────────────┐
    │              │                       │               │
    ▼              ▼                       ▼               ▼
┌───────┐    ┌───────┐              ┌───────────────┐ ┌─────────┐
│ GMCP  │    │ ISDP  │              │ alarm-fusion  │ │  其他   │
│ 服务群 │    │ 服务群 │              │  WebSocket   │ │  服务   │
└───────┘    └───────┘              └───────────────┘ └─────────┘
```

### 4.2 API网关设计

推荐使用 **Kong** 或 **Traefik** 作为API网关，或开发轻量级Node.js网关。

#### 4.2.1 服务路由配置

```yaml
# API Gateway 路由配置 (示例)
routes:
  # GMCP 服务
  - path: /api/gmcp/data-ingestion/*
    service: data-ingestion:8001
  - path: /api/gmcp/time-series/*
    service: time-series:8002
  - path: /api/gmcp/topology/*
    service: topology:8003
  - path: /api/gmcp/knowledge/*
    service: knowledge:8004
  - path: /api/gmcp/consistency/*
    service: consistency:8005

  # ISDP 服务
  - path: /api/isdp/llm/*
    service: llm-engine:8011
  - path: /api/isdp/scheduling/*
    service: scheduling:8012
  - path: /api/isdp/retrieval/*
    service: retrieval:8013
  - path: /api/isdp/risk/*
    service: risk-check:8014
  - path: /api/isdp/ticket/*
    service: ticket-gen:8015

  # FCDS 服务
  - path: /api/fcds/alarm/*
    service: alarm-fusion:8021
  - path: /api/fcds/diagnosis/*
    service: diagnosis:8022
  - path: /api/fcds/situation/*
    service: situation:8023
  - path: /api/fcds/decision/*
    service: decision:8024

  # WebSocket 路由
  - path: /ws/alarms
    service: alarm-fusion:8021
    protocol: websocket
```

### 4.3 前端代理配置更新

```typescript
// vite.config.ts
export default defineConfig({
  plugins: [react()],
  server: {
    port: 3000,
    proxy: {
      // API网关代理
      "/api": {
        target: "http://localhost:8080",
        changeOrigin: true,
      },
      // WebSocket代理
      "/ws": {
        target: "ws://localhost:8080",
        ws: true,
        changeOrigin: true,
      },
    },
  },
});
```

---

## 5. 前端功能点缺失分析

### 5.1 已有功能 vs 缺失功能

| 后端服务 | 已有前端功能 | 缺失前端功能 |
|---------|-------------|-------------|
| data-ingestion | - | 数据源管理面板、实时指标展示 |
| time-series | - | 时序图表、异常可视化、特征分析 |
| topology | - | 拓扑图可视化、GNN预测结果展示 |
| knowledge | - | 知识图谱浏览器、实体关系图 |
| consistency | - | 校验结果展示、差异报告 |
| **llm-engine** | **✅ FloatingChatCard (完整)** | **模板管理界面** |
| scheduling | TaskQueue (Mock) | 真实调度、约束验证、Agent会话 |
| **retrieval** | **✅ Chat集成RAG** | **独立检索界面** |
| risk-check | - | 潮流计算可视化、N-1分析、风险仪表板 |
| **ticket-gen** | **✅ TicketDraftCard** | **模板编辑器** |
| alarm-fusion | - | 实时告警流(WebSocket)、CEP模式可视化 |
| diagnosis | FaultPanel (Mock) | 真实诊断、历史查询、定位可视化 |
| situation | - | 态势感知大屏、风险预测图 |
| decision | DecisionExplainer (Mock) | 真实决策、验证流程、执行监控 |
| **autopilot** | **✅ 完整Chat系统(14组件)** | **- (已完成)** |

**Chat系统实现的功能**:
- ✅ AI对话界面 (GlobalChatSidebar, FloatingChatCard)
- ✅ 多LLM提供商支持 (ollama, vLLM, OpenAI, Anthropic, DeepSeek, Kimi, MiniMax等)
- ✅ 流式响应显示
- ✅ 会话管理 (创建、切换、删除)
- ✅ 卡片系统 (8种业务卡片,可扩展)
- ✅ RLHF反馈系统 (评分、修正、拒绝)
- ✅ 浮动聊天窗口 (可拖拽、缩放、最小化)
- ✅ 光标位置AI助手
- ✅ 文本选择快捷操作
- ✅ 后台执行模式

### 5.2 需要新增的页面/组件

#### 5.2.1 导航结构建议

```
├── 首页仪表板 (Dashboard)
│   ├── 系统健康状态
│   ├── 实时指标卡片
│   └── 快速操作入口
│
├── GMCP 数据认知
│   ├── 数据源管理 (DataSourceManager)
│   ├── 时序分析 (TimeSeriesAnalyzer)
│   ├── 拓扑可视化 (TopologyViewer)
│   ├── 知识图谱 (KnowledgeGraphExplorer)
│   └── 图实校验 (ConsistencyChecker)
│
├── ISDP 智能调度
│   ├── AI助手 (LLMAssistant)
│   ├── 调度计划 (SchedulingPanel)
│   ├── 知识检索 (RetrievalSearch)
│   ├── 风险校核 (RiskAssessment)
│   └── 票据管理 (TicketManager)
│
├── FCDS 故障处置
│   ├── 告警中心 (AlarmCenter) - WebSocket实时
│   ├── 故障诊断 (DiagnosisPanel)
│   ├── 态势感知 (SituationAwareness)
│   └── 处置决策 (DecisionCenter)
│
└── 系统设置 (Settings)
    ├── 服务状态监控
    ├── API配置
    └── 用户偏好
```

---

## 6. 新增组件详细设计

### 6.1 核心组件规划

#### 6.1.1 API客户端层

```typescript
// src/api/client.ts
import axios from 'axios';

const API_BASE = '/api';

export const apiClient = axios.create({
  baseURL: API_BASE,
  timeout: 30000,
});

// 服务API封装
export const gmcpApi = {
  dataIngestion: {
    getSources: () => apiClient.get('/gmcp/data-ingestion/api/v1/sources'),
    getHealth: () => apiClient.get('/gmcp/data-ingestion/health'),
    startSource: (id: string) => apiClient.post(`/gmcp/data-ingestion/api/v1/sources/${id}/start`),
  },
  timeSeries: {
    analyze: (data: TimeSeriesRequest) => apiClient.post('/gmcp/time-series/api/v1/analyze', data),
    detectAnomalies: (data: TimeSeriesRequest) => apiClient.post('/gmcp/time-series/api/v1/anomalies', data),
  },
  topology: {
    analyze: (data: TopologyRequest) => apiClient.post('/gmcp/topology/api/v1/analyze', data),
    predictLinks: (data: TopologyRequest) => apiClient.post('/gmcp/topology/api/v1/predict-links', data),
  },
  knowledge: {
    query: (data: QueryRequest) => apiClient.post('/gmcp/knowledge/api/v1/query', data),
    reason: (data: ReasoningRequest) => apiClient.post('/gmcp/knowledge/api/v1/reason', data),
    getOntology: () => apiClient.get('/gmcp/knowledge/api/v1/ontology'),
  },
  consistency: {
    validate: (data: ValidationRequest) => apiClient.post('/gmcp/consistency/api/v1/validate', data),
  },
};

export const isdpApi = {
  llm: {
    chat: (data: ChatRequest) => apiClient.post('/isdp/llm/v1/chat/completions', data),
    listTemplates: () => apiClient.get('/isdp/llm/api/v1/templates'),
    renderTemplate: (data: TemplateRenderRequest) => apiClient.post('/isdp/llm/api/v1/templates/render', data),
  },
  scheduling: {
    createSchedule: (data: ScheduleRequest) => apiClient.post('/isdp/scheduling/v1/schedule', data),
    validatePlan: (data: ValidateRequest) => apiClient.post('/isdp/scheduling/v1/validate', data),
    listPlans: (params?: PlanListParams) => apiClient.get('/isdp/scheduling/v1/plans', { params }),
    getPlan: (id: string) => apiClient.get(`/isdp/scheduling/v1/plans/${id}`),
  },
  retrieval: {
    search: (data: SearchRequest) => apiClient.post('/isdp/retrieval/v1/search', data),
    rag: (data: RAGRequest) => apiClient.post('/isdp/retrieval/v1/rag', data),
  },
  risk: {
    assess: (data: RiskRequest) => apiClient.post('/isdp/risk/v1/risk-assessment', data),
    powerFlow: (data: PowerFlowRequest) => apiClient.post('/isdp/risk/v1/power-flow', data),
  },
  ticket: {
    generate: (data: TicketRequest) => apiClient.post('/isdp/ticket/v1/generate', data),
    listTemplates: () => apiClient.get('/isdp/ticket/v1/templates'),
  },
};

export const fcdsApi = {
  alarm: {
    submit: (data: AlarmRequest) => apiClient.post('/fcds/alarm/v1/alarms', data),
    getAggregated: (params?: AggregatedParams) => apiClient.get('/fcds/alarm/v1/aggregated', { params }),
    getCepPatterns: () => apiClient.get('/fcds/alarm/v1/cep/patterns'),
  },
  diagnosis: {
    diagnose: (data: DiagnosisRequest) => apiClient.post('/fcds/diagnosis/v1/diagnose', data),
    locate: (data: LocateRequest) => apiClient.post('/fcds/diagnosis/v1/locate', data),
    getHistory: (params?: HistoryParams) => apiClient.get('/fcds/diagnosis/v1/history', { params }),
    getStatistics: () => apiClient.get('/fcds/diagnosis/v1/statistics'),
  },
  situation: {
    evaluate: (data: SituationRequest) => apiClient.post('/fcds/situation/v1/evaluate', data),
    getStatus: () => apiClient.get('/fcds/situation/v1/status'),
    predict: (data: PredictRequest) => apiClient.post('/fcds/situation/v1/predict', data),
  },
  decision: {
    decide: (data: DecisionRequest) => apiClient.post('/fcds/decision/v1/decide', data),
    validate: (data: ValidateDecisionRequest) => apiClient.post('/fcds/decision/v1/validate', data),
    explain: (data: ExplainRequest) => apiClient.post('/fcds/decision/v1/explain', data),
  },
};
```

#### 6.1.2 WebSocket管理器

```typescript
// src/api/websocket.ts
import { useEffect, useRef, useState } from 'react';

export interface AlarmMessage {
  type: 'alarm' | 'pattern_match' | 'connected' | 'subscribed';
  data?: any;
  timestamp?: string;
}

export function useAlarmWebSocket(topics: string[] = ['alarms']) {
  const [isConnected, setIsConnected] = useState(false);
  const [messages, setMessages] = useState<AlarmMessage[]>([]);
  const wsRef = useRef<WebSocket | null>(null);

  useEffect(() => {
    const ws = new WebSocket('/ws/alarms');
    wsRef.current = ws;

    ws.onopen = () => {
      setIsConnected(true);
      // 订阅主题
      ws.send(JSON.stringify({ type: 'subscribe', topics }));
    };

    ws.onmessage = (event) => {
      const message = JSON.parse(event.data);
      setMessages((prev) => [...prev.slice(-99), message]);
    };

    ws.onclose = () => {
      setIsConnected(false);
    };

    ws.onerror = (error) => {
      console.error('WebSocket error:', error);
    };

    return () => {
      ws.close();
    };
  }, [topics.join(',')]);

  const sendMessage = (message: object) => {
    if (wsRef.current?.readyState === WebSocket.OPEN) {
      wsRef.current.send(JSON.stringify(message));
    }
  };

  return { isConnected, messages, sendMessage };
}
```

### 6.2 新增页面组件详细设计

#### 6.2.1 告警中心 (AlarmCenter) - 核心组件

```typescript
// src/components/alarm/AlarmCenter.tsx
interface AlarmCenterProps {
  maxAlarms?: number;
}

export function AlarmCenter({ maxAlarms = 100 }: AlarmCenterProps) {
  const { isConnected, messages } = useAlarmWebSocket(['alarms', 'patterns', 'storms']);
  const [alarms, setAlarms] = useState<Alarm[]>([]);
  const [filters, setFilters] = useState<AlarmFilters>({});

  // 功能:
  // - 实时WebSocket告警流
  // - 告警过滤 (按严重程度、设备、类型)
  // - 告警聚合展示
  // - CEP模式匹配高亮
  // - 告警详情抽屉
  // - 告警确认/处理操作
}
```

#### 6.2.2 拓扑可视化 (TopologyViewer)

```typescript
// src/components/topology/TopologyViewer.tsx
// 使用 react-force-graph 或 cytoscape.js

export function TopologyViewer() {
  // 功能:
  // - 电网拓扑图可视化
  // - 节点/边颜色编码 (状态、类型)
  // - 点击节点查看详情
  // - GNN嵌入可视化 (t-SNE降维)
  // - 链路预测结果展示
  // - 拓扑变化检测高亮
}
```

#### 6.2.3 知识图谱浏览器 (KnowledgeGraphExplorer)

```typescript
// src/components/knowledge/KnowledgeGraphExplorer.tsx

export function KnowledgeGraphExplorer() {
  // 功能:
  // - 知识图谱交互式浏览
  // - Cypher查询界面
  // - 自然语言查询
  // - 推理路径可视化
  // - 实体详情面板
  // - 关系过滤器
}
```

#### 6.2.4 AI助手 (LLMAssistant)

```typescript
// src/components/llm/LLMAssistant.tsx

export function LLMAssistant() {
  // 功能:
  // - 对话式AI界面
  // - 流式响应显示
  // - 预设模板快捷使用
  // - 响应解析 (JSON、动作、调度)
  // - 历史对话管理
  // - 上下文设置
}
```

#### 6.2.5 风险评估仪表板 (RiskAssessment)

```typescript
// src/components/risk/RiskAssessment.tsx

export function RiskAssessment() {
  // 功能:
  // - 潮流计算结果可视化
  // - N-1分析结果表格
  // - 风险热力图
  // - 安全规则违反列表
  // - 缓解措施建议
  // - 历史风险趋势图
}
```

#### 6.2.6 态势感知大屏 (SituationAwareness)

```typescript
// src/components/situation/SituationAwareness.tsx

export function SituationAwareness() {
  // 功能:
  // - 全网态势概览
  // - ST-GNN预测可视化
  // - 风险区域标注
  // - 时间轴预测展示
  // - 高风险节点列表
  // - 处置建议显示
}
```

---

## 7. 实时数据展示方案

### 7.1 WebSocket集成架构

```
┌─────────────────────────────────────────────────────────────┐
│                       前端应用                               │
├─────────────────────────────────────────────────────────────┤
│  ┌─────────────┐  ┌─────────────┐  ┌─────────────┐         │
│  │ AlarmStore  │  │ MetricStore │  │ StatusStore │   ...   │
│  │  (Zustand)  │  │  (Zustand)  │  │  (Zustand)  │         │
│  └──────┬──────┘  └──────┬──────┘  └──────┬──────┘         │
│         │                │                │                 │
│  ┌──────┴────────────────┴────────────────┴──────┐         │
│  │            WebSocket Connection Manager        │         │
│  │  - 自动重连                                    │         │
│  │  - 心跳保活                                    │         │
│  │  - 消息路由                                    │         │
│  └────────────────────────┬──────────────────────┘         │
└───────────────────────────┼─────────────────────────────────┘
                            │
                            ▼
                    ┌───────────────┐
                    │  API Gateway  │
                    │   WebSocket   │
                    │    Proxy      │
                    └───────┬───────┘
                            │
            ┌───────────────┼───────────────┐
            ▼               ▼               ▼
    ┌───────────────┐  ┌─────────┐  ┌─────────────┐
    │ alarm-fusion  │  │  其他   │  │   未来      │
    │  /ws/alarms   │  │  服务   │  │  WebSocket  │
    └───────────────┘  └─────────┘  └─────────────┘
```

### 7.2 WebSocket消息类型

```typescript
// 告警消息
interface AlarmWSMessage {
  type: 'alarm';
  data: {
    alarm_id: string;
    device_id: string;
    alarm_type: string;
    severity: 'critical' | 'major' | 'minor' | 'warning' | 'info';
    description: string;
    timestamp: string;
    correlation_id?: string;
  };
}

// CEP模式匹配
interface PatternMatchMessage {
  type: 'pattern_match';
  data: {
    pattern_id: string;
    pattern_name: string;
    matched_alarms: string[];
    output_event: Record<string, any>;
    timestamp: string;
  };
}

// 告警风暴
interface StormMessage {
  type: 'storm';
  data: {
    status: 'started' | 'ongoing' | 'ended';
    alarm_count: number;
    duration_seconds: number;
    affected_devices: string[];
  };
}
```

### 7.3 实时更新策略

| 数据类型 | 更新方式 | 频率 | 说明 |
|---------|---------|------|------|
| 告警 | WebSocket推送 | 实时 | alarm-fusion服务主动推送 |
| 系统指标 | REST轮询 | 5-10秒 | 各服务/metrics端点 |
| 态势感知 | REST轮询 | 30秒 | situation服务status端点 |
| 服务健康 | REST轮询 | 30秒 | 各服务/health端点 |
| 调度计划 | REST按需 | 用户触发 | 用户操作时拉取 |

---

## 8. 实施计划

### 8.1 阶段划分

#### Phase 1: 基础设施 (1周)

- [ ] 搭建API网关服务
- [ ] 配置多服务代理路由
- [ ] 实现WebSocket代理
- [ ] 创建统一API客户端层

#### Phase 2: 核心集成 (2周)

- [ ] 集成alarm-fusion WebSocket实时告警
- [ ] 集成scheduling服务替换mock数据
- [ ] 集成diagnosis服务替换mock数据
- [ ] 集成decision服务替换mock数据

#### Phase 3: 功能扩展 (2周)

- [ ] 新增TopologyViewer组件
- [ ] 新增KnowledgeGraphExplorer组件
- [ ] 新增RiskAssessment仪表板
- [ ] 新增SituationAwareness大屏

#### Phase 4: AI增强 (1周)

- [ ] 集成LLM对话界面
- [ ] 集成RAG知识检索
- [ ] 集成票据生成功能

#### Phase 5: 优化完善 (1周)

- [ ] 性能优化
- [ ] 错误处理增强
- [ ] 离线支持
- [ ] 移动端适配

### 8.2 技术债务

| 问题 | 优先级 | 建议方案 |
|------|--------|---------|
| 无状态管理 | 高 | 扩展Zustand store结构 |
| 无API错误处理 | 高 | 添加统一错误拦截器 |
| 无加载状态 | 中 | 添加React Query |
| 无离线缓存 | 中 | 添加Service Worker |
| 无国际化 | 低 | 添加i18n支持 |

---

## 9. 性能考量

### 9.1 前端性能优化建议

1. **代码分割**: 按路由懒加载页面组件
2. **虚拟列表**: 告警列表使用虚拟滚动
3. **图表优化**: 限制数据点数量，使用Canvas渲染
4. **WebSocket节流**: 高频消息批量更新
5. **状态管理**: 避免不必要的重渲染

### 9.2 网络优化建议

1. **API网关缓存**: 对静态配置进行缓存
2. **压缩**: 启用gzip/brotli压缩
3. **连接复用**: HTTP/2多路复用
4. **预取**: 关键路由预加载

---

## 10. 总结

本报告详细分析了Grid AutoPilot项目的前后端集成现状，识别出:

1. **14个后端服务**功能完善但前端未集成
2. 现有**5个前端组件**全部使用Mock数据
3. **WebSocket**实时功能(alarm-fusion)未利用
4. 缺少**API网关**进行服务聚合

建议按照本报告的实施计划，分5个阶段完成集成工作，预计总工期7周。首先搭建API网关基础设施，然后逐步替换Mock数据为真实API调用，最后扩展新功能组件。

---

**报告生成时间**: 2026-01-04
**最后更新时间**: 2026-01-16
**分析范围**: /Users/zhengxiaodong/exps/grid-autopilot
**前端路径**: /services/isdp/human-ai/frontend
**后端服务数**: 14个

## 更新日志

### 2026-01-16 更新
- ✅ Chat智能对话系统已完整实现 (14个组件 + 8种卡片类型)
- ✅ 集成多LLM提供商 (ollama, vLLM, OpenAI, Anthropic, DeepSeek, Kimi等)
- ✅ 实现完整的RLHF反馈系统
- ✅ 支持浮动聊天窗口、光标助手、文本选择快捷操作
- ⚠️ 其他GMCP/ISDP/FCDS组件仍使用Mock数据,待集成
