# Design: Chat 功能增强技术设计

## Context

Grid AutoPilot 是电网自主巡航系统，Chat 模块是核心人机交互入口。当前系统已具备：
- LangGraph Agent 编排 (75+ 工具)
- 8 种业务卡片 (TaskCard, PlanCard, DiagnosisCard 等)
- SSE 流式传输
- 多 LLM 提供商支持 (8个)

用户期望获得类似 Claude Artifacts / ChatGPT Canvas 的体验，包括数据可视化、代码预览、项目工作空间等能力。

**关键约束**：
- 渐进式集成，复用现有 90% 代码
- 保持系统稳定性，分阶段交付
- 双向联动初期采用固定按钮，避免误操作

## Goals / Non-Goals

**Goals**:
- 实现 Artifacts 面板，支持图表、拓扑图、代码预览
- 重构卡片系统为统一插件架构
- 实现项目工作空间，支持文档上传和项目记忆
- 支持电网专用文件格式上传

**Non-Goals**:
- 全局跨项目记忆 (P1+)
- 语音输入 (仅预留接口)
- Python 沙盒执行 (P3)
- 企业级多用户协作 (后续迭代)

## Decisions

### 1. 架构方案：渐进式集成

**决策**：在现有架构上扩展，而非参考 LibreChat/LobeChat 重构

**理由**：
- 现有代码已经成熟稳定
- 可分阶段交付，风险可控
- 插件系统做好后，可逐步向更现代架构演进

**替代方案**：参考 LibreChat 重构
- 优点：架构更现代
- 缺点：工作量大，交付周期长

### 2. 卡片系统：混合模式插件规范

**决策**：支持 JSON Schema 和 React 组件两种模式

```typescript
// JSON 模式 - 简单卡片
interface JsonCardPlugin {
  mode: 'json';
  schema: JSONSchema;
  template: 'key-value' | 'table' | 'list';
}

// React 模式 - 复杂卡片
interface ReactCardPlugin {
  mode: 'react';
  component: React.ComponentType<CardPluginProps>;
}
```

**理由**：
- JSON 模式降低简单卡片开发门槛
- React 模式保留完全灵活性
- 统一 `CardPluginProps` 接口

### 3. 图表双向联动：固定按钮模式

**决策**：初期使用预定义的操作按钮，而非自由点击联动

```typescript
interface ArtifactAction {
  id: string;
  label: string;           // 如 "深度分析"、"生成报告"
  trigger: 'click';
  agentPrompt: string;     // "分析设备 {{deviceId}} 的历史数据"
}
```

**理由**：
- 避免误操作
- 渐进开放，后续可增加交互能力
- 用户体验可预期

### 4. 文档处理：混合策略

**决策**：根据文件大小自动选择处理策略

| 文件大小 | 策略 | 说明 |
|---------|------|------|
| < 10KB | full_inject | 全文注入 system prompt |
| 10KB - 100KB | rag | 分块 + 向量检索 |
| > 100KB | rag + summary | 分块检索 + 摘要注入 |

**理由**：
- 智能平衡上下文窗口利用率
- 小文档直接注入效果最好
- 大文档避免超出 token 限制

### 5. 状态持久化：PostgresCheckpointer

**决策**：使用 `langgraph-checkpoint-postgres` 替代 `MemorySaver`

**理由**：
- 项目已有 PostgreSQL
- 官方支持，稳定可靠
- 支持跨会话状态恢复

### 6. 代码预览：Sandpack

**决策**：使用 CodeSandbox 的 Sandpack 库

**理由**：
- 成熟稳定，CodeSandbox 生产环境使用
- iframe 沙箱隔离，安全性高
- 支持自托管 bundler
- LibreChat 也采用此方案

## Risks / Trade-offs

| 风险 | 影响 | 缓解措施 |
|------|------|---------|
| 卡片重写工作量大 | 中 | 并行开发8个卡片，复用现有逻辑 |
| pgvector 性能 | 低 | 使用 IVFFlat 索引，分批处理 |
| CAD 文件解析复杂 | 中 | 先提取元数据，复杂解析后续迭代 |
| Sandpack 安全性 | 低 | iframe 沙盒隔离，可自托管 |
| 大文件上传阻塞 | 中 | 分片上传，异步处理 |

## Migration Plan

### Phase 1: 基础框架 (P0)
1. 创建 CardPluginSystem 插件框架
2. 重写现有8个卡片为插件格式 (可并行)
3. 实现 ArtifactPane 基础面板
4. 集成 ChartRenderer + 双向联动按钮

### Phase 2: 项目工作空间 (P1)
1. 数据库迁移 (4张新表 + 1张修改)
2. 实现 Project API
3. 实现 ProjectSidebar 组件
4. 集成 PostgresCheckpointer
5. 实现 ProjectContextManager

### Phase 3: 文件与多模态 (P2)
1. 实现 FileUploadZone 组件
2. 实现 File API
3. 实现 DocumentProcessor
4. 集成 pgvector
5. 集成多模态 LLM

### Phase 4: 代码预览增强 (P2+)
1. 集成 Sandpack
2. 实现 TopologyRenderer
3. 集成 Monaco Editor

### 回滚策略
- 每个 Phase 独立部署
- 功能开关控制新特性
- 数据库迁移支持回滚

## Open Questions

1. **CAD 文件解析深度** - 初期仅提取元数据，还是解析完整图形？
   - 建议：初期元数据，后续迭代

2. **Sandpack 自托管** - 是否需要自托管 bundler？
   - 建议：初期使用公共 CDN，后续评估

3. **向量维度选择** - 1536 (OpenAI) 还是其他维度？
   - 建议：1536，兼容主流 embedding 模型

## References

- 设计文档：`docs/plans/2026-01-22-chat-enhancement-design.md`
- 调研参考：
  - [LobeChat](https://github.com/lobehub/lobe-chat)
  - [Sandpack](https://github.com/codesandbox/sandpack)
  - [langgraph-checkpoint-postgres](https://pypi.org/project/langgraph-checkpoint-postgres/)
