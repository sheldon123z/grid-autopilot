# ISDP AutoPilot Agents 使用文档

## 概述

本目录包含 ISDP（智能调度决策平台）自主巡航服务的三个核心 Agent，基于 LangGraph 框架实现，提供故障诊断、处置决策和计划编排能力。

### 三大核心 Agent

| Agent | 功能 | 输入 | 输出 | 架构特点 |
|-------|------|------|------|---------|
| **DiagnosisAgent** | 故障诊断 | 告警信息 | 诊断结果 | 线性流程 |
| **DecisionAgent** | 处置决策 | 诊断结果 | 处置方案 | 条件分支 |
| **SchedulingAgent** | 计划编排 | 处置方案 | 执行计划 | Human-in-the-Loop |

### 技术栈

- **框架**: LangGraph (基于 LangChain)
- **状态管理**: TypedDict + Annotated Reducers
- **LLM 集成**: LangChain LLM 抽象（支持 OpenAI、Azure OpenAI、Qwen 等）
- **持久化**: PostgreSQL Checkpointer
- **工具系统**: LangChain Tools

---

## Agent 详细说明

### 1. DiagnosisAgent（故障诊断代理）

#### 功能

分析电网告警信息，识别故障类型、定位故障设备和确定影响范围。

#### 状态定义

```python
class DiagnosisState(BaseState):
    """故障诊断状态"""
    # 继承自 BaseState
    messages: Annotated[Sequence[BaseMessage], add_messages]
    errors: Annotated[list[str], add_errors]
    status: AgentStatus

    # 业务字段
    alarm_id: str                          # 告警 ID
    alarm_data: dict                       # 告警原始数据
    device_topology: dict | None           # 设备拓扑
    diagnosis_result: dict | None          # 诊断结果
```

#### 执行流程

```
入口
  │
  ▼
收集告警 (collect_alarms)
  │
  ▼
获取拓扑 (fetch_topology)
  │
  ▼
LLM诊断 (llm_diagnosis)
  │
  ▼
结构化输出 (format_result)
  │
  ▼
结束
```

#### 关键节点

**1. CollectAlarmsNode** - 收集和预处理告警

```python
class CollectAlarmsNode(BaseNode[DiagnosisState]):
    async def execute(self, state: DiagnosisState) -> DiagnosisState:
        # 从告警系统获取详细信息
        alarm_detail = await alarm_service.get_alarm(state["alarm_id"])

        return {
            "status": AgentStatus.RUNNING,
            "alarm_data": alarm_detail
        }
```

**2. FetchTopologyNode** - 获取设备拓扑

```python
class FetchTopologyNode(BaseNode[DiagnosisState]):
    async def execute(self, state: DiagnosisState) -> DiagnosisState:
        device_id = state["alarm_data"]["device_id"]
        topology = await topology_service.get_device_topology(device_id)

        return {
            "status": AgentStatus.RUNNING,
            "device_topology": topology
        }
```

**3. LLMDiagnosisNode** - LLM 诊断分析

```python
class LLMDiagnosisNode(LLMNode[DiagnosisState]):
    def __init__(self):
        llm = ChatOpenAI(model="gpt-4", temperature=0)
        super().__init__(llm)

    async def prepare_messages(self, state: DiagnosisState) -> list[BaseMessage]:
        prompt = f"""
        你是电网故障诊断专家，请分析以下告警信息：

        告警数据：{state['alarm_data']}
        设备拓扑：{state['device_topology']}

        请给出：
        1. 故障类型
        2. 故障设备
        3. 影响范围
        4. 严重程度
        """
        return [SystemMessage(content="电网故障诊断"), HumanMessage(content=prompt)]

    async def process_response(
        self, state: DiagnosisState, response: BaseMessage
    ) -> DiagnosisState:
        # 解析 LLM 响应
        diagnosis = self._parse_diagnosis(response.content)
        return {
            "status": AgentStatus.RUNNING,
            "diagnosis_result": diagnosis
        }
```

