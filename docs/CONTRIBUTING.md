# 文档贡献指南

本指南规定了项目文档的撰写规范，供开发者和 AI 助手参考。

## 📝 文档类型与命名

### 1. 命名规范

**统一使用 kebab-case（小写连字符）**：

```bash
# ✅ 正确
deployment-guide.md
user-management-api.md
performance-optimization.md

# ❌ 错误
DEPLOYMENT_GUIDE.md
DeploymentGuide.md
deployment_guide.md
```

**特殊命名规则**：
- **归档文档**：`YYYY-MM-DD-topic.md`（如 `2026-01-26-deployment.md`）
- **版本化文档**：`topic-v1.2.md`（仅在必要时使用）
- **索引文件**：统一使用 `README.md`

### 2. 文档分类

| 类别 | 目录 | 用途 | 示例 |
|------|------|------|------|
| **架构设计** | `architecture/` | 系统架构、设计决策 | `system-overview.md` |
| **部署运维** | `deployment/` | 部署流程、配置管理 | `deployment-guide.md` |
| **用户指南** | `guides/` | 快速入门、开发指南 | `quickstart.md` |
| **API 文档** | `api/` | 接口规范、API 参考 | `api-specification.md` |
| **认证授权** | `authentication/` | 认证集成、权限管理 | `auth-integration-guide.md` |
| **性能优化** | `performance/` | 性能报告、优化方案 | `performance-report.md` |
| **测试文档** | `testing/` | 测试策略、测试指南 | `e2e-testing.md` |
| **安全相关** | `security/` | 安全审计、修复建议 | `security-fixes.md` |
| **参考资料** | `reference/` | 技术栈、端口列表 | `technology-stack.md` |
| **归档文档** | `archive/` | 历史记录、过时文档 | `2026-01-26-deployment.md` |

## 🎯 文档结构

### 元数据（Front Matter）

**每个文档必须包含以下元数据**：

```yaml
---
title: 文档标题
category: architecture  # 所属分类
tags: [tag1, tag2, tag3]  # 关键标签
last_updated: 2026-01-27  # 最后更新日期
related_code:  # 关联代码路径
  - services/gmcp/
  - shared/models/
status: current  # current | deprecated | draft
review_cycle: quarterly  # monthly | quarterly | yearly
author: AI | Human | Team  # 作者类型
---
```

**元数据字段说明**：

| 字段 | 必填 | 说明 | 示例值 |
|------|------|------|--------|
| `title` | ✅ | 文档标题 | `系统架构概览` |
| `category` | ✅ | 文档分类 | `architecture`, `deployment`, `guides` |
| `tags` | ✅ | 关键标签（2-5个） | `[architecture, microservices, kafka]` |
| `last_updated` | ✅ | 最后更新日期 | `2026-01-27` |
| `related_code` | ⚪ | 关联代码路径 | `- services/gmcp/` |
| `status` | ✅ | 文档状态 | `current`, `deprecated`, `draft` |
| `review_cycle` | ✅ | 复审周期 | `monthly`, `quarterly`, `yearly` |
| `author` | ⚪ | 作者类型 | `AI`, `Human`, `Team` |

### 文档结构模板

```markdown
---
title: 系统架构概览
category: architecture
tags: [architecture, microservices, system-design]
last_updated: 2026-01-27
related_code:
  - services/gmcp/
  - services/isdp/
  - services/fcds/
status: current
review_cycle: quarterly
author: Team
---

# 系统架构概览

> **简介**：一句话描述文档内容和目标读者

## 目录

- [概述](#概述)
- [核心概念](#核心概念)
- [架构设计](#架构设计)
- [相关文档](#相关文档)

## 概述

### 背景

说明为什么需要这个文档，解决什么问题。

### 目标读者

- **开发者**：了解系统架构
- **运维人员**：部署和维护系统
- **架构师**：评估技术选型

## 核心概念

### 术语表

| 术语 | 说明 | 示例 |
|------|------|------|
| GMCP | 电网多模态认知平台 | 数据接入、视觉识别 |

### 关键原则

1. **原则一**：说明
2. **原则二**：说明

## 架构设计

### 系统架构图

```mermaid
graph TD
    A[组件A] --> B[组件B]
    B --> C[组件C]
