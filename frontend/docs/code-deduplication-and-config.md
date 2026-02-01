# 代码去重与配置优化实现文档

## 概述

本文档记录了前端项目中代码去重和配置管理优化的实现，包括通用API调用hooks、错误处理组件、加载状态管理和环境变量验证。

## 1. 通用API调用Hooks

### 1.1 `useApiCall` - 通用API调用Hook

**文件位置**: `frontend/src/hooks/useApiCall.ts`

**功能**:
- 统一的API调用模式，包含加载、错误处理和中止支持
- 自动重试机制（可配置）
- 指数退避重试策略
- 请求中止和清理
- 完整的TypeScript类型支持

**使用示例**:
```typescript
import { useApiCall } from '@/hooks';

function MyComponent() {
  const { data, loading, error, execute } = useApiCall({
    apiFn: async (userId: string) => {
      const response = await fetch(`/api/users/${userId}`);
      return response.json();
    },
    retry: true,
    retryAttempts: 3,
    onSuccess: (data) => {
      console.log('Success:', data);
    },
    onError: (error) => {
      console.error('Error:', error);
    },
  });

  return (
    <button onClick={() => execute('user-123')}>
      {loading ? 'Loading...' : 'Fetch User'}
    </button>
  );
}
```

**特性**:
- ✅ 自动加载状态管理
- ✅ 错误处理和重试逻辑
- ✅ 请求中止支持
- ✅ 成功/错误回调
- ✅ 指数退避重试
- ✅ 完整的TypeScript类型

### 1.2 `useApiGet` - GET请求Hook

**功能**: 自动执行的GET请求，支持enabled控制

**使用示例**:
```typescript
const { data, loading, error } = useApiGet(
  () => fetchUserProfile(),
  { enabled: isAuthenticated }
);
```

### 1.3 `useApiMutation` - 变更操作Hook

**功能**: POST/PUT/PATCH/DELETE等变更操作

**使用示例**:
```typescript
const { execute, loading } = useApiMutation(
  (data) => createUser(data),
  {
    onSuccess: () => {
      showToast('User created!');
      refetchUsers();
    },
  }
);
```

## 2. 加载状态管理

### 2.1 `useLoadingState` - 统一加载状态

**文件位置**: `frontend/src/hooks/useLoadingState.ts`

**功能**:
- 跟踪多个并发异步操作
- 进度百分比跟踪
- 平均加载时长统计
- 单个操作取消支持
- 全局取消所有操作

**使用示例**:
```typescript
import { useLoadingState } from '@/hooks';

function DataLoader() {
  const {
    loading,
    loadingCount,
    overallProgress,
    startLoading,
    updateProgress,
    stopLoading,
    cancelAll,
  } = useLoadingState({
    enableProgress: true,
    enableTiming: true,
  });

  const loadData = async () => {
    const loadId = 'data-fetch';
    startLoading(loadId, {
      label: 'Fetching data...',
      cancel: () => controller.abort(),
    });

    try {
      updateProgress(loadId, 50);
      await fetchData();
      stopLoading(loadId);
    } catch (error) {
      stopLoading(loadId);
    }
  };

  return (
    <div>
      {loading && (
        <div>
          Loading {loadingCount} operations...
          {overallProgress !== null && `${overallProgress}%`}
        </div>
      )}
    </div>
  );
}
```

### 2.2 `useSimpleLoading` - 简单布尔加载状态

**功能**: 当不需要进度跟踪或多操作管理时使用

**使用示例**:
```typescript
const { loading, startLoading, stopLoading } = useSimpleLoading();
```

### 2.3 `useLoadingWithTimeout` - 带超时的加载状态

**功能**: 自动在超时后停止加载

**使用示例**:
```typescript
const { startLoading, stopLoading } = useLoadingWithTimeout(5000);
```

## 3. 错误处理组件

### 3.1 `ErrorBoundary` - React错误边界

**文件位置**: `frontend/src/components/ui/ErrorBoundary.tsx`

**功能**:
- 捕获组件树中的错误
- 提供友好的错误回退UI
- 区分API错误和组件错误
- 开发环境显示详细错误信息
- 支持重试和页面刷新

