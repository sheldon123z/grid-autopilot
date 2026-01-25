# Chat功能增强设计方案

> **文档版本**: v1.0
> **创建日期**: 2026-01-22
> **状态**: 设计完成，待实施

---

## 1. 执行摘要

本文档是针对 Grid AutoPilot 电网自主巡航系统 Chat 模块的功能增强设计方案，通过头脑风暴和调研，确定了以下核心增强方向：

| 优先级 | 功能模块 | 决策 |
|--------|----------|------|
| **P0** | 数据可视化 (Artifacts) | 双向联动，初期固定按钮动作 |
| **P1** | 卡片插件系统 | 完全插件化重写，混合模式规范 |
| **P1** | 项目工作空间 | 项目级隔离，混合文档策略 |
| **P2** | 图片识别 | 纯多模态 LLM |
| **P2** | 文件上传 | 电网专用型 (图片/PDF/文档/CAD/SVG/CSV/JSON) |
| **P3** | Python 沙盒 | 后期规划 |

---

## 2. 整体架构

### 2.1 系统架构图

```
┌────────────────────────────────────────────────────────────────────┐
│                           前端层 (React)                            │
├────────────────────────────────────────────────────────────────────┤
│                                                                     │
│  ┌──────────────┐  ┌──────────────┐  ┌──────────────┐              │
│  │ ProjectPanel │  │  ChatMain    │  │ ArtifactPane │              │
│  │ 项目侧边栏    │  │  聊天主区域   │  │ Artifact面板 │              │
│  └──────────────┘  └──────────────┘  └──────────────┘              │
│         │                 │                 │                       │
│         └─────────────────┼─────────────────┘                       │
│                           ↓                                         │
│              ┌─────────────────────────┐                           │
│              │   CardPluginSystem      │                           │
│              │   统一卡片插件系统        │                           │
│              └─────────────────────────┘                           │
│                           │                                         │
└───────────────────────────┼─────────────────────────────────────────┘
                            ↓ HTTP/SSE
┌───────────────────────────┼─────────────────────────────────────────┐
│                      后端层 (FastAPI)                                │
├────────────────────────────────────────────────────────────────────┤
│  ┌────────────┐ ┌────────────┐ ┌────────────┐ ┌────────────┐       │
│  │ ProjectAPI │ │  ChatAPI   │ │  FileAPI   │ │ ArtifactAPI│       │
│  └────────────┘ └────────────┘ └────────────┘ └────────────┘       │
│         │              │              │              │              │
│         └──────────────┴──────────────┴──────────────┘              │
│                                 ↓                                   │
│              ┌─────────────────────────────────┐                   │
│              │  LangGraph Orchestrator (增强)   │                   │
│              │  + PostgresCheckpointer         │                   │
│              │  + ProjectContextManager        │                   │
│              └─────────────────────────────────┘                   │
│                                 │                                   │
└─────────────────────────────────┼───────────────────────────────────┘
                                  ↓
┌─────────────────────────────────┼───────────────────────────────────┐
│                           数据层                                     │
├────────────────────────────────────────────────────────────────────┤
│  ┌────────────┐ ┌────────────┐ ┌────────────┐ ┌────────────┐       │
│  │ PostgreSQL │ │  pgvector  │ │   Redis    │ │  文件存储   │       │
│  │ 核心数据    │ │  向量检索   │ │   缓存     │ │ 本地/MinIO │       │
│  └────────────┘ └────────────┘ └────────────┘ └────────────┘       │
└────────────────────────────────────────────────────────────────────┘
```

### 2.2 核心模块划分

| 模块 | 职责 | 优先级 |
|------|------|--------|
| **CardPluginSystem** | 统一卡片插件框架，支持JSON/React混合 | P0 |
| **ArtifactPane** | Artifacts展示面板，支持图表/代码预览 | P0 |
| **ProjectPanel** | 项目工作空间管理 | P1 |
| **FileUploadSystem** | 多格式文件上传与处理 | P2 |
| **ProjectContextManager** | 项目上下文与文档检索 | P1 |

---

## 3. 卡片插件系统 (CardPluginSystem)

### 3.1 插件协议定义

