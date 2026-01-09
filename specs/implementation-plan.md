# Grid AutoPilot - 详细实施方案

> **版本**: v1.0.0
> **更新日期**: 2026-01-09
> **状态**: 实施中

---

## 一、数字孪生仿真后端 (gmcp-digital-twin)

### 1.1 PandaPower 集成方案

#### 1.1.1 核心功能

| 功能模块 | 实现方式 | 优先级 |
|---------|---------|--------|
| 潮流计算 | `pp.runpp()` Newton-Raphson 算法 | P0 |
| N-1 校核 | `pp.run_contingency()` | P0 |
| 最优潮流 | `pp.runopp()` OPF优化 | P1 |
| 短路计算 | `pp.calc_sc()` | P1 |
| 时间序列仿真 | `pp.timeseries` 模块 | P2 |

#### 1.1.2 电网模型构建

```python
# 核心数据结构映射
class PandaPowerNetworkBuilder:
    """将数字孪生状态转换为 PandaPower 网络模型"""

    def __init__(self):
        self.net = pp.create_empty_network()

    def add_bus(self, bus_data: BusState) -> int:
        """添加母线节点"""
        return pp.create_bus(
            self.net,
            vn_kv=bus_data.voltage_level,
            name=bus_data.name,
            geodata=(bus_data.x, bus_data.y),
            min_vm_pu=0.95,
            max_vm_pu=1.05
        )

    def add_line(self, line_data: LineState, from_bus: int, to_bus: int) -> int:
        """添加线路"""
        return pp.create_line_from_parameters(
            self.net,
            from_bus=from_bus,
            to_bus=to_bus,
            length_km=line_data.length,
            r_ohm_per_km=line_data.resistance,
            x_ohm_per_km=line_data.reactance,
            c_nf_per_km=line_data.capacitance,
            max_i_ka=line_data.max_current
        )

    def add_transformer(self, trafo_data: TransformerState) -> int:
        """添加变压器"""
        return pp.create_transformer_from_parameters(
            self.net,
            hv_bus=trafo_data.hv_bus_idx,
            lv_bus=trafo_data.lv_bus_idx,
            sn_mva=trafo_data.rated_power,
            vn_hv_kv=trafo_data.hv_voltage,
            vn_lv_kv=trafo_data.lv_voltage,
            vk_percent=trafo_data.short_circuit_voltage,
            vkr_percent=trafo_data.copper_loss_percent
        )

    def add_load(self, load_data: LoadState, bus_idx: int) -> int:
        """添加负荷"""
        return pp.create_load(
            self.net,
            bus=bus_idx,
            p_mw=load_data.active_power,
            q_mvar=load_data.reactive_power,
            name=load_data.name
        )

    def add_generator(self, gen_data: GeneratorState, bus_idx: int) -> int:
        """添加发电机"""
        return pp.create_gen(
            self.net,
            bus=bus_idx,
            p_mw=gen_data.active_power,
            vm_pu=gen_data.voltage_setpoint,
            max_p_mw=gen_data.max_power,
            min_p_mw=gen_data.min_power
        )
```

#### 1.1.3 潮流计算服务

