# Chat Enhancement Implementation Tasks

> **For Claude:** REQUIRED SUB-SKILL: Use superpowers:executing-plans to implement this plan task-by-task.

**Goal:** 实现 Chat 功能增强，包括 Artifacts 面板、卡片插件系统、项目工作空间和文件上传

**Architecture:** 渐进式集成，复用现有架构，分4个阶段交付

**Tech Stack:** React + Zustand + ECharts + Sandpack | FastAPI + LangGraph + PostgreSQL + pgvector

---

## Phase 1: 基础框架 (P0)

### 1.1 Card Plugin System 插件框架

- [ ] 1.1.1 创建 CardPlugin 类型定义
  - **File:** Create `frontend/src/components/CardPlugin/types.ts`
  - **Code:** CardPluginManifest, JsonCardPlugin, ReactCardPlugin, CardPluginProps, CardAction interfaces

- [ ] 1.1.2 实现 CardPluginRegistry
  - **File:** Create `frontend/src/components/CardPlugin/registry.ts`
  - **Code:** CardPluginRegistry class with register, get, getByCategory methods
  - **Test:** `frontend/src/components/CardPlugin/__tests__/registry.test.ts`

- [ ] 1.1.3 实现 CardRenderer 组件
  - **File:** Create `frontend/src/components/CardPlugin/CardRenderer.tsx`
  - **Code:** 查找插件 → 根据mode渲染 → 降级到GenericCard
  - **Test:** `frontend/src/components/CardPlugin/__tests__/CardRenderer.test.tsx`

- [ ] 1.1.4 创建 GenericCard 降级组件
  - **File:** Create `frontend/src/components/CardPlugin/GenericCard.tsx`
  - **Code:** 渲染未知类型卡片的通用组件

- [ ] 1.1.5 创建 JSON 模板渲染器
  - **File:** Create `frontend/src/components/CardPlugin/templates/`
  - **Code:** KeyValueTemplate, TableTemplate, ListTemplate

### 1.2 重写现有8个卡片为插件格式

- [ ] 1.2.1 重写 TaskCard 插件
  - **File:** Modify `frontend/src/components/Chat/cards/TaskCard.tsx`
  - **Code:** 导出 defineCardPlugin({ id: 'task-card', mode: 'react', ... })
  - **Test:** 更新现有测试

- [ ] 1.2.2 重写 PlanCard 插件
  - **File:** Modify `frontend/src/components/Chat/cards/PlanCard.tsx`
  - **Code:** 导出 defineCardPlugin({ id: 'plan-card', mode: 'react', ... })

- [ ] 1.2.3 重写 ExecutionLogCard 插件
  - **File:** Modify `frontend/src/components/Chat/cards/ExecutionLogCard.tsx`
  - **Code:** 导出 defineCardPlugin({ id: 'execution-log', mode: 'react', ... })

- [ ] 1.2.4 重写 AlarmClusterCard 插件
  - **File:** Modify `frontend/src/components/Chat/cards/AlarmClusterCard.tsx`
  - **Code:** 导出 defineCardPlugin({ id: 'alarm-cluster', mode: 'react', ... })

- [ ] 1.2.5 重写 TopologyLocateCard 插件
  - **File:** Modify `frontend/src/components/Chat/cards/TopologyLocateCard.tsx`
  - **Code:** 导出 defineCardPlugin({ id: 'topology-locate', mode: 'react', ... })

- [ ] 1.2.6 重写 TicketDraftCard 插件
  - **File:** Modify `frontend/src/components/Chat/cards/TicketDraftCard.tsx`
  - **Code:** 导出 defineCardPlugin({ id: 'ticket-draft', mode: 'react', ... })

- [ ] 1.2.7 重写 RiskAssessmentCard 插件
  - **File:** Modify `frontend/src/components/Chat/cards/RiskAssessmentCard.tsx`
  - **Code:** 导出 defineCardPlugin({ id: 'risk-assessment', mode: 'react', ... })

- [ ] 1.2.8 重写 CruiseReportCard 插件
  - **File:** Modify `frontend/src/components/Chat/cards/CruiseReportCard.tsx`
  - **Code:** 导出 defineCardPlugin({ id: 'cruise-report', mode: 'react', ... })

