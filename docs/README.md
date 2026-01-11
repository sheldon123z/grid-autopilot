# Grid AutoPilot 文档中心

> **更新日期**: 2026-01-09
> **项目状态**: 开发中 (Phase 1-3, 5-6 已完成)

欢迎来到 Grid AutoPilot 文档中心！这里包含系统的所有技术文档。

---

## 文档导航

### 核心文档

| 文档 | 说明 | 适合读者 |
|------|------|---------|
| [项目概述](PROJECT_OVERVIEW.md) | 项目背景、目标与研究内容 | 所有人 |
| [系统架构](ARCHITECTURE.md) | 完整系统架构设计 (64KB) | 架构师、开发者 |
| [技术栈说明](TECHNOLOGY_STACK.md) | 技术选型与详细说明 | 开发者 |
| [服务端口参考](SERVICE_PORTS.md) | 所有服务端口与 API 路径 | 开发者、运维 |

### 使用指南

| 文档 | 说明 | 适合读者 |
|------|------|---------|
| [快速开始](guides/QUICKSTART.md) | 10分钟搭建开发环境 | 新用户 |
| [开发指南](guides/DEVELOPMENT.md) | 开发规范与流程 | 开发者 |
| [部署指南](guides/DEPLOYMENT.md) | 生产环境部署 | 运维人员 |
| [评估基准指南](guides/EVALUATION_BENCHMARKS.md) | 评估基准运行与回归对比 | 开发者、QA |
| [反馈系统指南](guides/FEEDBACK_SYSTEM.md) | 反馈采集与闭环流程 | 开发者、产品 |
| [反馈安全复核](guides/FEEDBACK_SECURITY_REVIEW.md) | 反馈数据安全审查 | 安全、合规 |

### 架构详解

| 文档 | 说明 |
|------|------|
| [服务详细设计](architecture/SERVICE_DETAILS.md) | 微服务模板与规范 |
| [多智能体编排](architecture/MULTI_AGENT_ORCHESTRATION.md) | 多智能体协作与状态机 |

### API 文档

| 文档 | 说明 |
|------|------|
| [API 索引](api/README.md) | API 概览与快速入门 |
| [API 规范](api/API_SPECIFICATION.md) | 完整 API 规范 |
| [Phase 5 服务速览](api/PHASE5_SERVICES.md) | Phase 5 服务接口速览 |

### 技术规范

详细技术规范请参阅项目根目录:

| 文档 | 说明 |
|------|------|
| [TODO.md](../TODO.md) | 项目任务清单与进度 |
| [@fix_plan.md](../@fix_plan.md) | 当前优先级任务 |
| [specs/](../specs/) | 详细技术规范文档 |

---

## 文档结构

```
docs/
├── README.md                    # 本文件 - 文档索引
├── PROJECT_OVERVIEW.md          # 项目概述
├── ARCHITECTURE.md              # 系统架构 (完整版)
├── TECHNOLOGY_STACK.md          # 技术栈说明
├── SERVICE_PORTS.md             # 服务端口参考
│
├── guides/                      # 使用指南
│   ├── QUICKSTART.md           # 快速开始
│   ├── DEVELOPMENT.md          # 开发指南
│   ├── DEPLOYMENT.md           # 部署指南
│   ├── EVALUATION_BENCHMARKS.md # 评估基准指南
│   ├── FEEDBACK_SYSTEM.md       # 反馈系统指南
│   └── FEEDBACK_SECURITY_REVIEW.md # 反馈安全复核
│
├── architecture/                # 架构文档
│   ├── SERVICE_DETAILS.md      # 服务详细设计
│   └── MULTI_AGENT_ORCHESTRATION.md # 多智能体编排
│
├── api/                         # API 文档
│   ├── README.md               # API 索引
│   ├── API_SPECIFICATION.md    # API 规范
│   └── PHASE5_SERVICES.md      # Phase 5 API 速览
│
└── archive/                     # 归档文档 (历史参考)
    ├── DEVELOPMENT_PLAN.md     # 原始开发计划
    ├── SYSTEM_ARCHITECTURE.md  # 早期架构文档
    ├── backend_architecture_assessment.md
    ├── chat-feature-design.md
    └── frontend-backend-integration-report.md
```

---

## 项目快速参考

### 三大子系统

| 子系统 | 英文缩写 | 核心定位 |
|--------|---------|---------|
| 电网多模态认知平台 | GMCP | 感知认知层 (多模态融合 + GNN) |
| 智能调度决策平台 | ISDP | 决策执行层 (LLM + Multi-Agent) |
| 故障协同处置系统 | FCDS | 应急响应层 (ST-GNN + 神经符号) |

### 服务端口速查

| 端口范围 | 系统 | 说明 |
|----------|------|------|
| 3000 | Frontend | Vite 开发服务器 |
| 8102-8111 | ISDP/FCDS | 核心平台服务 |
| 8201-8207 | GMCP | 多模态认知服务 |

### 快速启动

```bash
# 安装依赖
pip install -r requirements.txt

# 启动前端
cd services/isdp/human-ai/frontend && npm run dev

# 启动后端服务
cd services/isdp/chat && uvicorn main:app --port 8102 --reload
```

---

## 阅读建议

### 新手入门

1. 阅读 [项目概述](PROJECT_OVERVIEW.md) 了解项目背景
2. 按照 [快速开始](guides/QUICKSTART.md) 搭建环境
3. 浏览 [系统架构](ARCHITECTURE.md) 理解整体设计

### 开发者

1. 熟悉 [开发指南](guides/DEVELOPMENT.md) 中的规范
2. 查阅 [API 文档](api/) 了解接口
3. 参考 [服务端口](SERVICE_PORTS.md) 进行开发

### 运维人员

1. 阅读 [系统架构](ARCHITECTURE.md) 理解系统组成
2. 按照 [部署指南](guides/DEPLOYMENT.md) 进行部署
3. 参考 [技术规范](../specs/) 中的运维章节

---

## 归档文档说明

`archive/` 目录包含已完成或过时的文档，保留供历史参考：

| 文档 | 归档原因 |
|------|---------|
| DEVELOPMENT_PLAN.md | 已被 TODO.md 取代 |
| SYSTEM_ARCHITECTURE.md | 已合并到 ARCHITECTURE.md |
| backend_architecture_assessment.md | 评估报告，已应用改进 |
| chat-feature-design.md | 功能已实现 |
| frontend-backend-integration-report.md | 集成已完成 |

---

## 文档贡献

如果您发现错误或想改进文档:

1. Fork 仓库
2. 修改文档
3. 提交 Pull Request

文档编写规范:
- 使用中文撰写，技术术语保留英文
- 使用 Markdown 格式
- 保持简洁清晰的表述
- 提供实际可运行的代码示例

---

最后更新: 2026-01-09
