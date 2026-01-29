# Grid AutoPilot 移动端适配计划

> 全面扫描结果和移动端组件脚手架规范

## 📊 扫描概览

### 组件统计

| 类别 | 总数 | 需要移动端适配 | 已有移动端版本 |
|------|------|--------------|--------------|
| **页面组件** | 28 | 24 | 4 (基础布局) |
| **Chat 组件** | 43 | 15 | 0 |
| **弹窗/抽屉** | 10 | 8 | 2 |
| **表格/数据展示** | 8 | 6 | 2 |
| **表单组件** | 8 | 4 | 0 |
| **ArtifactPane** | 18 | 5 | 0 |
| **Agent UI** | 6 | 6 | 0 |
| **3D 可视化** | 10 | 3 | 0 |

### 优先级分级

- 🔴 **P0 - 紧急**: Chat 核心功能，用户无法在移动端使用
- 🟠 **P1 - 高优先级**: 主要页面和功能
- 🟡 **P2 - 中优先级**: 次要功能和增强
- 🟢 **P3 - 低优先级**: 桌面专属功能

---

## 🔴 P0 - Chat 功能移动端适配

### 问题分析

当前 Chat 功能在移动端存在以下严重问题：

1. **GlobalChatSidebar.tsx** - 固定 `w-[420px]` 宽度，完全超出移动端屏幕
2. **ChatWorkspace.tsx** - 使用固定像素 `marginRight`，不响应式
3. **ArtifactPane.tsx** - 默认宽度 300-600px，移动端无法正常显示
4. **FloatingChatCard.tsx** - 拖拽卡片在移动端体验差，尺寸不适配
5. **QuickChatDialog.tsx** - 固定 `w-80` 宽度，移动端可能溢出

### 需要创建的移动端组件

#### 1. MobileChatPage.tsx (全屏对话页面)

```tsx
// 移动端专用全屏对话界面
// 替代 GlobalChatSidebar，提供原生移动端体验

interface MobileChatPageProps {
  onBack?: () => void;
  platform?: 'gmcp' | 'isdp' | 'fcds';
}

功能要求：
- 全屏布局，底部固定输入框
- 顶部导航栏带返回按钮
- 虚拟键盘自适应
- 支持下拉刷新加载历史
- 集成 Agent Mode 切换
```

#### 2. MobileChatSessionDrawer.tsx (会话历史抽屉)

```tsx
// 移动端会话列表抽屉
// 从底部滑出的会话历史管理

interface MobileChatSessionDrawerProps {
  isOpen: boolean;
  onClose: () => void;
  onSelectSession: (sessionId: string) => void;
}

功能要求：
- 底部向上滑出 (Sheet 风格)
- 最大高度 70vh
- 支持滑动关闭
- 会话列表带搜索过滤
- 左滑删除会话
```

#### 3. MobileArtifactViewer.tsx (Artifact 查看器)

```tsx
// 移动端 Artifact 全屏查看器
// 替代固定宽度的 ArtifactPane

interface MobileArtifactViewerProps {
  artifact: Artifact;
  onClose: () => void;
}

功能要求：
- 全屏模态框
- 支持缩放手势 (图片/图表)
- 代码块水平滚动
- 底部操作栏 (复制/下载/分享)
- 支持横屏显示
```

#### 4. MobileAgentModePanel.tsx (Agent 模式面板)

```tsx
// 移动端 Agent 模式控制面板
// 底部 Sheet 风格

interface MobileAgentModePanelProps {
  isOpen: boolean;
  agentMode: boolean;
  onToggle: (enabled: boolean) => void;
  onClose: () => void;
}

功能要求：
- 底部 Sheet 布局
- Agent 模式开关
- 快捷指令列表
- 执行状态指示
```

---

## 🟠 P1 - 主要页面适配

### 需要适配的页面

#### Dashboard.tsx (1,050 行)

问题：
- 卡片网格布局不响应式
- 服务健康卡片尺寸固定
- 图表在小屏幕上不可读

解决方案：
```tsx
// 移动端响应式改造
- 单列堆叠布局 (max-sm)
- 双列网格 (sm-md)
- 三列网格 (md+)
- 图表使用 ResponsiveContainer
- 服务状态使用水平滚动卡片
```

#### SettingsModal.tsx (682 行)

问题：
- `max-w-2xl` 固定宽度
- 标签页导航在小屏幕拥挤
- 设置项布局不响应式

解决方案：
```tsx
// 移动端改造为全屏设置页
MobileSettingsPage:
  - 路由式设置页面
  - 分组折叠面板
  - 返回导航
  - 底部安全区适配
```

