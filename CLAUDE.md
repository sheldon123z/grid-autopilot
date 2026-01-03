# Grid AutoPilot - 电网自主巡航系统

## 项目概述

本项目是"基于AI大模型感知及主配一体协同全流程调度业务自主巡航技术研究"的软件系统实现，面向新型电力系统建设需求，构建"感知-认知-决策-执行"一体化的智能调度技术体系。

## 架构概览

项目包含三大核心子系统：

- **GMCP** (Grid Multi-modal Cognition Platform) - 电网多模态认知平台
- **ISDP** (Intelligent Scheduling Decision Platform) - 智能调度决策平台
- **FCDS** (Fault Collaborative Decision System) - 故障协同处置系统

## 目录结构

```
grid-autopilot/
├── services/                    # 微服务
│   ├── gmcp/                   # 电网多模态认知平台
│   │   ├── data-ingestion/     # 数据接入服务
│   │   ├── time-series/        # 时序分析服务
│   │   ├── vision/             # 视觉识别服务
│   │   ├── nlp/                # 文本理解服务
│   │   ├── topology/           # 拓扑建模服务
│   │   ├── consistency/        # 图实校验服务
│   │   ├── knowledge/          # 知识图谱服务
│   │   └── digital-twin/       # 数字孪生服务
│   ├── isdp/                   # 智能调度决策平台
│   │   ├── llm-engine/         # 调度大模型服务
│   │   ├── retrieval/          # 知识检索服务
│   │   ├── scheduling/         # 计划编排服务
│   │   ├── risk-check/         # 风险校核服务
│   │   ├── ticket-gen/         # 票据生成服务
│   │   ├── task-graph/         # 任务图谱服务
│   │   ├── autopilot/          # 自主巡航服务
│   │   └── human-ai/           # 人机协同服务
│   └── fcds/                   # 故障协同处置系统
│       ├── alarm-fusion/       # 告警汇聚服务
│       ├── situation/          # 态势感知服务
│       ├── diagnosis/          # 故障诊断服务
│       ├── decision/           # 处置决策服务
│       ├── evaluation/         # 方案评估服务
│       ├── explanation/        # 方案解释服务
│       └── execution/          # 执行监控服务
├── shared/                      # 共享代码
│   ├── models/                 # 共享模型定义
│   ├── utils/                  # 工具函数
│   ├── proto/                  # gRPC协议定义
│   └── schemas/                # 数据Schema
├── infrastructure/              # 基础设施配置
│   ├── k8s/                    # Kubernetes配置
│   ├── docker/                 # Docker配置
│   └── helm/                   # Helm Charts
├── configs/                     # 配置文件
├── scripts/                     # 脚本工具
├── tests/                       # 测试代码
├── docs/                        # 文档
├── notebooks/                   # Jupyter Notebooks
└── data/                        # 数据目录
```

## 核心技术栈

### AI模型技术栈
- **大语言模型**: Qwen2.5-72B, vLLM, LLaMA-Factory
- **图神经网络**: PyTorch Geometric, GAT, GraphSAGE
- **多模态融合**: ViT, PaddleOCR, Temporal Transformer
- **强化学习**: Stable-Baselines3, MAPPO, LangGraph

### 工程化技术栈
- **后端框架**: FastAPI, Spring Cloud Alibaba
- **消息队列**: Apache Kafka, Flink CEP
- **数据库**: PostgreSQL, TimescaleDB, Neo4j, Milvus, Redis
- **容器编排**: Kubernetes, Helm, Harbor
- **模型服务**: Triton Inference Server

## 常用命令

### 开发环境
```bash
# 安装依赖
pip install -r requirements.txt

# 启动开发服务
make dev

# 运行测试
make test

# 代码检查
make lint
```

### Docker操作
```bash
# 构建镜像
make docker-build

# 推送镜像
make docker-push
```

### Kubernetes操作
```bash
# 部署到开发环境
make k8s-deploy-dev

# 部署到生产环境
make k8s-deploy-prod
```

## 开发规范

### 代码风格
- Python: 遵循 PEP 8, 使用 Black 格式化, Ruff 检查
- TypeScript: 遵循 ESLint + Prettier 规范
- 提交信息: 遵循 Conventional Commits 规范

### 分支策略
- `main`: 生产分支
- `develop`: 开发分支
- `feature/*`: 功能分支
- `hotfix/*`: 热修复分支

### PR规范
- 每个PR需要关联Issue
- 需要通过所有CI检查
- 需要至少1人Code Review

## 注意事项

1. **安全性**: 所有AI决策需要通过风险校核，关键操作需人工确认
2. **实时性**: 大模型推理需要优化延迟，使用vLLM/TensorRT加速
3. **可解释性**: AI决策需要提供可解释的推理链
4. **数据隐私**: 敏感数据需要脱敏处理

## 联系方式

如有问题请联系项目负责人或提交Issue。
