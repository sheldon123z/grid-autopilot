# 服务细节架构

## 1. 服务通用规范

### 1.1 服务模板结构

```
services/{subsystem}/{service-name}/
├── src/
│   ├── __init__.py
│   ├── main.py              # 服务入口
│   ├── config.py            # 配置管理
│   ├── api/                 # API路由
│   │   ├── __init__.py
│   │   ├── v1/
│   │   │   ├── __init__.py
│   │   │   ├── routes.py
│   │   │   └── schemas.py
│   │   └── health.py
│   ├── core/                # 核心业务逻辑
│   │   ├── __init__.py
│   │   └── service.py
│   ├── models/              # 数据模型
│   │   ├── __init__.py
│   │   ├── domain.py
│   │   └── dto.py
│   ├── repositories/        # 数据访问层
│   │   ├── __init__.py
│   │   └── repository.py
│   ├── integrations/        # 外部服务集成
│   │   └── __init__.py
│   └── utils/               # 工具函数
│       └── __init__.py
├── tests/
│   ├── __init__.py
│   ├── conftest.py
│   ├── unit/
│   └── integration/
├── Dockerfile
├── requirements.txt
└── README.md
```

### 1.2 配置管理

```python
# src/config.py
from pydantic_settings import BaseSettings

class Settings(BaseSettings):
    # 服务配置
    SERVICE_NAME: str = "service-name"
    SERVICE_PORT: int = 8000
    DEBUG: bool = False

    # 数据库配置
    DATABASE_URL: str = "postgresql://..."
    REDIS_URL: str = "redis://..."

    # Kafka配置
    KAFKA_BROKERS: str = "kafka:9092"

    # 外部服务
    LLM_ENDPOINT: str = "http://llm-service:8080"

    class Config:
        env_file = ".env"

settings = Settings()
```

### 1.3 健康检查

```python
# src/api/health.py
from fastapi import APIRouter, Response

router = APIRouter()

@router.get("/health")
async def health_check():
    return {"status": "healthy"}

@router.get("/ready")
async def readiness_check():
    # 检查数据库连接、依赖服务等
    checks = {
        "database": await check_database(),
        "redis": await check_redis(),
        "kafka": await check_kafka()
    }
    all_ready = all(checks.values())
    return Response(
        content=json.dumps({"ready": all_ready, "checks": checks}),
        status_code=200 if all_ready else 503
    )
```

---

## 2. GMCP 服务细节

### 2.1 gmcp-data-ingestion 数据接入服务

#### 功能描述
- 接收SCADA/PMU实时数据
- 协议解析与格式转换
- 数据质量校验
- 发布到Kafka

#### 核心类设计

```python
# src/core/adapters/base.py
from abc import ABC, abstractmethod
from typing import AsyncIterator
from ..models.domain import Measurement

class BaseAdapter(ABC):
    """数据适配器基类"""

    @abstractmethod
    async def connect(self) -> None:
        """建立连接"""
        pass

    @abstractmethod
    async def disconnect(self) -> None:
        """断开连接"""
        pass

    @abstractmethod
    async def read_stream(self) -> AsyncIterator[Measurement]:
        """读取数据流"""
        pass


# src/core/adapters/iec104_adapter.py
class IEC104Adapter(BaseAdapter):
    """IEC 104协议适配器"""

    def __init__(self, host: str, port: int):
        self.host = host
        self.port = port
        self.client = None

    async def connect(self) -> None:
        self.client = await IEC104Client.connect(self.host, self.port)

    async def disconnect(self) -> None:
        if self.client:
            await self.client.close()

    async def read_stream(self) -> AsyncIterator[Measurement]:
        async for asdu in self.client.receive():
            yield self._parse_asdu(asdu)

    def _parse_asdu(self, asdu) -> Measurement:
        # 解析ASDU数据单元
        return Measurement(
            timestamp=asdu.timestamp,
            point_id=asdu.address,
            value=asdu.value,
            quality=asdu.quality
        )
```

#### 数据处理流水线

