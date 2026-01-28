# Grid AutoPilot - 电网自主巡航系统

<p align="center">
  <img src="docs/assets/logo.png" alt="Grid AutoPilot Logo" width="200" />
</p>

<p align="center">
  <strong>基于AI大模型的主配网调度业务自主巡航系统</strong>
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

Grid AutoPilot 是面向新型电力系统建设需求的智能调度技术系统，构建**"感知-认知-决策-执行"**一体化的智能调度技术体系。系统覆盖主配网全流程调度业务，实现从电网态势感知、智能计划编排、自主巡航执行到故障协同处置的闭环自治。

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

### 多智能体系统 (Multi-Agent)
- 🎯 **Supervisor 协调** - 中央调度器自动路由任务到专业子 Agent
- 🔬 **深度研究 Agent** - TodoList 驱动的多轮深度分析
- 📚 **知识检索 Agent** - 知识图谱 + 向量检索混合查询
- 💡 **头脑风暴 Agent** - 四阶段方案生成（发散/评估/收敛/精炼）
- 🔄 **闭环机制** - 结果校验、循环检测、状态检查点、审计日志
- ⚡ **实时通信** - WebSocket 流式响应，Generative UI 动态渲染

### 故障协同处置 (FCDS)
- 🚨 **告警融合** - 多源告警智能汇聚与关联分析
- 🎯 **故障定位** - 时空图神经网络精准故障定位
- 🔎 **诊断推理** - 神经符号融合的故障诊断
- 💡 **决策推荐** - 多智能体协同处置方案生成
- 📖 **可解释输出** - 推理链透明的方案解释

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
# .venv\Scripts\activate  # Windows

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

# 启动特定平台服务
docker-compose up -d gmcp-data-ingestion gmcp-time-series

# 查看服务状态
docker-compose ps

# 查看服务日志
docker-compose logs -f gmcp-data-ingestion
```

### Kubernetes/Helm 部署

```bash
# 安装/升级 Helm Chart
helm upgrade --install grid-autopilot infrastructure/helm/grid-autopilot \
  --namespace grid-autopilot \
  --create-namespace

# 使用自定义配置
helm upgrade --install grid-autopilot infrastructure/helm/grid-autopilot \
  --namespace grid-autopilot \
  --set common.environment=production \
  --set ingress.enabled=true \
  --set ingress.host=grid-autopilot.example.com

# 查看部署状态
kubectl get pods -n grid-autopilot -l app.kubernetes.io/instance=grid-autopilot

# 按平台查看服务
kubectl get pods -n grid-autopilot -l grid-autopilot.io/platform=gmcp
kubectl get pods -n grid-autopilot -l grid-autopilot.io/platform=isdp
kubectl get pods -n grid-autopilot -l grid-autopilot.io/platform=fcds

# 端口转发本地访问
kubectl port-forward -n grid-autopilot svc/grid-autopilot-gmcp-data-ingestion 8001:8001
```

详细部署指南请参阅 [部署文档](docs/guides/DEPLOYMENT.md)。

### 服务端口映射

| 平台 | 服务 | 端口 |
|------|------|------|
| Base | user-management | 8000 |
| GMCP | data-ingestion ~ digital-twin | 8001-8008 |
| ISDP | llm-engine ~ human-ai | 8101-8112 |
| FCDS | alarm-fusion ~ decision | 8201-8204 |
| FCDS | explanation, execution | 8113-8114 |

## 系统架构

```
┌─────────────────────────────────────────────────────────────────────────┐
│                           Grid AutoPilot                                 │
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

### 数据流向

```
SCADA/PMU ──┬──▶ 数据接入 ──┬──▶ 时序分析 ──┐
图纸/文档 ──┤              ├──▶ 视觉识别 ──┼──▶ 拓扑建模 ──▶ 知识图谱
台账数据 ──┘              └──▶ 文本理解 ──┘                     │
                                                                 │
                         ┌───────────────────────────────────────┘
                         ▼
调度需求 ──▶ 意图理解 ──▶ 计划编排 ──▶ 风险校核 ──▶ 票据生成 ──▶ 自主执行
                                                                 │
                         ┌───────────────────────────────────────┘
                         ▼
故障信号 ──▶ 告警融合 ──▶ 故障定位 ──▶ 诊断推理 ──▶ 方案生成 ──▶ 协同处置
```

## 项目结构