```python
class PowerFlowService:
    """潮流计算服务"""

    async def calculate(self, network: pp.pandapowerNet) -> PowerFlowResult:
        """执行潮流计算"""
        try:
            pp.runpp(
                network,
                algorithm='nr',  # Newton-Raphson
                init='auto',
                max_iteration=50,
                tolerance_mva=1e-8
            )

            return PowerFlowResult(
                converged=network.converged,
                iterations=network._ppc['iterations'],
                bus_results=self._extract_bus_results(network),
                line_results=self._extract_line_results(network),
                trafo_results=self._extract_trafo_results(network)
            )
        except pp.powerflow.LoadflowNotConverged:
            return PowerFlowResult(converged=False, error="潮流不收敛")

    async def run_contingency_analysis(
        self,
        network: pp.pandapowerNet,
        contingencies: list[Contingency]
    ) -> ContingencyResult:
        """N-1 安全校核"""
        results = []

        for contingency in contingencies:
            # 创建网络副本
            net_copy = copy.deepcopy(network)

            # 应用故障
            if contingency.element_type == "line":
                net_copy.line.at[contingency.element_idx, "in_service"] = False
            elif contingency.element_type == "trafo":
                net_copy.trafo.at[contingency.element_idx, "in_service"] = False

            # 计算潮流
            pf_result = await self.calculate(net_copy)

            # 检查约束违反
            violations = self._check_violations(net_copy, pf_result)

            results.append(ContingencyCase(
                contingency=contingency,
                converged=pf_result.converged,
                violations=violations
            ))

        return ContingencyResult(cases=results)
```

### 1.2 仿真引擎实现

#### 1.2.1 时间步进仿真

```python
class SimulationEngine:
    """数字孪生仿真引擎"""

    def __init__(self, power_flow_service: PowerFlowService):
        self.pf_service = power_flow_service
        self.running = False
        self.current_time = 0.0
        self.time_step = 1.0  # 秒
        self.speed_factor = 1.0

    async def run_simulation(
        self,
        scenario: ScenarioTemplate,
        network_state: NetworkState,
        frame_callback: Callable[[SimulationFrame], Awaitable[None]]
    ) -> SimulationResult:
        """执行仿真推演"""
        self.running = True
        builder = PandaPowerNetworkBuilder()
        network = builder.build_from_state(network_state)

        frames = []
        event_queue = self._build_event_queue(scenario.events)

        while self.running and self.current_time < scenario.duration:
            # 处理当前时间点的事件
            events_to_apply = event_queue.pop_events(self.current_time)
            for event in events_to_apply:
                self._apply_event(network, event)

            # 执行潮流计算
            pf_result = await self.pf_service.calculate(network)

            # 构建仿真帧
            frame = SimulationFrame(
                timestamp=self.current_time,
                power_flow=pf_result,
                network_state=self._extract_state(network),
                applied_events=events_to_apply
            )

            frames.append(frame)
            await frame_callback(frame)

            # 时间推进
            await asyncio.sleep(self.time_step / self.speed_factor)
            self.current_time += self.time_step

        return SimulationResult(
            scenario_id=scenario.id,
            frames=frames,
            duration=self.current_time,
            final_state=self._extract_state(network)
        )

    def _apply_event(self, network: pp.pandapowerNet, event: ScenarioEvent):
        """应用场景事件"""
        if event.event_type == EventType.LINE_FAULT:
            network.line.at[event.target_id, "in_service"] = False
        elif event.event_type == EventType.LOAD_CHANGE:
            network.load.at[event.target_id, "p_mw"] = event.parameters["p_mw"]
            network.load.at[event.target_id, "q_mvar"] = event.parameters["q_mvar"]
        elif event.event_type == EventType.GENERATOR_TRIP:
            network.gen.at[event.target_id, "in_service"] = False
        elif event.event_type == EventType.BREAKER_OPERATION:
            network.switch.at[event.target_id, "closed"] = event.parameters["closed"]
```

#### 1.2.2 WebSocket 实时推送

```python
class SimulationWebSocketManager:
    """仿真 WebSocket 管理器"""

    def __init__(self):
        self.active_connections: dict[str, WebSocket] = {}
        self.simulation_subscriptions: dict[str, set[str]] = {}

    async def connect(self, simulation_id: str, websocket: WebSocket, client_id: str):
        """客户端连接"""
        await websocket.accept()
        self.active_connections[client_id] = websocket

        if simulation_id not in self.simulation_subscriptions:
            self.simulation_subscriptions[simulation_id] = set()
        self.simulation_subscriptions[simulation_id].add(client_id)

    async def broadcast_frame(self, simulation_id: str, frame: SimulationFrame):
        """广播仿真帧"""
        if simulation_id not in self.simulation_subscriptions:
            return

        frame_data = frame.model_dump_json()

        for client_id in self.simulation_subscriptions[simulation_id]:
            if client_id in self.active_connections:
                try:
                    await self.active_connections[client_id].send_text(frame_data)
                except WebSocketDisconnect:
                    await self.disconnect(simulation_id, client_id)
```