```python
# src/core/pipeline.py
from dataclasses import dataclass
from typing import List, Callable

@dataclass
class ProcessingPipeline:
    """数据处理流水线"""
    processors: List[Callable]

    async def process(self, data):
        result = data
        for processor in self.processors:
            result = await processor(result)
        return result


# 处理器定义
class DataCleaner:
    """数据清洗处理器"""
    async def __call__(self, measurement: Measurement) -> Measurement:
        # 去除无效值
        if measurement.quality.invalid:
            return None
        return measurement


class Normalizer:
    """数据归一化处理器"""
    def __init__(self, config: dict):
        self.config = config

    async def __call__(self, measurement: Measurement) -> Measurement:
        # 单位转换、标准化
        normalized_value = self._normalize(
            measurement.value,
            measurement.point_id
        )
        return measurement.copy(value=normalized_value)


class KafkaPublisher:
    """Kafka发布处理器"""
    def __init__(self, producer, topic: str):
        self.producer = producer
        self.topic = topic

    async def __call__(self, measurement: Measurement) -> None:
        await self.producer.send(
            self.topic,
            key=measurement.point_id.encode(),
            value=measurement.to_avro()
        )
```

---

### 2.2 gmcp-topology 拓扑建模服务

#### 功能描述
- 电网拓扑图构建与维护
- 拓扑变化检测
- 链路预测
- 拓扑查询服务

#### 核心类设计

```python
# src/core/topology_manager.py
from neo4j import AsyncGraphDatabase
from torch_geometric.data import Data
import torch

class TopologyManager:
    """拓扑管理器"""

    def __init__(self, neo4j_driver, redis_client):
        self.neo4j = neo4j_driver
        self.redis = redis_client
        self.gnn_model = None

    async def get_topology(self, region: str = None) -> Data:
        """获取电网拓扑图"""
        cache_key = f"topology:{region or 'all'}"

        # 尝试从缓存获取
        cached = await self.redis.get(cache_key)
        if cached:
            return self._deserialize(cached)

        # 从Neo4j查询
        query = """
        MATCH (n:Device)-[r:CONNECTS]->(m:Device)
        WHERE $region IS NULL OR n.region = $region
        RETURN n, r, m
        """
        async with self.neo4j.session() as session:
            result = await session.run(query, region=region)
            graph_data = await self._build_pyg_graph(result)

        # 缓存结果
        await self.redis.setex(cache_key, 300, self._serialize(graph_data))

        return graph_data

    async def update_topology(self, changes: List[TopologyChange]) -> None:
        """更新拓扑"""
        async with self.neo4j.session() as session:
            for change in changes:
                if change.type == ChangeType.ADD_NODE:
                    await self._add_node(session, change)
                elif change.type == ChangeType.ADD_EDGE:
                    await self._add_edge(session, change)
                elif change.type == ChangeType.REMOVE_NODE:
                    await self._remove_node(session, change)
                # ... 其他变更类型

        # 清除缓存
        await self.redis.delete("topology:*")

        # 发布变更事件
        await self._publish_change_event(changes)

    async def predict_link(
        self,
        node_a: str,
        node_b: str
    ) -> LinkPrediction:
        """链路预测"""
        graph = await self.get_topology()
        prediction = self.gnn_model.predict_link(
            graph,
            node_a,
            node_b
        )
        return LinkPrediction(
            probability=prediction.probability,
            confidence=prediction.confidence
        )
```

#### GNN模型服务

```python
# src/core/gnn_service.py
import torch
from torch_geometric.nn import GATConv

class TopologyGNN(torch.nn.Module):
    """拓扑图神经网络"""

    def __init__(self, in_channels, hidden_channels, out_channels):
        super().__init__()
        self.conv1 = GATConv(in_channels, hidden_channels, heads=4)
        self.conv2 = GATConv(hidden_channels * 4, hidden_channels, heads=4)
        self.conv3 = GATConv(hidden_channels * 4, out_channels, heads=1)

    def forward(self, x, edge_index, edge_attr=None):
        x = F.elu(self.conv1(x, edge_index, edge_attr))
        x = F.elu(self.conv2(x, edge_index, edge_attr))
        x = self.conv3(x, edge_index, edge_attr)
        return x

    def predict_link(self, graph, node_a, node_b):
        """链路预测"""
        embeddings = self.forward(graph.x, graph.edge_index)
        z_a = embeddings[graph.node_map[node_a]]
        z_b = embeddings[graph.node_map[node_b]]
        score = torch.sigmoid((z_a * z_b).sum())
        return score


class GNNService:
    """GNN模型服务"""

    def __init__(self, model_path: str):
        self.model = self._load_model(model_path)
        self.model.eval()

    def _load_model(self, path: str) -> TopologyGNN:
        model = TopologyGNN(
            in_channels=64,
            hidden_channels=128,
            out_channels=64
        )
        model.load_state_dict(torch.load(path))
        return model

    @torch.no_grad()
    def encode(self, graph: Data) -> torch.Tensor:
        """编码图结构"""
        return self.model(graph.x, graph.edge_index)

    @torch.no_grad()
    def predict_link(
        self,
        graph: Data,
        node_a: str,
        node_b: str
    ) -> float:
        """预测链路存在概率"""
        return self.model.predict_link(graph, node_a, node_b).item()
```

