# FCDS Explanation Service - 架构文档

## 服务架构

```mermaid
graph TB
    Client[客户端/前端] --> API[FastAPI应用]

    API --> Auth[认证中间件]
    Auth --> Router[路由层]

    Router --> ExplainAPI[/v1/explain]
    Router --> ChainAPI[/v1/explain/reasoning-chain]
    Router --> RiskAPI[/v1/explain/risks]
    Router --> CompareAPI[/v1/explain/compare]

    ExplainAPI --> Explainer[DecisionExplainer]
    ChainAPI --> Explainer
    RiskAPI --> Explainer
    CompareAPI --> Explainer

    Explainer --> Summary[生成摘要]
    Explainer --> Chain[构建推理链]
    Explainer --> Risk[分析风险]
    Explainer --> Compare[对比方案]

    Chain --> Builder[ReasoningChainBuilder]
    Builder --> Validator[推理链验证器]

    Explainer --> LLM[LLM服务<br/>可选]
    Explainer --> Template[模板生成器<br/>默认]
```

## 数据流

```mermaid
sequenceDiagram
    participant Client as 客户端
    participant API as FastAPI
    participant Auth as 认证
    participant Explainer as 解释器
    participant Builder as 推理链构建器

    Client->>API: POST /v1/explain/reasoning-chain
    API->>Auth: 验证JWT Token
    Auth-->>API: 认证成功
    API->>Explainer: build_reasoning_chain(decision_data)

    Explainer->>Builder: new ReasoningChainBuilder()
    Explainer->>Builder: add_step() x N
    Builder->>Builder: 构建步骤依赖
    Explainer->>Builder: build()
    Builder-->>Explainer: reasoning_steps[]

    Explainer->>Builder: to_graph()
    Builder->>Builder: 生成nodes和edges
    Builder-->>Explainer: graph_data

    Explainer->>Builder: validate_chain()
    Builder-->>Explainer: is_valid, errors

    Explainer-->>API: ReasoningChainResponse
    API-->>Client: JSON响应
```

## 模块架构

```mermaid
graph LR
    subgraph "核心模块"
        Config[config.py<br/>配置管理]
        Models[models.py<br/>数据模型]
        Explainer[explainer.py<br/>解释器]
        Chain[reasoning_chain.py<br/>推理链]
    end

    subgraph "API层"
        Main[main.py<br/>FastAPI应用]
        Routes[API路由]
    end

    subgraph "外部依赖"
        Shared[shared/<br/>共享模块]
        Auth[认证服务]
        LLM[LLM服务<br/>可选]
    end

    Main --> Routes
    Routes --> Explainer
    Explainer --> Chain
    Explainer --> Models
    Explainer --> Config
    Main --> Shared
    Main --> Auth
    Explainer --> LLM
```

## 推理链构建流程

```mermaid
flowchart TD
    Start[开始] --> Init[初始化Builder]
    Init --> AddInitial[添加初始步骤<br/>问题识别]

    AddInitial --> LoopStart{遍历决策步骤}
    LoopStart -->|有步骤| AddStep[添加推理步骤]
    AddStep --> SetDep[设置依赖关系]
    SetDep --> LoopStart

    LoopStart -->|无步骤| AddFinal[添加最终步骤<br/>结果评估]
    AddFinal --> Validate[验证推理链]

    Validate --> CheckDep{检查依赖?}
    CheckDep -->|存在无效依赖| Error[返回错误]
    CheckDep -->|依赖有效| CheckCycle{检查循环?}

    CheckCycle -->|存在循环| Error
    CheckCycle -->|无循环| BuildGraph[生成图结构]

    BuildGraph --> CreateNodes[创建节点列表]
    CreateNodes --> CreateEdges[创建边列表]
    CreateEdges --> Return[返回推理链]
    Return --> End[结束]
    Error --> End
```

## 风险分析流程

```mermaid
flowchart TD
    Start[开始风险分析] --> GetData[获取决策数据]
    GetData --> InitList[初始化风险列表]

    InitList --> CheckComp{检查复杂度}
    CheckComp -->|步骤>7| AddCompRisk[添加复杂度风险]
    CheckComp -->|步骤≤7| CheckConf

    AddCompRisk --> CheckConf{检查置信度}
    CheckConf -->|<0.7| AddConfRisk[添加低置信度风险]
    CheckConf -->|≥0.7| CheckRisk

    AddConfRisk --> CheckRisk{检查风险评分}
    CheckRisk -->|>0.6| AddRiskScore[添加高风险因素]
    CheckRisk -->|≤0.6| CheckViol

    AddRiskScore --> CheckViol{检查验证违规}
    CheckViol -->|有违规| AddViolRisk[添加违规风险]
    CheckViol -->|无违规| CalcOverall

    AddViolRisk --> CalcOverall[计算总体风险]
    CalcOverall --> GenMitigation[生成缓解措施]
    GenMitigation --> GenRecommend[生成建议]
    GenRecommend --> Return[返回风险分析]
    Return --> End[结束]
```