**4. FormatResultNode** - 格式化输出

```python
class FormatResultNode(BaseNode[DiagnosisState]):
    async def execute(self, state: DiagnosisState) -> DiagnosisState:
        formatted = {
            "alarm_id": state["alarm_id"],
            "fault_type": state["diagnosis_result"]["fault_type"],
            "faulty_device": state["diagnosis_result"]["faulty_device"],
            "impact_scope": state["diagnosis_result"]["impact_scope"],
            "severity": state["diagnosis_result"]["severity"],
            "timestamp": datetime.now().isoformat()
        }
        return {
            "status": AgentStatus.COMPLETED,
            "diagnosis_result": formatted
        }
```

#### 使用示例

```python
from services.isdp.autopilot.agents.diagnosis_agent_v2 import create_diagnosis_agent

# 创建 Agent
agent = create_diagnosis_agent()

# 运行诊断
result = await agent.ainvoke({
    "alarm_id": "ALM-20260105-001",
    "status": AgentStatus.IDLE
})

print(result["diagnosis_result"])
# {
#   "fault_type": "短路故障",
#   "faulty_device": "10kV母线-1",
#   "impact_scope": "变电站A全站失电",
#   "severity": "高"
# }
```

---

### 2. DecisionAgent（处置决策代理）

#### 功能

基于诊断结果生成处置方案，支持多方案对比、风险评估和优先级排序。

#### 状态定义

```python
class DecisionState(BaseState):
    """处置决策状态"""
    messages: Annotated[Sequence[BaseMessage], add_messages]
    errors: Annotated[list[str], add_errors]
    status: AgentStatus

    # 业务字段
    diagnosis_result: dict                 # 诊断结果
    available_resources: list[dict]        # 可用资源
    candidate_plans: list[dict] | None     # 候选方案
    risk_assessment: dict | None           # 风险评估
    final_plan: dict | None                # 最终方案
```

#### 执行流程

```
入口
  │
  ▼
获取资源 (fetch_resources)
  │
  ▼
生成候选方案 (generate_plans)
  │
  ▼
风险评估 (assess_risk)
  │
  ▼
选择方案? ─────┐
  │ 是         │ 否
  ▼            ▼
LLM选择      人工选择
  │            │
  └────┬───────┘
       ▼
格式化输出
  │
  ▼
结束
```

#### 关键节点

**1. FetchResourcesNode** - 获取可用资源

```python
class FetchResourcesNode(BaseNode[DecisionState]):
    async def execute(self, state: DecisionState) -> DecisionState:
        # 查询可用的抢修队伍、备件等
        resources = await resource_service.get_available_resources(
            fault_type=state["diagnosis_result"]["fault_type"],
            location=state["diagnosis_result"]["location"]
        )
        return {
            "status": AgentStatus.RUNNING,
            "available_resources": resources
        }
```

**2. GeneratePlansNode** - 生成候选方案（LLM）

```python
class GeneratePlansNode(LLMNode[DecisionState]):
    async def prepare_messages(self, state: DecisionState) -> list[BaseMessage]:
        prompt = f"""
        根据故障诊断结果和可用资源，生成3个处置方案：

        诊断结果：{state['diagnosis_result']}
        可用资源：{state['available_resources']}

        每个方案包括：
        1. 处置步骤
        2. 所需资源
        3. 预计时间
        4. 风险等级
        """
        return [SystemMessage(content="电网故障处置专家"), HumanMessage(content=prompt)]

    async def process_response(
        self, state: DecisionState, response: BaseMessage
    ) -> DecisionState:
        plans = self._parse_plans(response.content)
        return {
            "status": AgentStatus.RUNNING,
            "candidate_plans": plans
        }
```

**3. AssessRiskNode** - 风险评估