```typescript
// frontend/src/components/CardPlugin/types.ts

/**
 * 卡片插件基础接口 - 所有卡片必须实现
 */
interface CardPluginManifest {
  id: string;                    // 唯一标识，如 'diagnosis-card'
  version: string;               // 语义化版本
  name: string;                  // 显示名称
  description?: string;          // 描述
  category: CardCategory;        // 分类：visualization | business | system
  mode: 'json' | 'react';        // 渲染模式
}

/**
 * JSON Schema 模式 - 简单卡片
 */
interface JsonCardPlugin extends CardPluginManifest {
  mode: 'json';
  schema: JSONSchema;            // 数据结构定义
  template: string;              // 模板名称：'key-value' | 'table' | 'list' | 'custom'
  actions?: CardAction[];        // 可选操作按钮
}

/**
 * React 组件模式 - 复杂卡片
 */
interface ReactCardPlugin extends CardPluginManifest {
  mode: 'react';
  component: React.ComponentType<CardPluginProps>;
  schema?: ZodSchema;            // 可选，用于数据校验
}

/**
 * 统一的卡片组件 Props
 */
interface CardPluginProps {
  cardId: string;
  data: Record<string, any>;
  actions: CardAction[];
  onAction: (actionId: string, payload?: any) => void;
  onArtifactOpen?: (artifactData: ArtifactData) => void;
}

/**
 * 卡片动作定义
 */
interface CardAction {
  id: string;
  label: string;
  icon?: string;
  style?: 'primary' | 'secondary' | 'danger';
  confirm?: string;              // 需要确认的提示文本
  agentAction?: string;          // 触发的Agent动作
}
```

### 3.2 插件注册表

```typescript
// frontend/src/components/CardPlugin/registry.ts

class CardPluginRegistry {
  private plugins = new Map<string, CardPlugin>();

  register(plugin: CardPlugin): void {
    if (this.plugins.has(plugin.id)) {
      console.warn(`Plugin ${plugin.id} already registered, overwriting`);
    }
    this.plugins.set(plugin.id, plugin);
  }

  registerAll(plugins: CardPlugin[]): void {
    plugins.forEach(p => this.register(p));
  }

  get(cardType: string): CardPlugin | undefined {
    return this.plugins.get(cardType);
  }

  getByCategory(category: CardCategory): CardPlugin[] {
    return Array.from(this.plugins.values())
      .filter(p => p.category === category);
  }
}

export const cardPluginRegistry = new CardPluginRegistry();
```

### 3.3 现有卡片重写映射

| 现有卡片 | 新插件ID | 模式 | 说明 |
|---------|---------|------|------|
| TaskCard | `task-card` | React | 保持复杂交互 |
| PlanCard | `plan-card` | React | 步骤展示+进度 |
| ExecutionLogCard | `execution-log` | React | 实时日志流 |
| AlarmClusterCard | `alarm-cluster` | React | 告警聚类+图表 |
| TopologyLocateCard | `topology-locate` | React | 拓扑定位+联动 |
| TicketDraftCard | `ticket-draft` | React | 可编辑表单 |
| RiskAssessmentCard | `risk-assessment` | React | 风险矩阵+图表 |
| CruiseReportCard | `cruise-report` | React | 报告+数据表格 |

---

## 4. Artifacts 面板 (ArtifactPane)

### 4.1 Artifact 类型定义

```typescript
// frontend/src/components/Artifacts/types.ts

type ArtifactType =
  | 'chart'        // ECharts/D3.js 图表
  | 'topology'     // 电网拓扑图
  | 'react'        // React 组件预览
  | 'html'         // HTML 页面
  | 'svg'          // SVG 图形
  | 'markdown'     // Markdown 文档
  | 'json'         // JSON 数据查看
  | 'image'        // 图片展示
  | 'python'       // Python 代码 (P3阶段)
  ;

interface ArtifactData {
  id: string;
  type: ArtifactType;
  title: string;
  content: string | object;
  metadata?: {
    createdAt: string;
    sourceMessageId?: string;
    editable?: boolean;
  };
  actions?: ArtifactAction[];
}

interface ArtifactAction {
  id: string;
  label: string;
  trigger: 'click' | 'select' | 'hover';
  targetType?: string;
  agentPrompt: string;
}
```

### 4.2 面板布局结构