### 1.3 API 接口设计

```python
# 仿真 REST API
router = APIRouter(prefix="/api/v1/simulations", tags=["simulations"])

@router.post("/", response_model=Simulation)
async def create_simulation(request: SimulationCreateRequest):
    """创建仿真任务"""
    pass

@router.post("/{simulation_id}/start")
async def start_simulation(simulation_id: str):
    """启动仿真"""
    pass

@router.post("/{simulation_id}/pause")
async def pause_simulation(simulation_id: str):
    """暂停仿真"""
    pass

@router.post("/{simulation_id}/stop")
async def stop_simulation(simulation_id: str):
    """停止仿真"""
    pass

@router.post("/{simulation_id}/inject-event")
async def inject_event(simulation_id: str, event: EventInjectionRequest):
    """注入事件(What-If分析)"""
    pass

@router.get("/{simulation_id}/frames")
async def get_frames(simulation_id: str, start: int = 0, limit: int = 100):
    """获取仿真帧历史"""
    pass

# WebSocket 端点
@router.websocket("/{simulation_id}/ws")
async def simulation_websocket(websocket: WebSocket, simulation_id: str):
    """仿真实时数据流"""
    pass
```

---

## 二、多智能体协作系统 (Phase 5)

### 2.1 技术选型

| 框架 | 特点 | 适用场景 | 推荐度 |
|-----|------|---------|--------|
| **LangGraph** | 状态图驱动、循环支持、可靠 | 复杂工作流、审批流程 | ⭐⭐⭐⭐⭐ |
| CrewAI | 角色化协作、简单易用 | 快速原型、简单任务 | ⭐⭐⭐⭐ |
| AutoGen | 对话式协作、灵活 | 研发探索、对话场景 | ⭐⭐⭐ |

**推荐方案**: LangGraph + 自定义 Agent 框架

### 2.2 Agent 角色设计

```python
# 故障处置多智能体系统
class FaultHandlingAgentSystem:
    """故障处置多智能体系统"""

    def __init__(self):
        self.planner = PlannerAgent()      # 规划者
        self.analyzer = AnalyzerAgent()    # 分析者
        self.executor = ExecutorAgent()    # 执行者
        self.critic = CriticAgent()        # 批评者
        self.coordinator = CoordinatorAgent()  # 协调者

    async def handle_fault(self, fault: FaultEvent) -> FaultResolution:
        """处理故障事件"""
        # 1. 分析故障
        analysis = await self.analyzer.analyze(fault)

        # 2. 制定计划
        plan = await self.planner.create_plan(analysis)

        # 3. 批评审核
        review = await self.critic.review(plan)

        if not review.approved:
            # 迭代优化
            plan = await self.planner.refine_plan(plan, review.feedback)

        # 4. 执行计划
        result = await self.executor.execute(plan)

        return FaultResolution(
            fault_id=fault.id,
            analysis=analysis,
            plan=plan,
            execution_result=result
        )
```

### 2.3 LangGraph 工作流