```python
class AssessRiskNode(BaseNode[DecisionState]):
    async def execute(self, state: DecisionState) -> DecisionState:
        risk_results = []
        for plan in state["candidate_plans"]:
            risk = await risk_service.assess_plan(plan)
            risk_results.append({
                "plan_id": plan["id"],
                "risk_score": risk["score"],
                "risk_factors": risk["factors"]
            })

        return {
            "status": AgentStatus.RUNNING,
            "risk_assessment": {"plans": risk_results}
        }
```

**4. 条件路由** - 自动选择 vs 人工选择

```python
def route_by_risk(state: DecisionState) -> str:
    """根据风险等级决定是否需要人工介入"""
    max_risk = max(
        plan["risk_score"]
        for plan in state["risk_assessment"]["plans"]
    )

    if max_risk > 0.7:  # 高风险需要人工选择
        return "manual_selection"
    return "auto_selection"
```

**5. AutoSelectionNode** - 自动选择（LLM）

```python
class AutoSelectionNode(LLMNode[DecisionState]):
    async def prepare_messages(self, state: DecisionState) -> list[BaseMessage]:
        prompt = f"""
        从以下候选方案中选择最优方案：

        候选方案：{state['candidate_plans']}
        风险评估：{state['risk_assessment']}

        选择标准：风险最低、时间最短、资源消耗最少
        """
        return [SystemMessage(content="决策专家"), HumanMessage(content=prompt)]

    async def process_response(
        self, state: DecisionState, response: BaseMessage
    ) -> DecisionState:
        selected_plan = self._parse_selection(response.content)
        return {
            "status": AgentStatus.COMPLETED,
            "final_plan": selected_plan
        }
```

#### 使用示例

```python
from services.isdp.autopilot.agents.decision_agent_v2 import create_decision_agent

# 创建 Agent
agent = create_decision_agent()

# 运行决策
result = await agent.ainvoke({
    "diagnosis_result": {
        "fault_type": "短路故障",
        "faulty_device": "10kV母线-1",
        "severity": "高"
    },
    "status": AgentStatus.IDLE
})

print(result["final_plan"])
# {
#   "plan_id": "PLAN-001",
#   "steps": [
#     "隔离故障母线",
#     "切换至备用电源",
#     "派遣抢修队伍"
#   ],
#   "estimated_time": "2小时",
#   "risk_level": "中"
# }
```

---

### 3. SchedulingAgent（计划编排代理）

#### 功能

将处置方案转化为可执行的调度计划，包括任务分解、资源分配、时序编排，支持 Human-in-the-Loop 审核。

#### 状态定义

```python
class SchedulingState(BaseState):
    """计划编排状态"""
    messages: Annotated[Sequence[BaseMessage], add_messages]
    errors: Annotated[list[str], add_errors]
    status: AgentStatus

    # 业务字段
    disposal_plan: dict                    # 处置方案
    task_breakdown: list[dict] | None      # 任务分解
    resource_allocation: dict | None       # 资源分配
    execution_schedule: dict | None        # 执行计划
    approval_status: str | None            # 审批状态
    ticket_id: str | None                  # 工作票 ID
```

#### 执行流程（带 HITL）

```
入口
  │
  ▼
任务分解 (decompose_tasks)
  │
  ▼
资源分配 (allocate_resources)
  │
  ▼
生成时序 (generate_schedule)
  │
  ▼
[暂停] 等待人工审核 ⏸
  │
  │ (人工审核通过)
  ▼
生成工作票 (generate_ticket)
  │
  ▼
下发计划 (dispatch_plan)
  │
  ▼
结束
```

#### 关键节点

**1. DecomposeTasksNode** - 任务分解（LLM）

```python
class DecomposeTasksNode(LLMNode[SchedulingState]):
    async def prepare_messages(self, state: SchedulingState) -> list[BaseMessage]:
        prompt = f"""
        将处置方案分解为具体任务：

        方案：{state['disposal_plan']}

        输出格式：
        - 任务名称
        - 任务类型（操作/检查/通知）
        - 前置任务
        - 预计耗时
        """
        return [SystemMessage(content="调度专家"), HumanMessage(content=prompt)]

    async def process_response(
        self, state: SchedulingState, response: BaseMessage
    ) -> SchedulingState:
        tasks = self._parse_tasks(response.content)
        return {
            "status": AgentStatus.RUNNING,
            "task_breakdown": tasks
        }
```

