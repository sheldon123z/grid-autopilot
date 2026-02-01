# Grid AutoPilot - 电网自主巡航系统（后端）

<p align="center">
  <img src="docs/assets/logo.png" alt="Grid AutoPilot Logo" width="200" />
</p>

<p align="center">
  <strong>基于AI大模型的主配网调度业务自主巡航系统 - 后端服务</strong>
</p>

<p align="center">
  <a href="#功能特性">功能特性</a> •
  <a href="#快速开始">快速开始</a> •
  <a href="#系统架构">系统架构</a> •
  <a href="#文档">文档</a> •
  <a href="#贡献指南">贡献指南</a>
</p>

<p align="center">
  <img src="https://img.shields.io/badge/python-3.11+-blue.svg" alt="Python 3.11+" />
  <img src="https://img.shields.io/badge/license-MIT-green.svg" alt="License: MIT" />
  <img src="https://img.shields.io/badge/status-alpha-orange.svg" alt="Status: Alpha" />
</p>

---

## 项目简介

Grid AutoPilot 后端是面向新型电力系统建设需求的智能调度技术系统，构建**"感知-认知-决策-执行"**一体化的智能调度技术体系。系统覆盖主配网全流程调度业务，实现从电网态势感知、智能计划编排、自主巡航执行到故障协同处置的闭环自治。