---

## 3. ISDP 服务细节

### 3.1 isdp-llm-engine 调度大模型服务

#### 功能描述
- 调度指令理解
- 调度计划生成
- 操作票文本生成
- RAG知识增强

#### 核心类设计

```python
# src/core/llm_engine.py
from langchain.chat_models import ChatOpenAI
from langchain.prompts import ChatPromptTemplate
from langchain.chains import LLMChain

class DispatchLLMEngine:
    """调度大模型引擎"""

    def __init__(
        self,
        llm_endpoint: str,
        retriever,
        prompt_manager
    ):
        self.llm = ChatOpenAI(
            base_url=llm_endpoint,
            model="qwen2.5-dispatch-72b"
        )
        self.retriever = retriever
        self.prompt_manager = prompt_manager

    async def understand_intent(
        self,
        user_input: str,
        context: dict = None
    ) -> IntentResult:
        """理解调度意图"""
        prompt = self.prompt_manager.get_prompt("intent_understanding")
        chain = LLMChain(llm=self.llm, prompt=prompt)

        result = await chain.arun(
            user_input=user_input,
            context=context or {}
        )

        return self._parse_intent_result(result)

    async def generate_plan(
        self,
        intent: IntentResult,
        constraints: List[Constraint]
    ) -> SchedulingPlan:
        """生成调度计划"""
        # 检索相关知识
        relevant_docs = await self.retriever.retrieve(
            query=intent.description,
            filters={"type": ["规程", "案例"]}
        )

        prompt = self.prompt_manager.get_prompt("plan_generation")
        chain = LLMChain(llm=self.llm, prompt=prompt)

        result = await chain.arun(
            intent=intent.to_dict(),
            constraints=[c.to_dict() for c in constraints],
            knowledge=relevant_docs
        )

        return self._parse_plan_result(result)

    async def generate_ticket(
        self,
        plan: SchedulingPlan,
        template: str = None
    ) -> OperationTicket:
        """生成操作票"""
        prompt = self.prompt_manager.get_prompt("ticket_generation")

        result = await self.llm.agenerate([
            prompt.format(
                plan=plan.to_dict(),
                template=template
            )
        ])

        return self._parse_ticket_result(result)
```

#### RAG检索服务

```python
# src/core/retriever.py
from langchain.vectorstores import Milvus
from langchain.embeddings import HuggingFaceEmbeddings

class KnowledgeRetriever:
    """知识检索器"""

    def __init__(
        self,
        milvus_host: str,
        milvus_port: int,
        collection_name: str
    ):
        self.embeddings = HuggingFaceEmbeddings(
            model_name="BAAI/bge-m3"
        )
        self.vectorstore = Milvus(
            embedding_function=self.embeddings,
            connection_args={
                "host": milvus_host,
                "port": milvus_port
            },
            collection_name=collection_name
        )
        self.reranker = self._load_reranker()

    async def retrieve(
        self,
        query: str,
        filters: dict = None,
        top_k: int = 10
    ) -> List[Document]:
        """检索相关文档"""
        # 向量检索
        docs = await self.vectorstore.asimilarity_search(
            query,
            k=top_k * 2,
            filter=filters
        )

        # 重排序
        if self.reranker:
            docs = self._rerank(query, docs, top_k)

        return docs[:top_k]

    def _rerank(
        self,
        query: str,
        docs: List[Document],
        top_k: int
    ) -> List[Document]:
        """重排序"""
        scores = self.reranker.compute_score(
            [(query, doc.page_content) for doc in docs]
        )
        ranked_indices = sorted(
            range(len(scores)),
            key=lambda i: scores[i],
            reverse=True
        )
        return [docs[i] for i in ranked_indices[:top_k]]
```