```
┌─────────────────────────────────────────────────────────────┐
│  ArtifactPane                                                │
├─────────────────────────────────────────────────────────────┤
│  ┌─────────────────────────────────────────────────────┐    │
│  │ Header                                               │    │
│  │ [标题]                    [Code] [Preview] [⋮ 更多]  │    │
│  └─────────────────────────────────────────────────────┘    │
│                                                              │
│  ┌─────────────────────────────────────────────────────┐    │
│  │ Content Area                                         │    │
│  │                                                      │    │
│  │   Tab: Code      │   Tab: Preview                   │    │
│  │   ┌───────────┐  │   ┌───────────────────────┐     │    │
│  │   │ Monaco    │  │   │                       │     │    │
│  │   │ Editor    │  │   │   Sandpack Preview    │     │    │
│  │   │           │  │   │   / ECharts Render    │     │    │
│  │   │           │  │   │   / Topology View     │     │    │
│  │   └───────────┘  │   └───────────────────────┘     │    │
│  │                                                      │    │
│  └─────────────────────────────────────────────────────┘    │
│                                                              │
│  ┌─────────────────────────────────────────────────────┐    │
│  │ Action Bar (双向联动按钮)                             │    │
│  │ [📊 深度分析] [📋 生成报告] [🔍 查看详情]             │    │
│  └─────────────────────────────────────────────────────┘    │
└─────────────────────────────────────────────────────────────┘
```

### 4.3 渲染器注册表

```typescript
// frontend/src/components/Artifacts/renderers/index.ts

export const artifactRenderers: Record<ArtifactType, React.ComponentType<RendererProps>> = {
  chart: ChartRenderer,          // ECharts 封装
  topology: TopologyRenderer,    // 基于 AntV G6 或 ECharts Graph
  react: SandpackRenderer,       // CodeSandbox Sandpack
  html: SandpackRenderer,        // 复用 Sandpack
  svg: SvgRenderer,              // 直接渲染 SVG
  markdown: MarkdownRenderer,    // react-markdown
  json: JsonRenderer,            // react-json-view
  image: ImageRenderer,          // 图片查看器
  python: PythonRenderer,        // P3: Pyodide 沙盒
};
```

### 4.4 图表双向联动示例

```typescript
// frontend/src/components/Artifacts/renderers/ChartRenderer.tsx

export function ChartRenderer({ artifact, onAction }: ChartRendererProps) {
  const chartRef = useRef<EChartsInstance>(null);

  const option = useMemo(() => {
    return typeof artifact.content === 'string'
      ? JSON.parse(artifact.content)
      : artifact.content;
  }, [artifact.content]);

  // 双向联动：图表点击 → 触发Agent动作
  const onEvents = useMemo(() => ({
    'click': (params: ECElementEvent) => {
      const action = artifact.actions?.find(a =>
        a.trigger === 'click' &&
        (!a.targetType || params.componentType === a.targetType)
      );

      if (action) {
        const prompt = action.agentPrompt.replace(
          /\{\{(\w+)\}\}/g,
          (_, key) => params.data?.[key] ?? params[key] ?? ''
        );
        onAction(action.id, { prompt, sourceData: params.data });
      }
    }
  }), [artifact.actions, onAction]);

  return (
    <ReactECharts
      ref={chartRef}
      option={option}
      onEvents={onEvents}
      style={{ height: '100%', width: '100%' }}
    />
  );
}
```

---

## 5. 项目工作空间 (Project Workspace)

### 5.1 数据模型设计

```sql
-- 新增表：projects (项目工作空间)
CREATE TABLE projects (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id UUID NOT NULL REFERENCES users(id),
    name VARCHAR(255) NOT NULL,
    description TEXT,
    icon VARCHAR(50),
    settings JSONB DEFAULT '{}',
    created_at TIMESTAMPTZ DEFAULT NOW(),
    updated_at TIMESTAMPTZ DEFAULT NOW(),
    archived_at TIMESTAMPTZ
);

-- 新增表：project_documents (项目文档)
CREATE TABLE project_documents (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    project_id UUID NOT NULL REFERENCES projects(id) ON DELETE CASCADE,
    filename VARCHAR(255) NOT NULL,
    file_type VARCHAR(50) NOT NULL,
    file_size BIGINT NOT NULL,
    storage_path VARCHAR(500) NOT NULL,
    processing_status VARCHAR(20) DEFAULT 'pending',
    content_strategy VARCHAR(20) NOT NULL,  -- 'full_inject' | 'rag' | 'summary'
    full_text TEXT,
    summary TEXT,
    chunk_count INTEGER DEFAULT 0,
    metadata JSONB DEFAULT '{}',
    created_at TIMESTAMPTZ DEFAULT NOW()
);

-- 新增表：project_memories (项目记忆)
CREATE TABLE project_memories (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    project_id UUID NOT NULL REFERENCES projects(id) ON DELETE CASCADE,
    memory_type VARCHAR(50) NOT NULL,
    content TEXT NOT NULL,
    source_message_id UUID,
    confidence FLOAT DEFAULT 1.0,
    created_at TIMESTAMPTZ DEFAULT NOW(),
    expires_at TIMESTAMPTZ
);

-- 修改现有表：chat_sessions 添加项目关联
ALTER TABLE chat_sessions
ADD COLUMN project_id UUID REFERENCES projects(id) ON DELETE SET NULL;

-- 向量索引 (pgvector)
CREATE TABLE document_chunks (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    document_id UUID NOT NULL REFERENCES project_documents(id) ON DELETE CASCADE,
    chunk_index INTEGER NOT NULL,
    content TEXT NOT NULL,
    embedding vector(1536),
    metadata JSONB DEFAULT '{}'
);

CREATE INDEX ON document_chunks USING ivfflat (embedding vector_cosine_ops);
```

