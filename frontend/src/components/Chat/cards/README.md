# Chat 卡片系统

Grid AutoPilot 的结构化业务卡片渲染系统,用于在聊天界面展示任务、计划、风险评估等复杂信息。

---

## 📋 目录

- [概述](#概述)
- [可用卡片](#可用卡片)
- [使用指南](#使用指南)
- [开发新卡片](#开发新卡片)
- [卡片动作系统](#卡片动作系统)
- [API 参考](#api-参考)

---

## 概述

卡片系统提供了一套标准化的组件,用于在 Chat 界面中渲染结构化的业务数据。每种卡片类型针对特定的业务场景设计,具有一致的交互模式和样式。

### 架构

```
cards/
├── CardRegistry.tsx          # 卡片注册中心
├── CardBase.tsx              # 基础卡片组件
├── CardActionHandler.ts      # 动作处理器
└── [业务卡片组件].tsx       # 具体卡片实现
```

### 核心特性

- **统一的卡片容器** - 所有卡片基于 `CardBase` 组件
- **展开/折叠** - 支持可选的展开折叠功能
- **动作按钮** - 每个卡片可配置多个动作按钮
- **主题变体** - 支持 default/success/warning/error/info 五种主题
- **类型安全** - 完整的 TypeScript 类型定义

---

## 可用卡片

### 1. TaskCard - 任务卡片

显示从自然语言提取的任务定义。

**适用场景**: 任务意图解析、任务分配、任务跟踪

**数据结构**:
```typescript
interface TaskCardContent {
  task_id: string;
  task_type: string;
  title: string;
  description: string;
  scope: {
    regions?: string[];
    device_types?: string[];
    time_range?: { start: string; end: string };
    equipment_ids?: string[];
  };
  priority: 'high' | 'medium' | 'low';
  risk_level: 'critical' | 'high' | 'medium' | 'low' | 'unknown';
  focus_areas?: string[];
  expected_outputs?: string[];
}
```

**示例**:
```json
{
  "card_id": "task-001",
  "card_type": "task",
  "title": "220kV主变负荷分析",
  "content": {
    "task_id": "T20260116001",
    "task_type": "power_analysis",
    "description": "分析220kV变电站主变负荷情况",
    "scope": {
      "regions": ["华北电网"],
      "device_types": ["transformer"]
    },
    "priority": "high",
    "risk_level": "medium"
  }
}
```

---

### 2. PlanCard - 计划卡片

显示生成的调度计划或操作步骤。

**适用场景**: 操作计划展示、步骤确认

**数据结构**:
```typescript
interface PlanCardContent {
  plan_id: string;
  plan_type: string;
  operations: Array<{
    step: number;
    operation: string;
    equipment_id: string;
    description: string;
    preconditions?: string[];
    duration_minutes?: number;
  }>;
  total_duration_minutes?: number;
  constraints?: string[];
  safety_considerations?: string[];
}
```

---

### 3. ExecutionLogCard - 执行日志卡片

显示工具执行结果和日志。

**适用场景**: 工具调用结果、执行状态跟踪

**数据结构**:
```typescript
interface ExecutionLogCardContent {
  execution_id: string;
  tool_name: string;
  status: 'running' | 'success' | 'error' | 'timeout';
  start_time: string;
  end_time?: string;
  input_params?: Record<string, unknown>;
  output?: Record<string, unknown>;
  error_message?: string;
  logs?: Array<{
    timestamp: string;
    level: 'info' | 'warning' | 'error';
    message: string;
  }>;
}
```

---

### 4. AlarmClusterCard - 告警聚类卡片

显示告警汇聚和关联分析结果。

**适用场景**: 告警分析、故障定位

**数据结构**:
```typescript
interface AlarmClusterCardContent {
  cluster_id: string;
  alarm_count: number;
  severity: 'critical' | 'major' | 'minor' | 'warning';
  first_alarm_time: string;
  last_alarm_time: string;
  affected_devices: Array<{
    device_id: string;
    device_name: string;
    device_type: string;
  }>;
  probable_cause?: string;
  correlation_pattern?: string;
}
```

---

### 5. TopologyLocateCard - 拓扑定位卡片

显示拓扑分析和设备定位结果。

**适用场景**: 设备查找、拓扑路径分析

**数据结构**:
```typescript
interface TopologyLocateCardContent {
  query: string;
  matched_devices: Array<{
    device_id: string;
    device_name: string;
    device_type: string;
    voltage_level: string;
    location: string;
    confidence: number;
  }>;
  topology_path?: Array<{
    device_id: string;
    connection_type: string;
  }>;
}
```

---

### 6. TicketDraftCard - 票据草稿卡片

显示生成的操作票据草稿。

**适用场景**: 操作票生成、票据审核

**数据结构**:
```typescript
interface TicketDraftCardContent {
  ticket_id: string;
  ticket_type: string;
  operations: Array<{
    sequence: number;
    operation: string;
    operator_actions: string[];
    monitor_actions: string[];
  }>;
  safety_measures: string[];
  recovery_plan?: string;
}
```

---

### 7. RiskAssessmentCard - 风险评估卡片

显示风险校核和评估结果。

**适用场景**: 风险分析、安全校核

**数据结构**:
```typescript
interface RiskAssessmentCardContent {
  assessment_id: string;
  overall_risk: 'low' | 'medium' | 'high' | 'critical';
  risk_items: Array<{
    category: string;
    description: string;
    risk_level: string;
    mitigation?: string;
  }>;
  power_flow_violations?: Array<{
    branch_id: string;
    violation_type: string;
    severity: string;
  }>;
  n_minus_1_results?: {
    passed: boolean;
    critical_contingencies?: string[];
  };
}
```

---

### 8. CruiseReportCard - 巡航报告卡片

显示自主巡航的周期性报告。

**适用场景**: 巡航状态总结、异常发现汇总

**数据结构**:
```typescript
interface CruiseReportCardContent {
  report_id: string;
  cruise_period: {
    start: string;
    end: string;
  };
  summary: {
    tasks_completed: number;
    anomalies_found: number;
    actions_taken: number;
  };
  highlights: Array<{
    type: 'info' | 'warning' | 'critical';
    title: string;
    description: string;
  }>;
  metrics?: Record<string, number>;
}
```

---

## 使用指南

### 基础使用

1. **包裹应用根组件**

```tsx
import { CardRegistry } from "@/components/Chat/cards";

function App() {
  return (
    <CardRegistry>
      <YourApp />
    </CardRegistry>
  );
}
```

2. **渲染卡片**

```tsx
import { ChatCardRenderer } from "@/components/Chat/cards";
import type { CardData } from "@/components/Chat/cards";

function ChatMessage({ cardData }: { cardData: CardData }) {
  const handleAction = (actionId: string, payload?: Record<string, unknown>) => {
    console.log("Action:", actionId, payload);

    // 处理具体动作
    if (actionId === "approve") {
      // 批准操作
    } else if (actionId === "reject") {
      // 拒绝操作
    }
  };

  return (
    <ChatCardRenderer
      data={cardData}
      onAction={handleAction}
    />
  );
}
```

### 完整示例

```tsx
import { CardRegistry, ChatCardRenderer } from "@/components/Chat/cards";
import type { CardData } from "@/components/Chat/cards";

function MyComponent() {
  const taskCard: CardData = {
    card_id: "task-001",
    card_type: "task",
    title: "负荷分析任务",
    content: {
      task_id: "T001",
      task_type: "load_analysis",
      description: "分析220kV主变负荷",
      scope: {
        regions: ["华北"],
        device_types: ["transformer"]
      },
      priority: "high",
      risk_level: "medium"
    },
    actions: [
      {
        action_id: "start",
        label: "开始执行",
        action_type: "primary",
        primary: true
      },
      {
        action_id: "cancel",
        label: "取消",
        action_type: "secondary"
      }
    ],
    expandable: true,
    expanded: false
  };

  return (
    <CardRegistry>
      <ChatCardRenderer
        data={taskCard}
        onAction={(actionId, payload) => {
          console.log(`Action: ${actionId}`, payload);
        }}
      />
    </CardRegistry>
  );
}
```

---

## 开发新卡片

### 步骤1: 创建卡片组件

```tsx
// cards/MyNewCard.tsx
import React from 'react';
import { CardBase } from './CardBase';
import type { CardData } from './index';

export interface MyNewCardProps {
  data: CardData;
  onAction?: (actionId: string, payload?: Record<string, unknown>) => void;
}

export const MyNewCard: React.FC<MyNewCardProps> = ({ data, onAction }) => {
  const content = data.content as {
    // 定义你的数据结构
    field1: string;
    field2: number;
  };

  return (
    <CardBase
      cardId={data.card_id}
      title={data.title}
      expandable={data.expandable}
      defaultExpanded={data.expanded}
      actions={data.actions}
      onAction={onAction}
      variant="default" // 或 'success' | 'warning' | 'error' | 'info'
    >
      <div className="space-y-3">
        {/* 自定义卡片内容 */}
        <div>
          <p className="text-sm text-gray-700 dark:text-gray-300">
            {content.field1}
          </p>
        </div>
      </div>
    </CardBase>
  );
};
```

### 步骤2: 注册卡片

在 `CardRegistry.tsx` 中注册:

```tsx
import { MyNewCard } from './MyNewCard';

const defaultRegistry: Map<CardType, CardComponent> = new Map([
  ['task', TaskCard],
  ['plan', PlanCard],
  // ... 其他卡片
  ['my_new_card', MyNewCard], // 新增
]);
```

### 步骤3: 更新类型定义

在 `cards/index.ts` 中添加类型:

```tsx
export type CardType =
  | 'task'
  | 'plan'
  // ... 其他类型
  | 'my_new_card'; // 新增

export { MyNewCard, type MyNewCardProps } from './MyNewCard';
```

### 步骤4: 后端返回卡片数据

确保后端 API 返回正确的卡片数据:

```json
{
  "card_id": "unique-id",
  "card_type": "my_new_card",
  "title": "卡片标题",
  "content": {
    "field1": "值1",
    "field2": 123
  },
  "actions": [
    {
      "action_id": "action1",
      "label": "操作1",
      "action_type": "primary",
      "primary": true
    }
  ],
  "expandable": true,
  "expanded": false
}
```

---

## 卡片动作系统

### 动作类型

每个卡片可以定义多个动作按钮:

```typescript
interface CardAction {
  action_id: string;        // 动作唯一标识
  label: string;            // 按钮文本
  action_type: string;      // 动作类型(用于样式)
  payload?: Record<string, unknown>;  // 附加数据
  primary?: boolean;        // 是否为主要按钮
}
```

### 动作处理

```tsx
function handleAction(actionId: string, payload?: Record<string, unknown>) {
  switch (actionId) {
    case "approve":
      // 批准操作
      await approveTask(payload);
      break;

    case "reject":
      // 拒绝操作
      await rejectTask(payload);
      break;

    case "edit":
      // 编辑操作
      openEditDialog(payload);
      break;

    default:
      console.warn(`Unknown action: ${actionId}`);
  }
}
```

### 使用 CardActionHandler

可以使用 `CardActionHandler` 类来统一处理动作:

```tsx
import { CardActionHandler } from "@/components/Chat/cards";

const actionHandler = new CardActionHandler();

// 注册动作处理器
actionHandler.register("approve", async (payload) => {
  await approveTask(payload);
  return { success: true, message: "已批准" };
});

actionHandler.register("reject", async (payload) => {
  await rejectTask(payload);
  return { success: true, message: "已拒绝" };
});

// 使用
const result = await actionHandler.handle("approve", { taskId: "123" });
```

---

## API 参考

### CardBase Props

```typescript
interface CardBaseProps {
  cardId: string;              // 卡片ID
  title: string;               // 卡片标题
  expandable?: boolean;        // 是否可展开(默认true)
  defaultExpanded?: boolean;   // 默认展开状态(默认false)
  actions?: CardAction[];      // 动作按钮
  onAction?: (actionId: string, payload?: Record<string, unknown>) => void;
  children: React.ReactNode;   // 卡片内容
  className?: string;          // 额外CSS类
  variant?: 'default' | 'success' | 'warning' | 'error' | 'info';
}
```

### CardData 接口

```typescript
interface CardData {
  card_id: string;
  card_type: CardType;
  title: string;
  content: Record<string, unknown>;
  actions: CardAction[];
  expandable: boolean;
  expanded: boolean;
  metadata?: Record<string, unknown>;
}
```

### CardAction 接口

```typescript
interface CardAction {
  action_id: string;
  label: string;
  action_type: string;
  payload?: Record<string, unknown>;
  primary?: boolean;
}
```

---

## 样式指南

### 主题变体

- **default** - 默认灰色主题
- **success** - 绿色主题,用于成功/正常状态
- **warning** - 黄色主题,用于警告
- **error** - 红色主题,用于错误/故障
- **info** - 蓝色主题,用于信息提示

### 自定义样式

所有卡片组件都使用 Tailwind CSS 类名,可以通过以下方式自定义:

```tsx
<CardBase
  className="my-custom-class"
  // ...其他props
>
  <div className="custom-content">
    {/* 自定义样式 */}
  </div>
</CardBase>
```

### 响应式设计

卡片组件默认支持响应式布局,在移动设备上会自动调整:

```tsx
<div className="grid grid-cols-1 md:grid-cols-2 gap-4">
  {/* 桌面端2列,移动端1列 */}
</div>
```

---

## 最佳实践

### 1. 数据验证

在渲染卡片前验证数据结构:

```tsx
function isValidCardData(data: unknown): data is CardData {
  return (
    typeof data === 'object' &&
    data !== null &&
    'card_id' in data &&
    'card_type' in data &&
    'title' in data &&
    'content' in data
  );
}
```

### 2. 错误处理

捕获和展示卡片渲染错误:

```tsx
try {
  return <ChatCardRenderer data={cardData} onAction={handleAction} />;
} catch (error) {
  console.error('Card rendering error:', error);
  return <ErrorCard error={error} />;
}
```

### 3. 性能优化

对于大量卡片,使用虚拟滚动:

```tsx
import { useVirtualizer } from '@tanstack/react-virtual';

function CardList({ cards }: { cards: CardData[] }) {
  const parentRef = useRef<HTMLDivElement>(null);

  const virtualizer = useVirtualizer({
    count: cards.length,
    getScrollElement: () => parentRef.current,
    estimateSize: () => 200,
  });

  return (
    <div ref={parentRef} className="h-[600px] overflow-auto">
      {virtualizer.getVirtualItems().map((virtualItem) => (
        <ChatCardRenderer
          key={cards[virtualItem.index].card_id}
          data={cards[virtualItem.index]}
        />
      ))}
    </div>
  );
}
```

### 4. 动作反馈

提供清晰的动作执行反馈:

```tsx
async function handleAction(actionId: string, payload?: Record<string, unknown>) {
  try {
    // 显示加载状态
    toast.loading("处理中...");

    // 执行动作
    await executeAction(actionId, payload);

    // 成功反馈
    toast.success("操作成功");
  } catch (error) {
    // 错误反馈
    toast.error(`操作失败: ${error.message}`);
  }
}
```

---

## 测试

### 单元测试示例

```tsx
import { render, screen } from '@testing-library/react';
import { TaskCard } from './TaskCard';

describe('TaskCard', () => {
  const mockData: CardData = {
    card_id: 'test-001',
    card_type: 'task',
    title: '测试任务',
    content: {
      task_id: 'T001',
      priority: 'high',
      risk_level: 'medium'
    },
    actions: [],
    expandable: true,
    expanded: false
  };

  it('renders task card correctly', () => {
    render(<TaskCard data={mockData} />);
    expect(screen.getByText('测试任务')).toBeInTheDocument();
  });

  it('handles action clicks', async () => {
    const handleAction = jest.fn();
    render(<TaskCard data={mockData} onAction={handleAction} />);

    // 测试动作点击
    const button = screen.getByRole('button', { name: '执行' });
    await userEvent.click(button);

    expect(handleAction).toHaveBeenCalledWith('execute', expect.any(Object));
  });
});
```

---

## 常见问题

### Q: 如何动态注册卡片组件?

A: 使用 `CardRegistry` 的 `register` 方法:

```tsx
const registry = useCardRegistry();
registry.register('custom_card', CustomCardComponent);
```

### Q: 卡片内容可以是复杂的嵌套结构吗?

A: 可以,`content` 字段接受任意 `Record<string, unknown>` 结构。

### Q: 如何处理卡片的异步动作?

A: 在 `onAction` 回调中使用 `async/await`:

```tsx
const handleAction = async (actionId: string, payload?: Record<string, unknown>) => {
  const result = await executeAsyncAction(actionId, payload);
  // 处理结果
};
```

### Q: 卡片可以包含其他卡片吗?

A: 可以,但不建议嵌套太深。可以在卡片内容中渲染其他卡片组件。

---

## 贡献指南

欢迎贡献新的卡片类型!请遵循以下规范:

1. **命名规范** - 卡片组件使用 `XxxCard.tsx` 命名
2. **类型定义** - 提供完整的 TypeScript 接口定义
3. **文档注释** - 在组件文件顶部添加 JSDoc 注释
4. **测试覆盖** - 为新卡片编写单元测试
5. **示例数据** - 在 README 中提供示例数据结构

---

## 许可

Copyright © 2026 Grid AutoPilot Team