---

### 3.2 isdp-scheduling 计划编排服务

#### 功能描述
- 多智能体协同编排
- 调度优化求解
- 方案评估比选

#### 核心类设计

```python
# src/core/scheduler.py
from langgraph.graph import StateGraph

class MultiAgentScheduler:
    """多智能体调度器"""

    def __init__(self, llm_engine, risk_checker, optimizer):
        self.llm_engine = llm_engine
        self.risk_checker = risk_checker
        self.optimizer = optimizer
        self.workflow = self._build_workflow()

    def _build_workflow(self) -> StateGraph:
        """构建智能体工作流"""
        workflow = StateGraph(SchedulingState)

        # 添加节点
        workflow.add_node("intent_parser", self._intent_parser_agent)
        workflow.add_node("mode_planner", self._mode_planner_agent)
        workflow.add_node("maintenance_coordinator", self._maintenance_agent)
        workflow.add_node("renewable_coordinator", self._renewable_agent)
        workflow.add_node("safety_checker", self._safety_checker_agent)

        # 添加边
        workflow.add_edge("intent_parser", "mode_planner")
        workflow.add_edge("mode_planner", "safety_checker")
        workflow.add_conditional_edges(
            "safety_checker",
            self._safety_router,
            {
                "pass": END,
                "fail": "mode_planner"
            }
        )

        return workflow.compile()

    async def _intent_parser_agent(self, state: SchedulingState):
        """意图解析Agent"""
        intent = await self.llm_engine.understand_intent(
            state.user_input,
            state.context
        )
        return {"intent": intent}

    async def _mode_planner_agent(self, state: SchedulingState):
        """方式规划Agent"""
        # 获取当前拓扑
        topology = await self._get_topology()

        # 规划运行方式
        plan = await self.optimizer.optimize(
            intent=state.intent,
            topology=topology,
            constraints=state.constraints
        )

        return {"plan": plan}

    async def _safety_checker_agent(self, state: SchedulingState):
        """安全校核Agent"""
        results = await self.risk_checker.check_all(
            plan=state.plan,
            checks=[
                PowerFlowCheck(),
                N1SecurityCheck(),
                StabilityCheck(),
                ProtectionCheck()
            ]
        )
        return {"safety_results": results}

    def _safety_router(self, state: SchedulingState) -> str:
        """安全校核路由"""
        if all(r.passed for r in state.safety_results):
            return "pass"
        return "fail"

    async def schedule(self, user_input: str, context: dict = None):
        """执行调度"""
        initial_state = SchedulingState(
            user_input=user_input,
            context=context or {}
        )
        final_state = await self.workflow.ainvoke(initial_state)
        return final_state.plan
```

---

### 3.3 isdp-autopilot 自主巡航服务

#### 功能描述
- 任务图谱执行
- 实时状态监控
- 风险预警与回退
- 知识回流

#### 核心类设计

