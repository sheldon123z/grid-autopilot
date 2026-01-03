# 智能体架构设计文档

## 概述

本文档描述电网自主巡航系统中的多智能体协同架构，包括智能体类型、交互模式、决策流程和安全约束。

## 智能体分类

### 1. ISDP 智能编排层智能体

#### 1.1 意图解析Agent (Intent Parser Agent)
- **职责**: 理解调度员自然语言指令，提取任务意图和约束条件
- **技术**: LLM + NLU
- **输入**: 调度员语音/文本指令
- **输出**: 结构化任务描述 (任务类型、关键实体、约束条件)

#### 1.2 方式规划Agent (Mode Planning Agent)
- **职责**: 生成电网运行方式调整方案
- **技术**: LLM + 知识图谱推理
- **能力**:
  - 拓扑分析
  - 转供路径规划
  - 运行方式生成

#### 1.3 检修协调Agent (Maintenance Coordination Agent)
- **职责**: 协调检修计划，优化资源调配
- **技术**: 约束满足求解 + LLM
- **能力**:
  - 检修窗口优化
  - 资源协调调度
  - 时序编排

#### 1.4 新能源协调Agent (Renewable Energy Agent)
- **职责**: 新能源出力预测与消纳评估
- **技术**: 时序预测模型 + 优化算法
- **能力**:
  - 出力曲线预测
  - 消纳能力评估
  - 功率平衡分析

#### 1.5 安全校核Agent (Safety Check Agent)
- **职责**: 对调度方案进行多维度安全校核
- **技术**: 潮流计算 + 规则引擎
- **校核内容**:
  - 潮流校核
  - N-1/N-2安全校核
  - 稳定性校核
  - 保护配合校核

### 2. ISDP 自主巡航层智能体

#### 2.1 状态感知Agent (State Monitor Agent)
- **职责**: 实时监控电网状态，感知任务执行进度
- **技术**: 流数据处理 + 状态机
- **输出**: 电网状态快照、异常事件

#### 2.2 执行监护Agent (Execution Guard Agent)
- **职责**: 监护任务执行过程，确保操作正确性
- **技术**: 规则引擎 + 序列验证
- **能力**:
  - 操作顺序验证
  - 状态变化检测
  - 超时告警

#### 2.3 风险预警Agent (Risk Warning Agent)
- **职责**: 实时评估执行风险，预警潜在问题
- **技术**: 在线风险评估模型
- **输出**: 风险等级、预警信息

#### 2.4 应急协同Agent (Emergency Coordination Agent)
- **职责**: 异常情况下的应急响应与协同处置
- **技术**: 事件驱动 + 回退策略
- **能力**:
  - 异常识别
  - 回退决策
  - 升级报告

### 3. FCDS 故障处置智能体

#### 3.1 故障隔离Agent (Isolation Agent)
- **职责**: 快速隔离故障区段，防止故障扩散
- **技术**: MARL + 图搜索
- **动作空间**: 开关分合操作

#### 3.2 供电恢复Agent (Restoration Agent)
- **职责**: 规划供电恢复路径，最大化负荷恢复
- **技术**: MARL + 路径规划
- **目标**: 最小化停电负荷、最短恢复时间

#### 3.3 负荷转移Agent (Transfer Agent)
- **职责**: 合理分配负荷，优化转供方案
- **技术**: MARL + 潮流优化
- **约束**: 设备容量、电压质量

## 智能体协同模式

### 层级协同

```
┌─────────────────────────────────────────┐
│           协调者Agent (Coordinator)      │
│         任务分解 │ Agent调度 │ 结果汇总  │
└─────────────────────┬───────────────────┘
          ┌───────────┼───────────┐
          ▼           ▼           ▼
    ┌──────────┐ ┌──────────┐ ┌──────────┐
    │ 专业Agent │ │ 专业Agent │ │ 专业Agent │
    └──────────┘ └──────────┘ └──────────┘
```

### 通信协议

智能体间通过消息传递进行协同：

```python
class AgentMessage:
    sender: str           # 发送者ID
    receiver: str         # 接收者ID
    msg_type: MessageType # 消息类型
    content: dict         # 消息内容
    timestamp: datetime   # 时间戳
    priority: int         # 优先级
```

### 消息类型

| 类型 | 说明 |
|------|------|
| TASK_ASSIGN | 任务分配 |
| TASK_RESULT | 任务结果 |
| STATE_UPDATE | 状态更新 |
| REQUEST_INFO | 信息请求 |
| COORDINATION | 协调请求 |
| ALERT | 告警通知 |

