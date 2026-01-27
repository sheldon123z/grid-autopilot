# Change: Frontend GMCP Fixes and Neo4j Integration

## Why

经过对前端 GMCP（数据认知平台）的全面审查，发现以下关键问题：

1. **黑屏问题（严重）**: `LazyRoute` 组件仅使用 `Suspense` 包裹懒加载组件，缺少 `ErrorBoundary`。当懒加载组件抛出错误时，整个页面崩溃显示黑屏，用户无法获得任何错误反馈。

2. **加载性能问题**:
   - TimeSeriesAnalyzer 同时初始化 3 个 ECharts 实例
   - KnowledgeGraphExplorer 的 Monaco Editor 使用同步方式注册 Cypher 语言
   - 多个重型库（ECharts ~800KB, Monaco ~2MB, Three.js ~600KB）缺乏渐进式加载

3. **后端集成不完整**: KnowledgeGraphExplorer 使用模拟数据，未接入真实的 Neo4j API

## What Changes

### Phase 1: 黑屏问题紧急修复

- 在 `App.tsx` 的 `LazyRoute` 组件中添加 `ErrorBoundary` 包裹
- 创建专用的 `ErrorFallbackPage` 组件，提供友好的错误提示和重试功能
- 添加错误日志收集机制

**修复前**:
```typescript
function LazyRoute({ element, skeleton }) {
  return (
    <Suspense fallback={skeleton || <PageLoadingFallback />}>
      {element}
    </Suspense>
  );
}
```

**修复后**:
```typescript
function LazyRoute({ element, skeleton }) {
  return (
    <ErrorBoundary
      fallback={<ErrorFallbackPage />}
      onError={(error) => console.error('[Route Error]', error)}
    >
      <Suspense fallback={skeleton || <PageLoadingFallback />}>
        {element}
      </Suspense>
    </ErrorBoundary>
  );
}
```

### Phase 2: 性能优化

#### TimeSeriesAnalyzer 优化
- 实现渐进式图表加载，延迟初始化非首屏 ECharts 实例
- 使用 `IntersectionObserver` 实现可见时加载

#### KnowledgeGraphExplorer 优化
- Monaco Editor 异步加载 Cypher 语言定义
- 使用 `React.lazy` 和动态 import 优化 Monaco 组件
- 添加 Monaco 加载状态指示器

#### 通用优化
- 扩展 `RoutePreloader` 预加载列表
- 实现组件级别的加载骨架屏

### Phase 3: Neo4j API 集成

- 创建 Neo4j API 客户端 (`frontend/src/api/neo4j.ts`)
- 实现 Cypher 查询执行接口
- 替换 KnowledgeGraphExplorer 中的模拟数据
- 添加查询结果缓存机制
- 实现错误处理和重试逻辑

**新增 API 端点**:
```typescript
// POST /api/gmcp/knowledge/cypher
interface CypherQueryRequest {
  query: string;
  parameters?: Record<string, unknown>;
}

interface CypherQueryResponse {
  nodes: Node[];
  relationships: Relationship[];
  properties: Record<string, unknown>[];
}
```

## Impact

- **Affected specs**: frontend-pages (GMCP section)
- **Affected code**:
  - `frontend/src/App.tsx` - ErrorBoundary 包装
  - `frontend/src/components/ui/ErrorFallbackPage.tsx` - 新组件
  - `frontend/src/pages/gmcp/TimeSeriesAnalyzer.tsx` - 性能优化
  - `frontend/src/pages/gmcp/KnowledgeGraphExplorer.tsx` - 性能优化 + Neo4j 集成
  - `frontend/src/api/neo4j.ts` - 新 API 客户端
  - `frontend/src/hooks/useNeo4jQuery.ts` - 新 hook
- **Dependencies**:
  - `services/gmcp/knowledge/` - 需要确认 Neo4j API 端点可用
  - `frontend/src/components/ui/ErrorBoundary.tsx` - 已存在，需导入使用
- **Risk level**: Low - 仅修改前端代码，不影响后端服务
- **Testing scope**:
  - ErrorBoundary 单元测试
  - LazyRoute 集成测试
  - Neo4j 查询 hook 测试
  - E2E 页面加载测试

## Success Criteria

1. **黑屏问题**: 任何 GMCP 页面组件错误都能显示友好的错误页面
2. **性能**: GMCP 页面首屏加载时间 < 3 秒（3G 网络）
3. **Neo4j 集成**: KnowledgeGraphExplorer 能执行真实 Cypher 查询并可视化结果