- [ ] 1.2.9 更新 CardRegistry 导出所有插件
  - **File:** Modify `frontend/src/components/Chat/cards/CardRegistry.tsx`
  - **Code:** 导入并注册所有卡片插件

- [ ] 1.2.10 集成测试：验证所有卡片渲染
  - **Test:** `frontend/src/components/Chat/cards/__tests__/all-cards.test.tsx`

### 1.3 Artifact Store 状态管理

- [ ] 1.3.1 创建 Artifact 类型定义
  - **File:** Create `frontend/src/components/Artifacts/types.ts`
  - **Code:** ArtifactType, ArtifactData, ArtifactAction interfaces

- [ ] 1.3.2 实现 artifactStore
  - **File:** Create `frontend/src/stores/artifactStore.ts`
  - **Code:** activeArtifact, artifacts[], setActiveArtifact, addArtifact, updateArtifact
  - **Test:** `frontend/src/stores/__tests__/artifactStore.test.ts`

### 1.4 ArtifactPane 基础面板

- [ ] 1.4.1 创建 ArtifactPane 组件
  - **File:** Create `frontend/src/components/Artifacts/ArtifactPane.tsx`
  - **Code:** Header + Content (Code/Preview tabs) + ActionBar
  - **Deps:** 安装 `@monaco-editor/react`

- [ ] 1.4.2 创建 ArtifactHeader 组件
  - **File:** Create `frontend/src/components/Artifacts/ArtifactHeader.tsx`
  - **Code:** 标题 + Code/Preview 切换 + 关闭按钮

- [ ] 1.4.3 创建 ArtifactActionBar 组件
  - **File:** Create `frontend/src/components/Artifacts/ArtifactActionBar.tsx`
  - **Code:** 渲染 artifact.actions 为按钮，处理点击

- [ ] 1.4.4 创建 CodeView 组件
  - **File:** Create `frontend/src/components/Artifacts/CodeView.tsx`
  - **Code:** Monaco Editor 集成，语法高亮

- [ ] 1.4.5 创建渲染器注册表
  - **File:** Create `frontend/src/components/Artifacts/renderers/index.ts`
  - **Code:** artifactRenderers Map

- [ ] 1.4.6 实现 ArtifactPane 测试
  - **Test:** `frontend/src/components/Artifacts/__tests__/ArtifactPane.test.tsx`

### 1.5 ChartRenderer (ECharts 双向联动)

- [ ] 1.5.1 安装 ECharts 依赖
  - **Command:** `cd frontend && npm install echarts echarts-for-react`

- [ ] 1.5.2 创建 ChartRenderer 组件
  - **File:** Create `frontend/src/components/Artifacts/renderers/ChartRenderer.tsx`
  - **Code:** ReactECharts + onEvents 双向联动
  - **Test:** `frontend/src/components/Artifacts/renderers/__tests__/ChartRenderer.test.tsx`

### 1.6 集成到 ChatWorkspace

- [ ] 1.6.1 修改 ChatBody 集成 CardRenderer
  - **File:** Modify `frontend/src/components/Chat/parts/ChatBody.tsx`
  - **Code:** 使用 CardRenderer 替代直接渲染，添加 onArtifactOpen

- [ ] 1.6.2 创建 ChatWorkspace 布局
  - **File:** Create `frontend/src/pages/ChatWorkspace.tsx`
  - **Code:** 三栏布局：Sidebar + ChatMain + ArtifactPane

- [ ] 1.6.3 集成测试：完整流程
  - **Test:** `frontend/src/pages/__tests__/ChatWorkspace.test.tsx`

- [ ] 1.6.4 提交 Phase 1
  - **Command:** `git add . && git commit -m "feat(chat): implement card plugin system and artifacts pane (Phase 1)"`

---

## Phase 2: 项目工作空间 (P1)

### 2.1 数据库迁移

- [ ] 2.1.1 创建 projects 表迁移
  - **File:** Create `services/isdp/chat/database/migrations/003_add_projects.sql`
  - **SQL:** CREATE TABLE projects (id, user_id, name, description, icon, settings, created_at, updated_at, archived_at)

