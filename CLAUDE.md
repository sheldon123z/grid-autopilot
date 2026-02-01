
# Grid AutoPilot - 电网自主巡航系统

## 项目概述

本项目是"基于AI大模型感知及主配一体协同全流程调度业务自主巡航技术研究"的软件系统实现，面向新型电力系统建设需求，构建"感知-认知-决策-执行"一体化的智能调度技术体系。

## 📋 任务跟踪

### 关键文档

| 文档 | 用途 | 更新频率 |
|------|------|---------|
| [TODO.md](./TODO.md) | 完整项目任务清单，分阶段组织 | 每完成任务后更新 |
| [@fix_plan.md](./@fix_plan.md) | 当前优先级任务和短期计划 | 每次循环检查 |
| [specs/](./specs/) | 技术规范文档 | 需求变更时更新 |

### 当前开发阶段

**全部23个微服务已完成** ✅

最新完成任务:
- 人机协同服务 (isdp-human-ai) - 反馈收集、审批流程、任务升级
- 方案解释服务 (fcds-explanation) - 决策摘要、推理链、风险分析、方案对比
- 执行监控服务 (fcds-execution) - 状态跟踪、异常检测、回滚操作

已完成阶段:
- Phase 1: 基础设施与数据接入 ✅ 100%
- Phase 2: 感知认知层 (GMCP) ✅ 100% (8个服务)
- Phase 3: 决策层 (ISDP) ✅ 100% (8个服务)
- Phase 4: 故障处置 (FCDS) ✅ 100% (6个服务: alarm-fusion, situation, diagnosis, decision, explanation, execution)
- Phase 5: 智能增强与智能体扩展 ✅ 100%
- Phase 6: 前后端集成 ✅ 100%
- Phase 7: Chat-Driven Agent ✅ 100%

核心能力:
- 23个微服务全部实现 (基础服务 1个 + GMCP 8个 + ISDP 8个 + FCDS 6个)
- AI模型集成完成 (YOLOv8, OCR, BERT, GAT, PPO, LLM)
- 完整的监控告警体系 (Jaeger, Prometheus, Grafana)
- **异步任务执行系统** (PostgreSQL 持久化 + WebSocket 实时推送 + 降级轮询)
- 500+ 单元测试 + 90+ 集成测试 + 10+ 性能测试

### 任务完成检查清单 (必须执行)

每完成一个任务后，**必须**执行以下步骤:

1. ✅ **更新 TODO.md** - 在相应任务前打勾 `[x]`，更新进度百分比
2. ✅ **运行测试** - 执行 `make test` 或相关测试命令确保代码正常
3. ✅ **验证功能** - 手动验证新功能是否正常工作
4. ✅ **提交代码** - 使用 Conventional Commits 规范提交
5. ✅ **更新文档** - 如有 API 变更，更新相关文档

```bash
# 任务完成后的标准流程
make test                    # 运行测试
git add .                    # 暂存更改
git commit -m "feat(scope): description"  # 提交
```

### 🔍 自动检查机制

项目配置了**重大更改检查Hook**，在Claude Code完成任务前自动判断是否需要更新项目文档。

**工作原理**：
- 触发时机：Claude准备停止时自动执行
- 检查指标：文件操作数量、代码规模、架构变更、功能变更
- 判断逻辑：任何一个指标触发（特别是多个同时触发）时认为发生"重大更改"

**Hook的提示示例**：
```json
{
  "hasMajorChanges": true,
  "reason": "修改了8个文件，包含核心API和数据模型重构",
  "recommendedUpdates": ["CLAUDE.md", "README.md", "TODO.md"]
}
```