**使用示例**:
```typescript
import ErrorBoundary from '@/components/ui/ErrorBoundary';

function App() {
  return (
    <ErrorBoundary
      fallback={(error, errorInfo, reset) => (
        <CustomErrorUI error={error} onRetry={reset} />
      )}
      onError={(error, errorInfo) => {
        logErrorToService(error, errorInfo);
      }}
    >
      <YourApp />
    </ErrorBoundary>
  );
}
```

**特性**:
- ✅ 自动捕获React组件错误
- ✅ 自定义错误回退UI
- ✅ API错误识别
- ✅ 开发模式详细错误信息
- ✅ 错误日志回调
- ✅ 重试和刷新操作
- ✅ 完整的中英文支持

### 3.2 `withErrorBoundary` - HOC包装器

**功能**: 快速为组件添加错误边界

**使用示例**:
```typescript
const SafeComponent = withErrorBoundary(MyComponent, {
  errorMessage: 'Failed to load component',
  onError: (error) => console.error(error),
});
```

## 4. API配置管理

### 4.1 统一API端点配置

**文件位置**: `frontend/src/config/api.ts`

**改进**:
- 所有API端点集中管理
- 类型安全的端点访问
- 统一的超时配置
- WebSocket配置支持
- 构建URL工具函数

**使用**:
```typescript
import { API_ENDPOINTS, buildApiUrl, getTimeout } from '@/config/api';

// 使用配置的端点
const url = buildApiUrl(API_ENDPOINTS.chat.sessions);
const timeout = getTimeout('chat'); // 2分钟
```

### 4.2 chatApi统一配置

**更新**: `frontend/src/services/chatApi.ts`

**改进**:
- 使用 `API_ENDPOINTS` 替代硬编码路径
- 使用 `buildApiUrl()` 构建完整URL
- 使用 `getTimeout()` 获取超时配置
- 添加请求超时和中止支持

**变更前**:
```typescript
const API_BASE = "/api/v1/chat";
const res = await fetch(`${API_BASE}/sessions`);
```

**变更后**:
```typescript
import { API_ENDPOINTS, buildApiUrl, getTimeout } from '../config/api';

const url = buildApiUrl(API_ENDPOINTS.chat.sessions);
const timeout = getTimeout('chat');
const res = await fetch(url, { signal: controller.signal });
```

## 5. 环境变量验证

### 5.1 环境配置验证模块

**文件位置**: `frontend/src/config/env.ts`

**功能**:
- 应用启动时验证环境变量
- 提供类型安全的环境配置访问
- 默认值和验证规则
- 详细的错误和警告信息

**使用示例**:
```typescript
import { env, isDevelopment, debugLog } from '@/config/env';

// 访问配置
console.log('API Base:', env.apiBaseUrl);

// 环境检查
if (isDevelopment()) {
  debugLog('Debug message');
}
```

**验证的变量**:
- `VITE_API_BASE_URL` - API基础URL（默认: /api）
- `MODE` - 环境模式（development/production/test）
- `VITE_DEBUG` - 调试模式（默认: false）
- `VITE_VERSION` - 应用版本（默认: 0.0.0）

### 5.2 环境变量示例文件

**文件位置**: `frontend/.env.example`

**用途**: 提供完整的环境变量配置示例

**使用**:
```bash
cp .env.example .env.local
# 编辑 .env.local 配置你的环境
```

## 6. 导出和索引

### 6.1 Hooks索引更新

**文件位置**: `frontend/src/hooks/index.ts`

**新增导出**:
```typescript
export {
  useApiCall,
  useApiGet,
  useApiMutation,
  // ... types
} from './useApiCall';

export {
  useLoadingState,
  useSimpleLoading,
  useLoadingWithTimeout,
  // ... types
} from './useLoadingState';
```

## 7. 优势和收益

### 7.1 代码质量提升

- ✅ 减少重复代码
- ✅ 统一的错误处理模式
- ✅ 一致的加载状态管理
- ✅ 类型安全的API调用
- ✅ 更好的可维护性