### 5.2 后端 API 设计

```python
# services/isdp/chat/api/v1/project_routes.py

router = APIRouter(prefix="/projects", tags=["projects"])

# 项目 CRUD
@router.post("/", response_model=ProjectResponse)
async def create_project(request: CreateProjectRequest, ...): pass

@router.get("/", response_model=List[ProjectResponse])
async def list_projects(...): pass

@router.get("/{project_id}", response_model=ProjectDetailResponse)
async def get_project(project_id: UUID, ...): pass

@router.patch("/{project_id}", response_model=ProjectResponse)
async def update_project(project_id: UUID, request: UpdateProjectRequest, ...): pass

@router.delete("/{project_id}")
async def archive_project(project_id: UUID, ...): pass

# 项目文档
@router.post("/{project_id}/documents", response_model=DocumentResponse)
async def upload_document(project_id: UUID, file: UploadFile, ...): pass

@router.get("/{project_id}/documents", response_model=List[DocumentResponse])
async def list_documents(project_id: UUID, ...): pass

@router.delete("/{project_id}/documents/{document_id}")
async def delete_document(project_id: UUID, document_id: UUID, ...): pass

# 项目记忆
@router.get("/{project_id}/memories", response_model=List[MemoryResponse])
async def list_memories(project_id: UUID, ...): pass

@router.delete("/{project_id}/memories/{memory_id}")
async def delete_memory(project_id: UUID, memory_id: UUID, ...): pass
```

### 5.3 文档处理策略 (混合模式)

```python
# services/isdp/chat/services/document_processor.py

class DocumentProcessor:
    FULL_INJECT_MAX_SIZE = 10 * 1024      # 10KB 以下全文注入
    SUMMARY_THRESHOLD = 100 * 1024         # 100KB 以上生成摘要

    async def process_document(self, document, file_content: bytes):
        file_size = len(file_content)
        text = await self._extract_text(document.file_type, file_content)

        if file_size <= self.FULL_INJECT_MAX_SIZE:
            strategy = 'full_inject'
            document.full_text = text
        elif file_size >= self.SUMMARY_THRESHOLD:
            strategy = 'rag'
            chunks = self._chunk_text(text)
            embeddings = await self._embed_chunks(chunks)
            await self._store_chunks(document.id, chunks, embeddings)
            document.summary = await self._generate_summary(text)
        else:
            strategy = 'rag'
            chunks = self._chunk_text(text)
            embeddings = await self._embed_chunks(chunks)
            await self._store_chunks(document.id, chunks, embeddings)

        document.content_strategy = strategy
```

---

## 6. 文件上传系统

### 6.1 支持的文件类型

```typescript
export const SUPPORTED_FILE_TYPES = {
  image: {
    extensions: ['.jpg', '.jpeg', '.png', '.gif', '.webp'],
    maxSize: 20 * 1024 * 1024,  // 20MB
  },
  document: {
    extensions: ['.pdf', '.docx', '.doc', '.txt'],
    maxSize: 50 * 1024 * 1024,  // 50MB
  },
  spreadsheet: {
    extensions: ['.xlsx', '.xls', '.csv'],
    maxSize: 30 * 1024 * 1024,  // 30MB
  },
  cad: {
    extensions: ['.dwg', '.dxf'],
    maxSize: 100 * 1024 * 1024, // 100MB
  },
  vector: {
    extensions: ['.svg'],
    maxSize: 10 * 1024 * 1024,  // 10MB
  },
  data: {
    extensions: ['.json', '.xml'],
    maxSize: 20 * 1024 * 1024,  // 20MB
  },
};
```

