# Change: Chat 功能增强 - Artifacts、项目工作空间与多模态支持

## Why

当前 Chat 模块虽已具备基础的 Agent 编排和工具调用能力，但与 Claude/ChatGPT 等主流 AI 助手相比，在用户体验、数据可视化、持久化工作空间和多模态输入方面存在明显差距。用户需要：
1. **数据可视化双向联动** - 图表与 Agent 交互，点击触发分析动作
2. **项目工作空间** - 持久化上下文和文档，支持长期任务
3. **Artifacts 面板** - 代码预览、图表展示、拓扑图可视化
4. **多模态输入** - 文件上传、图片识别，支持电网专用文件格式

## What Changes

### P0 - 数据可视化与 Artifacts
- **NEW** ArtifactPane 组件 - 右侧可折叠面板，支持 Code/Preview 双标签
- **NEW** ChartRenderer - ECharts 封装，支持双向联动按钮
- **NEW** TopologyRenderer - 电网拓扑图渲染
- **NEW** SandpackRenderer - React/HTML 代码预览沙盒
- **BREAKING** CardPluginSystem - 完全重写现有8个卡片为插件格式

### P1 - 项目工作空间
- **NEW** projects 表 - 项目工作空间数据模型
- **NEW** project_documents 表 - 项目文档存储
- **NEW** project_memories 表 - 项目记忆存储
- **NEW** document_chunks 表 - 向量索引 (pgvector)
- **NEW** Project API - 项目 CRUD、文档上传、记忆管理
- **NEW** ProjectSidebar 组件 - 前端项目侧边栏
- **NEW** PostgresCheckpointer 集成 - LangGraph 状态持久化
- **NEW** ProjectContextManager - 混合文档策略 (全文/RAG/摘要)
- **MODIFIED** chat_sessions 表 - 添加 project_id 关联

### P2 - 多模态与文件上传
- **NEW** FileUploadZone 组件 - 拖拽、粘贴、点击上传
- **NEW** File API - 文件上传与处理
- **NEW** DocumentProcessor - 混合文档处理策略
- **NEW** 多模态 LLM 集成 - 图片识别

### P3 - Python 沙盒 (后续规划)
- **NEW** PythonRenderer - Pyodide 或后端沙盒方案

## Impact

- **Affected specs**:
  - `frontend-chat` - 新增 Artifacts、卡片插件系统
  - `project-workspace` (新增) - 项目工作空间规范
  - `artifacts` (新增) - Artifacts 面板规范
  - `file-upload` (新增) - 文件上传规范

- **Affected code**:
  - `frontend/src/components/Chat/` - 重构卡片系统
  - `frontend/src/components/Artifacts/` - 新增 Artifacts 面板
  - `frontend/src/components/CardPlugin/` - 新增卡片插件系统
  - `frontend/src/components/FileUpload/` - 新增文件上传组件
  - `frontend/src/stores/` - 新增 projectStore, artifactStore
  - `services/isdp/chat/api/v1/` - 新增 project_routes, file_routes
  - `services/isdp/chat/services/` - 新增 document_processor
  - Database schema - 新增4张表，修改1张表

- **Dependencies**:
  - 前端新增: `@codesandbox/sandpack-react`, `echarts`, `echarts-for-react`, `@monaco-editor/react`
  - 后端新增: `langgraph-checkpoint-postgres`, `pgvector`, `python-docx`, `openpyxl`, `ezdxf`, `pypdf2`
