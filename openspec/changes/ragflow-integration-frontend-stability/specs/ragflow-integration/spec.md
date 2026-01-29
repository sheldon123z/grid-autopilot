## ADDED Requirements

### Requirement: RAGFlow API 代理服务
系统 SHALL 提供 RAGFlow API 代理层，通过后端统一转发请求到独立部署的 RAGFlow 实例，隐藏 API 凭据并支持认证。

#### Scenario: 代理请求到 RAGFlow
- **WHEN** 前端发送知识库相关 API 请求到 `/api/v1/ragflow/*`
- **THEN** Chat Service 将请求转发到配置的 `RAGFLOW_API_URL`（格式：`http://{address}/api/v1/`），并附加 `Authorization: Bearer {RAGFLOW_API_KEY}` 认证头

#### Scenario: RAGFlow 服务不可用熔断
- **WHEN** RAGFlow 服务连续 5 次请求失败
- **THEN** 系统 SHALL 触发熔断，返回降级响应 `{"code": 503, "message": "知识库服务暂时不可用"}`，前端显示知识库不可用状态

#### Scenario: 响应格式统一
- **WHEN** RAGFlow 返回响应
- **THEN** 系统将 RAGFlow 格式 `{"code": 0, "data": {...}}` 保持原样返回，前端统一处理

### Requirement: 知识库（Dataset）管理
系统 SHALL 支持知识库的完整生命周期管理，包括创建、配置、查询和删除。

#### Scenario: 创建知识库（基础）
- **WHEN** 用户提交创建请求，包含名称（name）和可选描述（description）
- **THEN** 系统调用 `POST /api/v1/datasets` 创建 dataset，使用默认配置

#### Scenario: 创建知识库（高级配置）
- **WHEN** 用户创建知识库时指定高级配置
- **THEN** 系统支持配置：embedding_model（嵌入模型）、chunk_method（分块方法）、parser_config（解析配置）、permission（权限）

#### Scenario: 支持的分块方法
- **WHEN** 用户选择分块方法
- **THEN** 系统支持：naive（通用）、manual（手动）、qa（问答对）、table（表格）、paper（论文）、book（书籍）、laws（法规）、presentation（演示文稿）、picture（图片）、one（单块）、email（邮件）、knowledge-graph（知识图谱）

#### Scenario: 配置解析参数
- **WHEN** 用户使用 naive 分块方法
- **THEN** 系统支持配置：chunk_token_num（分块大小，默认512）、delimiter（分隔符）、layout_recognize（版面识别）、raptor.use_raptor（启用 RAPTOR 层次检索）

#### Scenario: 列出知识库
- **WHEN** 用户请求知识库列表
- **THEN** 系统调用 `GET /api/v1/datasets`，返回：id、name、description、document_count、chunk_count、embedding_model、chunk_method、create_date

#### Scenario: 更新知识库配置
- **WHEN** 用户更新知识库名称或配置
- **THEN** 系统调用 `PUT /api/v1/datasets/{dataset_id}` 更新

#### Scenario: 删除知识库
- **WHEN** 用户删除知识库
- **THEN** 系统调用 `DELETE /api/v1/datasets?ids={dataset_id}` 删除 dataset 及其所有文档和 chunks

### Requirement: 文档管理
系统 SHALL 支持向知识库上传、管理和删除文档。

#### Scenario: 上传文档
- **WHEN** 用户上传文件到指定知识库
- **THEN** 系统调用 `POST /api/v1/datasets/{dataset_id}/documents`（multipart/form-data），返回文档 ID

#### Scenario: 支持的文件类型
- **WHEN** 用户上传文档
- **THEN** 系统支持：PDF、DOCX、DOC、TXT、MD、HTML、XLSX、XLS、CSV、JSON、PPTX、PPT、图片（PNG、JPG、JPEG、GIF、BMP）

#### Scenario: 触发文档解析
- **WHEN** 文档上传成功
- **THEN** 系统调用 `POST /api/v1/datasets/{dataset_id}/chunks` 触发异步解析

#### Scenario: 查询文档列表
- **WHEN** 用户查询知识库中的文档
- **THEN** 系统调用 `GET /api/v1/datasets/{dataset_id}/documents`，返回：id、name、size、chunk_count、token_count、status、progress、create_date

#### Scenario: 文档解析状态
- **WHEN** 查询文档状态
- **THEN** 系统返回状态：UNSTART（未开始）、RUNNING（解析中，含 progress 百分比）、DONE（完成）、FAIL（失败，含 progress_msg 错误信息）