```
grid-autopilot/
├── services/                    # 微服务
│   ├── gmcp/                   # 电网多模态认知平台
│   │   ├── data-ingestion/     # 数据接入服务 (8001)
│   │   ├── time-series/        # 时序分析服务 (8002)
│   │   ├── vision/             # 视觉识别服务 (8003)
│   │   ├── nlp/                # 文本理解服务 (8004)
│   │   ├── topology/           # 拓扑建模服务 (8005)
│   │   ├── consistency/        # 图实校验服务 (8006)
│   │   ├── knowledge/          # 知识图谱服务 (8007)
│   │   └── digital-twin/       # 数字孪生服务 (8008)
│   ├── isdp/                   # 智能调度决策平台
│   │   ├── llm-engine/         # 调度大模型服务 (8101)
│   │   ├── retrieval/          # 知识检索服务 (8102)
│   │   ├── scheduling/         # 计划编排服务 (8103)
│   │   ├── risk-check/         # 风险校核服务 (8104)
│   │   ├── ticket-gen/         # 票据生成服务 (8105)
│   │   ├── task-graph/         # 任务图谱服务 (8106)
│   │   ├── chat/               # 对话驱动 Agent (8110)
│   │   ├── autopilot/          # 自主巡航服务 (8111)
│   │   └── human-ai/           # 人机协同服务 (8112)
│   └── fcds/                   # 故障协同处置系统
│       ├── alarm-fusion/       # 告警汇聚服务 (8201)
│       ├── situation/          # 态势感知服务 (8202)
│       ├── diagnosis/          # 故障诊断服务 (8203)
│       ├── decision/           # 处置决策服务 (8204)
│       ├── explanation/        # 方案解释服务 (8113)
│       └── execution/          # 执行监控服务 (8114)
├── shared/                      # 共享代码
│   ├── models/                 # 共享模型定义
│   ├── schemas/                # 数据Schema
│   ├── utils/                  # 工具函数
│   ├── proto/                  # gRPC协议定义
│   ├── agent/                  # Agent框架
│   └── llm/                    # LLM提供者
├── infrastructure/              # 基础设施配置
│   ├── k8s/                    # Kubernetes配置
│   ├── docker/                 # Docker配置
│   └── helm/                   # Helm Charts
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

## 文档

| 文档 | 说明 |
|------|------|
| [快速开始指南](docs/guides/QUICKSTART.md) | 快速搭建开发环境 |
| [开发指南](docs/guides/DEVELOPMENT.md) | 开发规范与流程 |
| [部署指南](docs/guides/DEPLOYMENT.md) | 生产环境部署 |
| [系统架构](docs/ARCHITECTURE.md) | 系统架构详解 |
| [API 文档](docs/api/API_SPECIFICATION.md) | RESTful API 规范 |
| [Agent API](docs/api/agent-api.md) | 多智能体系统 API |
| [Agent 开发指南](docs/guides/agent-development.md) | 创建和扩展 Agent |
| [前端 Agent 集成](docs/guides/frontend-agent-integration.md) | 前端 Agent 模式集成 |
| [技术规范](specs/) | 各子系统技术规范 |
| [文档索引](docs/INDEX.md) | 自动生成的文档索引 |

### 文档自动化

本项目采用自动化文档更新工作流，每两周自动检查并生成缺失的文档：

- **自动执行**: 每两周自动运行一次
- **手动触发**: 可通过 GitHub Actions 手动触发
- **自动生成**: 为缺失文档的服务自动创建 README 文件
- **Pull Request**: 自动创建 PR 供审核

详见 [文档自动化工作流](.github/workflows/docs-automation.yml)。

## 开发规范

### 代码风格
- **Python**: PEP 8, Black (100字符行宽), Ruff
- **提交信息**: [Conventional Commits](https://www.conventionalcommits.org/)

### 分支策略
- `main` - 生产分支
- `develop` - 开发分支
- `feature/*` - 功能分支
- `hotfix/*` - 热修复分支

### 质量要求
| 指标 | 要求 |
|------|------|
| 单元测试覆盖率 | >= 80% |
| 集成测试覆盖率 | >= 60% |
| 关键设备识别准确率 | >= 99% |

## 贡献指南

我们欢迎任何形式的贡献！请参阅 [CONTRIBUTING.md](CONTRIBUTING.md) 了解详情。

1. Fork 本仓库
2. 创建功能分支 (`git checkout -b feature/amazing-feature`)
3. 提交更改 (`git commit -m 'feat: add amazing feature'`)
4. 推送分支 (`git push origin feature/amazing-feature`)
5. 创建 Pull Request

## 许可证

本项目采用 MIT 许可证 - 详见 [LICENSE](LICENSE) 文件。

## 致谢

- 国网菏泽供电公司 - 需求方与试点单位
- 西安交通大学 - 技术支持

---

<p align="center">
  <sub>Built with ❤️ by Grid AutoPilot Team</sub>
</p>
