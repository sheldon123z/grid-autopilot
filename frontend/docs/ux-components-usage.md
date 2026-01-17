# 用户体验增强组件使用指南

本文档介绍Grid AutoPilot前端用户体验增强组件的使用方法。

## 目录
1. [加载状态组件](#加载状态组件)
2. [错误处理组件](#错误处理组件)
3. [进度指示器](#进度指示器)
4. [确认对话框](#确认对话框)
5. [状态反馈](#状态反馈)
6. [智能重试Hook](#智能重试hook)

---

## 加载状态组件

### ChatSkeleton - 聊天骨架屏

```tsx
import {
  ChatMessageSkeleton,
  ChatListSkeleton,
  TypingIndicator,
  StreamingMessageSkeleton,
  ChatWindowSkeleton
} from '@/components/ui';

// 1. 单条消息骨架屏
<ChatMessageSkeleton role="assistant" />
<ChatMessageSkeleton role="user" />

// 2. 消息列表骨架屏
<ChatListSkeleton count={3} />

// 3. 正在输入指示器
<TypingIndicator />

// 4. 流式消息骨架屏
<StreamingMessageSkeleton content="正在生成回复..." />

// 5. 完整聊天窗口骨架屏
<ChatWindowSkeleton />
```

---

## 错误处理组件

### ErrorDisplay - 错误展示

```tsx
import { ErrorDisplay, ErrorType, createErrorFromResponse } from '@/components/ui';

// 1. 基础错误展示
<ErrorDisplay
  error={{
    type: ErrorType.NETWORK,
    message: "无法连接到服务器",
    code: 500,
    retryable: true
  }}
  onRetry={() => refetch()}
  showSuggestions={true}
/>

// 2. 从HTTP响应创建错误
const handleError = async (response: Response) => {
  const error = createErrorFromResponse(response);
  setError(error);
};

// 3. Toast错误通知
import { ErrorToast } from '@/components/ui';

<ErrorToast
  error={error}
  onClose={() => setError(null)}
  duration={5000}
  position="top-right"
/>
```

### 错误类型

```tsx
enum ErrorType {
  NETWORK = "network",      // 网络连接错误
  API = "api",             // 服务器错误
  VALIDATION = "validation", // 验证错误
  AUTH = "auth",           // 认证错误
  TIMEOUT = "timeout",     // 超时错误
  UNKNOWN = "unknown"      // 未知错误
}
```

---

## 进度指示器

### ProgressIndicator - 基础进度指示器

```tsx
import {
  ProgressIndicator,
  LinearProgress,
  CircularProgress,
  StepProgress,
  SmartLoadingIndicator
} from '@/components/ui';

// 1. 基础进度指示器
<ProgressIndicator
  status="loading"
  progress={60}
  message="正在加载..."
  showPercentage={true}
/>

// 2. 线性进度条
<LinearProgress
  progress={75}
  status="loading"
  showLabel={true}
  label="上传文件"
/>

// 3. 圆形进度指示器
<CircularProgress
  progress={50}
  size={60}
  status="loading"
  showPercentage={true}
/>

// 4. 步骤进度
<StepProgress
  steps={[
    { label: "上传文件", status: "success", description: "已完成" },
    { label: "处理数据", status: "loading", description: "处理中..." },
    { label: "生成结果", status: "idle", description: "等待中" }
  ]}
  currentStep={1}
/>

// 5. 智能加载指示器（根据时间自动更新提示）
<SmartLoadingIndicator startTime={Date.now()} />
```

### 不确定进度条

```tsx
// 当无法确定进度时使用
<LinearProgress indeterminate={true} />
```

---

## 确认对话框

### ConfirmDialog - 操作确认

```tsx
import { ConfirmDialog, useConfirm, CancellableAction, ProgressDialog } from '@/components/ui';

// 1. 基础确认对话框
const [isOpen, setIsOpen] = useState(false);

<ConfirmDialog
  isOpen={isOpen}
  type="warning"
  title="确认删除"
  message="您确定要删除这条消息吗？此操作无法撤销。"
  confirmText="删除"
  cancelText="取消"
  onConfirm={handleDelete}
  onCancel={() => setIsOpen(false)}
/>

// 2. 使用Hook简化
const { confirm, Dialog } = useConfirm();

const handleDeleteClick = async () => {
  const confirmed = await confirm({
    type: "danger",
    title: "确认删除",
    message: "此操作无法撤销"
  });

  if (confirmed) {
    deleteItem();
  }
};

return (
  <>
    <button onClick={handleDeleteClick}>删除</button>
    {Dialog}
  </>
);

// 3. 可取消的操作
<CancellableAction
  isActive={isProcessing}
  message="正在处理数据..."
  progress={progress}
  onCancel={handleCancel}
/>

// 4. 进度对话框
<ProgressDialog
  isOpen={isProcessing}
  title="正在上传文件"
  message="请稍候，正在上传您的文件..."
  progress={uploadProgress}
  canCancel={true}
  onCancel={handleCancelUpload}
/>
```

---

## 状态反馈

### StatusFeedback - 操作状态反馈

```tsx
import {
  StatusFeedback,
  Toast,
  useToast,
  InlineStatus,
  StatusList,
  ActionButton
} from '@/components/ui';

// 1. 状态反馈卡片
<StatusFeedback
  status="success"
  message="保存成功"
  description="您的更改已保存"
  duration={3000}
  showClose={true}
  onClose={() => {}}
/>

// 2. Toast通知Hook
const { success, error, warning, info, loading, ToastContainer } = useToast();

function MyComponent() {
  const handleSave = async () => {
    try {
      await saveData();
      success("保存成功", "数据已成功保存");
    } catch (err) {
      error("保存失败", err.message);
    }
  };

  return (
    <>
      <button onClick={handleSave}>保存</button>
      {ToastContainer}
    </>
  );
}

// 3. 内联状态指示器
<InlineStatus
  status="loading"
  text="加载中..."
  size="md"
/>

// 4. 批量状态列表
<StatusList
  items={[
    { id: "1", label: "数据验证", status: "success", description: "验证通过" },
    { id: "2", label: "文件上传", status: "loading", description: "上传中..." },
    { id: "3", label: "处理完成", status: "idle" }
  ]}
/>

// 5. 带状态的操作按钮
<ActionButton
  status={isLoading ? "loading" : "idle"}
  onClick={handleSubmit}
  disabled={isLoading}
>
  提交
</ActionButton>
```

---

## 智能重试Hook

### useSmartRetry - 指数退避重试

```tsx
import { useSmartRetry, useApiRetry, usePollingRetry } from '@/hooks/useSmartRetry';

// 1. 基础智能重试
function MyComponent() {
  const fetchData = async () => {
    const response = await fetch('/api/data');
    if (!response.ok) throw new Error('Failed');
    return response.json();
  };

  const { execute, retry, cancel, reset, state } = useSmartRetry(fetchData, {
    maxAttempts: 3,
    initialDelay: 1000,
    backoffMultiplier: 2,
    onRetryAttempt: (attempt, delay) => {
      console.log(`重试第${attempt}次，${delay}ms后重试`);
    }
  });

  return (
    <div>
      <button onClick={() => execute()}>获取数据</button>

      {state.isRetrying && (
        <div>
          <p>正在重试... 第 {state.attemptCount} 次</p>
          <p>下次重试: {state.nextRetryDelay}ms</p>
          <button onClick={cancel}>取消重试</button>
        </div>
      )}

      {state.error && (
        <ErrorDisplay
          error={state.error}
          onRetry={retry}
        />
      )}
    </div>
  );
}

// 2. API调用重试（仅重试网络、超时和5xx错误）
const { execute, state } = useApiRetry(async () => {
  return await apiCall();
});

// 3. 轮询重试（固定间隔）
const { execute, state } = usePollingRetry(
  async () => {
    const status = await checkStatus();
    return status;
  },
  {
    interval: 3000,
    maxAttempts: 10,
    condition: (status) => status === 'completed'
  }
);

// 4. 条件重试
const { execute, state } = useSmartRetry(fetchData, {
  shouldRetry: (error, attempt) => {
    // 自定义重试逻辑
    if (error.type === ErrorType.AUTH) return false;
    if (attempt >= 5) return false;
    return true;
  }
});
```

---

## 最佳实践

### 1. 加载状态

```tsx
function ChatComponent() {
  const [isLoading, setIsLoading] = useState(true);
  const [messages, setMessages] = useState([]);

  if (isLoading) {
    return <ChatListSkeleton count={3} />;
  }

  return (
    <div>
      {messages.map(msg => <Message key={msg.id} {...msg} />)}
    </div>
  );
}
```

### 2. 错误处理

```tsx
function DataFetchComponent() {
  const [error, setError] = useState(null);
  const { execute, state } = useApiRetry(fetchData);

  useEffect(() => {
    execute().catch(err => {
      setError(createErrorFromException(err));
    });
  }, []);

  if (error) {
    return (
      <ErrorDisplay
        error={error}
        onRetry={execute}
        showSuggestions={true}
      />
    );
  }

  return <DataView />;
}
```

### 3. 用户反馈

```tsx
function FormComponent() {
  const { success, error, ToastContainer } = useToast();
  const { confirm, Dialog } = useConfirm();

  const handleSubmit = async (data) => {
    const confirmed = await confirm({
      type: "info",
      title: "确认提交",
      message: "确定要提交表单吗？"
    });

    if (!confirmed) return;

    try {
      await submitForm(data);
      success("提交成功", "表单已成功提交");
    } catch (err) {
      error("提交失败", err.message);
    }
  };

  return (
    <>
      <form onSubmit={handleSubmit}>
        {/* form fields */}
      </form>
      {ToastContainer}
      {Dialog}
    </>
  );
}
```

### 4. 进度追踪

```tsx
function UploadComponent() {
  const [progress, setProgress] = useState(0);
  const [isUploading, setIsUploading] = useState(false);

  const handleUpload = async (file) => {
    setIsUploading(true);

    try {
      await uploadWithProgress(file, (p) => setProgress(p));
      success("上传成功");
    } catch (err) {
      error("上传失败", err.message);
    } finally {
      setIsUploading(false);
      setProgress(0);
    }
  };

  return (
    <>
      <input type="file" onChange={(e) => handleUpload(e.target.files[0])} />

      <ProgressDialog
        isOpen={isUploading}
        title="正在上传文件"
        message="请稍候..."
        progress={progress}
        canCancel={true}
        onCancel={() => setIsUploading(false)}
      />
    </>
  );
}
```

---

## 组件文件位置

所有用户体验增强组件位于:
- **组件**: `frontend/src/components/ui/`
  - `ChatSkeleton.tsx`
  - `ProgressIndicator.tsx`
  - `ErrorHandler.tsx`
  - `ConfirmDialog.tsx`
  - `StatusFeedback.tsx`

- **Hooks**: `frontend/src/hooks/`
  - `useSmartRetry.ts`

- **导出**: `frontend/src/components/ui/index.ts`

---

## 自定义动画

所有动画效果定义在 `frontend/src/styles/globals.css` 中的 "UX Enhancement Animations" 部分。

可用的CSS类:
- `.animate-fadeIn`
- `.animate-fadeInUp`
- `.animate-fadeInDown`
- `.animate-slideInLeft`
- `.animate-slideInRight`
- `.animate-zoomIn`
- `.animate-bounce`
- `.animate-indeterminate`

---

## TypeScript类型

所有组件都提供完整的TypeScript类型定义，可以通过导入获取:

```tsx
import type {
  ErrorInfo,
  ErrorType,
  ProgressStatus,
  FeedbackStatus,
  ConfirmDialogType,
  RetryConfig,
  RetryState
} from '@/components/ui';
```