```python
# src/core/executor.py
from enum import Enum
from dataclasses import dataclass

class TaskStatus(Enum):
    PENDING = "pending"
    RUNNING = "running"
    COMPLETED = "completed"
    FAILED = "failed"
    ROLLED_BACK = "rolled_back"


@dataclass
class TaskNode:
    id: str
    name: str
    action: Callable
    preconditions: List[str]
    postconditions: List[str]
    rollback_action: Callable
    status: TaskStatus = TaskStatus.PENDING


class TaskGraphExecutor:
    """任务图谱执行器"""

    def __init__(
        self,
        state_monitor,
        risk_assessor,
        auth_manager,
        event_bus
    ):
        self.state_monitor = state_monitor
        self.risk_assessor = risk_assessor
        self.auth_manager = auth_manager
        self.event_bus = event_bus

    async def execute(
        self,
        task_graph: TaskGraph,
        auth_level: AuthLevel
    ) -> ExecutionResult:
        """执行任务图谱"""
        execution_log = []

        for task in task_graph.topological_order():
            # 1. 检查前置条件
            if not await self._check_preconditions(task):
                await self._handle_precondition_failure(task)
                continue

            # 2. 风险评估
            risk = await self.risk_assessor.assess(task)
            if risk.level > auth_level.max_auto_risk:
                # 需要人工确认
                confirmed = await self._request_confirmation(task, risk)
                if not confirmed:
                    continue

            # 3. 更新状态
            task.status = TaskStatus.RUNNING
            await self.event_bus.publish(TaskStartedEvent(task))

            try:
                # 4. 执行任务
                result = await self._execute_task(task)
                execution_log.append(ExecutionRecord(task, result))

                # 5. 验证后置条件
                if not await self._verify_postconditions(task):
                    raise PostconditionFailedError(task)

                task.status = TaskStatus.COMPLETED
                await self.event_bus.publish(TaskCompletedEvent(task))

            except Exception as e:
                # 6. 异常处理
                task.status = TaskStatus.FAILED
                await self.event_bus.publish(TaskFailedEvent(task, e))

                # 7. 回退决策
                recovery = await self._decide_recovery(task, e)
                if recovery.action == RecoveryAction.ROLLBACK:
                    await self._rollback(task_graph, task)
                elif recovery.action == RecoveryAction.ESCALATE:
                    await self._escalate(task, e)

        # 8. 执行复盘
        await self._post_execution_review(execution_log)

        return ExecutionResult(log=execution_log)

    async def _rollback(
        self,
        task_graph: TaskGraph,
        failed_task: TaskNode
    ) -> None:
        """回退操作"""
        rollback_path = task_graph.get_rollback_path(failed_task)

        for task in reversed(rollback_path):
            try:
                await task.rollback_action()
                task.status = TaskStatus.ROLLED_BACK
            except Exception as e:
                # 回退失败，需要人工介入
                await self._emergency_escalate(task, e)
                break
```

---

## 4. FCDS 服务细节

### 4.1 fcds-decision 处置决策服务

#### 功能描述
- 多智能体强化学习决策
- 故障处置方案生成
- 数字孪生仿真验证

#### 核心类设计

```python
# src/core/marl_decision.py
import gymnasium as gym
from stable_baselines3 import PPO

class FaultHandlingEnv(gym.Env):
    """故障处置仿真环境"""

    def __init__(self, grid_simulator):
        self.simulator = grid_simulator

        # 状态空间: 拓扑状态 + 电气量 + 故障信息
        self.observation_space = gym.spaces.Dict({
            "topology": gym.spaces.MultiBinary(1000),
            "electrical": gym.spaces.Box(-np.inf, np.inf, (200,)),
            "fault": gym.spaces.Box(0, 1, (50,))
        })

        # 动作空间: 开关操作
        self.action_space = gym.spaces.MultiDiscrete([3] * 100)

    def reset(self, seed=None):
        super().reset(seed=seed)
        self.simulator.reset()
        return self._get_observation(), {}

    def step(self, action):
        # 执行开关操作
        self.simulator.apply_action(action)

        # 运行潮流计算
        success = self.simulator.run_power_flow()

        # 计算奖励
        reward = self._compute_reward(success)

        # 检查终止条件
        done = self._check_termination()

        return self._get_observation(), reward, done, False, {}

    def _compute_reward(self, pf_success):
        """计算奖励"""
        reward = 0

        # 负荷恢复奖励
        load_recovery = self.simulator.get_load_recovery_ratio()
        reward += 10 * load_recovery

        # 操作次数惩罚
        num_operations = self.simulator.get_operation_count()
        reward -= 0.1 * num_operations

        # 安全约束惩罚
        violations = self.simulator.get_violations()
        reward -= 5 * len(violations)

        # 潮流失败惩罚
        if not pf_success:
            reward -= 10

        return reward


class MARLDecisionMaker:
    """多智能体决策器"""

    def __init__(self, model_path: str, simulator):
        self.env = FaultHandlingEnv(simulator)
        self.agents = {
            "isolation": self._load_agent(f"{model_path}/isolation"),
            "restoration": self._load_agent(f"{model_path}/restoration"),
            "transfer": self._load_agent(f"{model_path}/transfer")
        }

    async def generate_solutions(
        self,
        fault_diagnosis: FaultDiagnosis,
        current_state: GridState
    ) -> List[HandlingSolution]:
        """生成处置方案"""
        solutions = []

        # 多目标策略
        objectives = [
            {"name": "保供优先", "weights": {"load": 10, "time": 1, "ops": 1}},
            {"name": "快速恢复", "weights": {"load": 1, "time": 10, "ops": 1}},
            {"name": "最小操作", "weights": {"load": 1, "time": 1, "ops": 10}}
        ]

        for obj in objectives:
            # 重置环境
            obs, _ = self.env.reset()
            self.env.simulator.inject_fault(fault_diagnosis)

            # 协同决策
            actions_sequence = []
            done = False

            while not done:
                joint_action = await self._coordinate_agents(obs, obj)
                obs, reward, done, _, info = self.env.step(joint_action)
                actions_sequence.append(joint_action)

            # 记录方案
            solutions.append(HandlingSolution(
                objective=obj["name"],
                actions=actions_sequence,
                metrics=self.env.simulator.get_metrics()
            ))

        # 评估排序
        return self._rank_solutions(solutions)

    async def _coordinate_agents(self, obs, objective):
        """智能体协调"""
        actions = {}
        for name, agent in self.agents.items():
            action, _ = agent.predict(obs, deterministic=True)
            actions[name] = action

        # 协调整合
        joint_action = self._merge_actions(actions, objective)
        return joint_action
```