- [ ] 2.1.2 创建 project_documents 表迁移
  - **File:** Same migration file
  - **SQL:** CREATE TABLE project_documents (id, project_id, filename, file_type, file_size, storage_path, processing_status, content_strategy, full_text, summary, chunk_count, metadata, created_at)

- [ ] 2.1.3 创建 project_memories 表迁移
  - **File:** Same migration file
  - **SQL:** CREATE TABLE project_memories (id, project_id, memory_type, content, source_message_id, confidence, created_at, expires_at)

- [ ] 2.1.4 修改 chat_sessions 表
  - **File:** Same migration file
  - **SQL:** ALTER TABLE chat_sessions ADD COLUMN project_id UUID REFERENCES projects(id)

- [ ] 2.1.5 创建 document_chunks 表 (pgvector)
  - **File:** Same migration file
  - **SQL:** CREATE EXTENSION IF NOT EXISTS vector; CREATE TABLE document_chunks (..., embedding vector(1536)); CREATE INDEX ... USING ivfflat

- [ ] 2.1.6 运行迁移
  - **Command:** 执行迁移脚本

### 2.2 后端 Project API

- [ ] 2.2.1 创建 Project 数据模型
  - **File:** Create `services/isdp/chat/models/project.py`
  - **Code:** Project, ProjectDocument, ProjectMemory, DocumentChunk Pydantic models

- [ ] 2.2.2 创建 Project Repository
  - **File:** Create `services/isdp/chat/repositories/project_repository.py`
  - **Code:** CRUD operations for projects, documents, memories

- [ ] 2.2.3 创建 Project Service
  - **File:** Create `services/isdp/chat/services/project_service.py`
  - **Code:** Business logic for project operations

- [ ] 2.2.4 创建 Project API Routes
  - **File:** Create `services/isdp/chat/api/v1/project_routes.py`
  - **Code:** POST/GET/PATCH/DELETE /projects, /projects/{id}/documents, /projects/{id}/memories
  - **Test:** `services/isdp/chat/tests/test_project_routes.py`

- [ ] 2.2.5 注册路由到主应用
  - **File:** Modify `services/isdp/chat/main.py`
  - **Code:** app.include_router(project_router)

### 2.3 PostgresCheckpointer 集成

- [ ] 2.3.1 安装 langgraph-checkpoint-postgres
  - **Command:** `pip install langgraph-checkpoint-postgres`
  - **File:** Update `requirements.txt`

- [ ] 2.3.2 配置 PostgresCheckpointer
  - **File:** Modify `services/isdp/chat/agent/orchestrator.py`
  - **Code:** 替换 MemorySaver 为 PostgresSaver.from_conn_string()

- [ ] 2.3.3 测试状态持久化
  - **Test:** `services/isdp/chat/tests/test_checkpointer.py`

### 2.4 DocumentProcessor 文档处理器

- [ ] 2.4.1 安装文档处理依赖
  - **Command:** `pip install python-docx openpyxl pypdf2 ezdxf`
  - **File:** Update `requirements.txt`

- [ ] 2.4.2 创建 DocumentProcessor
  - **File:** Create `services/isdp/chat/services/document_processor.py`
  - **Code:** process_document, _extract_text, _chunk_text, _embed_chunks, _store_chunks

- [ ] 2.4.3 实现各类型文本提取
  - **File:** Same file
  - **Code:** _extract_pdf, _extract_docx, _extract_xlsx, _extract_csv, _extract_json, _extract_cad, _extract_svg

- [ ] 2.4.4 测试文档处理
  - **Test:** `services/isdp/chat/tests/test_document_processor.py`

### 2.5 ProjectContextManager

- [ ] 2.5.1 创建 ProjectContextManager
  - **File:** Create `services/isdp/chat/services/project_context.py`
  - **Code:** get_project_context, _inject_full_text, _query_rag, _inject_summaries

- [ ] 2.5.2 集成到 Agent Orchestrator
  - **File:** Modify `services/isdp/chat/agent/orchestrator.py`
  - **Code:** 在构建 messages 时调用 ProjectContextManager