**需要更新的文档**：
- **CLAUDE.md** - 添加/删除服务、改变开发规范、更新技术栈
- **README.md** - API变化、新特性、使用方式改变
- **TODO.md** - 完成任务进度、新增待做项、优先级变更
- **specs/** - API规范、数据模型、系统架构变更
- **@fix_plan.md** - 短期计划、优先级调整

详细说明请见 [HOOK_GUIDE.md](./HOOK_GUIDE.md)

## 前端仓库

前端代码已迁移到独立仓库，便于独立开发和部署：

| 属性 | 值 |
|------|-----|
| **本地路径** | `/home/zhengxiaodong/exps/grid-autopilot-frontend` |
| **部署地址** | https://frontend-iota-black-43.vercel.app |
| **技术栈** | React 18 + TypeScript + Vite + Tailwind CSS |
| **状态管理** | Zustand |
| **测试框架** | Vitest + Playwright |

### 前端开发

```bash
# 进入前端仓库
cd /home/zhengxiaodong/exps/grid-autopilot-frontend

# 安装依赖
npm ci

# 启动开发服务器
npm run dev

# 运行测试
npm run test

# 生产构建
npm run build
```

### 前端与后端协作

- 开发环境：前端通过 Vite 代理连接本地后端服务（见 `vite.config.ts`）
- 生产环境：通过 Vercel rewrites 代理到 Railway 后端（见 `vercel.json`）
- 3D 模型：现通过后端 API 获取（已移除本地模型服务插件）

## 架构概览

项目包含三大核心子系统，共 23 个微服务：

- **GMCP** (Grid Multi-modal Cognition Platform) - 电网多模态认知平台 (8个服务)
- **ISDP** (Intelligent Scheduling Decision Platform) - 智能调度决策平台 (8个服务)
- **FCDS** (Fault Collaborative Decision System) - 故障协同处置系统 (6个服务)

### 服务清单

**注**: user-management 服务已部署到生产环境（Railway）

| 平台 | 服务名称 | 端口 | 状态 | 核心功能 |
|------|---------|------|------|---------|
| **基础服务** | user-management | 8000 | 🌐 生产部署 | 用户认证、角色权限、组织管理、审计日志 |
| **GMCP** | data-ingestion | 8001 | ✅ | 多源数据接入与预处理 |
| | time-series | 8002 | ✅ | 时序数据分析与异常检测 |
| | vision | 8003 | ✅ | 图像识别 (YOLOv8/OCR) |
| | nlp | 8004 | ✅ | 文本理解 (BERT NER) |
| | topology | 8005 | ✅ | 电网拓扑建模 |
| | consistency | 8006 | ✅ | 图实校验 |
| | knowledge | 8007 | ✅ | 知识图谱管理 (Neo4j) |
| | digital-twin | 8008 | ✅ | 数字孪生仿真 (PandaPower) |
| **ISDP** | llm-engine | 8101 | ✅ | LLM 推理引擎 (vLLM) |
| | retrieval | 8102 | ⚪ | 知识检索 (Milvus) |
| | scheduling | 8103 | ✅ | 计划编排与优化 |
| | risk-check | 8104 | ⚪ | 风险校核 (PandaPower) |
| | ticket-gen | 8105 | ⚪ | 票据生成 |
| | task-graph | 8106 | ✅ | 任务图谱建模 |
| | chat | 8110 | ✅ | 对话驱动 Agent 引擎 + WebSocket 实时通知 |
| | autopilot | 8111 | ✅ | 自主巡航 Agent (LangGraph) |
| | human-ai | 8112 | ✅ | 人机协同与反馈收集 |
| **FCDS** | alarm-fusion | 8201 | ✅ | 告警汇聚与语义分析 |
| | situation | 8202 | ✅ | 态势感知 (GAT) |
| | diagnosis | 8203 | ✅ | 故障诊断与定位 |
| | decision | 8204 | ✅ | 处置决策生成 (PPO/LLM) |
| | explanation | 8113 | ✅ | 方案解释与推理链 |
| | execution | 8114 | ✅ | 执行监控与回滚 |

**图例**: ✅ 完整实现 | ⚪ 框架完成，待集成外部依赖

### 端口规范

服务端口遵循以下规范，便于运维和故障排查：

| 平台 | 端口范围 | 说明 |
|------|---------|------|
| **Base** | 8000 | 基础服务 (用户管理) |
| **GMCP** | 8001-8008 | 电网多模态认知平台 (8个服务) |
| **ISDP** | 8101-8112 | 智能调度决策平台 (8个服务，chat=8110) |
| **FCDS** | 8201-8204, 8113-8114 | 故障协同处置系统 (6个服务) |

**完整端口映射**:
```
Base:  user-management    → 8000

GMCP:  data-ingestion     → 8001
       time-series        → 8002
       vision             → 8003
       nlp                → 8004
       topology           → 8005
       consistency        → 8006
       knowledge          → 8007
       digital-twin       → 8008

ISDP:  llm-engine         → 8101
       retrieval          → 8102
       scheduling         → 8103
       risk-check         → 8104
       ticket-gen         → 8105
       task-graph         → 8106
       chat               → 8110
       autopilot          → 8111
       human-ai           → 8112

FCDS:  alarm-fusion       → 8201
       situation          → 8202
       diagnosis          → 8203
       decision           → 8204
       explanation        → 8113
       execution          → 8114
```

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

## 🚀 生产环境部署

### 部署状态

**最后部署时间**: 2026-01-26

| 组件 | 平台 | 状态 | 访问地址 |
|------|------|------|---------|
| **后端 API** | Railway | ✅ 运行中 | https://grid-autopilot-api-production-e516.up.railway.app |
| **前端应用** | Vercel | ✅ 运行中 | https://frontend-iota-black-43.vercel.app |
| **数据库** | Railway PostgreSQL | ✅ 运行中 | (内部访问) |

### 健康检查

```bash
# 后端健康检查
curl https://grid-autopilot-api-production-e516.up.railway.app/health
# 响应: {"status":"healthy","service":"user-management","version":"0.1.0"}

# 前端访问
open https://frontend-iota-black-43.vercel.app

# 前端 API 代理测试
curl https://frontend-iota-black-43.vercel.app/api/v1/permissions
# 响应: {"detail":"Not authenticated"}  # 符合预期，需要认证
```

### 关键配置

**后端 (Railway)**:
- Docker 多阶段构建
- 异步 PostgreSQL 驱动 (asyncpg)
- 环境变量自动预处理（CORS_ORIGINS、DATABASE_URL）
- 健康检查端点: `/health`

**前端 (Vercel)** - 已迁移到独立仓库 `grid-autopilot-frontend`:
- Vite 生产构建
- API 请求代理到后端
- 静态资源 CDN 缓存
- 安全响应头配置
- 详见上方「前端仓库」章节

### 部署文档

详细的部署过程、遇到的问题及解决方案，请参阅：
- 📄 **[部署总结文档](./docs/DEPLOYMENT_SUMMARY_2026-01-26.md)** - 完整部署流程和故障排查指南

**文档包含内容**:
- 部署步骤详解
- 6个主要问题及解决方案
- 环境变量配置
- Railway 和 Vercel CLI 使用指南
- 故障排查手册
- 性能优化建议
- 监控与日志配置

### 快速部署命令

```bash
# Railway 后端部署
cd services/user-management
railway up

# Vercel 前端部署
cd frontend
vercel --prod

# 查看部署状态
railway status
vercel ls
```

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
# 构建单个服务镜像
docker build -f services/gmcp/data-ingestion/Dockerfile -t grid-autopilot/gmcp-data-ingestion:latest .
docker build -f services/isdp/llm-engine/Dockerfile -t grid-autopilot/isdp-llm-engine:latest .
docker build -f services/fcds/alarm-fusion/Dockerfile -t grid-autopilot/fcds-alarm-fusion:latest .

# 批量构建所有镜像
make docker-build

# 推送镜像到仓库
make docker-push

# 运行单个服务容器
docker run -d -p 8001:8001 \
  -e JWT_SECRET_KEY=your-secret-key \
  -e DATABASE_URL=postgresql+asyncpg://user:pass@host:5432/db \
  grid-autopilot/gmcp-data-ingestion:latest
```

### Docker Compose 本地开发
```bash
# 启动所有服务（开发模式）
docker-compose up -d

# 启动特定平台服务
docker-compose up -d gmcp-data-ingestion gmcp-time-series

# 查看服务状态
docker-compose ps

# 查看服务日志
docker-compose logs -f gmcp-data-ingestion

# 停止所有服务
docker-compose down
```

### Kubernetes/Helm 部署
```bash
# 安装/升级 Helm Chart
helm upgrade --install grid-autopilot infrastructure/helm/grid-autopilot \
  --namespace grid-autopilot \
  --create-namespace \
  -f infrastructure/helm/grid-autopilot/values.yaml

# 使用自定义配置
helm upgrade --install grid-autopilot infrastructure/helm/grid-autopilot \
  --namespace grid-autopilot \
  --set common.environment=production \
  --set ingress.enabled=true \
  --set ingress.host=grid-autopilot.example.com

# 查看部署状态
kubectl get pods -n grid-autopilot -l app.kubernetes.io/instance=grid-autopilot

# 查看特定平台服务
kubectl get pods -n grid-autopilot -l grid-autopilot.io/platform=gmcp
kubectl get pods -n grid-autopilot -l grid-autopilot.io/platform=isdp
kubectl get pods -n grid-autopilot -l grid-autopilot.io/platform=fcds

# 端口转发本地访问
kubectl port-forward -n grid-autopilot svc/grid-autopilot-gmcp-data-ingestion 8001:8001

# 卸载 Helm Chart
helm uninstall grid-autopilot -n grid-autopilot
```

### 快速部署命令（简化版）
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

### Python 导入规范

**相对导入规则:**
- 同目录模块: `from .module import X`
- 父目录模块: `from ..module import X`
- **禁止**: 在目录 X 内使用 `from .X.module` (会查找不存在的 X/X/ 路径)

**目录命名规则:**
- Python 包目录只能使用: 字母、数字、下划线
- **禁止**: 连字符 (-) 和其他特殊字符 (Python 模块名中 `-` 是减法运算符)

**示例:**
```python
# ✓ 正确: 在 tools/ 目录内导入同级模块
from .base import BaseTool

# ✗ 错误: 在 tools/ 目录内使用自引用路径
from .tools.base import BaseTool  # 会查找 tools/tools/base.py

# ✓ 正确: 从子目录导入父目录模块
from ..executions import ExecutionStore  # tests/ → chat/executions/
```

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

## 实时通知系统 (WebSocket)

Chat 服务提供完整的异步任务执行和实时通知功能，类似 OpenAI Deep Research 的用户体验。

### 核心组件

| 组件 | 位置 | 功能 |
|-----|------|-----|
| PostgresExecutionStore | `services/isdp/chat/executions/` | 任务执行持久化存储 |
| NotificationManager | `services/isdp/chat/services/` | WebSocket 连接池和广播管理 |
| WebSocket 端点 | `/ws/notifications` | 实时推送执行状态更新 |
| 数据库触发器 | `007_add_executions_tables.sql` | PostgreSQL NOTIFY 机制 |

### 通知流程

```
用户发起任务 → 创建 Execution 记录 → PostgreSQL NOTIFY
                                           ↓
前端 WebSocket ← NotificationManager ← LISTEN 接收
       ↓
 更新 UI 进度条/Toast
```

### 前端集成

```tsx
import { NotificationProvider } from '@/components/notifications/NotificationProvider';

// 在 App 根组件包裹
<NotificationProvider>
  <YourApp />
</NotificationProvider>
```

### API 端点

| 端点 | 方法 | 说明 |
|-----|------|-----|
| `/ws/notifications?token=<JWT>` | WebSocket | 实时通知连接 |
| `/executions/user/list` | GET | 分页查询执行列表 |
| `/executions/{id}/detail` | GET | 执行详情 |
| `/executions/{id}/events` | GET | 事件流（用于断线重连同步） |

### 降级机制

1. WebSocket 连接失败后自动重试（指数退避，最多 5 次）
2. 重试耗尽后进入降级模式，使用 HTTP 轮询（默认 60 秒间隔）
3. 每 5 分钟尝试重新建立 WebSocket 连接

### 相关文档

- [WebSocket API 文档](docs/api/websocket-notifications-api.md)
- [前端集成指南](docs/guides/websocket-integration-guide.md)

## Multi-Agent System (多智能体系统)

基于 LangGraph 的多智能体协同系统，支持复杂任务的自动分解、执行和验证。

### 核心架构

```
用户请求 → Supervisor Agent → 任务分解 → Sub-Agents 执行
                  ↑                              ↓
              人工干预 ←──── 结果聚合 ←──── 验证闭环
```

### 组件列表

| 组件 | 位置 | 功能 |
|-----|------|-----|
| Supervisor | `shared/agent/supervisor/` | 任务编排、Agent 调度 |
| Deep Research | `shared/agent/agents/deep_research.py` | 深度研究、信息收集 |
| Knowledge Retrieval | `shared/agent/agents/knowledge_retrieval.py` | 知识检索、规程查询 |
| Brainstorm | `shared/agent/agents/brainstorm.py` | 方案生成、评估对比 |
| Loop Closure | `shared/agent/loop_closure/` | 结果验证、循环检测 |

### 后端 API

| 端点 | 方法 | 说明 |
|-----|------|-----|
| `/api/v1/agent/run` | POST | 同步执行 Agent 任务 |
| `/api/v1/agent/stream` | WebSocket | 实时流式执行 |
| `/api/v1/agent/state/{session_id}` | GET | 查询会话状态 |
| `/api/v1/agent/intervention/{session_id}/resolve` | POST | 提交人工干预响应 |
| `/api/v1/agent/cancel/{session_id}` | POST | 取消执行 |

### 前端集成

```tsx
import { useAgentStream, useAgentIntervention } from '@/hooks';
import { AgentModeWrapper } from '@/components/Chat/AgentModeWrapper';
import { useAgentModePreference } from '@/hooks/useAgentModePreference';

function ChatWorkspace() {
  const { agentMode, toggleAgentMode } = useAgentModePreference();

  return (
    <AgentModeWrapper
      agentMode={agentMode}
      onToggleAgentMode={toggleAgentMode}
    >
      <ChatContent />
    </AgentModeWrapper>
  );
}
```

### Generative UI 组件

Agent 执行过程中动态生成的 UI 组件:

| 组件 | 用途 |
|-----|------|
| `DiagnosisCard` | 故障诊断结果展示 |
| `SolutionComparison` | 方案对比表格 |
| `KnowledgeGraph` | 知识图谱可视化 |
| `HumanConfirmation` | 人工确认对话框 |
| `ProgressTracker` | 执行进度跟踪 |
| `TodoListView` | 任务列表视图 |
| `AgentTimeline` | 事件时间线 |

### 人工干预机制

触发条件:
- 关键操作 (停电、倒闸、跳闸等)
- 低置信度结果 (< 0.7)
- 连续失败 (> 2 次)
- 用户显式请求
- LLM 建议干预

### 相关文档

- [前端 Agent 集成指南](docs/guides/frontend-agent-integration.md)
- [Agent API 文档](docs/api/agent-api.md)

## RAGFlow 知识库集成

基于 RAGFlow 的知识库集成，支持 RAG 检索增强生成、GraphRAG 知识图谱、多格式文档解析。

### 部署配置

```bash
# 启动 RAGFlow 服务
cd infrastructure/docker/ragflow
docker-compose up -d

# 配置环境变量
export RAGFLOW_API_URL=http://localhost:9380
export RAGFLOW_API_KEY=your-api-key
```

### 后端 API 代理

| 端点 | 方法 | 说明 |
|-----|------|-----|
| `/api/v1/ragflow/health` | GET | RAGFlow 健康检查 |
| `/api/v1/ragflow/datasets` | GET/POST | 知识库 CRUD |
| `/api/v1/ragflow/datasets/{id}/documents` | GET/POST | 文档管理 |
| `/api/v1/ragflow/datasets/{id}/documents/{doc_id}/chunks` | GET | 分块查看 |
| `/api/v1/ragflow/retrieval` | POST | 检索查询 |
| `/api/v1/ragflow/knowledge-graph` | POST | 知识图谱构建 |

### 前端组件

| 组件 | 位置 | 功能 |
|-----|------|-----|
| KnowledgeBasePanel | `frontend/src/components/Chat/knowledge/` | 侧边栏知识库面板 |
| KnowledgeBaseList | 同上 | 知识库列表 |
| KnowledgeBaseCard | 同上 | 单个知识库卡片 |
| CreateKnowledgeBaseDialog | 同上 | 创建对话框 |
| DocumentUploader | 同上 | 文档上传（拖拽+进度） |
| DocumentList | 同上 | 文档列表及解析状态 |
| KnowledgeBaseSelector | 同上 | 聊天输入选择器 |
| CitationDisplay | 同上 | 引用来源显示 |

### 状态管理

```tsx
import { useChatStore } from '@/stores/chatStore';

function KnowledgeBaseUsage() {
  const {
    knowledgeBase,
    loadDatasets,
    selectDataset,
    toggleKnowledgeBasePanel,
  } = useChatStore();

  // 选中的知识库会自动用于 RAG 检索
  return (
    <button onClick={toggleKnowledgeBasePanel}>
      知识库 ({knowledgeBase.selectedDatasetIds.length})
    </button>
  );
}
```

### 前端稳定性特性

本次集成同时增强了前端稳定性：

| 特性 | 位置 | 说明 |
|-----|------|-----|
| 网络重试 | `frontend/src/utils/network/retryFetch.ts` | 指数退避重试 |
| WebSocket 管理 | `frontend/src/utils/network/WebSocketManager.ts` | 心跳+自动重连 |
| 离线队列 | `frontend/src/utils/network/OfflineQueue.ts` | IndexedDB 持久化 |
| 网络状态监测 | `frontend/src/utils/network/useNetworkStatus.ts` | 在线/离线检测 |
| 错误边界 | `frontend/src/components/common/ErrorBoundary.tsx` | React 错误捕获 |
| 性能指标 | `frontend/src/utils/monitoring/metricsCollector.ts` | Core Web Vitals |
| 错误上报 | `frontend/src/utils/monitoring/errorReporter.ts` | 全局错误收集 |
| 组件懒加载 | `frontend/src/components/common/LazyComponent.tsx` | 按需加载 |
| IndexedDB 存储 | `frontend/src/utils/storage/idbStorage.ts` | 大数据持久化 |
| 乐观更新 | `frontend/src/hooks/useOptimisticUpdate.ts` | 即时 UI 反馈 |
| 跨标签同步 | `frontend/src/hooks/useCrossTabSync.ts` | BroadcastChannel |

## 服务依赖关系

### GMCP (感知认知层) 数据流向

```
data-ingestion ──┬──▶ time-series ──┐
                 │                   │
                 ├──▶ vision ────────┼──▶ topology ──┬──▶ consistency
                 │                   │               │
                 └──▶ nlp ───────────┘               ├──▶ knowledge
                                                     │
                                                     └──▶ digital-twin
```

### ISDP (决策层) 服务关系

```
llm-engine ──┬──▶ retrieval ──────▶ scheduling ──┬──▶ risk-check ──▶ ticket-gen
             │                                    │
             └──▶ task-graph ──────▶ autopilot ───┴──▶ human-ai
                                       │
                                       └──▶ 反馈收集、审批流程、任务升级
```

### FCDS (故障处置) 处理流程

```
alarm-fusion ──▶ situation ──▶ diagnosis ──┬──▶ decision ──┬──▶ explanation
                                            │              │   (推理链、风险分析)
                                            │              │
                                            │              └──▶ execution
                                            │                  (监控、回滚)
                                            │
                                            └──▶ 实时反馈 ──▶ diagnosis (闭环)
```

### 跨平台协同

```
GMCP (digital-twin) ──▶ ISDP (risk-check) ──▶ FCDS (situation)
      拓扑态势              潮流校核              态势感知
                                                    │
ISDP (autopilot) ◀───────── FCDS (execution) ◀─────┘
   自主巡航                   执行监控
      │
      └──▶ ISDP (human-ai) ──▶ 人工审批/反馈
```

开发顺序建议:
1. **GMCP基础层**: data-ingestion → time-series/vision/nlp (并行) → topology → consistency/knowledge/digital-twin
2. **ISDP决策层**: llm-engine → retrieval → scheduling/task-graph (并行) → autopilot → human-ai
3. **FCDS故障处置**: alarm-fusion → situation → diagnosis → decision → explanation/execution (并行)
4. **跨平台集成**: 基于 Kafka 事件总线和 gRPC 服务调用实现协同

## 质量标准

### 代码覆盖率要求

| 测试类型 | 覆盖率要求 |
|---------|----------|
| 单元测试 | >= 80% |
| 集成测试 | >= 60% |
| E2E测试 | 关键路径100% |

### AI模型KPI (分级)

| 设备类别 | 识别准确率 |
|---------|----------|
| 关键设备（主变、断路器） | >= 99% |
| 重要设备（母线、电抗器） | >= 97% |
| 一般设备 | >= 95% |

## 规范文档参考

详细技术规范请参阅 `specs/` 目录:

- `specs/gmcp/` - GMCP平台技术规范
  - `01_overview.md` - 系统概述
  - `02_architecture.md` - 系统架构
  - `03_services/` - 各服务详细规范
  - `04_data_models.md` - 数据模型规范
  - `05_api.md` - API接口规范
  - `06_algorithms.md` - 算法模型规范
  - `07_configuration.md` - 配置管理规范
  - `08_deployment.md` - 部署运维规范
  - `09_quality.md` - 质量保证规范

## 联系方式

如有问题请联系项目负责人或提交Issue。