---

## 5. 共享模块设计

### 5.1 消息协议

```python
# shared/proto/messages.py
from dataclasses import dataclass
from datetime import datetime
from enum import Enum
from typing import Any

class MessageType(Enum):
    # 命令消息
    COMMAND = "command"
    COMMAND_RESPONSE = "command_response"

    # 事件消息
    EVENT = "event"
    ALERT = "alert"

    # 查询消息
    QUERY = "query"
    QUERY_RESPONSE = "query_response"


@dataclass
class Message:
    """统一消息格式"""
    id: str
    type: MessageType
    source: str
    target: str
    timestamp: datetime
    payload: dict[str, Any]
    correlation_id: str = None
    priority: int = 0

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "type": self.type.value,
            "source": self.source,
            "target": self.target,
            "timestamp": self.timestamp.isoformat(),
            "payload": self.payload,
            "correlation_id": self.correlation_id,
            "priority": self.priority
        }

    @classmethod
    def from_dict(cls, data: dict) -> "Message":
        return cls(
            id=data["id"],
            type=MessageType(data["type"]),
            source=data["source"],
            target=data["target"],
            timestamp=datetime.fromisoformat(data["timestamp"]),
            payload=data["payload"],
            correlation_id=data.get("correlation_id"),
            priority=data.get("priority", 0)
        )
```

### 5.2 通用工具

```python
# shared/utils/decorators.py
import functools
import time
from prometheus_client import Counter, Histogram

# 指标
REQUEST_COUNT = Counter(
    "request_total",
    "Total request count",
    ["service", "method", "status"]
)
REQUEST_LATENCY = Histogram(
    "request_latency_seconds",
    "Request latency",
    ["service", "method"]
)


def with_metrics(service_name: str):
    """添加指标监控装饰器"""
    def decorator(func):
        @functools.wraps(func)
        async def wrapper(*args, **kwargs):
            start_time = time.time()
            status = "success"
            try:
                return await func(*args, **kwargs)
            except Exception as e:
                status = "error"
                raise
            finally:
                latency = time.time() - start_time
                REQUEST_COUNT.labels(
                    service=service_name,
                    method=func.__name__,
                    status=status
                ).inc()
                REQUEST_LATENCY.labels(
                    service=service_name,
                    method=func.__name__
                ).observe(latency)
        return wrapper
    return decorator


def with_retry(max_retries: int = 3, delay: float = 1.0):
    """重试装饰器"""
    def decorator(func):
        @functools.wraps(func)
        async def wrapper(*args, **kwargs):
            last_exception = None
            for attempt in range(max_retries):
                try:
                    return await func(*args, **kwargs)
                except Exception as e:
                    last_exception = e
                    if attempt < max_retries - 1:
                        await asyncio.sleep(delay * (2 ** attempt))
            raise last_exception
        return wrapper
    return decorator
```