```

### 组件说明

#### 组件 A

- **功能**：描述功能
- **技术栈**：使用的技术
- **接口**：对外提供的接口

## 相关文档

- [部署指南](../deployment/deployment-guide.md)
- [API 规范](../api/api-specification.md)

## 更新历史

| 日期 | 版本 | 变更内容 | 作者 |
|------|------|----------|------|
| 2026-01-27 | v1.0 | 初始版本 | Team |

---

**反馈与贡献**：如有问题或建议，请提交 Issue 或 PR。
```

## 📋 文档类型指南

### 1. 架构文档 (`architecture/`)

**目的**：描述系统设计、技术选型、架构决策

**必须包含**：
- 架构图（Mermaid 或图片）
- 技术选型理由
- 设计权衡（Trade-offs）
- 未来演进方向

**示例**：
```markdown
---
title: 微服务架构设计
category: architecture
tags: [architecture, microservices, design]
last_updated: 2026-01-27
related_code:
  - services/
status: current
review_cycle: quarterly
---

# 微服务架构设计

## 设计目标

- **高可用**：服务隔离，单点故障不影响整体
- **可扩展**：水平扩展，按需增加实例
- **易维护**：服务独立部署，技术栈灵活

## 架构图

[包含架构图]

## 服务清单

[列出所有服务及其职责]

## 通信机制

[描述服务间通信方式]
```

### 2. 部署文档 (`deployment/`)

**目的**：指导部署流程、环境配置、故障排查

**必须包含**：
- 部署步骤（step-by-step）
- 环境要求（依赖、端口）
- 配置说明
- 健康检查方法
- 回滚流程

**示例**：
```markdown
---
title: 生产环境部署指南
category: deployment
tags: [deployment, production, kubernetes]
last_updated: 2026-01-27
related_code:
  - infrastructure/k8s/
status: current
review_cycle: monthly
---

# 生产环境部署指南

## 前置条件

- Kubernetes 1.28+
- Helm 3.x
- PostgreSQL 15+

## 部署步骤

### 1. 准备配置文件

```bash
cp configs/prod.example.yaml configs/prod.yaml
# 编辑配置
```

### 2. 部署数据库

```bash
helm install postgres bitnami/postgresql -f configs/postgres-values.yaml
```

[继续详细步骤]

## 健康检查

```bash
kubectl get pods -n grid-autopilot
curl https://api.example.com/health
```

## 故障排查

### 问题1：Pod 无法启动

**症状**：...
**原因**：...
**解决**：...
```

### 3. 用户指南 (`guides/`)

**目的**：帮助用户快速上手、解决常见问题

**必须包含**：
- 快速入门（5分钟内运行起来）
- 常见场景示例
- FAQ
- 故障排查

**示例**：
```markdown
---
title: 快速入门指南
category: guides
tags: [quickstart, tutorial, beginner]
last_updated: 2026-01-27
status: current
review_cycle: monthly
---

# 快速入门指南

## 5 分钟快速开始

### 步骤 1：克隆仓库

```bash
git clone https://github.com/example/grid-autopilot.git
cd grid-autopilot
```

### 步骤 2：启动服务

```bash
docker-compose up -d
```

### 步骤 3：验证运行

访问 http://localhost:8080

## 下一步

- [开发指南](development.md)
- [部署指南](../deployment/deployment-guide.md)
```

### 4. API 文档 (`api/`)

**目的**：定义接口规范、请求响应格式

**必须包含**：
- 接口列表
- 请求参数
- 响应格式
- 错误码
- 示例代码

**推荐工具**：OpenAPI/Swagger

### 5. 归档文档 (`archive/`)

**归档规则**：
- 文档状态为 `deprecated`
- 内容已被新文档替代
- 临时性报告（部署记录、状态报告）

**命名规则**：`YYYY-MM-DD-topic.md`

**示例**：
```markdown
---
title: 2026-01-26 部署记录
category: archive
tags: [deployment, history]
last_updated: 2026-01-26
status: deprecated
superseded_by: ../deployment/deployment-guide.md
---

# 2026-01-26 部署记录

**注意**：本文档已归档，最新部署指南请参考 [部署指南](../deployment/deployment-guide.md)

[保留历史记录]
```

## 🚫 文档撰写禁忌

### ❌ 不要做的事

1. **不要在根目录堆积文档**
   - ❌ 新文档直接放在 `docs/` 根目录
   - ✅ 按分类放入对应子目录

2. **不要使用日期作为常规文档名**
   - ❌ `deployment-guide-2026-01-27.md`
   - ✅ `deployment-guide.md`（在元数据中记录日期）
   - ✅ `2026-01-27-deployment.md`（仅用于归档）

