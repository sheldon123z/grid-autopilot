# 移动端组件汇总

> 已创建的移动端组件清单和使用说明

## 已创建组件

### Chat 移动端组件 (`components/Chat/mobile/`)

| 组件 | 文件 | 功能描述 |
|------|------|---------|
| `MobileChatPage` | `MobileChatPage.tsx` | 移动端全屏对话页面，替代 GlobalChatSidebar |
| `MobileChatSessionDrawer` | `MobileChatSessionDrawer.tsx` | 会话历史抽屉，底部滑出 |
| `MobileArtifactViewer` | `MobileArtifactViewer.tsx` | Artifact 全屏查看器，支持缩放 |
| `MobileAgentModePanel` | `MobileAgentModePanel.tsx` | Agent 模式控制面板 |

### 响应式通用组件 (`components/responsive/`)

| 组件 | 文件 | 功能描述 |
|------|------|---------|
| `ResponsiveDataTable` | `ResponsiveDataTable.tsx` | 响应式数据表格，自动切换表格/卡片视图 |
| `MobileSheet` | `MobileSheet.tsx` | 增强版底部抽屉，支持多档位高度 |
| `MobileActionSheet` | `MobileSheet.tsx` | 操作菜单抽屉 |

### 工具函数 (`utils/`)

| 函数 | 文件 | 功能描述 |
|------|------|---------|
| `formatDistanceToNow` | `date.ts` | 相对时间格式化 |
| `formatDate` | `date.ts` | 日期格式化 |
| `smartFormatDate` | `date.ts` | 智能日期显示 |

## 使用方式

### MobileChatPage

```tsx
import { MobileChatPage } from "@/components/Chat/mobile";

// 作为路由页面
<Route path="/chat/:platform?" element={<MobileChatPage standalone />} />

// 作为嵌入组件
<MobileChatPage
  onBack={() => navigate(-1)}
  platform="gmcp"
  standalone={false}
/>
```

### ResponsiveDataTable

```tsx
import { ResponsiveDataTable, Column } from "@/components/responsive";

interface User {
  id: string;
  name: string;
  email: string;
}

const columns: Column<User>[] = [
  { key: "name", header: "Name", headerZh: "姓名", cardPriority: 0 },
  { key: "email", header: "Email", headerZh: "邮箱", cardPriority: 1 },
];

<ResponsiveDataTable
  data={users}
  columns={columns}
  rowKey="id"
  searchable
  searchFields={["name", "email"]}
  onRowClick={(user) => navigate(`/users/${user.id}`)}
/>
```

### MobileSheet

```tsx
import { MobileSheet, MobileActionSheet } from "@/components/responsive";

// 基础 Sheet
<MobileSheet
  isOpen={isOpen}
  onClose={onClose}
  title="标题"
  initialHeight="half"
  snapPoints={["half", "threeQuarters"]}
>
  <div className="p-4">内容</div>
</MobileSheet>

// 操作菜单
<MobileActionSheet
  isOpen={isOpen}
  onClose={onClose}
  title="选择操作"
  options={[
    { id: "edit", label: "编辑", icon: Edit, onClick: handleEdit },
    { id: "delete", label: "删除", icon: Trash2, destructive: true, onClick: handleDelete },
  ]}
/>
```

## 响应式适配说明

### GlobalChatSidebar 自动适配

`GlobalChatSidebar` 组件已更新为响应式：
- **移动端 (<768px)**: 自动使用 `MobileChatPage` 全屏组件
- **桌面端 (>=768px)**: 保持原有 420px 宽度侧边栏

### SettingsModal 响应式改进

`SettingsModal` 已更新：
- **移动端**: 底部弹出，圆角顶部，最大高度 95vh
- **桌面端**: 居中模态框，最大宽度 2xl

## 断点参考

```typescript
const BREAKPOINTS = {
  xs: 0,      // 极小屏幕
  sm: 640,    // 大手机/小平板
  md: 768,    // 平板（移动端分界线）
  lg: 1024,   // 笔记本
  xl: 1280,   // 桌面
  "2xl": 1536 // 大屏幕
};
```

## 实现状态

### Phase 1: Chat 核心移动端组件 ✅ 完成

所有 Phase 1 组件已完成并通过类型检查和 ESLint 验证。

**完成的修复：**
- 修复 `messages` 类型问题（Record → 数组访问）
- 修复 `sendMessage` 调用签名
- 修复 `ChatSession` 导入路径
- 修复 Framer Motion 事件处理器类型
- 修复 MobileSheet useEffect setState 问题（重构为子组件模式）

## 下一步计划

1. **Phase 2**: 通用组件增强
   - [ ] 增强 FilterBar 移动端适配
   - [ ] 创建 MobileTimeline 组件
   - [ ] 创建 MobileCardStack 组件

2. **Phase 3**: 页面适配
   - [ ] Dashboard 响应式改造
   - [ ] GMCP 页面适配
   - [ ] ISDP 页面适配
   - [ ] FCDS 页面适配

3. **Phase 4**: Agent UI 适配
   - [ ] DiagnosisCard 移动端版本
   - [ ] SolutionComparison 移动端版本
   - [ ] ProgressTracker 移动端版本
