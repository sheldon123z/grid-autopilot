# Technical Design: Frontend GMCP Fixes and Neo4j Integration

## Context

前端 GMCP 数据认知平台已实现完整的 UI 功能，但在实际使用中发现以下问题：
1. 组件错误导致黑屏，无错误提示
2. 重型库同步加载导致页面加载缓慢
3. KnowledgeGraphExplorer 使用模拟数据，未接入真实 Neo4j

**Stakeholders**: 前端团队、GMCP 后端团队、调度员（最终用户）
**Constraints**:
- 必须兼容现有代码结构
- 不能影响其他模块（ISDP、FCDS）
- 性能优化不能牺牲功能完整性

## Goals / Non-Goals

**Goals**:
- 消除组件错误导致的黑屏问题
- 将 GMCP 页面首屏加载时间降低到 3 秒以内（3G 网络）
- 实现 KnowledgeGraphExplorer 与 Neo4j API 的真实集成

**Non-Goals**:
- 重写整个 GMCP 前端架构
- 优化非 GMCP 页面的性能
- 修改后端 Knowledge 服务（假设 API 已就绪）

## Decisions

### 1. ErrorBoundary 封装策略

**Decision**: 在 `LazyRoute` 组件中添加 `ErrorBoundary`，包裹所有懒加载路由

**Rationale**:
- 最小改动：只需修改一处代码
- 全局覆盖：所有懒加载页面自动获得错误边界保护
- 复用现有组件：`ErrorBoundary` 已在 `frontend/src/components/ui/` 中实现

**Implementation**:
```typescript
// App.tsx
import { ErrorBoundary } from '@/components/ui/ErrorBoundary';
import { ErrorFallbackPage } from '@/components/ui/ErrorFallbackPage';

function LazyRoute({ element, skeleton }: LazyRouteProps) {
  return (
    <ErrorBoundary
      fallback={<ErrorFallbackPage />}
      onError={(error, errorInfo) => {
        console.error('[Route Error]', error, errorInfo);
        // 可选：上报到监控系统
      }}
    >
      <Suspense fallback={skeleton || <PageLoadingFallback />}>
        {element}
      </Suspense>
    </ErrorBoundary>
  );
}
```

**Alternatives considered**:
- 每个页面单独添加 ErrorBoundary：代码重复，容易遗漏
- 使用 React Router 的 errorElement：需要升级路由配置结构

### 2. ECharts 渐进式加载

**Decision**: 使用 `IntersectionObserver` 实现图表按需加载

**Rationale**:
- 首屏只加载可见区域的图表
- 滚动时延迟加载其余图表
- 减少初始 JavaScript 执行时间

**Implementation**:
```typescript
// hooks/useLazyChart.ts
export function useLazyChart(chartRef: RefObject<HTMLDivElement>) {
  const [shouldRender, setShouldRender] = useState(false);

  useEffect(() => {
    const observer = new IntersectionObserver(
      ([entry]) => {
        if (entry.isIntersecting) {
          setShouldRender(true);
          observer.disconnect();
        }
      },
      { rootMargin: '200px' } // 提前 200px 开始加载
    );

    if (chartRef.current) {
      observer.observe(chartRef.current);
    }

    return () => observer.disconnect();
  }, []);

  return shouldRender;
}

// TimeSeriesAnalyzer.tsx
function ChartPanel({ data, type }) {
  const chartRef = useRef<HTMLDivElement>(null);
  const shouldRender = useLazyChart(chartRef);

  return (
    <div ref={chartRef} style={{ minHeight: '400px' }}>
      {shouldRender ? (
        <ReactECharts option={getChartOptions(data, type)} />
      ) : (
        <ChartSkeleton />
      )}
    </div>
  );
}
```

### 3. Monaco Editor 异步加载

**Decision**: 将 Cypher 语言定义延迟加载，并使用 `React.lazy` 包裹 Monaco 组件

**Rationale**:
- Monaco Editor 核心 ~2MB，Cypher 语言定义额外 ~50KB
- 同步注册语言会阻塞主线程
- 异步加载可以并行进行

**Implementation**:
```typescript
// components/CypherEditor/index.tsx
const MonacoEditor = lazy(() => import('@monaco-editor/react'));

// Cypher 语言定义异步注册
const registerCypherLanguage = async () => {
  const monaco = await import('monaco-editor');

  monaco.languages.register({ id: 'cypher' });

  // 异步加载语言定义
  const { cypherTokensProvider, cypherCompletionProvider } =
    await import('./cypher-language');

  monaco.languages.setMonarchTokensProvider('cypher', cypherTokensProvider);
  monaco.languages.registerCompletionItemProvider('cypher', cypherCompletionProvider);
};

export function CypherEditor({ value, onChange }) {
  const [languageReady, setLanguageReady] = useState(false);

  useEffect(() => {
    registerCypherLanguage().then(() => setLanguageReady(true));
  }, []);

  return (
    <Suspense fallback={<EditorSkeleton />}>
      {languageReady ? (
        <MonacoEditor
          language="cypher"
          value={value}
          onChange={onChange}
        />
      ) : (
        <EditorSkeleton message="Loading Cypher language..." />
      )}
    </Suspense>
  );
}
```