#### CommandPalette.tsx

问题：
- 桌面端 Cmd+K 快捷键不适用
- 搜索结果列表不响应式

解决方案：
```tsx
// 移动端改造
- 触发方式改为按钮点击
- 全屏搜索界面
- 最近搜索记录
- 语音搜索 (可选)
```

### GMCP 页面 (8 个)

| 页面 | 主要问题 | 适配方案 |
|------|---------|---------|
| TopologyViewer | Canvas 固定尺寸 | 响应式 Canvas + 捏合缩放 |
| TimeSeriesAnalyzer | 图表不响应式 | ResponsiveChart 组件 |
| DigitalTwin | 3D 控制器不适配 | 移动端简化控制 |
| KnowledgeGraphExplorer | 图谱交互复杂 | 移动端列表视图 |
| ConsistencyChecker | 表格过宽 | 卡片式展示 |
| DataSourceManager | 表单布局问题 | 全宽单列表单 |
| AIAssistant | 依赖 Chat 组件 | 使用 MobileChatPage |

### ISDP 页面 (8 个)

| 页面 | 主要问题 | 适配方案 |
|------|---------|---------|
| LLMAssistant | 依赖 Chat 组件 | MobileChatPage 集成 |
| RiskAssessment (2,474 行) | 复杂数据表格 | 分页卡片 + 详情抽屉 |
| TicketManager | 表格不响应式 | 卡片列表 + 筛选器 |
| SchedulingPanel | 时间线组件 | 垂直时间线布局 |
| TaskGraph | 图形交互 | 简化视图 + 详情模态 |
| RetrievalSearch | 搜索结果布局 | 单列卡片列表 |
| ExecutionCenter | 任务队列展示 | 分组折叠面板 |
| ComplianceDashboard | 多图表布局 | 单列堆叠 |

### FCDS 页面 (6 个)

| 页面 | 主要问题 | 适配方案 |
|------|---------|---------|
| AlarmCenter | 实时告警流 | 移动端告警卡片流 |
| SituationAwareness | 态势图复杂 | 简化指标面板 |
| DiagnosisPanel | 诊断树结构 | 折叠式诊断步骤 |
| DecisionCenter | 决策对比 | 横向滑动对比卡 |
| AIAssistant | 依赖 Chat | MobileChatPage |

---

## 🟡 P2 - 中优先级适配

### 通用组件

#### ResponsiveDataTable.tsx (新建)

```tsx
// 响应式数据表格，自动切换卡片/表格视图

interface ResponsiveDataTableProps<T> {
  data: T[];
  columns: Column<T>[];
  mobileCard?: (item: T) => React.ReactNode;
  breakpoint?: 'sm' | 'md' | 'lg';
}

特性：
- 自动检测屏幕宽度
- 桌面端表格视图
- 移动端卡片视图
- 可自定义卡片模板
- 支持排序/筛选
```

#### MobileSheet.tsx (增强现有)

```tsx
// 底部弹出抽屉组件
// 用于替代移动端的模态框

增强功能：
- 高度档位 (25%, 50%, 75%, 100%)
- 拖拽调整高度
- 背景点击关闭
- 键盘规避
- 安全区适配
```

#### MobileFilterBar.tsx (新建)

```tsx
// 移动端筛选条工具栏
// 水平滚动的筛选标签

interface MobileFilterBarProps {
  filters: Filter[];
  activeFilters: string[];
  onFilterChange: (filterId: string, value: any) => void;
}

特性：
- 水平滚动标签
- 点击展开筛选器
- 已选筛选汇总
- 一键清除
```

### Agent UI 组件

需要移动端适配的 Agent 输出组件：

1. **DiagnosisCard** → `MobileDiagnosisCard`
2. **SolutionComparison** → `MobileSolutionComparison` (横向滑动)
3. **KnowledgeGraph** → `MobileKnowledgeList` (列表视图)
4. **HumanConfirmation** → `MobileConfirmSheet` (底部 Sheet)
5. **ProgressTracker** → `MobileProgressSteps` (垂直步骤)
6. **TodoListView** → `MobileTodoList` (可折叠)

---

## 🟢 P3 - 低优先级

### 桌面专属功能

以下功能在移动端可以简化或隐藏：

1. **3D 数字孪生** - 提供 2D 平面图替代
2. **拓扑编辑器** - 仅查看模式
3. **复杂图表交互** - 简化为静态快照
4. **多窗口布局** - 单页面切换
5. **拖拽排序** - 长按菜单替代

