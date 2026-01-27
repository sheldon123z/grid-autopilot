# Grid AutoPilot 技术栈详细说明 (Technology Stack Specification)

> **文档版本 (Document Version)**: v1.1.0
> **最后更新 (Last Updated)**: 2026-01-25
> **文档状态 (Status)**: 正式版 (Official Release) 

---

## 目录 (Table of Contents)

1. [技术栈总览 (Technology Stack Overview)](#1-技术栈总览-technology-stack-overview)
2. [AI模型技术栈 (AI Model Stack)](#2-ai模型技术栈-ai-model-stack)
3. [后端技术栈 (Backend Stack)](#3-后端技术栈-backend-stack)
4. [数据存储技术栈 (Data Storage Stack)](#4-数据存储技术栈-data-storage-stack)
5. [消息队列与流处理 (Message Queue & Stream Processing)](#5-消息队列与流处理-message-queue--stream-processing)
6. [容器编排与基础设施 (Container Orchestration & Infrastructure)](#6-容器编排与基础设施-container-orchestration--infrastructure)
7. [监控与可观测性 (Monitoring & Observability)](#7-监控与可观测性-monitoring--observability)
8. [开发工具链 (Development Toolchain)](#8-开发工具链-development-toolchain)
9. [安全技术栈 (Security Stack)](#9-安全技术栈-security-stack)
10. [技术选型理由 (Technology Selection Rationale)](#10-技术选型理由-technology-selection-rationale)

---

## 1. 技术栈总览 (Technology Stack Overview)

### 1.1 技术栈全景图

```mermaid
graph TB
    subgraph "开发语言 (Programming Languages)"
        Python[Python 3.11+<br/>主要后端语言]
        TypeScript[TypeScript<br/>前端开发]
    end

    subgraph "AI/ML框架 (AI/ML Frameworks)"
        PyTorch[PyTorch 2.0+<br/>深度学习]
        PyG[PyTorch Geometric<br/>图神经网络]
        vLLM[vLLM<br/>LLM推理]
        LangChain[LangGraph<br/>Agent框架]
    end

    subgraph "后端框架 (Backend Frameworks)"
        FastAPI[FastAPI<br/>Python微服务]
        gRPC[gRPC<br/>服务间通信]
    end

    subgraph "数据存储 (Data Storage)"
        PostgreSQL[PostgreSQL<br/>关系数据库]
        TimescaleDB[TimescaleDB<br/>时序数据库]
        Neo4j[Neo4j<br/>图数据库]
        Milvus[Milvus<br/>向量数据库]
        Redis[Redis<br/>缓存]
        MinIO[MinIO<br/>对象存储]
    end

    subgraph "消息队列 (Message Queue)"
        Kafka[Apache Kafka<br/>消息队列]
        Flink[Apache Flink<br/>流处理]
    end

    subgraph "容器编排 (Orchestration)"
        Docker[Docker<br/>容器化]
        K8s[Kubernetes<br/>容器编排]
        Helm[Helm<br/>包管理]
    end

    subgraph "监控 (Monitoring)"
        Prometheus[Prometheus<br/>指标监控]
        Grafana[Grafana<br/>可视化]
        Jaeger[Jaeger<br/>链路追踪]
    end

    Python --> FastAPI
    Python --> PyTorch
    PyTorch --> PyG
    PyTorch --> vLLM

    FastAPI --> gRPC
    FastAPI --> PostgreSQL
    FastAPI --> Kafka

    Kafka --> Flink
    Flink --> TimescaleDB

    Docker --> K8s
    K8s --> Helm

    K8s --> Prometheus
    Prometheus --> Grafana
```

### 1.2 技术栈分类汇总

| 类别 | 核心技术 | 版本要求 | 用途 |
|------|---------|---------|------|
| **开发语言** | Python | 3.11+ | 后端服务开发 |
| | TypeScript | 5.0+ | 前端开发 |
| **AI框架** | PyTorch | 2.0+ | 深度学习训练与推理 |
| | PyTorch Geometric | 2.3+ | 图神经网络 |
| | vLLM | 0.2+ | LLM高性能推理 |
| | LangGraph | 0.0.20+ | Multi-Agent框架 |
| **后端框架** | FastAPI | 0.104+ | REST API服务 |
| | gRPC | 1.59+ | 服务间RPC通信 |
| **数据库** | PostgreSQL | 15+ | 主数据库 |
| | TimescaleDB | 2.13+ | 时序数据 |
| | Neo4j | 5.x | 知识图谱 |
| | Milvus | 2.4+ | 向量检索 |
| | Redis | 7.2+ | 缓存与会话 |
| **消息队列** | Kafka | 3.6+ | 事件流 |
| | Flink | 1.18+ | 流处理 |
| **容器编排** | Docker | 24+ | 容器化 |
| | Kubernetes | 1.28+ | 容器编排 |
| | Helm | 3.13+ | 应用打包 |
| **监控** | Prometheus | 2.48+ | 指标采集 |
| | Grafana | 10.2+ | 可视化 |
| | Jaeger | 1.52+ | 分布式追踪 |

---

## 2. AI模型技术栈 (AI Model Stack)

### 2.1 大语言模型 (Large Language Models)

#### 2.1.1 Qwen2.5-72B

**基本信息**:

- **开发者**: 阿里巴巴通义千问团队
- **参数量**: 72B
- **上下文长度**: 32K tokens
- **许可证**: Apache 2.0

**选型理由**:

1. **中文能力强**: 在中文理解和生成任务上表现优秀，适合电力调度领域
2. **指令遵循**: 经过RLHF训练，指令遵循能力强
3. **长上下文**: 32K上下文支持处理长篇调度规程
4. **开源可控**: 可本地部署，数据安全可控

**应用场景**:

- 调度指令自然语言理解
- 调度计划方案生成
- 操作票自动生成
- 故障处置方案解释

**部署配置**:

```yaml
# vLLM部署配置
model: Qwen2.5-72B-Instruct
dtype: float16  # FP16量化
tensor_parallel_size: 4  # 4卡并行
max_model_len: 32768  # 最大上下文
gpu_memory_utilization: 0.9
```

**性能指标**:

| 指标 | 目标值 | 实际值 |
|------|--------|--------|
| 推理延迟 (P95) | < 500ms | ~300ms |
| 吞吐量 | > 100 tokens/s | ~150 tokens/s |
| GPU显存占用 | < 80GB | ~60GB (FP16) |

#### 2.1.2 vLLM推理引擎

**核心特性**:

1. **PagedAttention**: 高效KV Cache管理
   - 将KV Cache划分为块（block）
   - 按需分配与释放内存
   - 减少显存碎片

2. **Continuous Batching**: 动态批处理
   - 请求到达即处理，无需等待批次填满
   - 自动调整批大小
   - 提升吞吐量

3. **优化内核**: CUDA优化
   - Flash Attention实现
   - Fused kernels减少内存读写
   - 高效采样算法

**配置示例**:

```python
from vllm import LLM, SamplingParams

llm = LLM(
    model="Qwen2.5-72B-Instruct",
    tensor_parallel_size=4,
    dtype="float16",
    max_model_len=32768,
    gpu_memory_utilization=0.9,
    trust_remote_code=True
)

sampling_params = SamplingParams(
    temperature=0.7,
    top_p=0.9,
    max_tokens=2048,
    stop=["<|endoftext|>", "<|im_end|>"]
)

outputs = llm.generate(prompts, sampling_params)
```

#### 2.1.3 LLaMA-Factory微调框架

**支持的微调方法**:

| 方法 | 参数量 | 显存占用 | 训练速度 | 性能 |
|------|--------|---------|---------|------|
| Full Fine-tuning | 72B | 很高 | 慢 | 最好 |
| LoRA | ~100M | 低 | 快 | 好 |
| QLoRA | ~100M | 很低 | 较快 | 较好 |

**LoRA配置示例**:

```yaml
# lora_config.yaml
model_name_or_path: Qwen2.5-72B-Instruct
dataset: grid_dispatch_instructions
finetuning_type: lora

lora_config:
  lora_rank: 16
  lora_alpha: 32
  lora_dropout: 0.1
  target_modules:
    - q_proj
    - k_proj
    - v_proj
    - o_proj

training_args:
  learning_rate: 5e-5
  num_train_epochs: 3
  per_device_train_batch_size: 4
  gradient_accumulation_steps: 4
```

**领域数据集**:

- 调度指令数据集: 10万条调度指令-操作映射
- 规程知识数据集: 5万条规程问答对
- 票据生成数据集: 3万条操作票样本

### 2.2 图神经网络 (Graph Neural Networks)

#### 2.2.1 PyTorch Geometric (PyG)

**核心组件**:

```python
import torch
from torch_geometric.nn import GATConv, GraphSAGE
from torch_geometric.data import Data

# 图数据结构
edge_index = torch.tensor([[0, 1, 2], [1, 2, 0]], dtype=torch.long)
node_features = torch.randn(3, 64)  # 3节点，64维特征

graph_data = Data(
    x=node_features,
    edge_index=edge_index,
    edge_attr=edge_features  # 可选边特征
)
```

**常用层**:

| 层类型 | 用途 | 特点 |
|-------|------|------|
| GCNConv | 图卷积 | 简单高效，适合同质图 |
| GATConv | 图注意力 | 自适应权重，适合异质图 |
| SAGEConv | 采样聚合 | 可扩展到大图 |
| EdgeConv | 动态边卷积 | 适合点云等动态图 |

#### 2.2.2 GAT (Graph Attention Network)

**模型架构**:

```python
import torch.nn as nn
from torch_geometric.nn import GATConv

class GridTopologyGNN(nn.Module):
    """电网拓扑识别GNN"""

    def __init__(
        self,
        in_channels: int = 64,
        hidden_channels: int = 128,
        out_channels: int = 32,
        num_heads: int = 4,
        dropout: float = 0.1
    ):
        super().__init__()

        # 第1层GAT
        self.conv1 = GATConv(
            in_channels,
            hidden_channels,
            heads=num_heads,
            dropout=dropout
        )

        # 第2层GAT
        self.conv2 = GATConv(
            hidden_channels * num_heads,
            hidden_channels,
            heads=num_heads,
            dropout=dropout
        )

        # 第3层GAT
        self.conv3 = GATConv(
            hidden_channels * num_heads,
            out_channels,
            heads=1,
            concat=False,
            dropout=dropout
        )

    def forward(self, x, edge_index):
        # Layer 1
        x = self.conv1(x, edge_index)
        x = F.elu(x)
        x = F.dropout(x, p=0.1, training=self.training)

        # Layer 2
        x = self.conv2(x, edge_index)
        x = F.elu(x)
        x = F.dropout(x, p=0.1, training=self.training)

        # Layer 3
        x = self.conv3(x, edge_index)

        return x
```

**应用场景**:

- **拓扑识别**: 从多模态特征中识别电网拓扑结构
- **链路预测**: 预测潜在的设备连接关系
- **节点分类**: 设备类型分类
- **异常检测**: 检测拓扑异常变化

**训练配置**:

```python
# 训练配置
optimizer = torch.optim.Adam(model.parameters(), lr=0.001)
criterion = nn.CrossEntropyLoss()

# 训练循环
for epoch in range(100):
    model.train()
    optimizer.zero_grad()

    out = model(data.x, data.edge_index)
    loss = criterion(out[data.train_mask], data.y[data.train_mask])

    loss.backward()
    optimizer.step()
```

#### 2.2.3 ST-GNN (Spatio-Temporal GNN)

**模型架构**:

```python
class STGNN(nn.Module):
    """时空图神经网络（故障定位）"""

    def __init__(
        self,
        node_features: int = 64,
        temporal_window: int = 12,
        hidden_dim: int = 128,
        num_layers: int = 3
    ):
        super().__init__()

        # 空间注意力（GAT）
        self.spatial_attention = nn.ModuleList([
            GATConv(hidden_dim, hidden_dim, heads=4)
            for _ in range(num_layers)
        ])

        # 时间注意力（Transformer）
        self.temporal_attention = nn.MultiheadAttention(
            embed_dim=hidden_dim,
            num_heads=4,
            batch_first=True
        )

        # 时空融合
        self.fusion = nn.Linear(hidden_dim * 2, hidden_dim)

    def forward(self, x, edge_index, temporal_x):
        # 空间维度建模
        spatial_out = x
        for layer in self.spatial_attention:
            spatial_out = layer(spatial_out, edge_index)
            spatial_out = F.relu(spatial_out)

        # 时间维度建模
        temporal_out, _ = self.temporal_attention(
            temporal_x, temporal_x, temporal_x
        )

        # 时空融合
        fused = torch.cat([spatial_out, temporal_out[:, -1, :]], dim=-1)
        output = self.fusion(fused)

        return output
```

### 2.3 多模态模型

#### 2.3.1 视觉模型

**YOLOv8 (目标检测)**:

```python
from ultralytics import YOLO

# 加载预训练模型
model = YOLO('yolov8x.pt')

# 在电气图纸上微调
model.train(
    data='grid_equipment.yaml',
    epochs=100,
    imgsz=640,
    batch=16
)

# 推理
results = model.predict('substation_drawing.png')
for r in results:
    boxes = r.boxes  # 检测框
    for box in boxes:
        cls = box.cls  # 类别
        conf = box.conf  # 置信度
        xyxy = box.xyxy  # 坐标
```

**设备类别**（电气图纸）:

- 变压器 (Transformer)
- 断路器 (Circuit Breaker)
- 隔离开关 (Disconnector)
- 母线 (Busbar)
- 电抗器 (Reactor)
- 电容器 (Capacitor)

**ViT (视觉Transformer)**:

```python
from transformers import ViTForImageClassification, ViTFeatureExtractor

# 加载ViT模型
feature_extractor = ViTFeatureExtractor.from_pretrained('google/vit-base-patch16-224')
model = ViTForImageClassification.from_pretrained('google/vit-base-patch16-224')

# 图像分类
inputs = feature_extractor(images=image, return_tensors="pt")
outputs = model(**inputs)
logits = outputs.logits
```

**PaddleOCR (文字识别)**:

```python
from paddleocr import PaddleOCR

ocr = PaddleOCR(use_angle_cls=True, lang='ch')

# 识别图纸上的文字
result = ocr.ocr(img_path, cls=True)

for line in result:
    for word_info in line:
        bbox = word_info[0]  # 边界框
        text = word_info[1][0]  # 文字内容
        confidence = word_info[1][1]  # 置信度
```

#### 2.3.2 文本模型

**BERT (文本编码)**:

```python
from transformers import BertTokenizer, BertModel

tokenizer = BertTokenizer.from_pretrained('bert-base-chinese')
model = BertModel.from_pretrained('bert-base-chinese')

# 文本编码
inputs = tokenizer("500kV母线1号刀闸", return_tensors="pt")
outputs = model(**inputs)

# 获取[CLS]向量作为句子表征
sentence_embedding = outputs.last_hidden_state[:, 0, :]
```

**UIE (通用信息抽取)**:

```python
from paddlenlp import Taskflow

# 初始化UIE模型
uie = Taskflow("information_extraction", schema=[
    "设备名称",
    "设备类型",
    "电压等级",
    "位置"
])

# 信息抽取
text = "220kV北郊变电站1号主变压器"
result = uie(text)
# 输出: {"设备名称": "1号主变压器", "设备类型": "变压器", "电压等级": "220kV", "位置": "北郊变电站"}
```

#### 2.3.3 时序模型

**Temporal Transformer**:

```python
class TemporalTransformer(nn.Module):
    """时序Transformer编码器"""

    def __init__(
        self,
        input_dim: int = 64,
        d_model: int = 128,
        nhead: int = 8,
        num_layers: int = 6,
        dim_feedforward: int = 512
    ):
        super().__init__()

        self.embedding = nn.Linear(input_dim, d_model)
        self.pos_encoder = PositionalEncoding(d_model)

        encoder_layers = nn.TransformerEncoderLayer(
            d_model=d_model,
            nhead=nhead,
            dim_feedforward=dim_feedforward,
            dropout=0.1,
            batch_first=True
        )
        self.transformer_encoder = nn.TransformerEncoder(
            encoder_layers,
            num_layers=num_layers
        )

    def forward(self, src):
        # src: [batch, seq_len, input_dim]
        src = self.embedding(src)
        src = self.pos_encoder(src)
        output = self.transformer_encoder(src)
        return output
```

### 2.4 强化学习

#### 2.4.1 Stable-Baselines3

**支持的算法**:

| 算法 | 类型 | 适用场景 |
|------|------|---------|
| PPO | On-policy | 调度计划优化 |
| SAC | Off-policy | 连续动作空间 |
| TD3 | Off-policy | 故障处置决策 |
| DQN | Off-policy | 离散动作空间 |

**PPO示例**:

```python
from stable_baselines3 import PPO
from stable_baselines3.common.env_util import make_vec_env

# 创建环境
env = make_vec_env("GridSchedulingEnv-v0", n_envs=4)

# 创建PPO模型
model = PPO(
    "MlpPolicy",
    env,
    learning_rate=3e-4,
    n_steps=2048,
    batch_size=64,
    n_epochs=10,
    gamma=0.99,
    gae_lambda=0.95,
    verbose=1
)

# 训练
model.learn(total_timesteps=1000000)

# 推理
obs = env.reset()
for _ in range(1000):
    action, _states = model.predict(obs, deterministic=True)
    obs, reward, done, info = env.step(action)
```

#### 2.4.2 MAPPO (Multi-Agent PPO)

**架构**:

```python
class MAPPOAgent:
    """多智能体PPO"""

    def __init__(
        self,
        num_agents: int,
        obs_dim: int,
        action_dim: int,
        hidden_dim: int = 256
    ):
        # 中心化Critic（全局状态）
        self.critic = CentralizedCritic(
            state_dim=obs_dim * num_agents,
            hidden_dim=hidden_dim
        )

        # 去中心化Actor（局部观测）
        self.actors = nn.ModuleList([
            Actor(obs_dim, action_dim, hidden_dim)
            for _ in range(num_agents)
        ])

    def get_actions(self, observations):
        """获取所有Agent的动作"""
        actions = []
        for i, obs in enumerate(observations):
            action = self.actors[i](obs)
            actions.append(action)
        return actions

    def get_values(self, global_state):
        """获取全局价值估计"""
        return self.critic(global_state)
```

**应用场景**:

- **故障协同处置**: 隔离Agent + 恢复Agent + 转供Agent
- **多站协调调度**: 多个变电站Agent协同优化
- **新能源调度**: 风电Agent + 光伏Agent + 储能Agent

### 2.5 LangGraph (Multi-Agent框架)

#### 2.5.1 核心概念

**状态图 (State Graph)**:

```python
from langgraph.graph import StateGraph, END
from typing import TypedDict

class AgentState(TypedDict):
    """Agent状态"""
    messages: list
    current_plan: dict
    validation_results: dict
    iteration: int

# 创建状态图
workflow = StateGraph(AgentState)

# 添加节点
workflow.add_node("planner", planning_agent)
workflow.add_node("validator", validation_agent)
workflow.add_node("executor", execution_agent)

# 添加边
workflow.add_edge("planner", "validator")
workflow.add_conditional_edges(
    "validator",
    should_continue,
    {
        "continue": "planner",
        "execute": "executor",
        "end": END
    }
)

# 编译
app = workflow.compile()

# 运行
result = app.invoke({"messages": [user_input]})
```

#### 2.5.2 Agent设计模式

**ReAct模式**:

```python
class ReActAgent:
    """ReAct (Reasoning + Acting) Agent"""

    def __init__(self, llm, tools):
        self.llm = llm
        self.tools = tools

    async def step(self, state):
        # 1. 思考 (Reasoning)
        thought = await self.llm.generate(
            prompt=f"Current state: {state}\nThought:"
        )

        # 2. 行动 (Acting)
        if "Action:" in thought:
            action = self.parse_action(thought)
            observation = await self.execute_tool(action)
            state.add_observation(observation)

        # 3. 判断是否完成
        if "Final Answer:" in thought:
            return state, True
        else:
            return state, False
```

---

## 3. 后端技术栈 (Backend Stack)

### 3.1 FastAPI

**核心特性**:

1. **高性能**: 基于Starlette和Pydantic，性能接近Go/Node.js
2. **异步支持**: 原生async/await支持
3. **自动文档**: OpenAPI (Swagger UI) + ReDoc
4. **类型检查**: 基于Python类型提示的自动验证

**示例服务**:

```python
from fastapi import FastAPI, Depends, HTTPException
from pydantic import BaseModel, Field
from typing import List, Optional

app = FastAPI(
    title="GMCP Topology Service",
    version="1.0.0",
    description="电网拓扑建模服务"
)

class TopologyRequest(BaseModel):
    """拓扑识别请求"""
    substation_id: str = Field(..., description="变电站ID")
    include_features: bool = Field(True, description="是否包含节点特征")

class TopologyResponse(BaseModel):
    """拓扑识别响应"""
    nodes: List[dict]
    edges: List[dict]
    confidence: float

@app.post("/v1/topology/recognize", response_model=TopologyResponse)
async def recognize_topology(
    request: TopologyRequest,
    service: TopologyService = Depends(get_topology_service)
):
    """拓扑识别API"""
    try:
        result = await service.recognize(
            substation_id=request.substation_id,
            include_features=request.include_features
        )
        return result
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
```

**中间件配置**:

```python
from fastapi.middleware.cors import CORSMiddleware
from fastapi.middleware.gzip import GZipMiddleware

# CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Gzip压缩
app.add_middleware(GZipMiddleware, minimum_size=1000)

# Prometheus监控
from prometheus_fastapi_instrumentator import Instrumentator
Instrumentator().instrument(app).expose(app)
```

### 3.2 gRPC

**Protocol Buffers定义**:

```protobuf
// topology/v1/service.proto
syntax = "proto3";

package gmcp.topology.v1;

service TopologyService {
  // 拓扑识别
  rpc RecognizeTopology(RecognizeTopologyRequest) returns (RecognizeTopologyResponse);

  // 链路预测
  rpc PredictLinks(PredictLinksRequest) returns (PredictLinksResponse);

  // 流式拓扑更新
  rpc StreamTopologyUpdates(StreamTopologyRequest) returns (stream TopologyUpdate);
}

message RecognizeTopologyRequest {
  string substation_id = 1;
  bool include_features = 2;
}

message RecognizeTopologyResponse {
  repeated Node nodes = 1;
  repeated Edge edges = 2;
  float confidence = 3;
}

message Node {
  string id = 1;
  string type = 2;
  map<string, string> properties = 3;
  repeated float features = 4;
}

message Edge {
  string id = 1;
  string source = 2;
  string target = 3;
  string type = 4;
}
```

**Python服务实现**:

```python
import grpc
from concurrent import futures
from topology.v1 import service_pb2, service_pb2_grpc

class TopologyServicer(service_pb2_grpc.TopologyServiceServicer):
    """拓扑服务实现"""

    async def RecognizeTopology(self, request, context):
        """拓扑识别"""
        result = await self.topology_engine.recognize(
            substation_id=request.substation_id,
            include_features=request.include_features
        )

        return service_pb2.RecognizeTopologyResponse(
            nodes=[
                service_pb2.Node(
                    id=node.id,
                    type=node.type,
                    properties=node.properties,
                    features=node.features
                )
                for node in result.nodes
            ],
            edges=[
                service_pb2.Edge(
                    id=edge.id,
                    source=edge.source,
                    target=edge.target,
                    type=edge.type
                )
                for edge in result.edges
            ],
            confidence=result.confidence
        )

# 启动gRPC服务器
async def serve():
    server = grpc.aio.server(futures.ThreadPoolExecutor(max_workers=10))
    service_pb2_grpc.add_TopologyServiceServicer_to_server(
        TopologyServicer(), server
    )
    server.add_insecure_port('[::]:50051')
    await server.start()
    await server.wait_for_termination()
```

### 3.3 依赖管理

**pyproject.toml** (现代Python项目配置):

```toml
[project]
name = "grid-autopilot"
version = "1.0.0"
description = "电网自主巡航系统"
requires-python = ">=3.11"

dependencies = [
    "fastapi>=0.104.0",
    "uvicorn[standard]>=0.24.0",
    "pydantic>=2.0.0",
    "torch>=2.0.0",
    "torch-geometric>=2.3.0",
    "transformers>=4.35.0",
    "kafka-python>=2.0.2",
    "neo4j>=5.14.0",
    "redis>=5.0.1",
    "psycopg[binary]>=3.1.0",
]

[project.optional-dependencies]
dev = [
    "pytest>=7.4.0",
    "pytest-asyncio>=0.21.0",
    "black>=23.11.0",
    "ruff>=0.1.5",
    "mypy>=1.7.0",
]

[tool.black]
line-length = 100
target-version = ['py311']

[tool.ruff]
line-length = 100
select = ["E", "F", "W", "I", "N"]

[tool.mypy]
python_version = "3.11"
warn_return_any = true
warn_unused_configs = true
disallow_untyped_defs = true

[tool.pytest.ini_options]
testpaths = ["tests"]
asyncio_mode = "auto"
```

---

## 4. 数据存储技术栈 (Data Storage Stack)

### 4.1 PostgreSQL

**版本**: 15+

**配置优化**:

```sql
-- postgresql.conf 性能优化

-- 内存配置
shared_buffers = 16GB               -- 总内存的25%
effective_cache_size = 48GB         -- 总内存的75%
work_mem = 64MB                     -- 单个查询工作内存
maintenance_work_mem = 2GB          -- 维护操作内存

-- 并发配置
max_connections = 200
max_worker_processes = 16
max_parallel_workers_per_gather = 4
max_parallel_workers = 16

-- WAL配置
wal_level = replica
max_wal_size = 4GB
min_wal_size = 1GB
checkpoint_completion_target = 0.9

-- 日志配置
log_min_duration_statement = 1000   -- 记录慢查询(>1s)
log_line_prefix = '%t [%p]: [%l-1] user=%u,db=%d,app=%a,client=%h '
```

**主从复制**:

```bash
# 主节点配置
# postgresql.conf
wal_level = replica
max_wal_senders = 10
wal_keep_size = 1GB

# pg_hba.conf
host replication replica 192.168.1.0/24 md5

# 从节点配置
# standby.signal
standby_mode = 'on'
primary_conninfo = 'host=192.168.1.10 port=5432 user=replica password=xxx'
restore_command = 'cp /archive/%f %p'
```

**数据库Schema设计**:

```sql
-- 设备台账表
CREATE TABLE equipment (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    name VARCHAR(255) NOT NULL,
    type VARCHAR(50) NOT NULL,
    substation_id UUID REFERENCES substations(id),
    voltage_level VARCHAR(20),
    status VARCHAR(20) DEFAULT 'normal',
    properties JSONB,
    created_at TIMESTAMP DEFAULT NOW(),
    updated_at TIMESTAMP DEFAULT NOW()
);

CREATE INDEX idx_equipment_substation ON equipment(substation_id);
CREATE INDEX idx_equipment_type ON equipment(type);
CREATE INDEX idx_equipment_properties ON equipment USING GIN(properties);

-- 拓扑关系表
CREATE TABLE topology_edges (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    source_id UUID REFERENCES equipment(id),
    target_id UUID REFERENCES equipment(id),
    edge_type VARCHAR(50),
    impedance_r FLOAT,
    impedance_x FLOAT,
    created_at TIMESTAMP DEFAULT NOW()
);

CREATE INDEX idx_topology_source ON topology_edges(source_id);
CREATE INDEX idx_topology_target ON topology_edges(target_id);
```

### 4.2 TimescaleDB

**版本**: 2.13+

**Hypertable配置**:

```sql
-- 创建Hypertable（时序优化表）
CREATE TABLE measurements (
    time TIMESTAMPTZ NOT NULL,
    device_id UUID NOT NULL,
    measurement_type VARCHAR(50),
    value DOUBLE PRECISION,
    quality INT
);

SELECT create_hypertable('measurements', 'time');

-- 设置分区间隔（1周）
SELECT set_chunk_time_interval('measurements', INTERVAL '1 week');

-- 创建压缩策略（>30天自动压缩）
ALTER TABLE measurements SET (
    timescaledb.compress,
    timescaledb.compress_segmentby = 'device_id,measurement_type'
);

SELECT add_compression_policy('measurements', INTERVAL '30 days');

-- 创建数据保留策略（>1年自动删除）
SELECT add_retention_policy('measurements', INTERVAL '1 year');
```

**连续聚合 (Continuous Aggregates)**:

```sql
-- 创建小时级聚合
CREATE MATERIALIZED VIEW measurements_hourly
WITH (timescaledb.continuous) AS
SELECT
    time_bucket('1 hour', time) AS bucket,
    device_id,
    measurement_type,
    AVG(value) as avg_value,
    MAX(value) as max_value,
    MIN(value) as min_value,
    COUNT(*) as count
FROM measurements
GROUP BY bucket, device_id, measurement_type;

-- 添加刷新策略
SELECT add_continuous_aggregate_policy('measurements_hourly',
    start_offset => INTERVAL '3 hours',
    end_offset => INTERVAL '1 hour',
    schedule_interval => INTERVAL '1 hour');
```

**性能指标**:

| 指标 | 目标值 |
|------|--------|
| 写入吞吐量 | > 1M rows/s |
| 查询延迟 (P95) | < 100ms |
| 压缩比 | > 10:1 |
| 数据保留期 | 1年热数据 + 归档 |

### 4.3 Neo4j

**版本**: 5.x

**因果集群配置**:

```conf
# neo4j.conf

# 集群模式
dbms.mode=CORE

# 初始节点
causal_clustering.initial_discovery_members=\
  neo4j-1:5000,neo4j-2:5000,neo4j-3:5000

# 数据库名称
initial.dbms.default_database=gridkg

# 内存配置
server.memory.heap.initial_size=8g
server.memory.heap.max_size=8g
server.memory.pagecache.size=16g

# 事务配置
db.transaction.timeout=300s
```

**知识图谱Schema**:

```cypher
// 节点类型
CREATE CONSTRAINT equipment_id IF NOT EXISTS
FOR (e:Equipment) REQUIRE e.id IS UNIQUE;

CREATE CONSTRAINT substation_id IF NOT EXISTS
FOR (s:Substation) REQUIRE s.id IS UNIQUE;

// 索引
CREATE INDEX equipment_name IF NOT EXISTS
FOR (e:Equipment) ON (e.name);

CREATE INDEX equipment_type IF NOT EXISTS
FOR (e:Equipment) ON (e.type);

// 示例数据
CREATE (s:Substation {
    id: 'sub-001',
    name: '220kV北郊变电站',
    voltage_level: '220kV'
})

CREATE (t:Equipment {
    id: 'trans-001',
    name: '1号主变',
    type: 'Transformer',
    capacity_mva: 180
})

CREATE (b:Equipment {
    id: 'bus-001',
    name: '220kV母线I',
    type: 'Busbar'
})

CREATE (s)-[:CONTAINS]->(t)
CREATE (t)-[:CONNECTED_TO {voltage: '220kV'}]->(b)
```

**Cypher查询示例**:

```cypher
// 查询变电站所有设备
MATCH (s:Substation {id: 'sub-001'})-[:CONTAINS]->(e:Equipment)
RETURN e.name, e.type, e.status

// 查询拓扑路径（最短路径）
MATCH path = shortestPath(
    (source:Equipment {id: 'bus-001'})-[:CONNECTED_TO*]-(target:Equipment {id: 'bus-010'})
)
RETURN path

// 查询N-1分析（去掉某设备后的连通性）
MATCH (e:Equipment {id: 'breaker-001'})
CALL apoc.path.subgraphAll(e, {
    relationshipFilter: 'CONNECTED_TO',
    blacklistNodes: [e]
}) YIELD nodes, relationships
RETURN nodes, relationships
```

### 4.4 Milvus

**版本**: 2.4+

**集合配置**:

```python
from pymilvus import connections, Collection, FieldSchema, CollectionSchema, DataType

# 连接Milvus
connections.connect("default", host="localhost", port="19530")

# 定义Schema
fields = [
    FieldSchema(name="id", dtype=DataType.INT64, is_primary=True, auto_id=True),
    FieldSchema(name="doc_id", dtype=DataType.VARCHAR, max_length=100),
    FieldSchema(name="embedding", dtype=DataType.FLOAT_VECTOR, dim=768),
    FieldSchema(name="text", dtype=DataType.VARCHAR, max_length=5000),
]

schema = CollectionSchema(fields, description="规程知识库")

# 创建集合
collection = Collection("procedure_knowledge", schema)

# 创建索引 (HNSW)
index_params = {
    "metric_type": "COSINE",
    "index_type": "HNSW",
    "params": {"M": 16, "efConstruction": 200}
}
collection.create_index("embedding", index_params)
```

**向量检索**:

```python
from sentence_transformers import SentenceTransformer

# 加载向量模型
encoder = SentenceTransformer('BAAI/bge-m3')

# 查询向量化
query = "如何进行500kV线路停电操作？"
query_vector = encoder.encode(query)

# 向量检索
search_params = {"metric_type": "COSINE", "params": {"ef": 64}}
results = collection.search(
    data=[query_vector],
    anns_field="embedding",
    param=search_params,
    limit=5,
    output_fields=["doc_id", "text"]
)

# 解析结果
for hits in results:
    for hit in hits:
        print(f"Document: {hit.entity.get('doc_id')}")
        print(f"Score: {hit.score}")
        print(f"Text: {hit.entity.get('text')}")
```

**性能指标**:

| 指标 | 目标值 |
|------|--------|
| 向量维度 | 768 (BGE-M3) |
| 索引类型 | HNSW |
| 检索延迟 (P95) | < 50ms |
| Top-K召回率 | > 95% (K=5) |

### 4.5 Redis

**版本**: 7.2+

**哨兵模式配置**:

```conf
# redis.conf (主从配置)

# 持久化
save 900 1
save 300 10
save 60 10000
appendonly yes
appendfsync everysec

# 主从复制
replicaof <masterip> <masterport>

# 哨兵配置 (sentinel.conf)
sentinel monitor mymaster 192.168.1.10 6379 2
sentinel down-after-milliseconds mymaster 5000
sentinel parallel-syncs mymaster 1
sentinel failover-timeout mymaster 10000
```

**应用场景**:

| 场景 | 数据结构 | 用途 | TTL |
|------|---------|------|-----|
| 拓扑缓存 | Hash | 缓存拓扑数据 | 1小时 |
| 会话管理 | String | 用户会话 | 30分钟 |
| 实时量测 | Sorted Set | 最新量测值 | 10分钟 |
| 任务队列 | List | 异步任务 | 无 |
| 限流计数 | String | API限流 | 1分钟 |

**代码示例**:

```python
import redis
from redis.sentinel import Sentinel

# 哨兵连接
sentinel = Sentinel([
    ('192.168.1.11', 26379),
    ('192.168.1.12', 26379),
    ('192.168.1.13', 26379)
], socket_timeout=0.1)

# 获取主节点连接
master = sentinel.master_for('mymaster', socket_timeout=0.1)

# 缓存拓扑数据
master.hset('topology:sub-001', mapping={
    'nodes': json.dumps(nodes),
    'edges': json.dumps(edges),
    'updated_at': datetime.now().isoformat()
})
master.expire('topology:sub-001', 3600)  # 1小时过期

# 获取缓存
cached = master.hgetall('topology:sub-001')
if cached:
    nodes = json.loads(cached['nodes'])
    edges = json.loads(cached['edges'])
```

### 4.6 MinIO

**版本**: RELEASE.2024-01

**部署配置**:

```yaml
# docker-compose.yml
version: '3.8'

services:
  minio1:
    image: minio/minio:latest
    command: server --console-address ":9001" http://minio{1...4}/data{1...2}
    environment:
      MINIO_ROOT_USER: admin
      MINIO_ROOT_PASSWORD: password
    volumes:
      - /data/minio1-1:/data1
      - /data/minio1-2:/data2

  minio2:
    image: minio/minio:latest
    command: server --console-address ":9001" http://minio{1...4}/data{1...2}
    # ... 类似配置
```

**Bucket配置**:

```python
from minio import Minio
from minio.error import S3Error

# 连接MinIO
client = Minio(
    "minio.grid-autopilot.local:9000",
    access_key="admin",
    secret_key="password",
    secure=False
)

# 创建Bucket
buckets = [
    "drawings",           # 图纸文件
    "ledger-exports",     # 台账导出
    "model-artifacts",    # 模型文件
    "fault-recordings"    # 故障录波
]

for bucket in buckets:
    if not client.bucket_exists(bucket):
        client.make_bucket(bucket)

# 上传文件
client.fput_object(
    "drawings",
    "substation-001/drawing-v1.pdf",
    "/local/path/drawing.pdf",
    content_type="application/pdf"
)

# 下载文件
client.fget_object(
    "drawings",
    "substation-001/drawing-v1.pdf",
    "/local/path/downloaded.pdf"
)
```

**对象生命周期**:

```json
{
  "Rules": [
    {
      "ID": "ArchiveOldDrawings",
      "Status": "Enabled",
      "Filter": {
        "Prefix": "drawings/"
      },
      "Transition": {
        "Days": 90,
        "StorageClass": "GLACIER"
      }
    },
    {
      "ID": "DeleteOldRecordings",
      "Status": "Enabled",
      "Filter": {
        "Prefix": "fault-recordings/"
      },
      "Expiration": {
        "Days": 365
      }
    }
  ]
}
```

---

## 5. 消息队列与流处理 (Message Queue & Stream Processing)

### 5.1 Apache Kafka

**版本**: 3.6+

**集群配置**:

```properties
# server.properties

# Broker ID
broker.id=1

# ZooKeeper连接（或KRaft模式）
zookeeper.connect=zk1:2181,zk2:2181,zk3:2181

# 监听地址
listeners=PLAINTEXT://kafka1:9092
advertised.listeners=PLAINTEXT://kafka1:9092

# 日志目录
log.dirs=/data/kafka-logs

# 分区数（默认）
num.partitions=8

# 副本因子（默认）
default.replication.factor=3

# 日志保留时间
log.retention.hours=168  # 7天

# 日志段大小
log.segment.bytes=1073741824  # 1GB

# 压缩
compression.type=lz4
```

**Topic管理**:

```bash
# 创建Topic
kafka-topics.sh --create \
  --bootstrap-server kafka1:9092 \
  --topic gmcp.data.scada_raw \
  --partitions 16 \
  --replication-factor 3 \
  --config retention.ms=604800000  # 7天

# 查看Topic列表
kafka-topics.sh --list --bootstrap-server kafka1:9092

# 查看Topic详情
kafka-topics.sh --describe \
  --bootstrap-server kafka1:9092 \
  --topic gmcp.data.scada_raw
```

**生产者配置**:

```python
from kafka import KafkaProducer
import json

producer = KafkaProducer(
    bootstrap_servers=['kafka1:9092', 'kafka2:9092', 'kafka3:9092'],
    value_serializer=lambda v: json.dumps(v).encode('utf-8'),
    compression_type='lz4',
    acks='all',  # 等待所有副本确认
    retries=3,
    max_in_flight_requests_per_connection=5
)

# 发送消息
future = producer.send(
    'gmcp.data.scada_raw',
    key=b'device-001',
    value={
        'timestamp': '2026-01-04T10:30:00Z',
        'device_id': 'device-001',
        'measurements': [
            {'type': 'voltage', 'value': 220.5},
            {'type': 'current', 'value': 150.2}
        ]
    }
)

# 等待确认
record_metadata = future.get(timeout=10)
print(f"Partition: {record_metadata.partition}, Offset: {record_metadata.offset}")
```

**消费者配置**:

```python
from kafka import KafkaConsumer
import json

consumer = KafkaConsumer(
    'gmcp.data.scada_raw',
    bootstrap_servers=['kafka1:9092', 'kafka2:9092', 'kafka3:9092'],
    group_id='time-series-processor',
    value_deserializer=lambda m: json.loads(m.decode('utf-8')),
    auto_offset_reset='earliest',
    enable_auto_commit=False,  # 手动提交
    max_poll_records=500
)

for message in consumer:
    try:
        # 处理消息
        process_scada_data(message.value)

        # 手动提交偏移量
        consumer.commit()
    except Exception as e:
        print(f"Error: {e}")
        # 重试或记录错误
```

### 5.2 Schema Registry

**Avro Schema管理**:

```python
from confluent_kafka import avro
from confluent_kafka.avro import AvroProducer

# Avro Schema定义
value_schema_str = """
{
    "type": "record",
    "name": "SCADAMeasurement",
    "fields": [
        {"name": "timestamp", "type": "long"},
        {"name": "device_id", "type": "string"},
        {"name": "voltage", "type": "float"},
        {"name": "current", "type": "float"}
    ]
}
"""

value_schema = avro.loads(value_schema_str)

# AvroProducer
producer = AvroProducer({
    'bootstrap.servers': 'kafka1:9092',
    'schema.registry.url': 'http://schema-registry:8081'
}, default_value_schema=value_schema)

# 发送Avro消息
producer.produce(
    topic='gmcp.data.scada_raw',
    value={
        'timestamp': 1704355800000,
        'device_id': 'device-001',
        'voltage': 220.5,
        'current': 150.2
    }
)
producer.flush()
```

### 5.3 Apache Flink

**版本**: 1.18+

**CEP复杂事件处理**:

```python
from pyflink.datastream import StreamExecutionEnvironment
from pyflink.datastream.functions import MapFunction
from pyflink.cep import CEP, Pattern

env = StreamExecutionEnvironment.get_execution_environment()

# Kafka数据源
kafka_source = KafkaSource.builder() \
    .set_bootstrap_servers("kafka1:9092") \
    .set_topic("gmcp.data.scada_raw") \
    .set_group_id("flink-cep-group") \
    .build()

stream = env.from_source(kafka_source, WatermarkStrategy.no_watermarks(), "Kafka Source")

# 定义CEP模式（检测电压异常）
pattern = Pattern.begin("normal") \
    .where(lambda event: 0.9 <= event['voltage'] <= 1.1) \
    .times(3) \
    .next("abnormal") \
    .where(lambda event: event['voltage'] < 0.9 or event['voltage'] > 1.1) \
    .within(timedelta(minutes=5))

# 应用模式
pattern_stream = CEP.pattern(stream, pattern)

# 处理匹配结果
result = pattern_stream.select(lambda pattern_event: {
    'device_id': pattern_event['abnormal'][0]['device_id'],
    'alert_type': 'voltage_abnormal',
    'timestamp': pattern_event['abnormal'][0]['timestamp']
})

# 输出到Kafka
result.add_sink(kafka_sink)

env.execute("Voltage Abnormal Detection")
```

**性能指标**:

| 指标 | 目标值 |
|------|--------|
| 吞吐量 | > 1M events/s |
| 延迟 (P95) | < 100ms |
| 状态大小 | < 100GB |
| Checkpoint间隔 | 1分钟 |

---

## 6. 容器编排与基础设施 (Container Orchestration & Infrastructure)

### 6.1 Docker

**版本**: 24+

**Dockerfile最佳实践**:

```dockerfile
# services/gmcp/topology/Dockerfile

# 多阶段构建
FROM python:3.11-slim as builder

WORKDIR /app

# 安装构建依赖
RUN apt-get update && apt-get install -y \
    build-essential \
    && rm -rf /var/lib/apt/lists/*

# 安装Python依赖
COPY requirements.txt .
RUN pip install --user --no-cache-dir -r requirements.txt

# 最终镜像
FROM python:3.11-slim

WORKDIR /app

# 复制依赖
COPY --from=builder /root/.local /root/.local
ENV PATH=/root/.local/bin:$PATH

# 复制应用代码
COPY . .

# 非root用户
RUN useradd -m -u 1000 app && chown -R app:app /app
USER app

# 健康检查
HEALTHCHECK --interval=30s --timeout=3s --start-period=40s --retries=3 \
  CMD curl -f http://localhost:8005/health || exit 1

# 启动命令
CMD ["uvicorn", "main:app", "--host", "0.0.0.0", "--port", "8005"]
```

**Docker Compose (本地开发)**:

```yaml
# docker-compose.yml
version: '3.8'

services:
  gmcp-topology:
    build:
      context: ./services/gmcp/topology
      dockerfile: Dockerfile
    ports:
      - "8005:8005"
    environment:
      - NEO4J_URI=bolt://neo4j:7687
      - KAFKA_BOOTSTRAP_SERVERS=kafka:9092
    depends_on:
      - neo4j
      - kafka
    volumes:
      - ./services/gmcp/topology:/app
    networks:
      - grid-autopilot

  neo4j:
    image: neo4j:5-community
    ports:
      - "7474:7474"
      - "7687:7687"
    environment:
      - NEO4J_AUTH=neo4j/password
    volumes:
      - neo4j-data:/data
    networks:
      - grid-autopilot

networks:
  grid-autopilot:
    driver: bridge

volumes:
  neo4j-data:
```

### 6.2 Kubernetes

**版本**: 1.28+

**Deployment配置**:

```yaml
# k8s/gmcp-topology-deployment.yaml
apiVersion: apps/v1
kind: Deployment
metadata:
  name: gmcp-topology
  namespace: gmcp-ns
  labels:
    app: gmcp-topology
    version: v1.0.0
spec:
  replicas: 3
  selector:
    matchLabels:
      app: gmcp-topology
  strategy:
    type: RollingUpdate
    rollingUpdate:
      maxSurge: 1
      maxUnavailable: 0
  template:
    metadata:
      labels:
        app: gmcp-topology
        version: v1.0.0
    spec:
      affinity:
        podAntiAffinity:
          requiredDuringSchedulingIgnoredDuringExecution:
          - labelSelector:
              matchExpressions:
              - key: app
                operator: In
                values:
                - gmcp-topology
            topologyKey: kubernetes.io/hostname
      containers:
      - name: topology
        image: harbor.grid-autopilot.local/gmcp/topology:v1.0.0
        ports:
        - containerPort: 8005
          name: http
          protocol: TCP
        - containerPort: 50051
          name: grpc
          protocol: TCP
        env:
        - name: NEO4J_URI
          valueFrom:
            secretKeyRef:
              name: neo4j-secret
              key: uri
        - name: KAFKA_BOOTSTRAP_SERVERS
          value: "kafka-0.kafka-headless:9092,kafka-1.kafka-headless:9092,kafka-2.kafka-headless:9092"
        resources:
          requests:
            cpu: 4000m
            memory: 16Gi
          limits:
            cpu: 8000m
            memory: 32Gi
        livenessProbe:
          httpGet:
            path: /health
            port: 8005
          initialDelaySeconds: 30
          periodSeconds: 10
          timeoutSeconds: 5
          failureThreshold: 3
        readinessProbe:
          httpGet:
            path: /ready
            port: 8005
          initialDelaySeconds: 10
          periodSeconds: 5
          timeoutSeconds: 3
          successThreshold: 1
          failureThreshold: 3
```

**Service配置**:

```yaml
# k8s/gmcp-topology-service.yaml
apiVersion: v1
kind: Service
metadata:
  name: gmcp-topology
  namespace: gmcp-ns
  labels:
    app: gmcp-topology
spec:
  type: ClusterIP
  ports:
  - port: 8005
    targetPort: 8005
    protocol: TCP
    name: http
  - port: 50051
    targetPort: 50051
    protocol: TCP
    name: grpc
  selector:
    app: gmcp-topology
```

**HPA (水平自动扩缩容)**:

```yaml
# k8s/gmcp-topology-hpa.yaml
apiVersion: autoscaling/v2
kind: HorizontalPodAutoscaler
metadata:
  name: gmcp-topology-hpa
  namespace: gmcp-ns
spec:
  scaleTargetRef:
    apiVersion: apps/v1
    kind: Deployment
    name: gmcp-topology
  minReplicas: 3
  maxReplicas: 10
  metrics:
  - type: Resource
    resource:
      name: cpu
      target:
        type: Utilization
        averageUtilization: 70
  - type: Resource
    resource:
      name: memory
      target:
        type: Utilization
        averageUtilization: 80
  behavior:
    scaleUp:
      stabilizationWindowSeconds: 60
      policies:
      - type: Percent
        value: 50
        periodSeconds: 60
    scaleDown:
      stabilizationWindowSeconds: 300
      policies:
      - type: Percent
        value: 10
        periodSeconds: 60
```

### 6.3 Helm

**版本**: 3.13+

**Chart结构**:

```
helm/gmcp-topology/
├── Chart.yaml
├── values.yaml
├── values-dev.yaml
├── values-prod.yaml
└── templates/
    ├── deployment.yaml
    ├── service.yaml
    ├── hpa.yaml
    ├── configmap.yaml
    ├── secret.yaml
    └── _helpers.tpl
```

**Chart.yaml**:

```yaml
apiVersion: v2
name: gmcp-topology
description: GMCP拓扑建模服务
type: application
version: 1.0.0
appVersion: "1.0.0"
dependencies:
  - name: neo4j
    version: 5.14.0
    repository: https://helm.neo4j.com/neo4j
```

**values.yaml**:

```yaml
replicaCount: 3

image:
  repository: harbor.grid-autopilot.local/gmcp/topology
  tag: v1.0.0
  pullPolicy: IfNotPresent

service:
  type: ClusterIP
  port: 8005
  grpcPort: 50051

resources:
  requests:
    cpu: 4000m
    memory: 16Gi
  limits:
    cpu: 8000m
    memory: 32Gi

autoscaling:
  enabled: true
  minReplicas: 3
  maxReplicas: 10
  targetCPUUtilizationPercentage: 70

neo4j:
  uri: "bolt://neo4j:7687"
  username: "neo4j"
  password: "changeme"  # 使用Secret管理

kafka:
  bootstrapServers: "kafka-0:9092,kafka-1:9092,kafka-2:9092"
```

**部署命令**:

```bash
# 安装
helm install gmcp-topology ./helm/gmcp-topology \
  --namespace gmcp-ns \
  --create-namespace \
  --values ./helm/gmcp-topology/values-prod.yaml

# 升级
helm upgrade gmcp-topology ./helm/gmcp-topology \
  --namespace gmcp-ns \
  --values ./helm/gmcp-topology/values-prod.yaml

# 回滚
helm rollback gmcp-topology 1 --namespace gmcp-ns

# 卸载
helm uninstall gmcp-topology --namespace gmcp-ns
```

---

## 7. 监控与可观测性 (Monitoring & Observability)

### 7.1 Prometheus

**版本**: 2.48+

**配置**:

```yaml
# prometheus.yml
global:
  scrape_interval: 15s
  evaluation_interval: 15s

scrape_configs:
  # Kubernetes服务发现
  - job_name: 'kubernetes-pods'
    kubernetes_sd_configs:
    - role: pod
    relabel_configs:
    - source_labels: [__meta_kubernetes_pod_annotation_prometheus_io_scrape]
      action: keep
      regex: true
    - source_labels: [__meta_kubernetes_pod_annotation_prometheus_io_path]
      action: replace
      target_label: __metrics_path__
      regex: (.+)
    - source_labels: [__address__, __meta_kubernetes_pod_annotation_prometheus_io_port]
      action: replace
      regex: ([^:]+)(?::\d+)?;(\d+)
      replacement: $1:$2
      target_label: __address__

  # GPU监控
  - job_name: 'dcgm'
    static_configs:
    - targets: ['gpu-node-1:9400', 'gpu-node-2:9400']

  # Kafka监控
  - job_name: 'kafka'
    static_configs:
    - targets: ['kafka-0:9308', 'kafka-1:9308', 'kafka-2:9308']

# 告警规则
rule_files:
  - /etc/prometheus/rules/*.yml
```

**告警规则**:

```yaml
# rules/service-alerts.yml
groups:
- name: service_alerts
  interval: 30s
  rules:
  - alert: HighErrorRate
    expr: rate(http_requests_total{status=~"5.."}[5m]) > 0.05
    for: 5m
    labels:
      severity: critical
    annotations:
      summary: "服务 {{ $labels.service }} 错误率过高"
      description: "错误率: {{ $value | humanizePercentage }}"

  - alert: HighLatency
    expr: histogram_quantile(0.95, rate(http_request_duration_seconds_bucket[5m])) > 1
    for: 5m
    labels:
      severity: warning
    annotations:
      summary: "服务 {{ $labels.service }} 延迟过高"
      description: "P95延迟: {{ $value }}s"

  - alert: PodNotReady
    expr: kube_pod_status_ready{condition="false"} == 1
    for: 5m
    labels:
      severity: warning
    annotations:
      summary: "Pod {{ $labels.pod }} 未就绪"
```

### 7.2 Grafana

**版本**: 10.2+

**Dashboard配置**:

```json
{
  "dashboard": {
    "title": "GMCP Topology Service",
    "panels": [
      {
        "title": "请求率 (QPS)",
        "targets": [
          {
            "expr": "rate(http_requests_total{service=\"gmcp-topology\"}[5m])"
          }
        ],
        "type": "graph"
      },
      {
        "title": "延迟分布 (P50/P95/P99)",
        "targets": [
          {
            "expr": "histogram_quantile(0.50, rate(http_request_duration_seconds_bucket[5m]))",
            "legendFormat": "P50"
          },
          {
            "expr": "histogram_quantile(0.95, rate(http_request_duration_seconds_bucket[5m]))",
            "legendFormat": "P95"
          },
          {
            "expr": "histogram_quantile(0.99, rate(http_request_duration_seconds_bucket[5m]))",
            "legendFormat": "P99"
          }
        ],
        "type": "graph"
      },
      {
        "title": "错误率",
        "targets": [
          {
            "expr": "rate(http_requests_total{status=~\"5..\"}[5m]) / rate(http_requests_total[5m])"
          }
        ],
        "type": "stat"
      }
    ]
  }
}
```

### 7.3 Jaeger

**版本**: 1.52+

**链路追踪集成**:

```python
from opentelemetry import trace
from opentelemetry.exporter.jaeger.thrift import JaegerExporter
from opentelemetry.sdk.trace import TracerProvider
from opentelemetry.sdk.trace.export import BatchSpanProcessor
from opentelemetry.instrumentation.fastapi import FastAPIInstrumentor

# 配置Jaeger Exporter
jaeger_exporter = JaegerExporter(
    agent_host_name="jaeger-agent",
    agent_port=6831,
)

# 配置Tracer Provider
trace.set_tracer_provider(TracerProvider())
trace.get_tracer_provider().add_span_processor(
    BatchSpanProcessor(jaeger_exporter)
)

# FastAPI自动追踪
FastAPIInstrumentor.instrument_app(app)

# 手动追踪
tracer = trace.get_tracer(__name__)

@app.post("/v1/topology/recognize")
async def recognize_topology(request: TopologyRequest):
    with tracer.start_as_current_span("topology_recognition"):
        # 业务逻辑
        result = await topology_service.recognize(request)

        # 添加属性
        span = trace.get_current_span()
        span.set_attribute("substation.id", request.substation_id)
        span.set_attribute("result.confidence", result.confidence)

        return result
```

---

## 8. 开发工具链 (Development Toolchain)

### 8.1 代码质量工具

#### Black (代码格式化)

```toml
# pyproject.toml
[tool.black]
line-length = 100
target-version = ['py311']
include = '\.pyi?$'
exclude = '''
/(
    \.git
  | \.mypy_cache
  | \.tox
  | \.venv
  | _build
  | buck-out
  | build
  | dist
)/
'''
```

#### Ruff (Linter)

```toml
# pyproject.toml
[tool.ruff]
line-length = 100
select = [
    "E",  # pycodestyle errors
    "W",  # pycodestyle warnings
    "F",  # pyflakes
    "I",  # isort
    "N",  # pep8-naming
    "UP", # pyupgrade
]
ignore = ["E501"]  # line too long (由Black处理)

[tool.ruff.per-file-ignores]
"__init__.py" = ["F401"]  # unused import
```

#### MyPy (类型检查)

```toml
# pyproject.toml
[tool.mypy]
python_version = "3.11"
warn_return_any = true
warn_unused_configs = true
disallow_untyped_defs = true
disallow_any_generics = true
check_untyped_defs = true
no_implicit_optional = true

[[tool.mypy.overrides]]
module = "torch.*"
ignore_missing_imports = true
```

### 8.2 测试框架

#### Pytest

```toml
# pyproject.toml
[tool.pytest.ini_options]
minversion = "7.0"
testpaths = ["tests"]
pythonpath = ["."]
asyncio_mode = "auto"
addopts = [
    "--cov=services",
    "--cov-report=html",
    "--cov-report=term-missing",
    "--cov-fail-under=80",
]
```

**测试示例**:

```python
# tests/unit/test_topology_service.py
import pytest
from services.gmcp.topology.service import TopologyService

@pytest.fixture
async def topology_service():
    service = TopologyService()
    await service.initialize()
    yield service
    await service.cleanup()

@pytest.mark.asyncio
async def test_recognize_topology(topology_service):
    """测试拓扑识别"""
    result = await topology_service.recognize(
        substation_id="sub-001",
        include_features=True
    )

    assert result is not None
    assert len(result.nodes) > 0
    assert result.confidence > 0.9
```

### 8.3 CI/CD工具

**GitLab CI配置**:

```yaml
# .gitlab-ci.yml
stages:
  - lint
  - test
  - build
  - deploy

variables:
  DOCKER_DRIVER: overlay2
  DOCKER_TLS_CERTDIR: "/certs"

lint:
  stage: lint
  image: python:3.11
  script:
    - pip install black ruff mypy
    - black --check .
    - ruff check .
    - mypy .

test:
  stage: test
  image: python:3.11
  services:
    - postgres:15
    - neo4j:5-community
  script:
    - pip install -r requirements.txt -r requirements-dev.txt
    - pytest --cov --cov-report=xml
  coverage: '/TOTAL.*\s+(\d+%)$/'
  artifacts:
    reports:
      coverage_report:
        coverage_format: cobertura
        path: coverage.xml

build:
  stage: build
  image: docker:24
  services:
    - docker:24-dind
  script:
    - docker login -u $CI_REGISTRY_USER -p $CI_REGISTRY_PASSWORD $CI_REGISTRY
    - docker build -t $CI_REGISTRY_IMAGE:$CI_COMMIT_SHA .
    - docker push $CI_REGISTRY_IMAGE:$CI_COMMIT_SHA
  only:
    - main
    - develop

deploy:dev:
  stage: deploy
  image: bitnami/kubectl:latest
  script:
    - kubectl set image deployment/gmcp-topology gmcp-topology=$CI_REGISTRY_IMAGE:$CI_COMMIT_SHA -n gmcp-ns
    - kubectl rollout status deployment/gmcp-topology -n gmcp-ns
  environment:
    name: development
  only:
    - develop
```

---

## 9. 安全技术栈 (Security Stack)

### 9.1 身份认证

**OAuth 2.0 + JWT**:

```python
from fastapi import Depends, HTTPException, status
from fastapi.security import OAuth2PasswordBearer, OAuth2PasswordRequestForm
from jose import JWTError, jwt
from passlib.context import CryptContext
from datetime import datetime, timedelta

# 密码哈希
pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")

# OAuth2配置
oauth2_scheme = OAuth2PasswordBearer(tokenUrl="token")

SECRET_KEY = "your-secret-key"  # 从环境变量加载
ALGORITHM = "HS256"
ACCESS_TOKEN_EXPIRE_MINUTES = 30

def create_access_token(data: dict):
    to_encode = data.copy()
    expire = datetime.utcnow() + timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES)
    to_encode.update({"exp": expire})
    encoded_jwt = jwt.encode(to_encode, SECRET_KEY, algorithm=ALGORITHM)
    return encoded_jwt

async def get_current_user(token: str = Depends(oauth2_scheme)):
    credentials_exception = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Could not validate credentials",
    )
    try:
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
        username: str = payload.get("sub")
        if username is None:
            raise credentials_exception
    except JWTError:
        raise credentials_exception

    user = get_user(username)
    if user is None:
        raise credentials_exception
    return user

@app.post("/token")
async def login(form_data: OAuth2PasswordRequestForm = Depends()):
    user = authenticate_user(form_data.username, form_data.password)
    if not user:
        raise HTTPException(status_code=400, detail="Incorrect username or password")

    access_token = create_access_token(data={"sub": user.username})
    return {"access_token": access_token, "token_type": "bearer"}
```

### 9.2 数据加密

**传输加密 (TLS)**:

```python
# HTTPS配置
import uvicorn

if __name__ == "__main__":
    uvicorn.run(
        app,
        host="0.0.0.0",
        port=8443,
        ssl_keyfile="/path/to/key.pem",
        ssl_certfile="/path/to/cert.pem",
    )
```

**存储加密**:

```python
from cryptography.fernet import Fernet

class DataEncryption:
    """数据加密工具"""

    def __init__(self, key: bytes):
        self.cipher = Fernet(key)

    def encrypt(self, data: str) -> bytes:
        return self.cipher.encrypt(data.encode())

    def decrypt(self, encrypted: bytes) -> str:
        return self.cipher.decrypt(encrypted).decode()

# 使用示例
encryption = DataEncryption(key=load_key())
encrypted_password = encryption.encrypt("sensitive_data")
```

### 9.3 安全扫描

**Trivy (容器镜像扫描)**:

```bash
# 扫描Docker镜像
trivy image harbor.grid-autopilot.local/gmcp/topology:v1.0.0

# CI集成
trivy image --exit-code 1 --severity HIGH,CRITICAL $CI_REGISTRY_IMAGE:$CI_COMMIT_SHA
```

**Bandit (Python代码安全扫描)**:

```bash
# 扫描Python代码
bandit -r services/ -f json -o bandit-report.json
```

---

## 10. 技术选型理由 (Technology Selection Rationale)

### 10.1 为什么选择Python?

**优势**:

1. **AI生态丰富**: PyTorch, Transformers, PyG等AI库成熟
2. **开发效率高**: 简洁语法，快速原型开发
3. **社区活跃**: 大量开源库和工具支持
4. **数据科学友好**: Pandas, NumPy等数据处理库强大

**劣势与应对**:

- **性能**: 通过Cython、Numba优化关键路径
- **并发**: 使用asyncio异步编程模型

### 10.2 为什么选择FastAPI?

**对比Flask/Django**:

| 框架 | 性能 | 异步支持 | 类型检查 | 自动文档 | 学习曲线 |
|------|------|---------|---------|---------|---------|
| FastAPI | ★★★★★ | ✅ | ✅ | ✅ | 低 |
| Flask | ★★★☆☆ | ⚠️ | ❌ | ❌ | 低 |
| Django | ★★★☆☆ | ⚠️ | ❌ | ⚠️ | 高 |

**选择理由**:

- 性能接近Go/Node.js
- 原生异步支持，适合IO密集型任务
- 自动OpenAPI文档生成
- Pydantic类型验证

### 10.3 为什么选择Neo4j?

**对比其他图数据库**:

| 数据库 | 查询语言 | 性能 | 成熟度 | 社区 |
|-------|---------|------|--------|------|
| Neo4j | Cypher | ★★★★★ | ★★★★★ | ★★★★★ |
| ArangoDB | AQL | ★★★★☆ | ★★★☆☆ | ★★★☆☆ |
| JanusGraph | Gremlin | ★★★☆☆ | ★★★☆☆ | ★★☆☆☆ |

**选择理由**:

- Cypher查询语言简洁易学
- 因果集群高可用
- 企业级支持
- 与电网知识图谱场景匹配

### 10.4 为什么选择Milvus?

**对比其他向量数据库**:

| 数据库 | 性能 | 可扩展性 | 易用性 | 开源 |
|-------|------|---------|--------|------|
| Milvus | ★★★★★ | ★★★★★ | ★★★★☆ | ✅ |
| Pinecone | ★★★★☆ | ★★★★★ | ★★★★★ | ❌ |
| Qdrant | ★★★★☆ | ★★★☆☆ | ★★★★☆ | ✅ |
| Weaviate | ★★★★☆ | ★★★★☆ | ★★★☆☆ | ✅ |

**选择理由**:

- 高性能向量检索（HNSW/IVF）
- 支持GPU加速
- 水平扩展能力强
- 开源，无vendor lock-in

### 10.5 为什么选择Kafka?

**对比其他消息队列**:

| 消息队列 | 吞吐量 | 持久化 | 流处理 | 生态 |
|---------|-------|--------|--------|------|
| Kafka | ★★★★★ | ✅ | ✅ | ★★★★★ |
| RabbitMQ | ★★★☆☆ | ⚠️ | ❌ | ★★★★☆ |
| Pulsar | ★★★★☆ | ✅ | ✅ | ★★★☆☆ |

**选择理由**:

- 高吞吐量（百万级/s）
- 持久化存储
- 流处理集成（Flink/Kafka Streams）
- 成熟的生态系统

---

**文档结束** | End of Document

**版权声明** | Copyright © 2026 Grid AutoPilot Project. All rights reserved.