#### Scenario: 删除文档
- **WHEN** 用户删除文档
- **THEN** 系统调用 `DELETE /api/v1/datasets/{dataset_id}/documents?ids={document_id}`

#### Scenario: 停止文档解析
- **WHEN** 用户取消正在解析的文档
- **THEN** 系统调用 `DELETE /api/v1/datasets/{dataset_id}/chunks` 停止解析任务

### Requirement: Chunk 管理
系统 SHALL 支持查看和管理文档的分块（chunks）。

#### Scenario: 查询 Chunks 列表
- **WHEN** 用户查看文档的 chunks
- **THEN** 系统调用 `GET /api/v1/datasets/{dataset_id}/documents/{document_id}/chunks`，返回：id、content、available、important_keywords、positions

#### Scenario: 关键词搜索 Chunks
- **WHEN** 用户在 chunks 中搜索关键词
- **THEN** 系统使用 keywords 查询参数过滤 chunks

#### Scenario: 手动添加 Chunk
- **WHEN** 用户手动添加 chunk 内容
- **THEN** 系统调用 `POST /api/v1/datasets/{dataset_id}/documents/{document_id}/chunks`

#### Scenario: 编辑 Chunk
- **WHEN** 用户编辑 chunk 内容
- **THEN** 系统调用 `PUT /api/v1/datasets/{dataset_id}/documents/{document_id}/chunks/{chunk_id}`

#### Scenario: 禁用/启用 Chunk
- **WHEN** 用户切换 chunk 的可用状态
- **THEN** 系统更新 chunk 的 available 字段

### Requirement: 高级检索功能
系统 SHALL 支持多种检索模式和高级配置。

#### Scenario: 基础语义检索
- **WHEN** 用户发送检索请求
- **THEN** 系统调用 `POST /api/v1/retrieval`，包含 question 和 dataset_ids

#### Scenario: 检索参数配置
- **WHEN** 发起检索请求
- **THEN** 系统支持配置：
  - top_k（向量检索数量，默认1024）
  - similarity_threshold（相似度阈值，默认0.2）
  - vector_similarity_weight（向量权重，默认0.3，关键词权重=1-向量权重）
  - page/page_size（分页）
  - keyword（启用关键词匹配）
  - highlight（高亮匹配词）

#### Scenario: 多知识库检索
- **WHEN** 用户选择多个知识库检索
- **THEN** 系统在 dataset_ids 传入多个 ID（需使用相同 embedding 模型）

#### Scenario: 元数据过滤检索
- **WHEN** 用户添加元数据过滤条件
- **THEN** 系统支持 metadata_condition：字段名（author、url 等）、比较运算符（=、≠、>、<、contains、not contains、start with、empty、not empty）、值

#### Scenario: 跨语言检索
- **WHEN** 用户启用跨语言检索
- **THEN** 系统使用 cross_languages 参数指定目标语言列表

#### Scenario: 重排序模型
- **WHEN** 用户启用重排序
- **THEN** 系统使用 rerank_id 参数指定重排序模型

### Requirement: GraphRAG 知识图谱
系统 SHALL 支持知识图谱的构建、查询和可视化。

#### Scenario: 启用知识图谱分块
- **WHEN** 用户创建知识库时选择 knowledge-graph 分块方法
- **THEN** 系统配置 entity_types（实体类型：organization、person、location、event、time 等）

#### Scenario: 触发知识图谱构建
- **WHEN** 用户请求构建知识图谱
- **THEN** 系统调用 `POST /api/v1/datasets/{dataset_id}/run_graphrag` 异步构建

#### Scenario: 查询知识图谱构建状态
- **WHEN** 用户查询构建进度
- **THEN** 系统调用 `GET /api/v1/datasets/{dataset_id}/trace_graphrag` 返回状态

#### Scenario: 获取知识图谱数据
- **WHEN** 知识图谱构建完成
- **THEN** 系统调用 `GET /api/v1/datasets/{dataset_id}/knowledge_graph` 返回：nodes（实体节点，含 entity_name、entity_type、pagerank）、edges（关系边，含 source、target、description、weight）

#### Scenario: 知识图谱可视化
- **WHEN** 前端请求知识图谱数据
- **THEN** 返回 D3.js 兼容的 graph 格式，用于力导向图渲染