**2. AllocateResourcesNode** - 资源分配

```python
class AllocateResourcesNode(BaseNode[SchedulingState]):
    async def execute(self, state: SchedulingState) -> SchedulingState:
        allocation = {}
        for task in state["task_breakdown"]:
            # 为每个任务分配资源
            resources = await resource_service.allocate(
                task_type=task["type"],
                required_skills=task["required_skills"]
            )
            allocation[task["id"]] = resources

        return {
            "status": AgentStatus.RUNNING,
            "resource_allocation": allocation
        }
```

**3. GenerateScheduleNode** - 生成时序（关键路径算法）

```python
class GenerateScheduleNode(BaseNode[SchedulingState]):
    async def execute(self, state: SchedulingState) -> SchedulingState:
        # 使用关键路径法（CPM）计算最优时序
        scheduler = CriticalPathScheduler()
        schedule = scheduler.compute(
            tasks=state["task_breakdown"],
            allocations=state["resource_allocation"]
        )

        return {
            "status": AgentStatus.PAUSED,  # 等待审核
            "execution_schedule": schedule
        }
```

**4. Human-in-the-Loop 审核**

```python
# 编译时设置中断点
graph = builder.compile(
    checkpointer=checkpointer,
    interrupt_before=["generate_ticket"]  # 在生成工作票前暂停
)

# 运行流程
config = {"configurable": {"thread_id": "schedule-001"}}

# 首次运行（暂停在审核点）
result = await graph.ainvoke(initial_state, config)
print(result["status"])  # AgentStatus.PAUSED
print(result["execution_schedule"])  # 查看待审核的计划

# 人工审核
# ... 调度员查看计划，确认无误 ...

# 继续执行
final_result = await graph.ainvoke(result, config)
print(final_result["ticket_id"])  # 生成的工作票 ID
```

**5. GenerateTicketNode** - 生成工作票

```python
class GenerateTicketNode(BaseNode[SchedulingState]):
    async def execute(self, state: SchedulingState) -> SchedulingState:
        # 生成符合规范的工作票
        ticket = await ticket_service.create_ticket(
            plan=state["disposal_plan"],
            schedule=state["execution_schedule"],
            resources=state["resource_allocation"]
        )

        return {
            "status": AgentStatus.RUNNING,
            "ticket_id": ticket["id"]
        }
```

**6. DispatchPlanNode** - 下发计划

```python
class DispatchPlanNode(BaseNode[SchedulingState]):
    async def execute(self, state: SchedulingState) -> SchedulingState:
        # 下发到执行系统
        await dispatch_service.send_to_execution(
            ticket_id=state["ticket_id"],
            schedule=state["execution_schedule"]
        )

        return {
            "status": AgentStatus.COMPLETED
        }
```

#### 使用示例（带 HITL）

```python
from services.isdp.autopilot.agents.scheduling_agent_v2 import create_scheduling_agent
from shared.agent.memory import GridPostgresCheckpointer

# 创建 Agent（带持久化）
checkpointer = GridPostgresCheckpointer("postgresql://...")
agent = create_scheduling_agent(checkpointer=checkpointer)

# 首次运行（暂停在审核点）
config = {"configurable": {"thread_id": "schedule-001"}}
result = await agent.ainvoke({
    "disposal_plan": {
        "plan_id": "PLAN-001",
        "steps": [...]
    },
    "status": AgentStatus.IDLE
}, config)

# 检查状态
assert result["status"] == AgentStatus.PAUSED
print("计划已生成，等待审核...")
print(result["execution_schedule"])

# 模拟人工审核过程
# 1. 查看计划详情
schedule = result["execution_schedule"]
for task in schedule["tasks"]:
    print(f"{task['name']}: {task['start_time']} - {task['end_time']}")

# 2. 调度员确认
approval = input("是否批准该计划？(yes/no): ")
if approval.lower() == "yes":
    # 继续执行
    final_result = await agent.ainvoke(result, config)
    print(f"计划已下发，工作票号：{final_result['ticket_id']}")
else:
    print("计划已拒绝，需要重新生成")
```