> **注意**: 前端代码已迁移到独立仓库 `grid-autopilot-frontend`，详见 [前端仓库](#前端仓库) 章节。

### 核心子系统

| 子系统 | 名称 | 说明 |
|--------|------|------|
| **GMCP** | 电网多模态认知平台 | Grid Multi-modal Cognition Platform，负责多源异构数据融合与电网态势感知 |
| **ISDP** | 智能调度决策平台 | Intelligent Scheduling Decision Platform，负责调度计划智能编排与自主巡航 |
| **FCDS** | 故障协同处置系统 | Fault Collaborative Decision System，负责故障快速诊断与协同处置 |

## 功能特性

### 电网多模态认知 (GMCP)
- 🔌 **多源数据接入** - 支持SCADA、PMU、图纸、文档等多源异构数据融合
- 🔍 **视觉识别** - 电气图纸智能识别，设备状态视觉检测
- 📊 **时序分析** - 电网量测数据时序特征提取与异常检测
- 🗺️ **拓扑建模** - 图神经网络驱动的电网拓扑动态建模
- ✅ **图实校验** - 电网模型与实际运行状态一致性校验

### 智能调度决策 (ISDP)
- 🧠 **调度大模型** - 基于Qwen2.5-72B的电力领域大语言模型
- 📋 **智能编排** - 调度计划自动编排与优化
- 📝 **票据生成** - 操作票智能生成与安全校核
- 🚀 **自主巡航** - 任务图谱驱动的自主执行引擎
- 👥 **人机协同** - 分级授权的人机协同决策
- 🤖 **多智能体系统** - LangGraph 驱动的 Supervisor + Sub-Agent 架构

### 故障协同处置 (FCDS)
- 🚨 **告警融合** - 多源告警智能汇聚与关联分析
- 🎯 **故障定位** - 时空图神经网络精准故障定位
- 🔎 **诊断推理** - 神经符号融合的故障诊断
- 💡 **决策推荐** - 多智能体协同处置方案生成
- 📖 **可解释输出** - 推理链透明的方案解释

## 前端仓库

前端代码已迁移到独立仓库：

| 属性 | 值 |
|------|-----|
| **本地路径** | `../grid-autopilot-frontend` |
| **部署地址** | https://frontend-iota-black-43.vercel.app |
| **技术栈** | React 18 + TypeScript + Vite + Tailwind CSS |

## 快速开始

### 环境要求

- Python 3.11+
- Docker 24.0+
- Kubernetes 1.28+ (生产环境)
- CUDA 12.0+ (GPU推理)

### 安装

```bash
# 克隆仓库
git clone https://github.com/your-org/grid-autopilot.git
cd grid-autopilot

# 创建虚拟环境
python -m venv .venv
source .venv/bin/activate  # Linux/macOS

# 安装依赖
pip install -e ".[dev]"

# 安装全部依赖（包括ML、LLM、DB）
pip install -e ".[all]"
```

### 本地开发

```bash
# 启动开发服务
make dev

# 运行测试
make test

# 代码检查
make lint

# 格式化代码
make format
```

### Docker 部署

```bash
# 构建镜像
make docker-build

# 启动所有服务
docker-compose up -d

# 查看服务状态
docker-compose ps
```

### 服务端口映射

| 平台 | 服务 | 端口 |
|------|------|------|
| Base | user-management | 8000 |
| GMCP | data-ingestion ~ digital-twin | 8001-8008 |
| ISDP | llm-engine ~ human-ai | 8101-8112 |
| FCDS | alarm-fusion ~ execution | 8201-8204, 8113-8114 |

## 系统架构

```
┌─────────────────────────────────────────────────────────────────────────┐
│                      Grid AutoPilot Backend                              │
├─────────────────────────────────────────────────────────────────────────┤
│  ┌─────────────────┐  ┌─────────────────┐  ┌─────────────────┐         │
│  │      GMCP       │  │      ISDP       │  │      FCDS       │         │
│  │  多模态认知平台  │──▶│  智能调度决策   │──▶│  故障协同处置   │         │
│  └────────┬────────┘  └────────┬────────┘  └────────┬────────┘         │
│           │                    │                    │                   │
│  ┌────────▼────────────────────▼────────────────────▼────────┐         │
│  │                     共享服务层 (Shared)                    │         │
│  │  ┌─────────┐ ┌─────────┐ ┌─────────┐ ┌─────────┐         │         │
│  │  │ Models  │ │ Schemas │ │  Utils  │ │  Proto  │         │         │
│  │  └─────────┘ └─────────┘ └─────────┘ └─────────┘         │         │
│  └───────────────────────────────────────────────────────────┘         │
│                                                                         │
│  ┌───────────────────────────────────────────────────────────┐         │
│  │                    基础设施层                              │         │
│  │  Kubernetes │ Kafka │ PostgreSQL │ Neo4j │ Milvus │ Redis │         │
│  └───────────────────────────────────────────────────────────┘         │
└─────────────────────────────────────────────────────────────────────────┘
```

## 项目结构

```
grid-autopilot/
├── services/                    # 微服务 (23个)
│   ├── gmcp/                   # 电网多模态认知平台 (8个服务)
│   ├── isdp/                   # 智能调度决策平台 (8个服务)
│   └── fcds/                   # 故障协同处置系统 (6个服务)
├── shared/                      # 共享代码
│   ├── models/                 # 共享模型定义
│   ├── schemas/                # 数据Schema
│   ├── utils/                  # 工具函数
│   ├── agent/                  # Agent框架
│   └── llm/                    # LLM提供者
├── infrastructure/              # 基础设施配置
├── configs/                     # 配置文件
├── scripts/                     # 脚本工具
├── tests/                       # 测试代码
├── docs/                        # 文档
└── specs/                       # 技术规范
```

## 技术栈

### AI 模型
| 组件 | 技术 |
|------|------|
| 大语言模型 | Qwen2.5-72B, vLLM, LLaMA-Factory |
| 图神经网络 | PyTorch Geometric, GAT, GraphSAGE |
| 多模态融合 | ViT, PaddleOCR, Temporal Transformer |
| 强化学习 | Stable-Baselines3, MAPPO |
| 智能体框架 | LangGraph, LangChain |

### 工程化
| 组件 | 技术 |
|------|------|
| 后端框架 | FastAPI, Python 3.11+ |
| 消息队列 | Apache Kafka, Flink CEP |
| 数据库 | PostgreSQL, TimescaleDB, Neo4j, Milvus, Redis |
| 容器编排 | Kubernetes, Helm, Harbor |
| 模型服务 | Triton Inference Server, vLLM |

## API 概览

### Multi-Agent System

| 端点 | 方法 | 说明 |
|-----|------|-----|
| `/api/v1/agent/run` | POST | 同步执行 Agent 任务 |
| `/api/v1/agent/stream` | WebSocket | 实时流式执行 |
| `/api/v1/agent/state/{session_id}` | GET | 查询会话状态 |
| `/api/v1/agent/intervention/{session_id}/resolve` | POST | 提交人工干预响应 |

### RAGFlow 知识库

| 端点 | 方法 | 说明 |
|-----|------|-----|
| `/api/v1/ragflow/health` | GET | RAGFlow 健康检查 |
| `/api/v1/ragflow/datasets` | GET/POST | 知识库 CRUD |
| `/api/v1/ragflow/retrieval` | POST | 检索查询 |

### WebSocket 实时通知

| 端点 | 方法 | 说明 |
|-----|------|-----|
| `/ws/notifications?token=<JWT>` | WebSocket | 实时通知连接 |
| `/executions/user/list` | GET | 分页查询执行列表 |

## 文档

| 文档 | 说明 |
|------|------|
| [快速开始指南](docs/guides/QUICKSTART.md) | 快速搭建开发环境 |
| [开发指南](docs/guides/DEVELOPMENT.md) | 开发规范与流程 |
| [部署指南](docs/guides/DEPLOYMENT.md) | 生产环境部署 |
| [API 文档](docs/api/API_SPECIFICATION.md) | RESTful API 规范 |
| [Agent API](docs/api/agent-api.md) | 多智能体系统 API |
| [技术规范](specs/) | 各子系统技术规范 |

## 开发规范

### 代码风格
- **Python**: PEP 8, Black (100字符行宽), Ruff
- **提交信息**: [Conventional Commits](https://www.conventionalcommits.org/)

### 质量要求
| 指标 | 要求 |
|------|------|
| 单元测试覆盖率 | >= 80% |
| 集成测试覆盖率 | >= 60% |
| 关键设备识别准确率 | >= 99% |

## 贡献指南

我们欢迎任何形式的贡献！请参阅 [CONTRIBUTING.md](CONTRIBUTING.md) 了解详情。

## 许可证

本项目采用 MIT 许可证 - 详见 [LICENSE](LICENSE) 文件。

---

<p align="center">
  <sub>Built with ❤️ by Grid AutoPilot Team</sub>
</p>