### Requirement: RAPTOR 层次检索
系统 SHALL 支持 RAPTOR（Recursive Abstractive Processing for Tree-Organized Retrieval）层次化检索。

#### Scenario: 启用 RAPTOR
- **WHEN** 用户创建知识库时启用 RAPTOR
- **THEN** 系统在 parser_config 中设置 raptor.use_raptor=true

#### Scenario: RAPTOR 跨文档构建
- **WHEN** RAPTOR 启用且知识库包含多个文档
- **THEN** 系统自动构建跨文档的层次化摘要树

### Requirement: Chat 助手集成
系统 SHALL 支持使用 RAGFlow 内置的 Chat 助手功能。

#### Scenario: 创建 Chat 助手
- **WHEN** 用户创建 Chat 助手关联知识库
- **THEN** 系统调用 `POST /api/v1/chats` 创建助手，关联 dataset_ids

#### Scenario: OpenAI 兼容接口对话
- **WHEN** 用户通过 Chat 助手对话
- **THEN** 系统调用 `POST /api/v1/chats_openai/{chat_id}/chat/completions`（OpenAI 兼容格式），支持流式响应

#### Scenario: 会话管理
- **WHEN** 用户管理对话会话
- **THEN** 系统支持：创建会话（POST /chats/{chat_id}/sessions）、列出会话（GET /chats/{chat_id}/sessions）

### Requirement: Agent 工作流（Agentic RAG）
系统 SHALL 支持 RAGFlow 的 Agent 工作流功能。

#### Scenario: 使用 Agent 对话
- **WHEN** 用户通过 Agent 进行对话
- **THEN** 系统调用 `POST /api/v1/agents_openai/{agent_id}/chat/completions`，支持工具调用

#### Scenario: Agent 文件上传
- **WHEN** 用户向 Agent 上传文件
- **THEN** 系统调用 `POST /v1/canvas/upload/{agent_id}` 上传，返回 file_id

### Requirement: 聊天集成知识库增强
系统 SHALL 支持在现有聊天对话中启用知识库增强。

#### Scenario: 检索增强对话（RAG 模式）
- **WHEN** 用户选择知识库并发送消息
- **THEN** 系统先调用 `POST /api/v1/retrieval` 获取相关 chunks，将检索结果作为上下文注入 LLM 提示词

#### Scenario: 显示引用来源
- **WHEN** AI 回复基于知识库内容
- **THEN** 在回复末尾显示引用的文档片段和来源

#### Scenario: 未选择知识库
- **WHEN** 用户未选择知识库
- **THEN** 系统按原有流程直接调用 Ollama LLM

### Requirement: 嵌入模型配置
系统 SHALL 支持配置不同的嵌入模型。

#### Scenario: 默认嵌入模型
- **WHEN** 创建知识库未指定嵌入模型
- **THEN** 使用默认模型 BAAI/bge-large-zh-v1.5@BAAI

#### Scenario: 可选嵌入模型
- **WHEN** 用户选择嵌入模型
- **THEN** 系统支持：BGE 系列、Jina 系列、BCE 系列、OpenAI embeddings（需配置 API Key）

### Requirement: 健康检查与监控
系统 SHALL 提供 RAGFlow 服务健康检查和状态监控。

#### Scenario: 健康检查
- **WHEN** 系统执行健康检查
- **THEN** 调用 `GET /api/v1/datasets?page=1&page_size=1`，成功返回 healthy

#### Scenario: 服务状态指示
- **WHEN** RAGFlow 服务状态变化
- **THEN** 前端实时显示：healthy（绿色）、degraded（黄色，响应慢）、unhealthy（红色，不可用）

### Requirement: 错误处理
系统 SHALL 正确处理 RAGFlow API 返回的各类错误。

#### Scenario: 认证失败（401）
- **WHEN** RAGFlow 返回 401 Unauthorized
- **THEN** 返回错误提示，建议检查 RAGFLOW_API_KEY 配置

#### Scenario: 资源不存在（404）
- **WHEN** RAGFlow 返回 404 Not Found
- **THEN** 返回错误提示，说明请求的知识库或文档不存在

#### Scenario: 业务错误码
- **WHEN** RAGFlow 返回非零 code（如 102）
- **THEN** 返回对应的错误消息（如 "The dataset doesn't exist"）

#### Scenario: 服务器错误（500）
- **WHEN** RAGFlow 返回 500 Server Error
- **THEN** 记录错误日志，触发重试机制（最多 3 次）