---

## 📐 移动端设计规范

### 断点定义

```css
/* Tailwind 断点 */
sm: 640px   /* 大手机/小平板 */
md: 768px   /* 平板 */
lg: 1024px  /* 笔记本 */
xl: 1280px  /* 桌面 */
2xl: 1536px /* 大屏幕 */
```

### 触摸目标尺寸

```css
/* 最小可点击区域 */
.touch-target {
  min-width: 44px;
  min-height: 44px;
}

/* 推荐按钮尺寸 */
.btn-mobile {
  padding: 12px 16px;
  font-size: 16px; /* 防止 iOS 缩放 */
}
```

### 安全区适配

```css
/* iOS 刘海/底部安全区 */
.safe-area-top {
  padding-top: env(safe-area-inset-top);
}

.safe-area-bottom {
  padding-bottom: env(safe-area-inset-bottom);
}
```

### 手势交互

```tsx
// 支持的手势
- 左滑删除
- 下拉刷新
- 捏合缩放 (图片/图表)
- 长按菜单
- 滑动关闭抽屉
```

---

## 🔧 实施计划

### Phase 1: Chat 核心 (1 周)

1. [ ] 创建 `MobileChatPage.tsx`
2. [ ] 创建 `MobileChatSessionDrawer.tsx`
3. [ ] 创建 `MobileArtifactViewer.tsx`
4. [ ] 集成到路由系统
5. [ ] 更新 `MobileBottomNav` 添加 Chat 入口

### Phase 2: 通用组件 (1 周)

1. [ ] 增强 `MobileSheet.tsx`
2. [ ] 创建 `ResponsiveDataTable.tsx`
3. [ ] 创建 `MobileFilterBar.tsx`
4. [ ] 适配 `SettingsModal` → `MobileSettingsPage`
5. [ ] 适配 `CommandPalette`

### Phase 3: 页面适配 (2 周)

1. [ ] Dashboard 响应式改造
2. [ ] GMCP 页面适配
3. [ ] ISDP 页面适配
4. [ ] FCDS 页面适配
5. [ ] Admin 页面适配

### Phase 4: Agent UI (1 周)

1. [ ] 创建移动端 Agent 组件
2. [ ] 集成人工干预流程
3. [ ] 优化通知推送体验

---

## 📁 目录结构

```
frontend/src/
├── components/
│   ├── Chat/
│   │   ├── mobile/                    # 新增移动端组件目录
│   │   │   ├── MobileChatPage.tsx
│   │   │   ├── MobileChatSessionDrawer.tsx
│   │   │   ├── MobileArtifactViewer.tsx
│   │   │   ├── MobileAgentModePanel.tsx
│   │   │   └── index.ts
│   │   └── ... (现有组件)
│   ├── mobile/                        # 通用移动端组件
│   │   ├── MobileSheet.tsx           # 增强
│   │   ├── MobileFilterBar.tsx       # 新增
│   │   ├── MobileActionSheet.tsx     # 新增
│   │   └── MobileTabs.tsx            # 新增
│   ├── responsive/                    # 响应式组件
│   │   ├── ResponsiveDataTable.tsx   # 新增
│   │   ├── ResponsiveCard.tsx        # 新增
│   │   └── ResponsiveChart.tsx       # 增强
│   └── agent/
│       ├── mobile/                    # 移动端 Agent UI
│       │   ├── MobileDiagnosisCard.tsx
│       │   ├── MobileSolutionComparison.tsx
│       │   └── ...
│       └── ...
├── pages/
│   └── mobile/                        # 移动端专用页面
│       ├── MobileSettingsPage.tsx
│       ├── MobileSearchPage.tsx
│       └── ...
└── hooks/
    └── useMobile.ts                   # 增强
```

---

## ✅ 验收标准

### 功能验收

- [ ] Chat 功能在 iPhone SE (375px) 上完全可用
- [ ] 所有页面在 iPad (768px) 上正常显示
- [ ] 横屏模式下布局正确
- [ ] 虚拟键盘弹出时不遮挡输入框
- [ ] 手势操作流畅无卡顿

### 性能验收

- [ ] 首屏加载 < 3 秒 (3G 网络)
- [ ] 页面切换 < 100ms
- [ ] 滚动帧率 > 50 FPS
- [ ] 内存占用 < 150MB

### 可访问性验收

- [ ] 支持屏幕阅读器
- [ ] 触摸目标 >= 44px
- [ ] 颜色对比度符合 WCAG 2.1 AA
- [ ] 支持系统字体大小设置