### 6.2 前端组件

- `FileUploadZone`: 支持拖拽、点击选择、粘贴图片
- 文件类型自动识别和图标显示
- 上传进度显示
- 文件大小验证

### 6.3 后端 API

- `POST /files/upload`: 通用文件上传
- `POST /files/upload/{file_id}/process-image`: 图片处理为 base64

---

## 7. 前端整体布局

### 7.1 页面布局结构

```
┌─────────────────────────────────────────────────────────────────────────┐
│  AppHeader                                                   [用户菜单] │
├─────────────────────────────────────────────────────────────────────────┤
│  ┌──────────┐  ┌────────────────────────────┐  ┌───────────────────┐   │
│  │ Project  │  │       ChatMain             │  │   ArtifactPane    │   │
│  │ Sidebar  │  │                            │  │                   │   │
│  │ (240px)  │  │      (flex-1, min 400px)   │  │   (400px, 可折叠)  │   │
│  └──────────┘  └────────────────────────────┘  └───────────────────┘   │
└─────────────────────────────────────────────────────────────────────────┘
```

### 7.2 状态管理

- `useProjectStore`: 项目列表、当前项目、文档、记忆
- `useChatStore`: 会话、消息、流式状态 (现有增强)
- `useArtifactStore`: 当前Artifact、历史列表、编辑状态

---

## 8. 实施计划

### Phase 1: 基础框架 (P0)
- 1.1 CardPluginSystem 插件框架搭建
- 1.2 现有8个卡片重写为插件格式
- 1.3 ArtifactPane 基础面板组件
- 1.4 ChartRenderer (ECharts) + 双向联动按钮

### Phase 2: 项目工作空间 (P1)
- 2.1 数据库表结构迁移
- 2.2 后端 Project API 实现
- 2.3 前端 ProjectSidebar 组件
- 2.4 LangGraph PostgresCheckpointer 集成
- 2.5 ProjectContextManager 上下文注入

### Phase 3: 文件与多模态 (P2)
- 3.1 FileUploadZone 组件
- 3.2 后端文件处理 API
- 3.3 文档处理器 (混合策略)
- 3.4 pgvector 向量存储集成
- 3.5 多模态 LLM 图片处理集成

### Phase 4: 代码预览增强 (P2+)
- 4.1 Sandpack 集成 (React/HTML预览)
- 4.2 TopologyRenderer (拓扑图)
- 4.3 更多可视化渲染器
- 4.4 Monaco 代码编辑器集成

### Phase 5: Python沙盒 (P3 - 后续规划)
- 5.1 Pyodide 浏览器端方案评估
- 5.2 后端沙盒容器方案评估
- 5.3 安全隔离与资源限制

---

## 9. 技术依赖

| 模块 | 新增依赖 | 用途 |
|------|---------|------|
| **前端** | `@codesandbox/sandpack-react` | 代码预览沙盒 |
| | `echarts` + `echarts-for-react` | 图表渲染 |
| | `@monaco-editor/react` | 代码编辑器 |
| | `react-markdown` | Markdown渲染 |
| | `react-json-view` | JSON查看器 |
| **后端** | `langgraph-checkpoint-postgres` | Agent状态持久化 |
| | `pgvector` | 向量存储扩展 |
| | `python-docx`, `openpyxl` | 文档解析 |
| | `ezdxf` | CAD文件解析 |
| | `pypdf2` | PDF解析 |

---

## 10. 参考资料

### 开源项目参考
- [LobeChat](https://github.com/lobehub/lobe-chat) - Artifacts + MCP插件系统
- [LibreChat](https://github.com/danny-avila/LibreChat) - 开源AI聊天平台
- [Sandpack](https://github.com/codesandbox/sandpack) - 代码预览沙盒
- [echarts-for-react](https://github.com/hustcc/echarts-for-react) - ECharts React封装

### 行业参考
- [Claude Artifacts](https://support.claude.com/en/articles/9487310) - Anthropic官方文档
- [ChatGPT Canvas](https://help.openai.com/en/articles/9930697) - OpenAI官方文档
- [LangGraph Memory](https://docs.langchain.com/oss/python/langgraph/add-memory) - LangChain文档

---

**文档状态**: 设计完成，待实施
**下一步**: 创建详细实施任务清单，启动 Phase 1 开发
