# Agent Design Prompt

设计新智能体时，请遵循以下指南：

## 1. 明确智能体职责

- 智能体应有单一、明确的职责
- 避免创建"上帝"智能体
- 职责边界应清晰

## 2. 定义输入输出

```python
class Agent:
    def act(self, observation: Observation) -> Action:
        """
        输入: 观察 (状态、历史、上下文)
        输出: 动作 (决策、响应)
        """
        pass
```

## 3. 状态管理

- 明确智能体的内部状态
- 状态应可序列化（用于持久化和恢复）
- 考虑状态的生命周期

## 4. 通信协议

- 使用标准消息格式
- 定义消息类型和优先级
- 考虑异步通信场景

## 5. 安全约束

### 必须实现
- 授权检查
- 输入验证
- 输出过滤
- 审计日志

### 建议实现
- 速率限制
- 熔断机制
- 超时处理

## 6. 可观测性

- 结构化日志
- 指标暴露
- 追踪集成

## 7. 测试策略

- 单元测试：独立测试智能体逻辑
- 集成测试：测试智能体间协作
- 仿真测试：在模拟环境中测试

## 模板代码

```python
from abc import ABC, abstractmethod
from typing import TypeVar, Generic

Observation = TypeVar('Observation')
Action = TypeVar('Action')

class BaseAgent(ABC, Generic[Observation, Action]):
    def __init__(self, agent_id: str, config: dict):
        self.agent_id = agent_id
        self.config = config
        self.logger = get_logger(agent_id)

    @abstractmethod
    async def act(self, observation: Observation) -> Action:
        pass

    @abstractmethod
    async def reset(self) -> None:
        pass

    async def receive_message(self, message: Message) -> None:
        self.logger.info(f"Received: {message}")
        # 处理消息逻辑

    async def send_message(self, receiver: str, content: dict) -> None:
        message = Message(
            sender=self.agent_id,
            receiver=receiver,
            content=content
        )
        await self.message_bus.publish(message)
```