### 4. Neo4j API 客户端设计

**Decision**: 创建专用的 Neo4j API 客户端，使用 React Query 进行缓存和状态管理

**Rationale**:
- 封装 HTTP 通信细节
- 提供类型安全的 API 接口
- 利用 React Query 的缓存避免重复请求
- 支持查询取消和重试

**API Design**:
```typescript
// api/neo4j.ts
interface CypherQueryParams {
  query: string;
  parameters?: Record<string, unknown>;
}

interface GraphData {
  nodes: GraphNode[];
  relationships: GraphRelationship[];
}

interface GraphNode {
  id: string;
  labels: string[];
  properties: Record<string, unknown>;
}

interface GraphRelationship {
  id: string;
  type: string;
  startNodeId: string;
  endNodeId: string;
  properties: Record<string, unknown>;
}

class Neo4jClient {
  private baseUrl = '/api/gmcp/knowledge';

  async executeCypher(params: CypherQueryParams): Promise<GraphData> {
    const response = await fetch(`${this.baseUrl}/cypher`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(params),
    });

    if (!response.ok) {
      throw new Neo4jQueryError(response.status, await response.text());
    }

    return response.json();
  }

  async getSchema(): Promise<GraphSchema> {
    const response = await fetch(`${this.baseUrl}/schema`);
    return response.json();
  }
}

// hooks/useNeo4jQuery.ts
export function useNeo4jQuery(query: string, params?: Record<string, unknown>) {
  return useQuery({
    queryKey: ['neo4j', query, params],
    queryFn: () => neo4jClient.executeCypher({ query, parameters: params }),
    staleTime: 5 * 60 * 1000, // 5 分钟缓存
    retry: 2,
    enabled: Boolean(query),
  });
}
```

### 5. KnowledgeGraphExplorer 数据流重构

**Decision**: 将模拟数据替换为 React Query + Neo4j API，保持 UI 组件不变

**Rationale**:
- 最小化 UI 改动
- 利用 React Query 的 loading/error 状态
- 支持数据刷新和缓存失效

**Implementation**:
```typescript
// pages/gmcp/KnowledgeGraphExplorer.tsx

function KnowledgeGraphExplorer() {
  const [cypherQuery, setCypherQuery] = useState(DEFAULT_QUERY);

  // 替换模拟数据为真实 API 调用
  const { data, isLoading, error, refetch } = useNeo4jQuery(cypherQuery);

  // 转换 API 响应为图可视化格式
  const graphData = useMemo(() => {
    if (!data) return { nodes: [], edges: [] };
    return transformToVisFormat(data);
  }, [data]);

  // UI 组件保持不变
  return (
    <div className="knowledge-graph-explorer">
      <CypherEditor value={cypherQuery} onChange={setCypherQuery} />
      <ExecuteButton onClick={() => refetch()} loading={isLoading} />
      {error && <ErrorAlert message={error.message} />}
      <GraphVisualization data={graphData} />
    </div>
  );
}
```

## Risks / Trade-offs

| Risk | Impact | Mitigation |
|------|--------|------------|
| ErrorBoundary 掩盖底层问题 | Low - 开发者可能忽略真实错误 | 错误日志 + 开发环境显示详细信息 |
| IntersectionObserver 兼容性 | Low - IE11 不支持 | 提供 polyfill 或降级方案 |
| Neo4j API 不可用 | Medium - 功能降级 | 保留模拟数据作为 fallback |
| React Query 缓存过期 | Low - 数据可能不是最新 | 提供手动刷新按钮 |
| Monaco 异步加载闪烁 | Low - 用户体验 | 添加 loading skeleton |

## Implementation Plan

### Phase 1: 黑屏修复（Day 1）
1. 创建 `ErrorFallbackPage` 组件
2. 修改 `LazyRoute` 添加 ErrorBoundary
3. 测试各 GMCP 页面的错误处理

### Phase 2: 性能优化（Day 2-3）
1. 实现 `useLazyChart` hook
2. 重构 `TimeSeriesAnalyzer` 图表加载
3. 重构 `CypherEditor` 异步加载
4. 扩展 `RoutePreloader` 配置

### Phase 3: Neo4j 集成（Day 4-5）
1. 创建 `Neo4jClient` API 客户端
2. 实现 `useNeo4jQuery` hook
3. 重构 `KnowledgeGraphExplorer` 数据层
4. 添加错误处理和 fallback

### Phase 4: 测试与验证（Day 6）
1. 编写单元测试
2. 进行性能基准测试
3. E2E 测试验证

## Open Questions

1. **Neo4j API 认证**: 是否需要 API Key 或使用现有 JWT？
   - Proposal: 复用现有用户认证 token

2. **图数据格式标准化**: Neo4j 返回格式与前端可视化组件兼容？
   - Proposal: 在 API 层做转换，前端保持 `{ nodes, edges }` 格式

3. **查询超时处理**: 复杂 Cypher 查询可能超时？
   - Proposal: 默认 30 秒超时，支持用户取消