```python
from langgraph.graph import StateGraph, END

class FaultHandlingState(TypedDict):
    fault: FaultEvent
    analysis: Optional[FaultAnalysis]
    plan: Optional[ActionPlan]
    review: Optional[PlanReview]
    execution: Optional[ExecutionResult]
    iteration: int

def build_fault_handling_graph() -> StateGraph:
    """构建故障处置状态图"""

    workflow = StateGraph(FaultHandlingState)

    # 添加节点
    workflow.add_node("analyze", analyze_fault)
    workflow.add_node("plan", create_plan)
    workflow.add_node("review", review_plan)
    workflow.add_node("execute", execute_plan)
    workflow.add_node("refine", refine_plan)

    # 添加边
    workflow.add_edge("analyze", "plan")
    workflow.add_edge("plan", "review")

    # 条件边
    workflow.add_conditional_edges(
        "review",
        should_execute,
        {
            "execute": "execute",
            "refine": "refine"
        }
    )

    workflow.add_edge("refine", "review")
    workflow.add_edge("execute", END)

    workflow.set_entry_point("analyze")

    return workflow.compile()
```

---

## 三、向量检索服务 (isdp-retrieval)

### 3.1 Milvus 集成

```python
from pymilvus import Collection, FieldSchema, CollectionSchema, DataType, connections

class MilvusVectorStore:
    """Milvus 向量存储"""

    def __init__(self, host: str = "localhost", port: int = 19530):
        connections.connect("default", host=host, port=port)
        self._init_collections()

    def _init_collections(self):
        """初始化集合"""
        # 知识文档集合
        doc_fields = [
            FieldSchema(name="id", dtype=DataType.VARCHAR, max_length=64, is_primary=True),
            FieldSchema(name="content", dtype=DataType.VARCHAR, max_length=65535),
            FieldSchema(name="doc_type", dtype=DataType.VARCHAR, max_length=32),
            FieldSchema(name="embedding", dtype=DataType.FLOAT_VECTOR, dim=1024)
        ]
        doc_schema = CollectionSchema(doc_fields, description="知识文档")
        self.documents = Collection("knowledge_documents", doc_schema)

        # 创建索引
        index_params = {
            "metric_type": "COSINE",
            "index_type": "HNSW",
            "params": {"M": 16, "efConstruction": 256}
        }
        self.documents.create_index("embedding", index_params)

    async def insert(self, documents: list[Document]) -> list[str]:
        """插入文档"""
        ids = [doc.id for doc in documents]
        contents = [doc.content for doc in documents]
        doc_types = [doc.doc_type for doc in documents]
        embeddings = await self._generate_embeddings(contents)

        self.documents.insert([ids, contents, doc_types, embeddings])
        return ids

    async def search(
        self,
        query: str,
        top_k: int = 10,
        filters: Optional[dict] = None
    ) -> list[SearchResult]:
        """向量搜索"""
        query_embedding = await self._generate_embedding(query)

        search_params = {"metric_type": "COSINE", "params": {"ef": 128}}
        expr = self._build_filter_expr(filters) if filters else None

        self.documents.load()
        results = self.documents.search(
            data=[query_embedding],
            anns_field="embedding",
            param=search_params,
            limit=top_k,
            expr=expr,
            output_fields=["content", "doc_type"]
        )

        return [
            SearchResult(
                id=hit.id,
                content=hit.entity.get("content"),
                doc_type=hit.entity.get("doc_type"),
                score=hit.score
            )
            for hit in results[0]
        ]
```

### 3.2 混合检索 Pipeline