## LangGraph 编排示例

```python
from langgraph.graph import StateGraph

# 定义状态
class DispatchState(TypedDict):
    user_intent: str
    parsed_task: dict
    scheduling_plan: dict
    safety_result: dict
    operation_ticket: str
    execution_status: str

# 创建工作流
workflow = StateGraph(DispatchState)

# 添加智能体节点
workflow.add_node("intent_parser", intent_parser_agent)
workflow.add_node("scheduler", scheduling_agent)
workflow.add_node("safety_checker", safety_check_agent)
workflow.add_node("ticket_generator", ticket_gen_agent)
workflow.add_node("executor", execution_agent)

# 定义边
workflow.add_edge("intent_parser", "scheduler")
workflow.add_conditional_edges(
    "scheduler",
    safety_router,
    {
        "pass": "ticket_generator",
        "fail": "scheduler"  # 重新规划
    }
)
workflow.add_edge("ticket_generator", "executor")

# 编译
app = workflow.compile()
```

## 安全约束

### 1. 授权边界

| 操作类型 | 授权级别 | 执行模式 |
|---------|---------|---------|
| 低风险操作 | Level 1 | 全自动 |
| 中风险操作 | Level 2 | 自动执行+人工确认 |
| 高风险操作 | Level 3 | 人工审批后执行 |
| 关键操作 | Level 4 | 双人确认+监护执行 |

### 2. 安全规则

1. **物理约束硬编码**: 违反物理定律的操作直接拒绝
2. **N-1安全原则**: 任何操作不得导致N-1不安全
3. **操作顺序校验**: 严格遵循操作票顺序
4. **状态验证**: 操作前后状态必须符合预期
5. **超时保护**: 操作超时自动回退

### 3. 回退策略

```python
class RollbackStrategy:
    def execute(self, task_graph: TaskGraph, failed_node: TaskNode):
        # 1. 停止后续任务
        self.halt_downstream(task_graph, failed_node)

        # 2. 评估回退路径
        rollback_path = self.compute_rollback_path(
            task_graph, failed_node
        )

        # 3. 执行回退
        for step in reversed(rollback_path):
            self.revert_step(step)

        # 4. 通知人工
        self.notify_operator(failed_node, rollback_path)
```

## 智能体开发规范

### 1. 基类定义

```python
from abc import ABC, abstractmethod

class BaseAgent(ABC):
    def __init__(self, agent_id: str, config: dict):
        self.agent_id = agent_id
        self.config = config
        self.state = AgentState.IDLE

    @abstractmethod
    async def act(self, observation: dict) -> dict:
        """根据观察返回动作"""
        pass

    @abstractmethod
    async def reset(self):
        """重置智能体状态"""
        pass

    async def receive_message(self, message: AgentMessage):
        """处理接收到的消息"""
        pass

    async def send_message(self, receiver: str, content: dict):
        """发送消息给其他智能体"""
        pass
```

### 2. 日志规范

所有智能体决策必须记录完整日志：

```python
@log_decision
async def act(self, observation: dict) -> dict:
    # 决策逻辑
    decision = self.make_decision(observation)

    # 日志自动记录:
    # - 输入观察
    # - 决策过程
    # - 输出动作
    # - 时间戳
    # - 置信度

    return decision
```

### 3. 测试要求

- 单元测试覆盖率 > 80%
- 集成测试覆盖主要场景
- 仿真环境压力测试
- 对抗测试(异常输入)

## 部署配置

### 智能体资源配置

```yaml
# k8s deployment example
apiVersion: apps/v1
kind: Deployment
metadata:
  name: intent-parser-agent
spec:
  replicas: 2
  template:
    spec:
      containers:
      - name: agent
        image: grid-autopilot/intent-parser:latest
        resources:
          requests:
            memory: "2Gi"
            cpu: "1"
          limits:
            memory: "4Gi"
            cpu: "2"
        env:
        - name: LLM_ENDPOINT
          value: "http://llm-service:8080"
        - name: KAFKA_BROKERS
          value: "kafka:9092"
```

## 监控指标

| 指标 | 说明 | 告警阈值 |
|------|------|---------|
| agent_response_time | 响应时间 | > 5s |
| agent_error_rate | 错误率 | > 1% |
| agent_decision_accuracy | 决策准确率 | < 95% |
| agent_queue_depth | 任务队列深度 | > 100 |