---

## LLM 集成配置

### 1. 配置 LLM Provider

所有 Agent 默认使用 LangChain 的 LLM 抽象，支持多种 Provider：

#### OpenAI

```python
from langchain_openai import ChatOpenAI

llm = ChatOpenAI(
    model="gpt-4",
    temperature=0,
    api_key="your-api-key"
)
```

#### Azure OpenAI

```python
from langchain_openai import AzureChatOpenAI

llm = AzureChatOpenAI(
    azure_endpoint="https://your-endpoint.openai.azure.com/",
    api_key="your-api-key",
    api_version="2024-02-01",
    deployment_name="gpt-4"
)
```

#### Qwen（通义千问）

```python
from langchain_community.chat_models import QianfanChatEndpoint

llm = QianfanChatEndpoint(
    qianfan_ak="your-ak",
    qianfan_sk="your-sk",
    model="ERNIE-Bot-4"
)
```

#### 本地部署 LLM（vLLM）

```python
from langchain_community.llms import VLLM

llm = VLLM(
    model="Qwen/Qwen2.5-72B-Instruct",
    vllm_kwargs={
        "tensor_parallel_size": 4,
        "gpu_memory_utilization": 0.9
    }
)
```

### 2. 在 Agent 中配置 LLM

#### 方式 1: 创建时传入

```python
from services.isdp.autopilot.agents.diagnosis_agent_v2 import create_diagnosis_agent
from langchain_openai import ChatOpenAI

llm = ChatOpenAI(model="gpt-4", temperature=0)
agent = create_diagnosis_agent(llm=llm)
```

#### 方式 2: 环境变量配置

```bash
# .env
OPENAI_API_KEY=your-api-key
OPENAI_MODEL=gpt-4
OPENAI_TEMPERATURE=0
```

```python
from langchain_openai import ChatOpenAI

# 自动从环境变量读取
llm = ChatOpenAI()
agent = create_diagnosis_agent(llm=llm)
```

#### 方式 3: 配置文件

```yaml
# config/llm.yaml
llm:
  provider: openai
  model: gpt-4
  temperature: 0
  max_tokens: 2048
```

```python
import yaml
from langchain_openai import ChatOpenAI

with open("config/llm.yaml") as f:
    config = yaml.safe_load(f)

llm = ChatOpenAI(**config["llm"])
agent = create_diagnosis_agent(llm=llm)
```

### 3. 多 LLM 场景

不同 Agent 使用不同 LLM：

```python
# 诊断使用快速模型
diagnosis_llm = ChatOpenAI(model="gpt-3.5-turbo")
diagnosis_agent = create_diagnosis_agent(llm=diagnosis_llm)

# 决策使用强大模型
decision_llm = ChatOpenAI(model="gpt-4")
decision_agent = create_decision_agent(llm=decision_llm)

# 编排使用本地模型
scheduling_llm = VLLM(model="Qwen2.5-72B-Instruct")
scheduling_agent = create_scheduling_agent(llm=scheduling_llm)
```

---

## Human-in-the-Loop 使用指南

### 1. 基础用法

#### 在编译时指定中断点

```python
from shared.agent.memory import GridPostgresCheckpointer

checkpointer = GridPostgresCheckpointer("postgresql://...")
graph = builder.compile(
    checkpointer=checkpointer,
    interrupt_before=["critical_action"]  # 在关键动作前暂停
)
```

#### 运行和恢复

```python
config = {"configurable": {"thread_id": "task-001"}}

# 首次运行（暂停）
result = await graph.ainvoke(initial_state, config)
assert result["status"] == AgentStatus.PAUSED

# 人工审核
print("请审核：", result["pending_action"])

# 继续执行
final_result = await graph.ainvoke(result, config)
```