- [ ] 2.5.3 测试上下文注入
  - **Test:** `services/isdp/chat/tests/test_project_context.py`

### 2.6 前端 ProjectSidebar

- [ ] 2.6.1 创建 projectStore
  - **File:** Create `frontend/src/stores/projectStore.ts`
  - **Code:** projects, currentProject, fetchProjects, createProject, setCurrentProject
  - **Test:** `frontend/src/stores/__tests__/projectStore.test.ts`

- [ ] 2.6.2 创建 projectApi
  - **File:** Create `frontend/src/services/projectApi.ts`
  - **Code:** list, get, create, update, archive, uploadDocument, listDocuments, deleteDocument

- [ ] 2.6.3 创建 ProjectSidebar 组件
  - **File:** Create `frontend/src/components/Project/ProjectSidebar.tsx`
  - **Code:** 项目列表 + 会话列表 + 文档列表 + 新建项目

- [ ] 2.6.4 创建 ProjectCreateDialog
  - **File:** Create `frontend/src/components/Project/ProjectCreateDialog.tsx`
  - **Code:** 项目创建对话框

- [ ] 2.6.5 创建 DocumentList 组件
  - **File:** Create `frontend/src/components/Project/DocumentList.tsx`
  - **Code:** 文档列表 + 处理状态

- [ ] 2.6.6 集成到 ChatWorkspace
  - **File:** Modify `frontend/src/pages/ChatWorkspace.tsx`
  - **Code:** 添加 ProjectSidebar

- [ ] 2.6.7 测试 ProjectSidebar
  - **Test:** `frontend/src/components/Project/__tests__/ProjectSidebar.test.tsx`

- [ ] 2.6.8 提交 Phase 2
  - **Command:** `git add . && git commit -m "feat(chat): implement project workspace with document processing (Phase 2)"`

---

## Phase 3: 文件与多模态 (P2)

### 3.1 File API

- [ ] 3.1.1 创建 File Storage Service
  - **File:** Create `services/isdp/chat/services/file_storage.py`
  - **Code:** save, read, delete 方法，支持本地和 MinIO

- [ ] 3.1.2 创建 File API Routes
  - **File:** Create `services/isdp/chat/api/v1/file_routes.py`
  - **Code:** POST /files/upload, GET /files/{id}, POST /files/{id}/process-image, DELETE /files/{id}
  - **Test:** `services/isdp/chat/tests/test_file_routes.py`

- [ ] 3.1.3 注册路由
  - **File:** Modify `services/isdp/chat/main.py`
  - **Code:** app.include_router(file_router)

### 3.2 FileUploadZone 组件

- [ ] 3.2.1 创建 FileUploadZone 类型
  - **File:** Create `frontend/src/components/FileUpload/types.ts`
  - **Code:** SUPPORTED_FILE_TYPES, FileUploadZoneProps

- [ ] 3.2.2 创建 FileUploadZone 组件
  - **File:** Create `frontend/src/components/FileUpload/FileUploadZone.tsx`
  - **Code:** 拖拽 + 粘贴 + 点击上传

- [ ] 3.2.3 创建 fileUploadApi
  - **File:** Create `frontend/src/services/fileUploadApi.ts`
  - **Code:** uploadFile with progress callback

- [ ] 3.2.4 创建 FilePreview 组件
  - **File:** Create `frontend/src/components/FileUpload/FilePreview.tsx`
  - **Code:** 文件预览 + 删除按钮

- [ ] 3.2.5 测试 FileUploadZone
  - **Test:** `frontend/src/components/FileUpload/__tests__/FileUploadZone.test.tsx`

### 3.3 集成到 ChatInput

- [ ] 3.3.1 修改 ChatInput 支持文件附件
  - **File:** Modify `frontend/src/components/Chat/parts/ChatInput.tsx`
  - **Code:** 添加 FileUploadZone (compact模式)，维护 attachedFiles 状态

- [ ] 3.3.2 修改发送逻辑支持附件
  - **File:** Same file
  - **Code:** 发送消息时包含 file_ids

### 3.4 多模态 LLM 集成