### 7.2 开发体验改善

- ✅ 简化的API调用代码
- ✅ 开箱即用的错误处理
- ✅ 自动重试和超时处理
- ✅ 完整的TypeScript支持
- ✅ 详细的JSDoc文档

### 7.3 性能优化

- ✅ 请求去重支持
- ✅ 自动中止清理
- ✅ 加载状态批处理
- ✅ 内存泄漏预防

## 8. 迁移指南

### 8.1 迁移现有API调用

**旧代码**:
```typescript
const [loading, setLoading] = useState(false);
const [error, setError] = useState(null);
const [data, setData] = useState(null);

const fetchData = async () => {
  setLoading(true);
  setError(null);
  try {
    const res = await fetch('/api/data');
    const json = await res.json();
    setData(json);
  } catch (err) {
    setError(err);
  } finally {
    setLoading(false);
  }
};
```

**新代码**:
```typescript
const { data, loading, error, execute } = useApiCall({
  apiFn: async () => {
    const res = await fetch('/api/data');
    return res.json();
  },
});
```

### 8.2 添加错误边界

```typescript
// App.tsx
import ErrorBoundary from '@/components/ui/ErrorBoundary';

function App() {
  return (
    <ErrorBoundary>
      <Router>
        <Routes />
      </Router>
    </ErrorBoundary>
  );
}
```

## 9. 最佳实践

### 9.1 使用useApiCall进行API调用

- 所有API调用使用 `useApiCall` 或其变体
- 使用 `useApiGet` 自动获取数据
- 使用 `useApiMutation` 进行变更操作
- 配置适当的重试策略

### 9.2 错误处理

- 在应用根部添加 `ErrorBoundary`
- 为关键功能添加专用错误边界
- 使用 `onError` 回调记录错误
- 在生产环境隐藏详细错误信息

### 9.3 加载状态

- 使用 `useSimpleLoading` 处理简单场景
- 使用 `useLoadingState` 处理多个并发操作
- 启用进度跟踪改善用户体验
- 设置合理的超时时间

### 9.4 环境配置

- 使用 `.env.local` 配置本地开发环境
- 不要提交 `.env.local` 到版本控制
- 使用环境验证确保配置正确
- 通过 `env` 对象访问配置

## 10. 相关文件

### 新增文件
- `frontend/src/hooks/useApiCall.ts`
- `frontend/src/hooks/useLoadingState.ts`
- `frontend/src/components/ui/ErrorBoundary.tsx`
- `frontend/src/config/env.ts`
- `frontend/.env.example`

### 修改文件
- `frontend/src/services/chatApi.ts` - 使用统一API配置
- `frontend/src/hooks/index.ts` - 添加新hooks导出

## 11. 测试

### 11.1 单元测试

```typescript
import { renderHook, act } from '@testing-library/react';
import { useApiCall } from '@/hooks';

test('useApiCall handles success', async () => {
  const { result } = renderHook(() =>
    useApiCall({
      apiFn: async () => ({ data: 'test' }),
    })
  );

  await act(async () => {
    await result.current.execute();
  });

  expect(result.current.data).toEqual({ data: 'test' });
  expect(result.current.success).toBe(true);
});
```

### 11.2 集成测试

确保API调用、错误处理和加载状态在实际使用场景中正常工作。

## 12. 未来改进

- [ ] 添加请求缓存机制集成
- [ ] 实现请求去重
- [ ] 添加离线支持
- [ ] 集成性能监控
- [ ] 添加更多错误恢复策略

## 13. 参考资料

- [React Error Boundaries](https://react.dev/reference/react/Component#catching-rendering-errors-with-an-error-boundary)
- [Fetch API](https://developer.mozilla.org/en-US/docs/Web/API/Fetch_API)
- [AbortController](https://developer.mozilla.org/en-US/docs/Web/API/AbortController)
- [TypeScript Generics](https://www.typescriptlang.org/docs/handbook/2/generics.html)

---

**文档版本**: 1.0.0
**最后更新**: 2026-01-17
**作者**: Grid AutoPilot 开发团队
