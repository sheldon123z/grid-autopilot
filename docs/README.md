# Grid AutoPilot 文档中心

> **更新日期**: 2026-01-25
> **项目状态**: 全部开发阶段完成 (Phase 1-7 ✅)

欢迎来到 Grid AutoPilot 文档中心！这里包含系统的所有技术文档。

---

## 文档导航

### 核心文档

| 文档 | 说明 | 适合读者 |
|------|------|---------|
| [项目概述](PROJECT_OVERVIEW.md) | 项目背景、目标与研究内容 | 所有人 |
| [系统架构](ARCHITECTURE.md) | 完整系统架构设计 | 架构师、开发者 |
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
| [文档自动化](guides/DOCUMENTATION_AUTOMATION.md) | 文档自动生成与维护 | 开发者 |

### 运维指南

| 文档 | 说明 | 适合读者 |
|------|------|---------|
| [运维手册](OPERATIONS_MANUAL.md) | 完整运维手册 | 运维人员 |
| [配置热更新](CONFIG_HOT_RELOAD_GUIDE.md) | 配置热更新指南 | 运维人员、开发者 |
| [基础设施集成](INFRASTRUCTURE_INTEGRATION_GUIDE.md) | 基础设施集成指南 | 运维人员 |
| [回滚流程](ROLLBACK_PROCEDURES.md) | 回滚操作流程 | 运维人员 |

### 认证与用户管理

| 文档 | 说明 | 适合读者 |
|------|------|---------|
| [认证集成概览](AUTHENTICATION_INTEGRATION_SUMMARY.md) | 认证系统集成概览 | 开发者 |
| [快速接入认证](QUICK_START_AUTH_INTEGRATION.md) | 快速接入认证指南 | 开发者 |
| [用户管理快速入门](user-management-quickstart.md) | 用户管理快速入门 | 开发者 |
| [用户管理指南](user-management-guide.md) | 完整用户管理指南 | 开发者 |
| [认证问题排查](troubleshooting-auth.md) | 认证问题排查指南 | 开发者、运维 |
| [初始管理员配置](initial-admin-setup-guide.md) | 初始管理员配置 | 运维人员 |

### 部署相关

| 文档 | 说明 | 适合读者 |
|------|------|---------|
| [部署检查清单](deployment-checklist.md) | 部署前检查清单 | 运维人员 |
| [部署总结](deployment-summary.md) | 部署总结报告 | 运维人员 |
| [用户管理部署](deploy-user-management.md) | 用户管理模块部署 | 运维人员 |
| [安全修复建议](security-fixes-recommendations.md) | 安全修复建议 | 安全、运维 |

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

### 质量与债务管理

| 文档 | 说明 | 适合读者 |
|------|------|---------|
| [技术债务仪表板](tech-debt/index.md) | 债务状态总览与追踪 | 开发者、Tech Lead |
| [技术债务追踪规范](tech-debt/TRACKING_GUIDE.md) | 债务管理流程与模板 | 开发者 |
| [综合审查报告](reviews/COMPREHENSIVE_REVIEW_2026-01-27.md) | 代码审查与债务识别 | 开发者、架构师 |

### 技术规范

详细技术规范请参阅项目根目录:

| 文档 | 说明 |
|------|------|
| [TODO.md](../TODO.md) | 项目任务清单与进度 |
| [specs/](../specs/) | 详细技术规范文档 |

---

## 文档结构

```
docs/
├── README.md                        # 本文件 - 文档索引
├── PROJECT_OVERVIEW.md              # 项目概述
├── ARCHITECTURE.md                  # 系统架构 (完整版)
├── TECHNOLOGY_STACK.md              # 技术栈说明
├── SERVICE_PORTS.md                 # 服务端口参考
├── OPERATIONS_MANUAL.md             # 运维手册
├── CONFIG_HOT_RELOAD_GUIDE.md       # 配置热更新指南
├── INFRASTRUCTURE_INTEGRATION_GUIDE.md # 基础设施集成指南
├── ROLLBACK_PROCEDURES.md           # 回滚流程
│
├── guides/                          # 使用指南
│   ├── QUICKSTART.md               # 快速开始
│   ├── DEVELOPMENT.md              # 开发指南
│   ├── DEPLOYMENT.md               # 部署指南
│   ├── EVALUATION_BENCHMARKS.md    # 评估基准指南
│   ├── FEEDBACK_SYSTEM.md          # 反馈系统指南
│   ├── FEEDBACK_SECURITY_REVIEW.md # 反馈安全复核
│   └── DOCUMENTATION_AUTOMATION.md # 文档自动化
│
├── architecture/                    # 架构文档
│   ├── SERVICE_DETAILS.md          # 服务详细设计
│   └── MULTI_AGENT_ORCHESTRATION.md # 多智能体编排
│
├── api/                             # API 文档
│   ├── README.md                   # API 索引
│   ├── API_SPECIFICATION.md        # API 规范
│   └── PHASE5_SERVICES.md          # Phase 5 API 速览
│
├── auth_integration_guides/         # 各服务认证集成指南
│   └── [服务名]_auth_integration.md
│
└── archive/                         # 归档文档 (历史参考)
    ├── progress-reports/           # 进度报告
    ├── status-reports/             # 状态报告
    ├── design-plans/               # 设计方案
    ├── analysis-reports/           # 分析报告
    └── [历史文档]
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
| 3000/5173 | Frontend | Vite 开发服务器 |
| 8102-8114 | ISDP/FCDS | 核心平台服务 |
| 8201-8207 | GMCP | 多模态认知服务 |

### 快速启动

```bash
# 安装依赖
pip install -r requirements.txt

# 启动前端
cd frontend && npm install && npm run dev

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
4. 了解 [认证集成](AUTHENTICATION_INTEGRATION_SUMMARY.md) 接入认证

### 运维人员

1. 阅读 [系统架构](ARCHITECTURE.md) 理解系统组成
2. 按照 [部署指南](guides/DEPLOYMENT.md) 进行部署
3. 参考 [运维手册](OPERATIONS_MANUAL.md) 进行运维
4. 熟悉 [回滚流程](ROLLBACK_PROCEDURES.md) 应对紧急情况

---

## 项目完成状态

| 阶段 | 状态 | 说明 |
|------|------|------|
| Phase 1: 基础设施与数据接入 | ✅ 100% | 项目脚手架、共享模块、通信框架 |
| Phase 2: 感知认知层核心服务 | ✅ 100% | GMCP 8个服务完成 |
| Phase 3: 决策层核心能力 | ✅ 100% | ISDP 6个服务完成 |
| Phase 4: 故障处置与集成 | ✅ 100% | FCDS + K8s + 监控告警 |
| Phase 5: 智能增强与智能体扩展 | ✅ 100% | 评测框架、规程验证、多智能体 |
| Phase 6: 前后端集成 | ✅ 100% | Chat系统、任务管理、实时监控 |
| Phase 7: Chat-Driven Agent | ✅ 100% | LangGraph状态机、工具注册表、UI卡片 |

---

## 归档文档说明

`archive/` 目录包含已完成或过时的文档，按类别组织保留供历史参考：

| 子目录 | 内容 |
|------|------|
| progress-reports/ | 阶段进度报告 (PHASE1, PHASE4, SESSION等) |
| status-reports/ | 测试状态报告 (e2e-test, frontend-test等) |
| design-plans/ | 设计方案文档 (chat-enhancement, optimization等) |
| analysis-reports/ | 分析报告 (performance, security, tech-debt等) |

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

最后更新: 2026-01-25