- [ ] 3.4.1 修改 LLM Client 支持图片
  - **File:** Modify `services/isdp/chat/services/llm_client.py`
  - **Code:** 支持 content: [{ type: 'text' }, { type: 'image_url' }] 格式

- [ ] 3.4.2 修改 Chat Service 处理图片消息
  - **File:** Modify `services/isdp/chat/services/chat_service.py`
  - **Code:** 识别图片附件，转换为多模态格式

- [ ] 3.4.3 测试多模态对话
  - **Test:** `services/isdp/chat/tests/test_multimodal.py`

- [ ] 3.4.4 提交 Phase 3
  - **Command:** `git add . && git commit -m "feat(chat): implement file upload and multimodal support (Phase 3)"`

---

## Phase 4: 代码预览增强 (P2+)

### 4.1 Sandpack 集成

- [ ] 4.1.1 安装 Sandpack
  - **Command:** `cd frontend && npm install @codesandbox/sandpack-react`

- [ ] 4.1.2 创建 SandpackRenderer
  - **File:** Create `frontend/src/components/Artifacts/renderers/SandpackRenderer.tsx`
  - **Code:** React/HTML 代码预览

- [ ] 4.1.3 测试 SandpackRenderer
  - **Test:** `frontend/src/components/Artifacts/renderers/__tests__/SandpackRenderer.test.tsx`

### 4.2 其他渲染器

- [ ] 4.2.1 创建 TopologyRenderer
  - **File:** Create `frontend/src/components/Artifacts/renderers/TopologyRenderer.tsx`
  - **Code:** 基于 ECharts Graph 的拓扑图渲染

- [ ] 4.2.2 创建 MarkdownRenderer
  - **File:** Create `frontend/src/components/Artifacts/renderers/MarkdownRenderer.tsx`
  - **Deps:** `npm install react-markdown remark-gfm`

- [ ] 4.2.3 创建 JsonRenderer
  - **File:** Create `frontend/src/components/Artifacts/renderers/JsonRenderer.tsx`
  - **Deps:** `npm install react-json-view-lite`

- [ ] 4.2.4 创建 SvgRenderer
  - **File:** Create `frontend/src/components/Artifacts/renderers/SvgRenderer.tsx`

- [ ] 4.2.5 创建 ImageRenderer
  - **File:** Create `frontend/src/components/Artifacts/renderers/ImageRenderer.tsx`

- [ ] 4.2.6 注册所有渲染器
  - **File:** Modify `frontend/src/components/Artifacts/renderers/index.ts`
  - **Code:** 导出 artifactRenderers Map

- [ ] 4.2.7 提交 Phase 4
  - **Command:** `git add . && git commit -m "feat(chat): implement code preview with Sandpack and additional renderers (Phase 4)"`

---

## Phase 5: Python 沙盒 (P3 - 后续规划)

### 5.1 方案评估

- [ ] 5.1.1 评估 Pyodide 浏览器端方案
  - **Task:** 调研 Pyodide 对 matplotlib, numpy 的支持情况

- [ ] 5.1.2 评估后端沙盒容器方案
  - **Task:** 调研 Docker + 资源限制方案

- [ ] 5.1.3 选择方案并创建设计文档
  - **File:** Create `docs/plans/python-sandbox-design.md`

### 5.2 实现 (基于选择的方案)

- [ ] 5.2.1 实现 PythonRenderer
  - **File:** Create `frontend/src/components/Artifacts/renderers/PythonRenderer.tsx`

- [ ] 5.2.2 后端沙盒服务 (如选择)
  - **File:** Create `services/isdp/chat/services/python_sandbox.py`

---

## 验收检查清单

- [ ] 所有单元测试通过: `npm test && pytest`
- [ ] 类型检查通过: `npm run typecheck`
- [ ] Lint 检查通过: `npm run lint && ruff check .`
- [ ] 手动测试完成:
  - [ ] 卡片正常渲染
  - [ ] Artifacts 面板打开/关闭
  - [ ] 图表双向联动
  - [ ] 项目创建/切换
  - [ ] 文档上传/处理
  - [ ] 图片识别对话
- [ ] 文档更新: README, API 文档
- [ ] OpenSpec 归档: `openspec archive add-chat-enhancement`
