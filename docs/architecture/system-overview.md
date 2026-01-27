# Grid AutoPilot 系统架构文档 (System Architecture Documentation)

> **文档版本 (Document Version)**: v1.1.0
> **最后更新 (Last Updated)**: 2026-01-25
> **文档状态 (Status)**: 正式版 (Official Release)

---

## 目录 (Table of Contents)

1. [文档概述 (Document Overview)](#1-文档概述-document-overview)
2. [系统定位与愿景 (System Positioning & Vision)](#2-系统定位与愿景-system-positioning--vision)
3. [总体架构设计 (Overall Architecture)](#3-总体架构设计-overall-architecture)
4. [核心子系统架构 (Core Subsystem Architecture)](#4-核心子系统架构-core-subsystem-architecture)
5. [技术架构与实现 (Technical Architecture)](#5-技术架构与实现-technical-architecture)
6. [数据架构与流转 (Data Architecture)](#6-数据架构与流转-data-architecture)
7. [部署架构 (Deployment Architecture)](#7-部署架构-deployment-architecture)
8. [安全架构 (Security Architecture)](#8-安全架构-security-architecture)
9. [演进路线 (Evolution Roadmap)](#9-演进路线-evolution-roadmap)

---

## 1. 文档概述 (Document Overview)

### 1.1 文档目的 (Purpose)

本文档是 **Grid AutoPilot（电网自主巡航系统）** 的核心技术架构文档，旨在：

- 全面阐述系统的架构设计理念与核心决策
- 详细描述三大子系统（GMCP、ISDP、FCDS）的职责边界与交互方式
- 说明技术选型的原因与实现路径
- 为系统开发、部署、运维提供权威技术指导
- 支持技术评审、架构演进与知识传承

### 1.2 目标读者 (Target Audience)

- **系统架构师**: 理解系统全貌，指导架构演进
- **技术负责人**: 掌握技术决策依据，规划开发路线
- **开发工程师**: 了解模块职责与接口规范，高效协作开发
- **运维工程师**: 理解部署架构，支撑系统稳定运行
- **技术评审专家**: 评估系统设计的合理性与可行性

### 1.3 术语定义 (Terminology)

| 中文术语 | 英文术语 | 缩写 | 定义 |
|---------|---------|------|------|
| 电网自主巡航系统 | Grid AutoPilot | - | 面向新型电力系统的智能调度技术体系 |
| 电网多模态认知平台 | Grid Multi-modal Cognition Platform | GMCP | 感知认知层核心平台 |
| 智能调度决策平台 | Intelligent Scheduling Decision Platform | ISDP | 决策执行层核心平台 |
| 故障协同处置系统 | Fault Collaborative Decision System | FCDS | 应急响应层核心系统 |
| 图神经网络 | Graph Neural Network | GNN | 用于处理图结构数据的深度学习模型 |
| 大语言模型 | Large Language Model | LLM | 基于Transformer的超大规模语言模型 |
| 多智能体强化学习 | Multi-Agent Reinforcement Learning | MARL | 多个智能体协同决策的强化学习范式 |
| 神经符号融合 | Neuro-Symbolic Integration | - | 结合神经网络与符号推理的AI技术 |
| 图实一致性 | Graph-Reality Consistency | - | 电网拓扑图与物理实际的一致性 |

---

## 2. 系统定位与愿景 (System Positioning & Vision)

### 2.1 业务背景 (Business Context)

#### 2.1.1 新型电力系统挑战

随着新能源大规模接入、源荷互动加剧、电网结构日趋复杂，传统调度模式面临严峻挑战：

1. **感知盲区**: 多源异构数据孤岛，缺乏统一认知
2. **决策滞后**: 人工决策效率低，难以应对快速变化
3. **风险失控**: 传统校核手段滞后，安全风险隐蔽
4. **故障应急**: 故障定位慢，处置方案生成依赖经验

#### 2.1.2 技术愿景

构建 **"感知-认知-决策-执行"一体化** 的智能调度技术体系，实现：

- **全域感知**: 融合SCADA、图纸、台账等多模态数据，构建数字孪生
- **智能认知**: 基于GNN的拓扑识别与图实校验，建立可信知识图谱
- **自主决策**: LLM驱动的调度计划生成与多Agent协同优化
- **协同执行**: 人机协同的自主巡航与故障应急处置

### 2.2 系统边界 (System Boundary)

```mermaid
graph TB
    subgraph "外部数据源 (External Data Sources)"
        SCADA[SCADA/EMS<br/>实时量测]
        PMU[PMU/WAMS<br/>同步相量]
        PMS[PMS<br/>生产管理]
        GIS[GIS<br/>地理信息]
        DMS[DMS<br/>配电管理]
        Files[图纸文件<br/>台账数据]
    end

    subgraph "Grid AutoPilot 核心系统"
        GMCP[GMCP<br/>电网多模态认知平台]
        ISDP[ISDP<br/>智能调度决策平台]
        FCDS[FCDS<br/>故障协同处置系统]
    end

    subgraph "下游消费系统 (Downstream Systems)"
        Workstation[调度员工作站]
        Dashboard[可视化大屏]
        Mobile[移动应用]
    end

    SCADA --> GMCP
    PMU --> GMCP
    PMS --> GMCP
    GIS --> GMCP
    DMS --> GMCP
    Files --> GMCP

    GMCP --> ISDP
    GMCP --> FCDS
    ISDP --> Workstation
    FCDS --> Workstation
    GMCP --> Dashboard
    ISDP --> Mobile
```

**系统边界说明**:

- **上游接入**: 接入SCADA、PMU、PMS、GIS、DMS等既有系统数据
- **核心处理**: GMCP负责感知认知，ISDP负责调度决策，FCDS负责故障处置
- **下游服务**: 为调度员工作站、可视化大屏、移动应用提供智能化支撑

### 2.3 设计理念 (Design Philosophy)

#### 2.3.1 核心原则

1. **分层解耦 (Layered Decoupling)**
   - 感知层、认知层、决策层、执行层职责清晰分离
   - 服务间通过标准化接口（REST/gRPC/Kafka）松耦合通信

2. **数据驱动 (Data-Driven)**
   - 多模态数据融合为统一拓扑表征
   - 基于知识图谱的决策增强
   - 闭环数据反馈持续优化模型

3. **AI赋能 (AI-Empowered)**
   - GNN实现电网拓扑智能识别
   - LLM支撑调度指令理解与票据生成
   - MARL驱动故障协同决策

4. **人机协同 (Human-AI Collaboration)**
   - AI提供决策建议，关键操作需人工确认
   - 可解释的决策链路，增强信任
   - 渐进式自主巡航，降低运行风险

5. **安全第一 (Safety-First)**
   - 多层次风险校核（潮流、N-1、稳定性）
   - 实时图实一致性校验
   - 全流程审计与回滚机制

#### 2.3.2 设计权衡 (Design Trade-offs)

| 维度 | 选择 | 理由 |
|------|------|------|
| 架构风格 | 微服务架构 | 支持独立部署、技术栈灵活、服务隔离 |
| 数据一致性 | 最终一致性 | 平衡性能与一致性，通过定期校验修正 |
| 计算模式 | 边缘+中心混合 | 实时处理在边缘，复杂推理在中心 |
| 模型推理 | GPU集群 | 满足LLM/GNN大规模推理性能要求 |
| 消息传递 | Kafka事件驱动 | 解耦服务、支持高吞吐实时数据流 |

---

## 3. 总体架构设计 (Overall Architecture)

### 3.1 分层架构视图 (Layered Architecture View)

```mermaid
graph TB
    subgraph "应用展示层 (Presentation Layer)"
        UI1[调度员工作站]
        UI2[可视化大屏]
        UI3[移动应用]
        UI4[Web管理控制台]
    end

    subgraph "业务服务层 (Business Service Layer)"
        GMCP[GMCP<br/>电网多模态认知平台]
        ISDP[ISDP<br/>智能调度决策平台]
        FCDS[FCDS<br/>故障协同处置系统]
    end

    subgraph "智能引擎层 (AI Engine Layer)"
        LLM[大语言模型引擎<br/>Qwen2.5-72B + vLLM]
        GNN[图神经网络引擎<br/>PyTorch Geometric]
        Multimodal[多模态融合引擎<br/>ViT + Transformer]
        RL[强化学习引擎<br/>MAPPO + Stable-Baselines3]
        KG[知识图谱引擎<br/>Neo4j + SPARQL]
        Rule[规则推理引擎<br/>Drools]
        Twin[数字孪生引擎<br/>Three.js + WebGL]
        Agent[智能体框架<br/>LangGraph + ReAct]
    end

    subgraph "数据中台层 (Data Platform Layer)"
        DataLake[数据湖<br/>MinIO]
        Stream[实时数据流<br/>Kafka + Flink]
        Feature[特征存储<br/>Redis]
        Model[模型仓库<br/>MLflow]
        Knowledge[知识库<br/>Neo4j]
        Vector[向量数据库<br/>Milvus]
    end

    subgraph "基础设施层 (Infrastructure Layer)"
        K8s[容器编排<br/>Kubernetes + Helm]
        GPU[GPU集群<br/>Triton Inference Server]
        MQ[消息中间件<br/>Kafka + Schema Registry]
        Storage[分布式存储<br/>PostgreSQL + TimescaleDB]
        Security[网络安全<br/>Istio Service Mesh]
    end

    subgraph "外部系统接口层 (External Interface Layer)"
        EXT1[SCADA/EMS]
        EXT2[D5000]
        EXT3[PMS/GIS]
        EXT4[配电自动化]
    end

    UI1 --> GMCP
    UI1 --> ISDP
    UI1 --> FCDS
    UI2 --> GMCP
    UI3 --> ISDP
    UI4 --> GMCP

    GMCP --> LLM
    GMCP --> GNN
    GMCP --> Multimodal
    ISDP --> LLM
    ISDP --> RL
    ISDP --> Agent
    FCDS --> GNN
    FCDS --> Rule

    LLM --> GPU
    GNN --> GPU
    Multimodal --> GPU
    RL --> GPU

    GMCP --> Stream
    GMCP --> Knowledge
    ISDP --> Vector
    ISDP --> Model
    FCDS --> Stream

    Stream --> MQ
    Knowledge --> Storage
    Vector --> Storage
    DataLake --> Storage

    K8s --> GPU
    K8s --> MQ
    K8s --> Storage

    EXT1 --> GMCP
    EXT2 --> GMCP
    EXT3 --> GMCP
    EXT4 --> GMCP
```

### 3.2 逻辑架构视图 (Logical Architecture View)

#### 3.2.1 三大子系统定位

```mermaid
graph LR
    A[外部数据源] --> B[GMCP<br/>感知认知层]
    B --> C[ISDP<br/>决策执行层]
    B --> D[FCDS<br/>应急响应层]
    C --> E[调度员工作站]
    D --> E
    B --> F[可视化大屏]

    style B fill:#e1f5ff
    style C fill:#fff4e1
    style D fill:#ffe1e1
```

| 子系统 | 定位 | 核心职责 | 关键技术 |
|-------|------|---------|---------|
| **GMCP** | 感知认知层 | 多模态数据融合、拓扑识别、图实校验、知识图谱构建 | GNN + 多模态融合 + 知识图谱 |
| **ISDP** | 决策执行层 | 调度指令理解、计划编排、风险校核、票据生成、自主巡航 | LLM + Multi-Agent RL + RAG |
| **FCDS** | 应急响应层 | 告警汇聚、故障诊断、协同决策、方案评估、执行监控 | ST-GNN + 神经符号推理 + MARL |

#### 3.2.2 核心能力矩阵

| 能力域 | GMCP | ISDP | FCDS | 支撑技术 |
|-------|------|------|------|---------|
| **数据接入** | ✅ 主导 | - | - | Kafka Connect, CDC |
| **特征提取** | ✅ 主导 | ⚪ 使用 | ⚪ 使用 | Transformer, ViT, BERT |
| **拓扑认知** | ✅ 主导 | ⚪ 使用 | ⚪ 使用 | GAT, GraphSAGE |
| **知识图谱** | ✅ 主导 | ⚪ 使用 | - | Neo4j, SPARQL |
| **调度决策** | - | ✅ 主导 | - | LLM, LangGraph |
| **风险校核** | ⚪ 辅助 | ✅ 主导 | ⚪ 辅助 | PandaPower, N-1分析 |
| **故障诊断** | - | - | ✅ 主导 | ST-GNN, 神经符号推理 |
| **协同决策** | - | ⚪ 使用 | ✅ 主导 | MAPPO, MARL |

### 3.3 物理架构视图 (Physical Architecture View)

```mermaid
graph TB
    subgraph "边缘节点 (Edge Nodes)"
        Edge1[变电站1<br/>数据采集器]
        Edge2[变电站2<br/>数据采集器]
        Edge3[配电站<br/>数据采集器]
    end

    subgraph "中心云平台 (Central Cloud)"
        subgraph "K8s集群 - 业务服务"
            GMCP_NS[GMCP Namespace<br/>8个微服务]
            ISDP_NS[ISDP Namespace<br/>8个微服务]
            FCDS_NS[FCDS Namespace<br/>7个微服务]
        end

        subgraph "K8s集群 - 共享服务"
            Kafka[Kafka集群<br/>3节点]
            Redis[Redis集群<br/>主从复制]
            Neo4j[Neo4j集群<br/>因果集群]
            Milvus[Milvus集群<br/>2.4+]
            Postgres[PostgreSQL<br/>主从HA]
            TimescaleDB[TimescaleDB<br/>时序存储]
        end

        subgraph "GPU节点池 (GPU Node Pool)"
            GPU1[GPU节点1<br/>LLM推理]
            GPU2[GPU节点2<br/>GNN推理]
            GPU3[GPU节点3<br/>多模态推理]
        end

        subgraph "存储层 (Storage)"
            MinIO[MinIO对象存储<br/>图纸/文件]
            PVC[持久卷<br/>数据库存储]
        end
    end

    Edge1 -->|MQTT/IEC104| Kafka
    Edge2 -->|MQTT/IEC104| Kafka
    Edge3 -->|MQTT/IEC104| Kafka

    GMCP_NS --> Kafka
    GMCP_NS --> Neo4j
    GMCP_NS --> MinIO
    GMCP_NS --> GPU2

    ISDP_NS --> Kafka
    ISDP_NS --> Milvus
    ISDP_NS --> Redis
    ISDP_NS --> GPU1

    FCDS_NS --> Kafka
    FCDS_NS --> TimescaleDB
    FCDS_NS --> GPU2

    Kafka --> PVC
    Neo4j --> PVC
    Postgres --> PVC
    TimescaleDB --> PVC
```

---

## 4. 核心子系统架构 (Core Subsystem Architecture)

### 4.1 GMCP - 电网多模态认知平台

#### 4.1.1 功能架构

```mermaid
graph TB
    subgraph "GMCP 功能架构"
        subgraph "数据接入层 (Data Ingestion Layer)"
            Adapter1[IEC 104适配器]
            Adapter2[IEC 61850适配器]
            Adapter3[CDC同步器]
            Adapter4[文件解析器]
        end

        subgraph "特征提取层 (Feature Extraction Layer)"
            TS[时序编码器<br/>Temporal Transformer]
            Vision[视觉编码器<br/>YOLOv8 + ViT]
            NLP[文本编码器<br/>BERT + UIE]
            Topo[拓扑编码器<br/>GAT]
        end

        subgraph "融合对齐层 (Fusion & Alignment Layer)"
            Proj[跨模态投影]
            Contrast[对比学习对齐]
            Attention[注意力融合]
            Unified[统一表征空间]
        end

        subgraph "认知推理层 (Cognitive Reasoning Layer)"
            TopoRec[拓扑识别引擎]
            AnomalyDet[异动检测引擎]
            Consistency[图实校验引擎]
        end

        subgraph "知识管理层 (Knowledge Management Layer)"
            KG[设备知识图谱]
            Version[拓扑版本库]
            Case[异常案例库]
            Twin[数字孪生同步]
        end
    end

    Adapter1 --> TS
    Adapter2 --> TS
    Adapter3 --> NLP
    Adapter4 --> Vision

    TS --> Proj
    Vision --> Proj
    NLP --> Proj

    Proj --> Attention
    Contrast --> Attention
    Attention --> Unified

    Unified --> TopoRec
    Unified --> AnomalyDet
    TopoRec --> Consistency

    TopoRec --> KG
    TopoRec --> Version
    AnomalyDet --> Case
    Consistency --> Twin
```

#### 4.1.2 服务组成

| 服务名称 | 服务标识 | 端口 | 核心功能 | 关键技术 |
|---------|---------|------|---------|---------|
| 数据接入服务 | gmcp-data-ingestion | 8001 | 多源数据采集、协议适配、数据清洗 | Kafka Connect, IEC 61850, CDC |
| 时序分析服务 | gmcp-time-series | 8002 | SCADA/PMU时序编码、特征提取 | Temporal Transformer, PyTorch |
| 视觉识别服务 | gmcp-vision | 8003 | 图纸解析、设备识别、OCR | YOLOv8, ViT, PaddleOCR |
| 文本理解服务 | gmcp-nlp | 8004 | 台账解析、实体抽取、关系识别 | BERT, BGE-M3, UIE |
| 拓扑建模服务 | gmcp-topology | 8005 | 电网图构建、链路预测、拓扑识别 | PyTorch Geometric, GAT |
| 图实校验服务 | gmcp-consistency | 8006 | 多源比对、一致性诊断、异常定位 | 神经符号融合, Drools |
| 知识图谱服务 | gmcp-knowledge | 8007 | 设备图谱构建、知识推理、关系查询 | Neo4j, SPARQL, RDF |
| 数字孪生服务 | gmcp-digital-twin | 8008 | 三维可视化、状态同步、仿真推演 | Three.js, WebGL |

#### 4.1.3 数据流设计

```mermaid
sequenceDiagram
    participant SCADA as SCADA/PMU
    participant Ingestion as 数据接入服务
    participant Kafka as Kafka
    participant TimeSeries as 时序分析服务
    participant Vision as 视觉识别服务
    participant NLP as 文本理解服务
    participant Topology as 拓扑建模服务
    participant Consistency as 图实校验服务
    participant Knowledge as 知识图谱服务

    SCADA->>Ingestion: 实时量测数据 (IEC 104)
    Ingestion->>Kafka: gmcp.data.scada_raw
    Kafka->>TimeSeries: 消费原始数据
    TimeSeries->>TimeSeries: Transformer编码
    TimeSeries->>Kafka: gmcp.feature.time_series

    Note over Vision: 图纸解析
    Vision->>Vision: YOLOv8设备检测
    Vision->>Kafka: gmcp.feature.vision

    Note over NLP: 台账分析
    NLP->>NLP: BERT实体识别
    NLP->>Kafka: gmcp.feature.text

    Kafka->>Topology: 消费多模态特征
    Topology->>Topology: GAT融合推理
    Topology->>Kafka: gmcp.topology.updates

    Kafka->>Consistency: 拓扑变更事件
    Consistency->>Consistency: 图实校验
    Consistency->>Kafka: gmcp.consistency.anomalies

    Topology->>Knowledge: 更新知识图谱
    Knowledge->>Knowledge: Neo4j存储
```

#### 4.1.4 关键设计决策

**决策1: 多模态融合策略**

- **问题**: 时序数据（毫秒级）、图纸数据（月级）、台账数据（事件驱动）时间粒度差异巨大
- **方案**: 采用事件驱动同步策略
  - 锚点事件: 检修计划变更、拓扑变更通知、告警事件
  - 非事件期: 使用缓存数据，维护版本时间线
- **理由**: 避免强制同步带来的性能损耗，通过事件触发局部校验

**决策2: 数据一致性模型**

- **问题**: 强一致性会严重影响系统性能
- **方案**: 最终一致性 + 分级校验
  - 实时增量: 分钟级，仅检查变更影响区域
  - 定期校验: 小时级，检查关键节点
  - 全量校验: 天级，全网一致性托底
- **理由**: 平衡性能与一致性，容忍短暂不一致，通过定期修正保证最终一致

**决策3: GNN拓扑识别**

- **问题**: 传统规则方法难以处理复杂拓扑变化
- **方案**: 采用GAT（Graph Attention Network）
  - 节点特征: 设备类型、量测值、历史状态
  - 边特征: 连接类型、阻抗参数
  - 注意力机制: 自适应学习重要连接
- **理由**: GNN能够学习拓扑模式，泛化能力强，适应动态变化

### 4.2 ISDP - 智能调度决策平台

#### 4.2.1 功能架构

```mermaid
graph TB
    subgraph "ISDP 功能架构"
        subgraph "意图理解层 (Intent Understanding)"
            NLU[自然语言理解]
            Parser[指令解析]
            Intent[意图分类]
            Slot[槽位填充]
        end

        subgraph "知识增强层 (Knowledge Enhancement)"
            Proc[规程知识库]
            EqGraph[设备图谱]
            CaseVec[案例向量库]
            RAG[RAG检索]
        end

        subgraph "智能编排层 (Intelligent Orchestration)"
            Plan[方式规划Agent]
            Maint[检修协调Agent]
            Renew[新能源Agent]
            Safety[安全校核Agent]
        end

        subgraph "风险校核层 (Risk Verification)"
            PowerFlow[潮流校核]
            N1[N-1/N-2校核]
            Protection[保护配合校核]
            Stability[稳定性校核]
        end

        subgraph "票据生成层 (Ticket Generation)"
            Template[操作票模板库]
            LLMGen[LLM语义生成]
            Valid[多维安全校核]
            Format[格式标准化]
        end

        subgraph "自主巡航层 (Autopilot)"
            StateAgent[状态感知Agent]
            ExecAgent[执行监护Agent]
            RiskAgent[风险预警Agent]
            EmergAgent[应急协同Agent]
        end
    end

    NLU --> Parser
    Parser --> Intent
    Intent --> Slot

    Slot --> RAG
    RAG --> Proc
    RAG --> EqGraph
    RAG --> CaseVec

    RAG --> Plan
    RAG --> Maint
    RAG --> Renew

    Plan --> Safety
    Maint --> Safety
    Renew --> Safety

    Safety --> PowerFlow
    Safety --> N1
    Safety --> Protection
    Safety --> Stability

    Safety --> LLMGen
    LLMGen --> Template
    LLMGen --> Valid
    Valid --> Format

    Format --> StateAgent
    StateAgent --> ExecAgent
    ExecAgent --> RiskAgent
    RiskAgent --> EmergAgent
```

#### 4.2.2 服务组成

| 服务名称 | 服务标识 | 端口 | 核心功能 | 关键技术 |
|---------|---------|------|---------|---------|
| 调度大模型服务 | isdp-llm-engine | 8101 | 指令理解、计划生成、票据生成 | Qwen2.5-72B, vLLM |
| 知识检索服务 | isdp-retrieval | 8102 | RAG检索、规程查询、案例匹配 | Milvus, BGE-M3 |
| 计划编排服务 | isdp-scheduling | 8103 | 运行方式规划、检修协调 | LangGraph, OR-Tools |
| 风险校核服务 | isdp-risk-check | 8104 | 潮流计算、N-1校核、稳定校核 | PandaPower, PSS/E |
| 票据生成服务 | isdp-ticket-gen | 8105 | 操作票生成、格式校验 | LLM + 模板引擎 |
| 任务图谱服务 | isdp-task-graph | 8106 | 任务建模、执行调度 | 状态机, DAG |
| 自主巡航服务 | isdp-autopilot | 8107 | 执行监护、风险预警 | Multi-Agent RL |
| 人机协同服务 | isdp-human-ai | 8112 | 授权管理、交互界面 | WebSocket, React |

#### 4.2.3 Multi-Agent协同流程

```mermaid
graph TB
    Input[调度员意图输入] --> IntentAgent[意图解析Agent]
    IntentAgent --> |任务类型识别| Coordinator[协调者Agent]

    Coordinator --> |运行方式| PlanAgent[方式规划Agent]
    Coordinator --> |检修申请| MaintAgent[检修协调Agent]
    Coordinator --> |新能源调度| RenewAgent[新能源Agent]

    PlanAgent --> |方案1| SafetyAgent[安全校核Agent]
    MaintAgent --> |方案2| SafetyAgent
    RenewAgent --> |方案3| SafetyAgent

    SafetyAgent --> |潮流校核| PowerFlow[PandaPower]
    SafetyAgent --> |N-1分析| N1Check[N-1引擎]
    SafetyAgent --> |稳定校核| Stability[稳定分析]

    PowerFlow --> |通过| TicketAgent[票据生成Agent]
    N1Check --> |通过| TicketAgent
    Stability --> |通过| TicketAgent

    TicketAgent --> |操作票| AutopilotAgents[自主巡航Agent群]
    AutopilotAgents --> StateMonitor[状态监控Agent]
    AutopilotAgents --> ExecMonitor[执行监护Agent]
    AutopilotAgents --> RiskAlert[风险预警Agent]

    StateMonitor --> Output[执行结果]
    ExecMonitor --> Output
    RiskAlert --> Output
```

#### 4.2.4 关键设计决策

**决策1: LangGraph Multi-Agent架构**

- **问题**: 调度任务复杂，涉及多领域知识（方式、检修、新能源、安全）
- **方案**: 采用LangGraph状态图实现Multi-Agent协同
  - 协调者Agent负责任务分解与结果汇总
  - 领域Agent各司其职（方式、检修、新能源）
  - 安全校核Agent统一把关
- **理由**: 模块化设计，易于扩展新Agent，支持复杂决策流程

**决策2: RAG知识增强**

- **问题**: LLM缺乏电网领域知识，易产生幻觉
- **方案**: 构建电网专用知识库 + RAG检索
  - 规程库: 调度规程、安全规程
  - 案例库: 历史调度案例
  - 设备图谱: 设备属性与关系
- **理由**: 结合LLM生成能力与领域知识，提升决策准确性

**决策3: vLLM推理优化**

- **问题**: Qwen2.5-72B推理延迟高（秒级），难以满足实时性要求
- **方案**: 采用vLLM推理引擎
  - PagedAttention: 优化KV Cache管理
  - Continuous Batching: 提升吞吐量
  - FP16量化: 降低显存占用
- **理由**: vLLM可将推理延迟降低至百毫秒级，满足实时调度需求

### 4.3 FCDS - 故障协同处置系统

#### 4.3.1 功能架构

```mermaid
graph TB
    subgraph "FCDS 功能架构"
        subgraph "告警汇聚层 (Alarm Fusion)"
            Protect[保护动作]
            Switch[开关变位]
            SCADAAlarm[SCADA突变]
            Wave[故障录波]
            Ticket[客服工单]
        end

        subgraph "态势感知层 (Situation Awareness)"
            STGNN[ST-GNN模型]
            Temporal[时间维度建模]
            Spatial[空间维度建模]
        end

        subgraph "智能诊断层 (Intelligent Diagnosis)"
            Neural[神经网络诊断]
            Symbolic[符号规则推理]
            Fusion[神经符号融合]
        end

        subgraph "协同决策层 (Collaborative Decision)"
            Isolate[隔离Agent]
            Restore[恢复Agent]
            Transfer[转供Agent]
            MARL[MARL协同优化]
        end

        subgraph "方案输出层 (Solution Output)"
            MultiPlan[多方案生成]
            Evaluation[多维评估]
            Ranking[排序推荐]
            Explain[LLM可解释说明]
        end

        subgraph "执行监控层 (Execution Monitoring)"
            Confirm[人机协同确认]
            Track[执行跟踪]
            Adjust[动态调整]
            Review[事后复盘]
        end
    end

    Protect --> STGNN
    Switch --> STGNN
    SCADAAlarm --> STGNN
    Wave --> STGNN
    Ticket --> STGNN

    STGNN --> Temporal
    STGNN --> Spatial
    Temporal --> Neural
    Spatial --> Neural

    Neural --> Fusion
    Symbolic --> Fusion

    Fusion --> Isolate
    Fusion --> Restore
    Fusion --> Transfer

    Isolate --> MARL
    Restore --> MARL
    Transfer --> MARL

    MARL --> MultiPlan
    MultiPlan --> Evaluation
    Evaluation --> Ranking
    Ranking --> Explain

    Explain --> Confirm
    Confirm --> Track
    Track --> Adjust
    Adjust --> Review
```

#### 4.3.2 服务组成

| 服务名称 | 服务标识 | 端口 | 核心功能 | 关键技术 |
|---------|---------|------|---------|---------|
| 告警汇聚服务 | fcds-alarm-fusion | 8201 | 多源告警接入、关联、去重 | Kafka, Flink CEP |
| 态势感知服务 | fcds-situation | 8202 | 故障定位、影响评估 | ST-GNN, PyTorch |
| 故障诊断服务 | fcds-diagnosis | 8203 | 故障类型判别、因果推理 | 神经符号融合 |
| 处置决策服务 | fcds-decision | 8204 | 多方案生成、协同优化 | MAPPO, 数字孪生 |
| 方案评估服务 | fcds-evaluation | 8205 | 安全校核、效果评估 | 潮流计算 |
| 方案解释服务 | fcds-explanation | 8113 | 自然语言解释 | LLM, 决策链追踪 |
| 执行监控服务 | fcds-execution | 8114 | 处置跟踪、动态调整 | 状态机, WebSocket |

#### 4.3.3 故障处置流程

```mermaid
sequenceDiagram
    participant Alarm as 告警源
    participant Fusion as 告警汇聚服务
    participant Situation as 态势感知服务
    participant Diagnosis as 故障诊断服务
    participant Decision as 处置决策服务
    participant Evaluation as 方案评估服务
    participant Explanation as 方案解释服务
    participant Human as 调度员
    participant Execution as 执行监控服务

    Alarm->>Fusion: 多源告警事件
    Fusion->>Fusion: Flink CEP关联分析
    Fusion->>Situation: 融合告警事件

    Situation->>Situation: ST-GNN故障定位
    Situation->>Diagnosis: 故障区段+影响范围

    Diagnosis->>Diagnosis: 神经网络初步诊断
    Diagnosis->>Diagnosis: 符号规则验证
    Diagnosis->>Decision: 故障类型+因果链

    Decision->>Decision: MAPPO生成多方案
    Decision->>Decision: 数字孪生快速仿真
    Decision->>Evaluation: 候选方案列表

    Evaluation->>Evaluation: 潮流校核
    Evaluation->>Evaluation: 安全评估
    Evaluation->>Explanation: 评估结果+排序

    Explanation->>Explanation: LLM生成解释
    Explanation->>Human: Top3方案+可解释说明

    Human->>Execution: 确认执行方案2
    Execution->>Execution: 监控执行进度
    Execution->>Execution: 动态调整（如需要）
    Execution->>Human: 执行完成反馈
```

#### 4.3.4 关键设计决策

**决策1: ST-GNN故障定位**

- **问题**: 传统告警关联依赖规则，难以处理复杂故障
- **方案**: 采用时空图神经网络（ST-GNN）
  - 空间维度: 电网拓扑传播建模（GAT）
  - 时间维度: 告警序列建模（Temporal Attention）
  - 融合推理: 时空联合注意力机制
- **理由**: ST-GNN能够同时建模拓扑关系与时序演化，提升定位准确性

**决策2: 神经符号融合诊断**

- **问题**: 纯神经网络缺乏可解释性，纯规则系统覆盖不全
- **方案**: 神经符号融合
  - 神经网络: 学习复杂故障模式，处理未知场景
  - 符号规则: 编码专家知识，保证逻辑一致性
  - 融合引擎: 神经网络提名 + 规则验证 + 冲突协调
- **理由**: 结合两者优势，既有学习能力又有可解释性

**决策3: MARL协同决策**

- **问题**: 故障处置涉及多目标优化（隔离、恢复、转供）
- **方案**: 采用MAPPO（Multi-Agent PPO）
  - Agent设计: 隔离Agent、恢复Agent、转供Agent
  - 奖励函数: 失电量最小化 + 操作步骤最少 + 安全约束满足
  - 协同训练: 中心化训练 + 去中心化执行
- **理由**: MARL支持多Agent并行决策，能够探索协同策略空间

---

## 5. 技术架构与实现 (Technical Architecture)

### 5.1 AI模型技术栈

#### 5.1.1 大语言模型 (LLM)

```mermaid
graph LR
    subgraph "LLM技术栈"
        Base[Qwen2.5-72B<br/>基座模型]
        Fine[LLaMA-Factory<br/>微调框架]
        Infer[vLLM<br/>推理引擎]
        Serve[Triton<br/>模型服务]
    end

    Base --> Fine
    Fine --> Infer
    Infer --> Serve

    subgraph "应用场景"
        A1[调度指令理解]
        A2[计划方案生成]
        A3[操作票生成]
        A4[故障方案解释]
    end

    Serve --> A1
    Serve --> A2
    Serve --> A3
    Serve --> A4
```

**技术选型说明**:

| 组件 | 选型 | 理由 |
|------|------|------|
| 基座模型 | Qwen2.5-72B | 中文能力强，指令遵循好，支持长上下文（32K） |
| 微调框架 | LLaMA-Factory | 支持LoRA/QLoRA，易用性好，社区活跃 |
| 推理引擎 | vLLM | PagedAttention优化，高吞吐低延迟 |
| 模型服务 | Triton Inference Server | 统一推理接口，支持多框架模型 |

**性能指标**:

- 推理延迟: P95 < 200ms（批处理），< 500ms（流式生成）
- 吞吐量: > 100 tokens/s/GPU
- 显存占用: < 48GB（FP16量化）

#### 5.1.2 图神经网络 (GNN)

```mermaid
graph TB
    subgraph "GNN技术栈"
        PyG[PyTorch Geometric<br/>图神经网络框架]

        subgraph "模型库"
            GAT[GAT<br/>图注意力网络]
            GraphSAGE[GraphSAGE<br/>图采样聚合]
            STGNN[ST-GNN<br/>时空图网络]
            SEAL[SEAL<br/>链路预测]
        end
    end

    PyG --> GAT
    PyG --> GraphSAGE
    PyG --> STGNN
    PyG --> SEAL

    subgraph "应用场景"
        B1[拓扑识别]
        B2[链路预测]
        B3[故障定位]
        B4[影响评估]
    end

    GAT --> B1
    SEAL --> B2
    STGNN --> B3
    GraphSAGE --> B4
```

**模型设计**:

| 任务 | 模型 | 架构 | 输入 | 输出 |
|------|------|------|------|------|
| 拓扑识别 | GAT | 3层，128维，4头注意力 | 节点特征（设备类型、量测） + 边索引 | 节点分类（设备类型） |
| 链路预测 | SEAL | GNN + MLP | 子图特征 | 边存在概率 |
| 故障定位 | ST-GNN | 时空注意力 | 时序图快照 | 故障节点概率 |

#### 5.1.3 多模态融合

```mermaid
graph TB
    subgraph "多模态技术栈"
        subgraph "视觉编码"
            YOLO[YOLOv8<br/>目标检测]
            ViT[ViT<br/>视觉Transformer]
            OCR[PaddleOCR<br/>文字识别]
        end

        subgraph "时序编码"
            TT[Temporal Transformer<br/>时序编码器]
        end

        subgraph "文本编码"
            BERT[BERT<br/>文本编码器]
            UIE[UIE<br/>信息抽取]
        end

        subgraph "融合模块"
            Proj[跨模态投影]
            Align[对比学习对齐]
            Fuse[多头注意力融合]
        end
    end

    YOLO --> Proj
    ViT --> Proj
    TT --> Proj
    BERT --> Proj

    Proj --> Align
    Align --> Fuse
    Fuse --> Output[统一表征]
```

**融合策略**:

1. **早期融合**: 特征级拼接（时序+拓扑）
2. **中期融合**: 跨模态注意力（视觉+文本）
3. **晚期融合**: 决策级融合（多模态投票）

### 5.2 工程化技术栈

#### 5.2.1 服务框架

```python
# 统一服务框架示例
from fastapi import FastAPI
from shared.utils.logging import setup_logging
from shared.utils.metrics import PrometheusMiddleware
from shared.llm.provider import LLMProviderFactory

app = FastAPI(title="ISDP LLM Engine")

# 日志配置
setup_logging(service_name="isdp-llm-engine")

# 监控中间件
app.add_middleware(PrometheusMiddleware)

# LLM Provider初始化
llm = LLMProviderFactory.create("vllm", model="Qwen2.5-72B")

@app.post("/v1/generate")
async def generate(request: GenerateRequest):
    response = await llm.generate(
        messages=request.messages,
        max_tokens=request.max_tokens
    )
    return response
```

**技术选型**:

| 层次 | 技术 | 理由 |
|------|------|------|
| Web框架 | FastAPI | 高性能、异步支持、自动OpenAPI文档 |
| RPC框架 | gRPC | 高效二进制传输、强类型、跨语言 |
| 消息队列 | Kafka | 高吞吐、持久化、分布式 |
| 流处理 | Flink | 低延迟CEP、精确一次语义 |

#### 5.2.2 数据存储

```mermaid
graph TB
    subgraph "数据存储层"
        subgraph "关系型数据库"
            PG[PostgreSQL<br/>主数据库]
            TS[TimescaleDB<br/>时序数据]
        end

        subgraph "NoSQL数据库"
            Neo4j[Neo4j<br/>知识图谱]
            Redis[Redis<br/>缓存]
        end

        subgraph "向量数据库"
            Milvus[Milvus<br/>向量检索]
        end

        subgraph "对象存储"
            MinIO[MinIO<br/>文件存储]
        end
    end

    subgraph "数据类型映射"
        A[设备台账] --> PG
        B[时序量测] --> TS
        C[拓扑关系] --> Neo4j
        D[热点数据] --> Redis
        E[知识向量] --> Milvus
        F[图纸文件] --> MinIO
    end
```

**存储选型**:

| 数据类型 | 存储 | 容量规划 | 备份策略 |
|---------|------|---------|---------|
| 设备台账 | PostgreSQL | 1TB | 日备份 + 归档 |
| 时序量测 | TimescaleDB | 10TB（1年） | 压缩 + 分区 |
| 知识图谱 | Neo4j | 500GB | 因果集群复制 |
| 向量索引 | Milvus | 2TB | 快照备份 |
| 图纸文件 | MinIO | 5TB | 纠删码 + 异地容灾 |

#### 5.2.3 监控与可观测性

```mermaid
graph TB
    subgraph "可观测性架构"
        subgraph "指标采集 (Metrics)"
            Prom[Prometheus]
            Node[Node Exporter]
            GPU[DCGM Exporter]
        end

        subgraph "日志聚合 (Logging)"
            Fluent[Fluentd]
            Loki[Loki]
        end

        subgraph "链路追踪 (Tracing)"
            Jaeger[Jaeger]
            OTEL[OpenTelemetry]
        end

        subgraph "可视化 (Visualization)"
            Grafana[Grafana]
        end
    end

    Node --> Prom
    GPU --> Prom
    Prom --> Grafana

    Fluent --> Loki
    Loki --> Grafana

    OTEL --> Jaeger
    Jaeger --> Grafana
```

**监控指标**:

| 维度 | 指标 | 阈值 |
|------|------|------|
| 服务健康 | 健康检查成功率 | > 99.9% |
| 性能 | API响应时间P95 | < 500ms |
| 资源 | GPU利用率 | 60%-80% |
| 业务 | 拓扑识别准确率 | > 95% |
| 业务 | 故障定位准确率 | > 90% |

### 5.3 共享模块架构

#### 5.3.1 LLM Provider统一接口

```python
# shared/llm/provider.py

from abc import ABC, abstractmethod
from typing import List, AsyncIterator

class LLMProvider(ABC):
    """统一LLM Provider接口"""

    @abstractmethod
    async def generate(
        self,
        messages: List[Message],
        max_tokens: int = 1024,
        temperature: float = 0.7,
        stream: bool = False
    ) -> Union[Response, AsyncIterator[Response]]:
        """生成响应"""
        pass

class VLLMProvider(LLMProvider):
    """vLLM本地推理"""

    def __init__(self, model: str, base_url: str):
        self.model = model
        self.base_url = base_url

    async def generate(self, ...):
        # vLLM推理实现
        pass

class APIProvider(LLMProvider):
    """OpenAI/Anthropic API"""

    async def generate(self, ...):
        # API调用实现
        pass
```

**支持的Provider**:

- **vLLMProvider**: 本地部署的vLLM推理引擎
- **OpenAIProvider**: OpenAI API（GPT-4等）
- **AnthropicProvider**: Anthropic API（Claude等）
- **AzureProvider**: Azure OpenAI Service

#### 5.3.2 Agent框架

Grid AutoPilot 采用基于 **LangGraph** 的现代化 Agent 架构，支持复杂的多阶段工作流、Human-in-the-Loop 交互和状态持久化。

```mermaid
graph TB
    subgraph "Agent 框架架构"
        subgraph "核心层 (Core Layer)"
            State[BaseState<br/>状态定义]
            Nodes[Node 基类<br/>BaseNode, LLMNode, ToolNode]
            Reducers[Reducers<br/>状态合并函数]
        end

        subgraph "图构建层 (Graph Builder)"
            PMB[PhaseMachineBuilder<br/>阶段状态机构建器]
            Helpers[辅助函数<br/>条件函数, 验证函数]
        end

        subgraph "工具层 (Tools Layer)"
            ToolBase[Tool 基类<br/>工具定义]
            Converters[工具转换器<br/>LangChain 兼容]
            Registry[ToolRegistry<br/>工具注册]
        end

        subgraph "持久化层 (Persistence)"
            Checkpointer[PostgreSQL Checkpointer<br/>状态持久化]
        end

        subgraph "兼容层 (Compatibility)"
            Compat[向后兼容适配器<br/>LangGraphAgentAdapter]
        end
    end

    State --> PMB
    Nodes --> PMB
    Reducers --> State
    PMB --> Checkpointer
    ToolBase --> Converters
    Converters --> Nodes
    Compat --> PMB
```

##### 核心组件

**1. 状态管理 (State Management)**

```python
# LangGraph 兼容的 TypedDict 状态
from typing_extensions import TypedDict
from typing import Annotated
from langgraph.graph.message import add_messages

class DiagnosisState(TypedDict, total=False):
    # 基础字段
    id: str
    messages: Annotated[list[AnyMessage], add_messages]
    status: AgentStatus
    iteration: int
    max_iterations: int
    errors: Annotated[list[str], add_errors]

    # 业务字段
    phase: DiagnosisPhase
    incident_id: str
    alarms: list[dict]
    diagnosis_result: Optional[dict]
```

**关键特性**:
- 使用 `TypedDict` 定义类型安全的状态
- `Annotated` + reducer 函数实现状态合并逻辑
- 支持嵌套状态和复杂数据结构

**2. 节点系统 (Node System)**

```python
# BaseNode: 所有节点的基类
class BaseNode(ABC, Generic[StateT]):
    def __init__(self, name: str, description: str = ""):
        self.name = name
        self.description = description

    @abstractmethod
    async def __call__(self, state: StateT) -> dict[str, Any]:
        """执行节点逻辑"""
        pass

# LLMNode: LLM 调用节点
class LLMNode(BaseNode[StateT]):
    def __init__(
        self,
        name: str,
        llm: BaseChatModel,
        system_prompt: Optional[str] = None,
        tools: Optional[list[BaseTool]] = None,
    ):
        super().__init__(name)
        self.llm = llm
        self.tools = tools
        if self.tools:
            self.llm = self.llm.bind_tools(self.tools)

    async def __call__(self, state: StateT) -> dict[str, Any]:
        messages = self._build_messages(state)
        response = await self.llm.ainvoke(messages)
        return self._process_response(state, response)
```

**节点类型**:
- **BaseNode**: 通用节点基类
- **LLMNode**: LLM 推理节点（支持工具调用）
- **ToolNode**: 工具执行节点
- **PhaseNode**: 阶段节点（用于多阶段工作流）

**3. 阶段状态机构建器 (Phase Machine Builder)**

```python
# 声明式构建复杂工作流
builder = PhaseMachineBuilder(DiagnosisState, DiagnosisPhase)

# 设置入口阶段
builder.set_entry_phase(DiagnosisPhase.INITIALIZATION)

# 添加线性转换的阶段
builder.add_phase(
    DiagnosisPhase.ALARM_ANALYSIS,
    alarm_analysis_node,
    next_phase=DiagnosisPhase.EVENT_CORRELATION
)

# 添加条件分支的阶段
builder.add_phase(
    DiagnosisPhase.RISK_ASSESSMENT,
    risk_assessment_node,
    conditional=lambda s: (
        DiagnosisPhase.APPROVAL if s.get("risk_level") == "high"
        else DiagnosisPhase.PLAN_GENERATION
    )
)

# 添加循环（带最大迭代限制）
builder.add_loop(
    from_phase=DiagnosisPhase.VALIDATION,
    to_phase=DiagnosisPhase.PLAN_GENERATION,
    condition=lambda s: s.get("validation_retry_count", 0) < 3,
    max_iterations=3
)

# 添加 Human-in-the-Loop 中断点
builder.add_interrupt(DiagnosisPhase.APPROVAL)

# 添加终止阶段
builder.add_terminal_phase(DiagnosisPhase.COMPLETED, completed_node)
builder.add_terminal_phase(DiagnosisPhase.FAILED, failed_node)

# 构建并编译图
graph = builder.build(checkpointer=checkpointer)
```

**构建器特性**:
- **声明式 API**: 易读易维护
- **自动边生成**: 根据配置自动创建状态转换
- **条件路由**: 支持动态决策
- **循环控制**: 内置重试逻辑
- **中断支持**: Human-in-the-Loop 集成

**4. 工具系统 (Tools)**

```python
# 定义 LangChain 工具
from langchain_core.tools import tool

@tool
async def analyze_alarms(
    alarm_ids: list[str],
    time_window_minutes: int = 5,
) -> dict[str, Any]:
    """分析告警模式和序列"""
    # 工具实现
    return {"patterns": [...], "sequence": [...]}

# 使用工具
DIAGNOSIS_TOOLS = [
    analyze_alarms,
    correlate_events,
    query_fault_topology,
]

# 在 LLMNode 中绑定工具
llm_node = LLMNode(
    name="diagnosis_llm",
    llm=llm,
    tools=DIAGNOSIS_TOOLS
)
```

**工具转换器**:
- `convert_legacy_tool()`: 将自定义工具转换为 LangChain BaseTool
- `langchain_tool` 装饰器: 快速创建 LangChain 兼容工具
- `DualTool`: 同时支持两种工具接口

**5. 状态持久化 (Checkpointing)**

```python
from shared.agent.memory import GridPostgresCheckpointer

# 创建 checkpointer
checkpointer = GridPostgresCheckpointer(
    config=CheckpointerConfig(
        host="localhost",
        database="grid_autopilot",
        user="admin",
        password="secret",
    )
)

# 使用 checkpointer
with checkpointer as cp:
    graph = builder.build(checkpointer=cp.saver)

    # 运行图（状态自动持久化）
    result = await graph.ainvoke(
        initial_state,
        config={"configurable": {"thread_id": "diag-001"}}
    )

    # 恢复执行（从中断点继续）
    result = await graph.ainvoke(
        Command(resume=approval_decision),
        config={"configurable": {"thread_id": "diag-001"}}
    )
```

**持久化特性**:
- PostgreSQL 后端存储
- 支持状态恢复和回放
- Human-in-the-Loop 必需
- 自动表创建和迁移

##### 已迁移的 Agent

**1. DiagnosisAgent (故障诊断)**
- **流程**: 初始化 → 告警分析 → 事件关联 → 拓扑分析 → 根因识别 → 影响评估 → 报告生成
- **特点**: 线性流程，LLM 集成根因识别
- **位置**: `services/isdp/autopilot/agents/diagnosis_agent_v2.py`

**2. DecisionAgent (决策支持)**
- **流程**: 初始化 → 上下文收集 → 选项生成 → 选项评估 → 风险分析 → 推荐 → 解释生成
- **特点**: 条件分支（风险级别），LLM 集成选项生成和解释
- **位置**: `services/isdp/autopilot/agents/decision_agent_v2.py`

**3. SchedulingAgent (调度规划)**
- **流程**: 初始化 → 信息收集 → 约束检查 → 风险评估 → (人工审批) → 计划生成 → 优化 → 验证
- **特点**: 复杂流程，Human-in-the-Loop，验证失败重试
- **位置**: `services/isdp/autopilot/agents/scheduling_agent_v2.py`

##### 向后兼容

**LangGraphAgentAdapter** 提供向后兼容层:

```python
from shared.agent.compat import LangGraphAgentAdapter

# 将 LangGraph 图包装为旧 API
graph = create_diagnosis_graph(llm_provider)
adapter = LangGraphAgentAdapter(
    graph=graph,
    name="diagnoser",
    state_class=DiagnosisState
)

# 使用旧 API
result = await adapter.run(
    incident_id="INC-001",
    alarms=[...]
)
```

##### 架构优势

| 维度 | 旧框架 (V1) | 新框架 (LangGraph V2) |
|------|------------|---------------------|
| **代码量** | ~3500行 | ~1000行 (核心) |
| **状态管理** | Pydantic BaseModel | TypedDict + Reducers |
| **工作流定义** | 手动编码 | 声明式 Builder |
| **LLM 集成** | 手动调用 | LLMNode 自动化 |
| **Human-in-the-Loop** | 不支持 | 原生支持 (interrupt) |
| **状态持久化** | 需自行实现 | PostgreSQL Checkpointer |
| **重试逻辑** | 手动编码 | Builder 内置循环 |
| **可视化** | 无 | LangGraph Studio 支持 |
| **生态系统** | 独立实现 | LangChain 生态集成 |

##### 使用示例

```python
# 完整的 Diagnosis Agent 使用示例
from shared.llm import create_provider, get_llm_config
from services.isdp.autopilot.agents.diagnosis_agent_v2 import (
    create_diagnosis_graph,
    create_initial_diagnosis_state,
    AlarmInfo
)

# 创建 LLM provider
llm = create_provider(get_llm_config())

# 创建 checkpointer (可选，用于持久化)
from langgraph.checkpoint.memory import MemorySaver
checkpointer = MemorySaver()

# 创建图
graph = create_diagnosis_graph(
    llm_provider=llm,
    checkpointer=checkpointer
)

# 创建初始状态
initial_state = create_initial_diagnosis_state(
    incident_id="INC-001",
    alarms=[
        {"id": "A1", "equipment_id": "T1", "alarm_type": "overcurrent",
         "severity": "critical", "message": "Overcurrent detected"},
        {"id": "A2", "equipment_id": "T1", "alarm_type": "overvoltage",
         "severity": "major", "message": "Voltage exceeds limit"}
    ]
)

# 运行诊断
config = {"configurable": {"thread_id": "diagnosis-001"}}
result = await graph.ainvoke(initial_state, config)

# 提取结果
diagnosis = result.get("diagnosis_result")
print(f"根因: {diagnosis['root_cause']}")
print(f"置信度: {diagnosis['confidence']}")
print(f"受影响设备: {diagnosis['affected_equipment']}")
print(f"推荐措施: {diagnosis['recommended_actions']}")
```

详细使用指南请参考:
- [Agent 模块 README](/Users/zhengxiaodong/exps/grid-autopilot/shared/agent/README.md)
- [Agent 实例使用文档](/Users/zhengxiaodong/exps/grid-autopilot/services/isdp/autopilot/agents/README.md)

---

## 6. 数据架构与流转 (Data Architecture)

### 6.1 数据分类与治理

#### 6.1.1 数据分类

```mermaid
graph TB
    subgraph "数据分类体系"
        subgraph "实时数据 (Real-time Data)"
            RT1[SCADA遥测<br/>毫秒级]
            RT2[PMU同步相量<br/>20ms]
            RT3[告警事件<br/>实时]
        end

        subgraph "准实时数据 (Near Real-time)"
            NRT1[开关变位<br/>秒级]
            NRT2[保护动作<br/>秒级]
        end

        subgraph "批量数据 (Batch Data)"
            Batch1[图纸文件<br/>天/周]
            Batch2[台账数据<br/>天/周]
            Batch3[运维记录<br/>日]
        end

        subgraph "历史数据 (Historical Data)"
            Hist1[量测归档<br/>月/年]
            Hist2[事件归档<br/>年]
        end
    end
```

**数据分级**:

| 数据级别 | 时效性 | 完整性要求 | 存储周期 | 典型用途 |
|---------|--------|-----------|---------|---------|
| L1-实时 | < 1s | 99% | 7天（热） | 实时监控、告警 |
| L2-准实时 | 1s-1min | 99.9% | 30天（温） | 事件分析、故障诊断 |
| L3-批量 | 小时/天 | 99.99% | 永久（冷） | 拓扑建模、知识图谱 |
| L4-历史 | - | 100% | 永久（归档） | 数据挖掘、模型训练 |

#### 6.1.2 数据质量管理

```python
# shared/utils/data_quality.py

from enum import Enum

class DataQualityRule(Enum):
    """数据质量规则"""
    COMPLETENESS = "completeness"      # 完整性
    ACCURACY = "accuracy"              # 准确性
    CONSISTENCY = "consistency"        # 一致性
    TIMELINESS = "timeliness"          # 时效性
    VALIDITY = "validity"              # 有效性

class DataQualityChecker:
    """数据质量检查器"""

    def check_completeness(self, data: Dict) -> bool:
        """检查数据完整性"""
        required_fields = ["timestamp", "device_id", "value"]
        return all(field in data for field in required_fields)

    def check_accuracy(self, data: Dict) -> bool:
        """检查数据准确性（范围校验）"""
        if "voltage" in data:
            # 电压范围：0.9-1.1标幺值
            return 0.9 <= data["voltage"] <= 1.1
        return True

    def check_timeliness(self, data: Dict) -> bool:
        """检查数据时效性"""
        now = datetime.now()
        data_time = data["timestamp"]
        return (now - data_time).total_seconds() < 60  # 1分钟内
```

### 6.2 数据流架构

#### 6.2.1 Lambda架构

```mermaid
graph TB
    subgraph "数据源 (Data Sources)"
        Source1[SCADA]
        Source2[PMU]
        Source3[图纸]
        Source4[台账]
    end

    subgraph "Speed Layer (实时层)"
        Kafka[Kafka]
        Flink[Flink流处理]
        Redis[Redis缓存]
    end

    subgraph "Batch Layer (批处理层)"
        MinIO[MinIO对象存储]
        Spark[Spark批处理]
        PG[PostgreSQL]
    end

    subgraph "Serving Layer (服务层)"
        Neo4j[Neo4j图数据库]
        Milvus[Milvus向量库]
        API[服务API]
    end

    Source1 --> Kafka
    Source2 --> Kafka
    Kafka --> Flink
    Flink --> Redis
    Flink --> Neo4j

    Source3 --> MinIO
    Source4 --> MinIO
    MinIO --> Spark
    Spark --> PG
    Spark --> Neo4j

    Redis --> API
    Neo4j --> API
    Milvus --> API
```

**架构说明**:

- **Speed Layer**: 处理实时数据流（SCADA、PMU），秒级延迟
- **Batch Layer**: 处理批量数据（图纸、台账），小时/天级延迟
- **Serving Layer**: 统一数据服务接口，支持多种查询模式

#### 6.2.2 数据流转示例

**场景: 拓扑变更事件处理**

```mermaid
sequenceDiagram
    participant User as 调度员
    participant PMS as PMS系统
    participant CDC as CDC同步器
    participant Kafka as Kafka
    participant NLP as NLP服务
    participant Topology as 拓扑服务
    participant Consistency as 校验服务
    participant Knowledge as 知识图谱

    User->>PMS: 修改设备台账
    PMS->>PMS: 数据库变更
    PMS->>CDC: Binlog事件
    CDC->>Kafka: gmcp.data.ledger_changes

    Kafka->>NLP: 消费变更事件
    NLP->>NLP: 实体识别+关系抽取
    NLP->>Kafka: gmcp.feature.text

    Kafka->>Topology: 消费文本特征
    Topology->>Topology: 图结构更新
    Topology->>Kafka: gmcp.topology.updates

    Kafka->>Consistency: 拓扑变更通知
    Consistency->>Consistency: 图实校验
    Consistency->>Kafka: gmcp.consistency.anomalies (如有异常)

    Topology->>Knowledge: 更新知识图谱
    Knowledge->>Knowledge: Neo4j持久化
```

### 6.3 Kafka Topic设计

#### 6.3.1 Topic命名规范

**规范**: `{platform}.{service}.{data_type}.{version}`

示例:
- `gmcp.data.scada_raw.v1`: GMCP平台数据接入服务的SCADA原始数据
- `isdp.decision.plan_generated.v1`: ISDP平台决策服务生成的计划

#### 6.3.2 核心Topic列表

| Topic名称 | 生产者 | 消费者 | 分区数 | 保留期 | 描述 |
|----------|-------|--------|-------|-------|------|
| gmcp.data.scada_raw | data-ingestion | time-series | 16 | 7天 | SCADA原始遥测 |
| gmcp.data.pmu_raw | data-ingestion | time-series | 8 | 3天 | PMU同步相量 |
| gmcp.data.ledger_changes | data-ingestion | nlp | 4 | 30天 | 台账变更事件 |
| gmcp.feature.time_series | time-series | topology | 8 | 7天 | 时序特征向量 |
| gmcp.feature.vision | vision | topology | 4 | 30天 | 视觉特征向量 |
| gmcp.feature.text | nlp | topology | 4 | 30天 | 文本特征向量 |
| gmcp.topology.updates | topology | consistency, knowledge | 8 | 365天 | 拓扑变更事件 |
| gmcp.consistency.anomalies | consistency | knowledge, ISDP | 4 | 365天 | 一致性异常 |
| fcds.alarm.fused | alarm-fusion | situation | 8 | 90天 | 融合告警事件 |
| fcds.fault.diagnosed | diagnosis | decision | 4 | 365天 | 故障诊断结果 |

#### 6.3.3 消息格式 (Avro Schema)

```json
// gmcp.topology.updates Schema
{
  "type": "record",
  "name": "TopologyUpdate",
  "namespace": "com.gridautopilot.gmcp",
  "fields": [
    {"name": "update_id", "type": "string"},
    {"name": "timestamp", "type": "long", "logicalType": "timestamp-millis"},
    {"name": "update_type", "type": {"type": "enum", "name": "UpdateType",
      "symbols": ["NODE_ADDED", "NODE_REMOVED", "EDGE_ADDED", "EDGE_REMOVED", "PROPERTY_CHANGED"]}},
    {"name": "affected_nodes", "type": {"type": "array", "items": "string"}},
    {"name": "affected_edges", "type": {"type": "array", "items": "string"}},
    {"name": "change_details", "type": "string"},
    {"name": "source_service", "type": "string"},
    {"name": "confidence", "type": "float"}
  ]
}
```

---

## 7. 部署架构 (Deployment Architecture)

### 7.1 Kubernetes集群架构

```mermaid
graph TB
    subgraph "K8s集群 - 生产环境"
        subgraph "Ingress层"
            Ingress[Nginx Ingress Controller<br/>负载均衡 + TLS终止]
        end

        subgraph "业务服务Namespace"
            GMCP_NS[gmcp-ns<br/>8个微服务 x 3副本]
            ISDP_NS[isdp-ns<br/>8个微服务 x 3副本]
            FCDS_NS[fcds-ns<br/>7个微服务 x 3副本]
        end

        subgraph "共享服务Namespace"
            Kafka_STS[Kafka StatefulSet<br/>3节点集群]
            Neo4j_STS[Neo4j StatefulSet<br/>因果集群 3节点]
            Milvus_STS[Milvus StatefulSet<br/>2节点]
            Redis_STS[Redis StatefulSet<br/>主从 + 哨兵]
            PG_STS[PostgreSQL StatefulSet<br/>主从HA]
        end

        subgraph "GPU节点池"
            GPU1[GPU节点1<br/>NVIDIA A100 x2<br/>LLM推理]
            GPU2[GPU节点2<br/>NVIDIA A100 x2<br/>GNN推理]
            GPU3[GPU节点3<br/>NVIDIA A100 x2<br/>多模态推理]
        end

        subgraph "监控Namespace"
            Prom[Prometheus]
            Grafana[Grafana]
            Jaeger[Jaeger]
        end
    end

    Ingress --> GMCP_NS
    Ingress --> ISDP_NS
    Ingress --> FCDS_NS

    GMCP_NS --> Kafka_STS
    GMCP_NS --> Neo4j_STS
    ISDP_NS --> Milvus_STS
    ISDP_NS --> Redis_STS
    FCDS_NS --> PG_STS

    GMCP_NS --> GPU2
    ISDP_NS --> GPU1
    FCDS_NS --> GPU2
```

### 7.2 资源配置规划

#### 7.2.1 业务服务资源配置

| 服务 | CPU Request/Limit | Memory Request/Limit | 副本数 | 存储 |
|------|------------------|---------------------|-------|------|
| gmcp-data-ingestion | 2c/4c | 4Gi/8Gi | 3 | - |
| gmcp-time-series | 4c/8c | 8Gi/16Gi | 3 | - |
| gmcp-topology | 4c/8c | 16Gi/32Gi | 3 | - |
| isdp-llm-engine | 8c/16c | 32Gi/64Gi | 3 | - |
| isdp-scheduling | 4c/8c | 8Gi/16Gi | 3 | - |
| fcds-situation | 4c/8c | 16Gi/32Gi | 3 | - |

#### 7.2.2 共享服务资源配置

| 服务 | 节点数 | 单节点配置 | 存储 | 备份策略 |
|------|-------|----------|------|---------|
| Kafka | 3 | 8c/32Gi | 2TB SSD/节点 | 多副本 |
| Neo4j | 3 | 16c/64Gi | 1TB SSD/节点 | 因果集群 |
| Milvus | 2 | 16c/128Gi | 4TB SSD/节点 | 快照备份 |
| PostgreSQL | 2 | 8c/32Gi | 2TB SSD | 流复制 |
| Redis | 3 | 4c/16Gi | 500GB SSD | RDB+AOF |

#### 7.2.3 GPU资源配置

| 用途 | GPU型号 | 数量 | 显存 | 工作负载 |
|------|---------|------|------|---------|
| LLM推理 | NVIDIA A100 | 4 | 80GB | Qwen2.5-72B (FP16) |
| GNN推理 | NVIDIA A100 | 2 | 80GB | ST-GNN, GAT |
| 多模态推理 | NVIDIA A100 | 2 | 80GB | ViT, YOLO, Transformer |

### 7.3 高可用设计

#### 7.3.1 服务层HA

```yaml
# 示例: gmcp-topology服务高可用配置
apiVersion: apps/v1
kind: Deployment
metadata:
  name: gmcp-topology
  namespace: gmcp-ns
spec:
  replicas: 3  # 3副本
  strategy:
    type: RollingUpdate
    rollingUpdate:
      maxSurge: 1
      maxUnavailable: 0  # 零停机更新
  template:
    spec:
      affinity:
        podAntiAffinity:  # Pod反亲和，分布在不同节点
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
        image: gmcp-topology:v1.0.0
        livenessProbe:  # 存活探针
          httpGet:
            path: /health
            port: 8005
          initialDelaySeconds: 30
          periodSeconds: 10
        readinessProbe:  # 就绪探针
          httpGet:
            path: /ready
            port: 8005
          initialDelaySeconds: 10
          periodSeconds: 5
```

#### 7.3.2 数据层HA

**PostgreSQL主从复制**:

```yaml
# PostgreSQL主节点
apiVersion: v1
kind: Service
metadata:
  name: postgres-primary
spec:
  type: ClusterIP
  ports:
  - port: 5432

---
# PostgreSQL从节点（只读）
apiVersion: v1
kind: Service
metadata:
  name: postgres-replica
spec:
  type: ClusterIP
  ports:
  - port: 5432
```

**Neo4j因果集群**:

- **Core节点**: 3个，负责写入和一致性
- **Read Replica**: 2个，负责读取扩展
- **仲裁**: Raft协议保证一致性

#### 7.3.3 跨AZ部署

```mermaid
graph TB
    subgraph "可用区1 (AZ-1)"
        Master1[K8s Master 1]
        Worker1[Worker节点 x5]
        Storage1[Ceph存储集群]
    end

    subgraph "可用区2 (AZ-2)"
        Master2[K8s Master 2]
        Worker2[Worker节点 x5]
        Storage2[Ceph存储集群]
    end

    subgraph "可用区3 (AZ-3)"
        Master3[K8s Master 3]
        Worker3[Worker节点 x5]
        Storage3[Ceph存储集群]
    end

    Master1 <--> Master2
    Master2 <--> Master3
    Master3 <--> Master1

    Storage1 <--> Storage2
    Storage2 <--> Storage3
```

**容灾指标**:

- **RTO (Recovery Time Objective)**: < 15分钟
- **RPO (Recovery Point Objective)**: < 5分钟
- **可用性目标**: 99.95% (年停机时间 < 4.4小时)

### 7.4 CI/CD流水线

```mermaid
graph LR
    A[代码提交] --> B[GitLab CI]
    B --> C{代码检查}
    C -->|Lint| D[Ruff/Black]
    C -->|类型检查| E[MyPy]
    C -->|单元测试| F[Pytest]

    D --> G{检查通过?}
    E --> G
    F --> G

    G -->|是| H[Docker构建]
    G -->|否| Z[通知开发者]

    H --> I[镜像推送Harbor]
    I --> J{环境选择}

    J -->|开发| K[Dev集群]
    J -->|测试| L[Test集群]
    J -->|生产| M[审批]

    M --> N[金丝雀发布]
    N --> O[监控指标]
    O -->|正常| P[全量发布]
    O -->|异常| Q[自动回滚]
```

**流水线阶段**:

1. **代码检查**: Ruff, Black, MyPy
2. **单元测试**: Pytest, 覆盖率 >= 80%
3. **镜像构建**: Docker多阶段构建
4. **安全扫描**: Trivy镜像扫描
5. **部署**: Helm Chart部署
6. **验证**: 健康检查 + 烟雾测试
7. **监控**: Prometheus指标监控

---

## 8. 安全架构 (Security Architecture)

### 8.1 分层防护体系

```mermaid
graph TB
    subgraph "安全防护层次"
        L1[网络层安全<br/>防火墙 + 网络隔离]
        L2[传输层安全<br/>TLS/mTLS加密]
        L3[应用层安全<br/>认证 + 授权]
        L4[数据层安全<br/>加密存储 + 脱敏]
        L5[审计层<br/>日志审计 + 追踪]
    end

    L1 --> L2
    L2 --> L3
    L3 --> L4
    L4 --> L5
```

### 8.2 身份认证与授权

#### 8.2.1 认证方案

**OAuth 2.0 + JWT**:

```python
# 认证流程示例
from fastapi import Depends, HTTPException
from fastapi.security import OAuth2PasswordBearer

oauth2_scheme = OAuth2PasswordBearer(tokenUrl="token")

async def get_current_user(token: str = Depends(oauth2_scheme)):
    """验证JWT Token"""
    try:
        payload = jwt.decode(token, SECRET_KEY, algorithms=["HS256"])
        username = payload.get("sub")
        if username is None:
            raise HTTPException(status_code=401)
        return User(username=username)
    except JWTError:
        raise HTTPException(status_code=401)

@app.get("/api/v1/topology")
async def get_topology(user: User = Depends(get_current_user)):
    """需要认证的API"""
    return topology_service.get_topology(user)
```

#### 8.2.2 授权模型 (RBAC)

| 角色 | 权限 | 典型操作 |
|------|------|---------|
| 调度员 | 读取 + 执行 | 查看拓扑、执行操作票 |
| 高级调度员 | 读取 + 执行 + 审批 | 审批调度计划、故障处置 |
| 系统管理员 | 全部权限 | 配置管理、用户管理 |
| 只读用户 | 仅读取 | 查看监控大屏 |

### 8.3 数据安全

#### 8.3.1 敏感数据加密

**存储加密**:

```python
# AES-256加密存储敏感数据
from cryptography.fernet import Fernet

class SecureStorage:
    def __init__(self, key: bytes):
        self.cipher = Fernet(key)

    def encrypt(self, data: str) -> bytes:
        return self.cipher.encrypt(data.encode())

    def decrypt(self, encrypted: bytes) -> str:
        return self.cipher.decrypt(encrypted).decode()

# 使用示例
storage = SecureStorage(key=load_encryption_key())
encrypted_password = storage.encrypt("admin123")
```

**传输加密**:

- 服务间通信: mTLS（双向TLS认证）
- 外部API: TLS 1.3
- Kafka: SASL_SSL

#### 8.3.2 数据脱敏

```python
# 日志脱敏
import re

def mask_sensitive_data(log_message: str) -> str:
    """脱敏处理"""
    # 手机号脱敏
    log_message = re.sub(r'(\d{3})\d{4}(\d{4})', r'\1****\2', log_message)
    # IP地址脱敏
    log_message = re.sub(r'(\d{1,3}\.\d{1,3}\.)\d{1,3}\.\d{1,3}', r'\1*.*', log_message)
    return log_message
```

### 8.4 审计与合规

#### 8.4.1 操作审计

**审计日志格式**:

```json
{
  "timestamp": "2026-01-04T10:30:00Z",
  "user": "dispatcher_zhang",
  "action": "execute_operation_ticket",
  "resource": "ticket_12345",
  "ip": "192.168.1.100",
  "result": "success",
  "details": {
    "ticket_type": "switching_operation",
    "affected_devices": ["breaker_001", "breaker_002"]
  }
}
```

#### 8.4.2 合规要求

- **等保三级**: 满足信息安全等级保护三级要求
- **ISO 27001**: 符合信息安全管理体系标准
- **电力行业标准**: 符合国家电网调控系统安全规范

---

## 9. 演进路线 (Evolution Roadmap)

### 9.1 已完成 (2026 Q1)

- ✅ 三大子系统核心服务开发（23个微服务）
- ✅ 共享模块（LLM Provider、Agent框架）
- ✅ 基础设施配置（Docker、K8s）
- ✅ 单元测试与集成测试

### 9.2 短期计划 (2026 Q2-Q3)

#### Q2: 系统集成与测试

- [ ] 端到端集成测试
- [ ] 性能基准测试与优化
- [ ] 模型训练与微调（GNN、LLM）
- [ ] 生产环境部署（试点变电站）

#### Q3: 试点运行与优化

- [ ] 2-3个变电站试点运行
- [ ] 数据质量监控与优化
- [ ] 模型在线学习与迭代
- [ ] 用户培训与反馈收集

### 9.3 中期计划 (2026 Q4 - 2027 Q2)

#### 功能增强

- **GMCP**: 增加红外测温、无人机巡检等新模态
- **ISDP**: 支持配网调度、新能源预测优化
- **FCDS**: 增加快速恢复控制、自愈功能

#### 技术演进

- **边缘计算**: 变电站侧边缘推理节点
- **联邦学习**: 多站点联邦模型训练
- **数字孪生增强**: 实时仿真与3D可视化

### 9.4 长期愿景 (2027-2028)

- **全域覆盖**: 覆盖省级电网所有变电站
- **主配协同**: 主网与配网一体化调度
- **L4级自主**: 实现高度自主巡航，人工干预比例 < 5%
- **技术输出**: 形成可复制的智能调度解决方案

---

## 附录 (Appendix)

### A. 参考文档

- [Grid AutoPilot CLAUDE.md](../CLAUDE.md) - 项目指南
- [TODO.md](../TODO.md) - 任务清单
- [GMCP技术规范](../specs/gmcp/) - GMCP详细规范
- [技术栈详细说明](./TECHNOLOGY_STACK.md) - 技术栈文档

### B. 关键设计文档

- [GMCP架构设计](../specs/gmcp/02_architecture.md)
- [数据模型规范](../specs/gmcp/04_data_models.md)
- [API接口规范](../specs/gmcp/05_api.md)
- [部署运维规范](../specs/gmcp/08_deployment.md)

### C. 联系方式

- **技术负责人**: [项目负责人]
- **邮箱**: grid-autopilot@example.com
- **Git仓库**: https://github.com/example/grid-autopilot
- **文档站点**: https://docs.grid-autopilot.example.com

---

**文档结束** | End of Document

**版权声明** | Copyright © 2026 Grid AutoPilot Project. All rights reserved.