### 2. 使用 `interrupt()` 函数

在节点内部动态请求人工输入：

```python
from langgraph.types import interrupt

class ReviewNode(BaseNode[MyState]):
    async def execute(self, state: MyState) -> MyState:
        # 请求人工决策
        approved = interrupt({
            "type": "approval_required",
            "data": state["plan"],
            "question": "是否批准该计划？"
        })

        if approved:
            return {"status": AgentStatus.RUNNING}
        else:
            return {"status": AgentStatus.FAILED, "errors": ["Plan rejected"]}
```

### 3. 实际场景：SchedulingAgent 审核流程

```python
async def run_scheduling_with_approval(disposal_plan: dict):
    """运行计划编排（带人工审核）"""
    from services.isdp.autopilot.agents.scheduling_agent_v2 import create_scheduling_agent
    from shared.agent.memory import GridPostgresCheckpointer

    # 创建 Agent
    checkpointer = GridPostgresCheckpointer("postgresql://...")
    agent = create_scheduling_agent(checkpointer=checkpointer)

    # 配置
    config = {
        "configurable": {
            "thread_id": f"schedule-{disposal_plan['plan_id']}"
        }
    }

    # 首次运行（生成计划并暂停）
    result = await agent.ainvoke({
        "disposal_plan": disposal_plan,
        "status": AgentStatus.IDLE
    }, config)

    # 检查是否暂停
    if result["status"] == AgentStatus.PAUSED:
        print("=" * 60)
        print("计划已生成，请审核：")
        print("=" * 60)

        # 显示计划详情
        schedule = result["execution_schedule"]
        print(f"总任务数：{len(schedule['tasks'])}")
        print(f"预计完成时间：{schedule['completion_time']}")
        print("\n任务列表：")
        for task in schedule["tasks"]:
            print(f"  - {task['name']}: {task['start_time']} - {task['end_time']}")

        # 等待调度员确认
        approval = input("\n是否批准该计划？(yes/no): ")

        if approval.lower() == "yes":
            # 继续执行
            final_result = await agent.ainvoke(result, config)
            return {
                "status": "approved",
                "ticket_id": final_result["ticket_id"]
            }
        else:
            return {"status": "rejected", "reason": "调度员拒绝"}
    else:
        # 未暂停（不应该发生）
        return {"status": "error", "message": "未进入审核流程"}

# 使用
result = await run_scheduling_with_approval({
    "plan_id": "PLAN-001",
    "steps": [...]
})
print(result)
```

### 4. Web 界面集成

将 HITL 集成到 Web 界面：

```python
from fastapi import FastAPI, WebSocket
from shared.agent.memory import GridPostgresCheckpointer

app = FastAPI()
checkpointer = GridPostgresCheckpointer("postgresql://...")

@app.post("/api/scheduling/start")
async def start_scheduling(disposal_plan: dict):
    """启动计划编排"""
    agent = create_scheduling_agent(checkpointer=checkpointer)
    config = {"configurable": {"thread_id": disposal_plan["plan_id"]}}

    result = await agent.ainvoke({
        "disposal_plan": disposal_plan,
        "status": AgentStatus.IDLE
    }, config)

    return {
        "status": result["status"],
        "schedule": result.get("execution_schedule")
    }

@app.post("/api/scheduling/approve/{plan_id}")
async def approve_plan(plan_id: str):
    """批准计划"""
    agent = create_scheduling_agent(checkpointer=checkpointer)
    config = {"configurable": {"thread_id": plan_id}}

    # 恢复状态
    state = await checkpointer.aget(config)

    # 继续执行
    final_result = await agent.ainvoke(state["values"], config)

    return {
        "status": "approved",
        "ticket_id": final_result["ticket_id"]
    }
```

---

## 工作流编排示例

### 完整故障处置流程

将三个 Agent 串联，实现端到端的故障处置自动化：