## 方案对比流程

```mermaid
flowchart TD
    Start[开始方案对比] --> CreatePrimary[创建主要方案]
    CreatePrimary --> ExtractPros[提取优点]
    ExtractPros --> ExtractCons[提取缺点]

    ExtractCons --> GenConserv{生成保守方案?}
    GenConserv -->|是| CreateConserv[创建保守方案<br/>低风险+长时间]
    GenConserv -->|否| GenAggress

    CreateConserv --> GenAggress{生成激进方案?}
    GenAggress -->|是| CreateAggress[创建激进方案<br/>高风险+短时间]
    GenAggress -->|否| BuildMatrix

    CreateAggress --> BuildMatrix[构建对比矩阵]
    BuildMatrix --> AddConfidence[添加置信度对比]
    AddConfidence --> AddRisk[添加风险对比]
    AddRisk --> AddDuration[添加时间对比]
    AddDuration --> AddCost[添加成本对比]

    AddCost --> CalcScore[计算综合评分]
    CalcScore --> Rank[方案排名]
    Rank --> GenRecommend[生成推荐]
    GenRecommend --> Return[返回对比结果]
    Return --> End[结束]
```

## 综合评分算法

```
综合评分 = 置信度 × 0.3
        + (1 - 风险) × 0.4
        + (1 / (1 + 时间/100)) × 0.15
        + (1 / (1 + 成本/1000)) × 0.15
```

权重分配：
- 置信度：30%
- 风险：40%（反向，风险越低分数越高）
- 时间：15%（反向，时间越短分数越高）
- 成本：15%（反向，成本越低分数越高）

## 部署架构

```mermaid
graph TB
    subgraph "Kubernetes集群"
        subgraph "Namespace: fcds"
            Ingress[Ingress<br/>负载均衡]

            subgraph "Explanation Service"
                Pod1[Pod 1<br/>explanation:latest]
                Pod2[Pod 2<br/>explanation:latest]
                Pod3[Pod 3<br/>explanation:latest]
            end

            Service[Service<br/>ClusterIP]
        end

        subgraph "外部服务"
            Decision[Decision Service]
            Diagnosis[Diagnosis Service]
            Evaluation[Evaluation Service]
        end
    end

    Internet[互联网] --> Ingress
    Ingress --> Service
    Service --> Pod1
    Service --> Pod2
    Service --> Pod3

    Pod1 -.调用.-> Decision
    Pod1 -.调用.-> Diagnosis
    Pod1 -.调用.-> Evaluation
```

## 技术栈

### 后端框架
- **FastAPI** - 高性能Web框架
- **Pydantic v2** - 数据验证和序列化
- **Uvicorn** - ASGI服务器

### 依赖库
- **httpx** - HTTP客户端（用于外部服务调用）
- **python-multipart** - 表单数据处理

### 共享模块
- **errors** - 错误处理
- **health** - 健康检查
- **telemetry** - 可观测性
- **auth** - 认证授权

## 可扩展性设计

### 水平扩展
- 无状态设计，每个实例独立运行
- 支持多副本部署
- 通过Kubernetes Service负载均衡

### 性能优化
- 轻量级计算，无需GPU
- 缓存配置数据
- 异步IO操作（预留）

### 可观测性
- 分布式追踪（OpenTelemetry）
- 结构化日志
- 健康检查端点（/health, /health/live, /health/ready）

## 安全性

### 认证授权
- JWT Token认证
- 基于角色的访问控制（RBAC）
- 组织级别隔离

### 数据安全
- 敏感数据不记录日志
- HTTPS传输加密
- 输入验证和清洗

## 监控指标

### 关键指标
- 请求延迟（P50, P95, P99）
- 请求成功率
- 错误率
- 并发请求数

### 业务指标
- 解释类型分布
- 平均推理链长度
- 平均风险因素数量
- 方案对比请求量

## 故障恢复

### 健康检查
- Liveness探针 - 服务存活检查
- Readiness探针 - 服务就绪检查

### 优雅关闭
- 完成处理中的请求
- 关闭外部连接
- 清理资源

### 容错机制
- LLM服务失败时回退到模板生成
- 外部服务调用超时保护
- 请求重试机制（可配置）