```python
class HybridRetrievalPipeline:
    """混合检索 Pipeline"""

    def __init__(
        self,
        vector_store: MilvusVectorStore,
        keyword_index: ElasticsearchIndex,
        reranker: CrossEncoderReranker
    ):
        self.vector_store = vector_store
        self.keyword_index = keyword_index
        self.reranker = reranker

    async def retrieve(
        self,
        query: str,
        top_k: int = 10,
        vector_weight: float = 0.7
    ) -> list[RetrievalResult]:
        """混合检索"""
        # 并行执行向量检索和关键词检索
        vector_results, keyword_results = await asyncio.gather(
            self.vector_store.search(query, top_k=top_k * 2),
            self.keyword_index.search(query, top_k=top_k * 2)
        )

        # 融合结果 (RRF - Reciprocal Rank Fusion)
        merged = self._reciprocal_rank_fusion(
            vector_results,
            keyword_results,
            vector_weight
        )

        # 重排序
        reranked = await self.reranker.rerank(query, merged[:top_k * 2])

        return reranked[:top_k]

    def _reciprocal_rank_fusion(
        self,
        vector_results: list,
        keyword_results: list,
        vector_weight: float
    ) -> list:
        """RRF 融合算法"""
        k = 60  # RRF 常数
        scores = {}

        for rank, result in enumerate(vector_results):
            scores[result.id] = scores.get(result.id, 0) + \
                vector_weight / (k + rank + 1)

        for rank, result in enumerate(keyword_results):
            scores[result.id] = scores.get(result.id, 0) + \
                (1 - vector_weight) / (k + rank + 1)

        # 按融合分数排序
        sorted_ids = sorted(scores.keys(), key=lambda x: scores[x], reverse=True)
        return [self._get_result_by_id(id) for id in sorted_ids]
```

---

## 四、实施计划

### 4.1 第一阶段: 数字孪生仿真后端 (预计工作量: 核心)

| 任务 | 文件 | 描述 |
|-----|------|-----|
| 1.1 | `services/gmcp/digital-twin/services/pandapower_solver.py` | PandaPower 潮流计算封装 |
| 1.2 | `services/gmcp/digital-twin/services/network_builder.py` | 网络模型构建器 |
| 1.3 | `services/gmcp/digital-twin/services/simulation_engine.py` | 仿真引擎实现 |
| 1.4 | `services/gmcp/digital-twin/api/routes/simulation.py` | 仿真 API 路由 |
| 1.5 | `services/gmcp/digital-twin/api/websocket/simulation_ws.py` | WebSocket 推送 |
| 1.6 | `tests/unit/gmcp/test_digital_twin_simulation.py` | 单元测试 |

### 4.2 第二阶段: 向量检索服务增强

| 任务 | 文件 | 描述 |
|-----|------|-----|
| 2.1 | `services/isdp/retrieval/vector_store.py` | Milvus 向量存储 |
| 2.2 | `services/isdp/retrieval/hybrid_retrieval.py` | 混合检索 Pipeline |
| 2.3 | `services/isdp/retrieval/reranker.py` | 重排序模型 |

### 4.3 第三阶段: 多智能体系统 (Phase 5)

| 任务 | 文件 | 描述 |
|-----|------|-----|
| 3.1 | `shared/llm/agents/` | Agent 基础框架 |
| 3.2 | `services/fcds/decision/agents/` | 故障处置 Agent |
| 3.3 | `services/isdp/autopilot/agents/` | 调度协作 Agent |

---

## 五、依赖要求

### Python 依赖

```toml
# pyproject.toml 新增依赖
[project.optional-dependencies]
simulation = [
    "pandapower>=2.14.0",
    "numba>=0.58.0",
]
retrieval = [
    "pymilvus>=2.4.0",
    "elasticsearch>=8.0.0",
    "sentence-transformers>=2.2.0",
]
agents = [
    "langgraph>=0.2.0",
    "langchain>=0.3.0",
]
```

### 基础设施依赖

- Milvus 2.4+ (向量数据库)
- Elasticsearch 8.x (关键词索引)
- Redis 7.x (缓存/消息)

---

## 六、验收标准

### 6.1 数字孪生仿真

- [ ] 潮流计算收敛率 > 99%
- [ ] N-1 校核覆盖所有关键设备
- [ ] 仿真帧延迟 < 100ms
- [ ] WebSocket 连接稳定性 > 99.9%

### 6.2 向量检索

- [ ] 检索召回率 > 90%
- [ ] 检索延迟 P99 < 200ms
- [ ] 支持百万级文档

### 6.3 多智能体系统

- [ ] Agent 任务完成率 > 95%
- [ ] 协作冲突解决率 > 90%
- [ ] 决策可追溯性 100%

---

**文档维护**: 每完成一个任务后更新对应状态