```python
from services.isdp.autopilot.agents import (
    create_diagnosis_agent,
    create_decision_agent,
    create_scheduling_agent
)
from shared.agent.core import AgentStatus
from shared.agent.memory import GridPostgresCheckpointer

async def full_fault_handling_workflow(alarm_id: str):
    """完整故障处置流程"""

    # 1. 故障诊断
    print("步骤 1: 故障诊断...")
    diagnosis_agent = create_diagnosis_agent()
    diagnosis_result = await diagnosis_agent.ainvoke({
        "alarm_id": alarm_id,
        "status": AgentStatus.IDLE
    })

    if diagnosis_result["status"] != AgentStatus.COMPLETED:
        return {"error": "诊断失败", "details": diagnosis_result["errors"]}

    print(f"诊断完成: {diagnosis_result['diagnosis_result']['fault_type']}")

    # 2. 处置决策
    print("\n步骤 2: 处置决策...")
    decision_agent = create_decision_agent()
    decision_result = await decision_agent.ainvoke({
        "diagnosis_result": diagnosis_result["diagnosis_result"],
        "status": AgentStatus.IDLE
    })

    if decision_result["status"] != AgentStatus.COMPLETED:
        return {"error": "决策失败", "details": decision_result["errors"]}

    print(f"方案已选定: {decision_result['final_plan']['plan_id']}")

    # 3. 计划编排（带 HITL）
    print("\n步骤 3: 计划编排...")
    checkpointer = GridPostgresCheckpointer("postgresql://...")
    scheduling_agent = create_scheduling_agent(checkpointer=checkpointer)

    config = {"configurable": {"thread_id": alarm_id}}
    scheduling_result = await scheduling_agent.ainvoke({
        "disposal_plan": decision_result["final_plan"],
        "status": AgentStatus.IDLE
    }, config)

    # 等待人工审核
    if scheduling_result["status"] == AgentStatus.PAUSED:
        print("\n计划已生成，等待调度员审核...")
        print(scheduling_result["execution_schedule"])

        # 模拟人工审核
        approval = input("是否批准？(yes/no): ")
        if approval.lower() == "yes":
            # 继续执行
            final_result = await scheduling_agent.ainvoke(scheduling_result, config)
            print(f"\n计划已下发，工作票号：{final_result['ticket_id']}")
            return {
                "status": "success",
                "ticket_id": final_result["ticket_id"]
            }
        else:
            return {"status": "rejected", "reason": "调度员拒绝"}
    else:
        return {"error": "计划编排失败", "details": scheduling_result["errors"]}

# 运行
result = await full_fault_handling_workflow("ALM-20260105-001")
print(f"\n最终结果: {result}")
```

---

## 测试和调试

### 1. 单元测试

```python
import pytest
from unittest.mock import AsyncMock, patch
from services.isdp.autopilot.agents.diagnosis_agent_v2 import create_diagnosis_agent
from shared.agent.core import AgentStatus

@pytest.mark.asyncio
async def test_diagnosis_agent():
    """测试诊断 Agent"""
    agent = create_diagnosis_agent()

    # Mock 外部依赖
    with patch("services.alarm_service.get_alarm") as mock_alarm:
        mock_alarm.return_value = {
            "alarm_id": "ALM-001",
            "device_id": "DEV-001",
            "type": "overcurrent"
        }

        # 运行 Agent
        result = await agent.ainvoke({
            "alarm_id": "ALM-001",
            "status": AgentStatus.IDLE
        })

        # 验证结果
        assert result["status"] == AgentStatus.COMPLETED
        assert "diagnosis_result" in result
        assert result["diagnosis_result"]["fault_type"] is not None
```

### 2. 集成测试

```python
@pytest.mark.asyncio
async def test_full_workflow():
    """测试完整工作流"""
    result = await full_fault_handling_workflow("ALM-TEST-001")
    assert result["status"] in ["success", "rejected"]
    if result["status"] == "success":
        assert "ticket_id" in result
```

### 3. 调试技巧

#### 启用详细日志

