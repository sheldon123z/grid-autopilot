# Prompt System Documentation

## 目录结构

```
prompts/
├── README.md                      # 本文档
├── system/
│   └── global.md                  # 全局系统Prompt
├── router/
│   └── intent_router.md           # 意图路由Prompt
├── modules/
│   ├── gmcp/
│   │   └── system.md              # GMCP模块系统Prompt
│   ├── isdp/
│   │   └── system.md              # ISDP模块系统Prompt
│   └── fcds/
│       └── system.md              # FCDS模块系统Prompt
├── playbooks/
│   ├── patrol.md                  # 设备巡检Playbook
│   ├── fault_diagnosis.md         # 故障诊断处置Playbook
│   ├── ticket_generation.md       # 票据生成Playbook
│   ├── risk_assessment.md         # 风险评估Playbook
│   └── report_generation.md       # 报告生成Playbook
├── tools/
│   └── tool_definitions.md        # 工具定义文档
└── formatter/
    └── card_formatter.md          # 结果格式化Prompt
```

## Prompt层次结构

```
┌─────────────────────────────────────────────────────┐
│                  Global System Prompt                │
│  (system/global.md)                                  │
│  角色定义、安全约束、权限边界、输出结构                   │
└─────────────────────────────────────────────────────┘
                          │
                          ▼
┌─────────────────────────────────────────────────────┐
│                    Router Prompt                     │
│  (router/intent_router.md)                          │
│  模块识别、任务类型判断、执行路径选择                    │
└─────────────────────────────────────────────────────┘
                          │
          ┌───────────────┼───────────────┐
          ▼               ▼               ▼
┌─────────────────┐ ┌─────────────────┐ ┌─────────────────┐
│  GMCP Module    │ │  ISDP Module    │ │  FCDS Module    │
│  (modules/gmcp/)│ │  (modules/isdp/)│ │  (modules/fcds/)│
└─────────────────┘ └─────────────────┘ └─────────────────┘
          │               │               │
          └───────────────┼───────────────┘
                          ▼
┌─────────────────────────────────────────────────────┐
│                Task/Playbook Prompts                 │
│  (playbooks/*.md)                                   │
│  标准化任务执行流程                                    │
└─────────────────────────────────────────────────────┘
                          │
                          ▼
┌─────────────────────────────────────────────────────┐
│                    Tool Prompts                      │
│  (tools/tool_definitions.md)                        │
│  工具参数、前置条件、错误处理                          │
└─────────────────────────────────────────────────────┘
                          │
                          ▼
┌─────────────────────────────────────────────────────┐
│                  Formatter Prompt                    │
│  (formatter/card_formatter.md)                      │
│  结果格式化、UI卡片生成                               │
└─────────────────────────────────────────────────────┘
```

## 使用指南

### 1. 全局系统Prompt

在每次对话开始时加载，定义Agent的角色、职责和约束。

```python
with open('prompts/system/global.md', 'r') as f:
    system_prompt = f.read()
```

### 2. 意图路由

用户输入后，首先通过Router Prompt识别意图：

```python
routing_prompt = load_prompt('prompts/router/intent_router.md')
result = await llm.ainvoke(routing_prompt.format(
    user_message=user_input,
    context=session_context
))
```

### 3. 模块Prompt

根据路由结果加载对应模块的Prompt：

```python
module = routing_result['module']  # GMCP/ISDP/FCDS
module_prompt = load_prompt(f'prompts/modules/{module.lower()}/system.md')
```

### 4. Playbook选择

根据任务类型选择对应的Playbook：

```python
playbook_mapping = {
    'patrol': 'prompts/playbooks/patrol.md',
    'fault_diagnosis': 'prompts/playbooks/fault_diagnosis.md',
    'ticket_generation': 'prompts/playbooks/ticket_generation.md',
    'risk_assessment': 'prompts/playbooks/risk_assessment.md',
    'report_generation': 'prompts/playbooks/report_generation.md',
}
```

### 5. 结果格式化

任务完成后，使用Formatter Prompt生成UI卡片：

```python
formatter_prompt = load_prompt('prompts/formatter/card_formatter.md')
cards = await llm.ainvoke(formatter_prompt.format(
    task=task_definition,
    results=tool_results,
    context=session_context
))
```

## Prompt变量说明

### 通用变量

| 变量 | 类型 | 描述 |
|------|------|------|
| {user_message} | string | 用户输入消息 |
| {context} | object | 会话上下文 |
| {task} | object | 任务定义 |
| {results} | array | 工具执行结果 |

### 上下文对象结构

```json
{
  "session_id": "会话ID",
  "user_id": "用户ID",
  "current_module": "当前模块",
  "selected_equipment": ["已选设备"],
  "active_alarms": ["活动告警"],
  "recent_operations": ["最近操作"],
  "permissions": ["用户权限"]
}
```

## 扩展指南

### 添加新模块Prompt

1. 在 `modules/` 下创建新目录
2. 创建 `system.md` 定义模块职责和工具
3. 更新 Router Prompt 添加新模块的路由规则

### 添加新Playbook

1. 在 `playbooks/` 下创建新的 `.md` 文件
2. 按照标准格式定义：
   - 基本信息
   - 触发条件
   - 输入参数
   - 执行步骤
   - 输出卡片
   - 异常处理

### 添加新工具

1. 在 `tools/tool_definitions.md` 添加工具定义
2. 包含：描述、HTTP端点、参数、返回值、错误处理
3. 更新相关模块Prompt的工具列表

## 版本管理

- 所有Prompt文件纳入Git版本控制
- 重大变更需要更新版本号
- 保持向后兼容性

## 相关文档

- [Chat-Driven Agent Specification](../specs/chat-driven-agent-specification.md) - 完整设计规范
- [Quick Actions Configuration](../services/isdp/human-ai/frontend/src/config/quickActions.ts) - 快捷操作配置