3. **不要创建重复文档**
   - ❌ `user-guide.md` + `user-manual.md` + `user-quickstart.md`
   - ✅ 合并为一个文档，使用章节区分

4. **不要省略元数据**
   - ❌ 直接写文档内容
   - ✅ 先添加 YAML Front Matter

5. **不要使用模糊的标题**
   - ❌ `说明.md`, `文档.md`, `README2.md`
   - ✅ `authentication-guide.md`, `api-specification.md`

6. **不要忘记更新相关文档**
   - ❌ 代码变更后不更新文档
   - ✅ 修改代码时同步更新 `related_code` 中的文档

## 🔄 文档更新流程

### 何时更新文档

**触发条件**（满足任一即需更新）：

1. **代码变更**：
   - 添加/删除服务
   - API 接口变更
   - 配置项变更
   - 数据模型变更

2. **架构调整**：
   - 技术栈升级
   - 部署方式改变
   - 服务拆分/合并

3. **定期复审**：
   - 每月复审 `review_cycle: monthly` 的文档
   - 每季度复审 `review_cycle: quarterly` 的文档
   - 每年复审 `review_cycle: yearly` 的文档

### 更新步骤

1. **修改文档内容**
2. **更新元数据**：
   ```yaml
   last_updated: 2026-01-27  # 更新日期
   ```
3. **更新版本历史**：
   ```markdown
   ## 更新历史

   | 日期 | 版本 | 变更内容 | 作者 |
   |------|------|----------|------|
   | 2026-01-27 | v1.1 | 新增 XXX 章节 | AI |
   | 2026-01-26 | v1.0 | 初始版本 | Team |
   ```
4. **更新相关文档**：如有交叉引用的文档也需同步更新

## 🤖 Claude AI 撰写指南

### AI 撰写文档时的检查清单

**创建新文档时**：
- [ ] 确认文档类型和目标目录
- [ ] 使用正确的命名规范（kebab-case）
- [ ] 添加完整的 YAML Front Matter
- [ ] 遵循对应文档类型的结构模板
- [ ] 包含必要的章节（目录、概述、相关文档）
- [ ] 使用 Mermaid 绘制架构图（如适用）
- [ ] 添加代码示例和命令行操作
- [ ] 创建或更新父目录的 README.md

**更新现有文档时**：
- [ ] 更新 `last_updated` 字段
- [ ] 在"更新历史"章节记录变更
- [ ] 检查是否有其他文档需要同步更新
- [ ] 验证所有链接仍然有效
- [ ] 确认代码示例仍然正确

**归档文档时**：
- [ ] 将文档移到 `archive/` 对应子目录
- [ ] 重命名为 `YYYY-MM-DD-topic.md`
- [ ] 设置 `status: deprecated`
- [ ] 添加 `superseded_by` 字段指向新文档
- [ ] 在文档开头添加归档提示

### 文档质量标准

**优秀文档的特征**：
- ✅ **完整性**：覆盖主题的所有重要方面
- ✅ **准确性**：信息与实际代码/配置一致
- ✅ **清晰性**：逻辑清晰，易于理解
- ✅ **实用性**：包含可执行的示例和命令
- ✅ **可维护性**：结构化，易于更新

**文档评分标准**：

| 维度 | 优秀 (90-100) | 良好 (70-89) | 及格 (60-69) | 不及格 (<60) |
|------|--------------|-------------|-------------|--------------|
| **元数据完整** | 所有字段完整 | 缺少1-2个可选字段 | 缺少必填字段 | 无元数据 |
| **结构清晰** | 有目录、章节分明 | 有章节但缺目录 | 结构混乱 | 无结构 |
| **内容准确** | 与代码100%一致 | 偶有过时信息 | 多处不一致 | 严重错误 |
| **示例代码** | 丰富且可执行 | 有示例但不完整 | 示例过少 | 无示例 |
| **更新及时** | 代码变更即更新 | 1周内更新 | 1月内更新 | 长期未更新 |

## 📚 参考资源

- [Markdown 语法指南](https://www.markdownguide.org/)
- [Mermaid 图表语法](https://mermaid.js.org/)
- [YAML Front Matter 规范](https://jekyllrb.com/docs/front-matter/)
- [OpenAPI 规范](https://swagger.io/specification/)

---

**最后更新**：2026-01-27
**维护者**：Grid AutoPilot Team