```python
import logging

logging.basicConfig(level=logging.DEBUG)
logging.getLogger("langgraph").setLevel(logging.DEBUG)
logging.getLogger("langchain").setLevel(logging.DEBUG)
```

#### 使用 LangSmith 追踪

```python
import os

os.environ["LANGCHAIN_TRACING_V2"] = "true"
os.environ["LANGCHAIN_API_KEY"] = "your-api-key"
os.environ["LANGCHAIN_PROJECT"] = "grid-autopilot"

# 运行时自动上传追踪
result = await agent.ainvoke(state)
```

#### 查看中间状态

```python
# 使用流式输出
async for event in agent.astream(state, config):
    print(f"Event: {event}")
```

---

## 性能优化

### 1. LLM 调用优化

#### 启用缓存

```python
from langchain.cache import SQLiteCache
from langchain.globals import set_llm_cache

set_llm_cache(SQLiteCache(database_path=".langchain.db"))
```

#### 批量调用

```python
# 使用 LLM.batch() 批量处理
llm = ChatOpenAI(model="gpt-4")
results = await llm.abatch([
    [HumanMessage(content="Query 1")],
    [HumanMessage(content="Query 2")],
    [HumanMessage(content="Query 3")]
])
```

### 2. 并行执行

LangGraph 自动并行执行无依赖的节点：

```python
# 这两个节点会并行执行
builder.add_phase("fetch_topology", FetchTopologyNode(), next_phase="merge")
builder.add_phase("fetch_resources", FetchResourcesNode(), next_phase="merge")
builder.add_phase("merge", MergeNode(), next_phase=None)
```

### 3. 数据库连接池

```python
from asyncpg import create_pool

# 创建连接池
db_pool = await create_pool(
    "postgresql://...",
    min_size=10,
    max_size=50
)

# 在节点中使用
class DatabaseNode(BaseNode[MyState]):
    def __init__(self, db_pool):
        self.db_pool = db_pool

    async def execute(self, state: MyState) -> MyState:
        async with self.db_pool.acquire() as conn:
            result = await conn.fetch("SELECT ...")
        return {"result": result}
```

---

## 常见问题

### Q1: Agent 执行失败如何排查？

**A**: 检查以下几点：
1. 查看 `errors` 字段: `result["errors"]`
2. 启用详细日志（见调试技巧）
3. 使用 LangSmith 追踪执行流程
4. 检查 LLM API 配额和网络连接

### Q2: Human-in-the-Loop 状态丢失？

**A**: 确保使用了 Checkpointer：
```python
checkpointer = GridPostgresCheckpointer("postgresql://...")
graph = builder.compile(checkpointer=checkpointer)
```

### Q3: LLM 响应格式不符合预期？

**A**: 使用结构化输出：
```python
from langchain_core.output_parsers import PydanticOutputParser
from pydantic import BaseModel

class DiagnosisOutput(BaseModel):
    fault_type: str
    faulty_device: str

parser = PydanticOutputParser(pydantic_object=DiagnosisOutput)
prompt = prompt_template + parser.get_format_instructions()
```

### Q4: 如何限制 Agent 执行时间？

**A**: 使用 `asyncio.timeout()`：
```python
import asyncio

try:
    async with asyncio.timeout(300):  # 5分钟超时
        result = await agent.ainvoke(state)
except asyncio.TimeoutError:
    print("Agent 执行超时")
```

---

## 相关文档

- [Agent 模块使用指南](../../../../shared/agent/README.md)
- [项目架构文档](../../../../docs/ARCHITECTURE.md)
- [LangGraph 官方文档](https://langchain-ai.github.io/langgraph/)

---

## 贡献指南

欢迎贡献新 Agent 或改进现有 Agent！请遵循以下规范：

1. 继承 `BaseNode[TState]` 实现节点
2. 使用 TypedDict 定义状态
3. 添加完整的类型注解
4. 编写单元测试（覆盖率 >= 80%）
5. 更新本文档

---

## License

本项目采用 [项目许可证] 许可。详见 LICENSE 文件。
