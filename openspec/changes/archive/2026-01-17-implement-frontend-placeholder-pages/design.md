# Design: Frontend Placeholder Pages Implementation

## Overview

This document captures architectural decisions and technical patterns for implementing the 11 placeholder pages in the Grid AutoPilot frontend.

## Key Design Decisions

### 1. Chart Library Selection

**Decision**: Use ECharts for complex visualizations, Recharts for simpler charts.

**Rationale**:
- ECharts provides better performance for large datasets (100k+ points)
- Built-in support for WebGL rendering
- Rich interaction features (zoom, pan, brush)
- Native support for heatmaps, scatter plots, and specialized charts
- Recharts already used in existing pages (consistency)

**Trade-offs**:
- Larger bundle size (~500KB for ECharts)
- Different API patterns between ECharts and Recharts

**Mitigation**:
- Use dynamic imports for ECharts-heavy pages
- Create wrapper components to normalize API

### 2. Graph Visualization Library

**Decision**: Use @antv/g6 for topology and knowledge graph visualization.

**Rationale**:
- Excellent performance with Canvas/WebGL rendering
- Built-in layout algorithms (force-directed, hierarchical, etc.)
- Rich interaction API
- Active maintenance and good documentation
- Better suited for large graphs (1000+ nodes) vs. cytoscape.js

**Alternatives Considered**:
- `cytoscape.js` - Good but slower for large graphs
- `react-force-graph` - WebGL but less customization
- `d3-force` - Requires more manual work

### 3. Code Editor for Cypher Queries

**Decision**: Use Monaco Editor (@monaco-editor/react).

**Rationale**:
- Full-featured code editor (VS Code engine)
- Easy syntax highlighting customization
- Built-in autocomplete API
- Existing pattern in codebase

**Implementation**:
```typescript
// Custom Cypher language definition
const cypherLanguage = {
  keywords: ['MATCH', 'WHERE', 'RETURN', 'CREATE', 'DELETE', ...],
  tokenizer: { /* ... */ }
};
```

### 4. Real-time Data Strategy

**Decision**: Use WebSocket with automatic reconnection for real-time data.

**Rationale**:
- Lower latency than SSE for bidirectional communication
- Existing WebSocket client in `frontend/src/api/websocket.ts`
- Better suited for high-frequency time-series data

**Pattern**:
```typescript
// Custom hook for WebSocket subscription
function useTimeSeriesStream(variables: string[], onData: (data) => void) {
  const ws = useRef<WebSocket>();

  useEffect(() => {
    ws.current = createWebSocket('/ws/time-series');
    ws.current.send(JSON.stringify({ subscribe: variables }));
    ws.current.onmessage = (event) => onData(JSON.parse(event.data));

    return () => ws.current?.close();
  }, [variables]);
}
```

### 5. Large Data Handling

**Decision**: Implement data sampling and virtual rendering for performance.

**Patterns**:

1. **LTTB Downsampling** for time-series visualization:
   ```typescript
   // Largest Triangle Three Buckets algorithm
   function downsample(data: Point[], threshold: number): Point[] {
     if (data.length <= threshold) return data;
     // LTTB implementation...
   }
   ```

2. **Virtual Scrolling** for large tables:
   - Use `@tanstack/react-virtual`
   - Only render visible rows

3. **Level of Detail (LOD)** for graphs:
   - Show simplified nodes when zoomed out
   - Load full details on zoom in

### 6. Page Component Structure

**Decision**: Follow existing page component patterns.

**Standard Structure**:
```
PageName/
├── index.tsx           # Main page component
├── components/         # Page-specific components
│   ├── ChartPanel.tsx
│   ├── ControlsPanel.tsx
│   └── DetailPanel.tsx
├── hooks/              # Page-specific hooks
│   └── usePageData.ts
└── utils/              # Page-specific utilities
```

**For simpler pages**: Single file in `pages/subsystem/PageName.tsx`

### 7. State Management

**Decision**: Use local state with React hooks; Zustand for cross-component state.

**Rationale**:
- Most page state is local (form values, UI state)
- Zustand already used for global state (theme, user, etc.)
- Avoid prop drilling for deeply nested components

**Pattern**:
```typescript
// Page-level state with Zustand slice
interface TimeSeriesPageState {
  selectedVariables: string[];
  timeRange: DateRange;
  setSelectedVariables: (vars: string[]) => void;
}

const useTimeSeriesStore = create<TimeSeriesPageState>((set) => ({
  selectedVariables: [],
  timeRange: { start: null, end: null },
  setSelectedVariables: (vars) => set({ selectedVariables: vars }),
}));
```

### 8. Error Handling and Loading States

**Decision**: Implement graceful degradation with mock data fallback.

**Pattern**:
```typescript
function useApiWithFallback<T>(
  fetcher: () => Promise<T>,
  mockData: T
) {
  const [data, setData] = useState<T | null>(null);
  const [isLoading, setIsLoading] = useState(true);
  const [error, setError] = useState<Error | null>(null);
  const [isMock, setIsMock] = useState(false);

  useEffect(() => {
    fetcher()
      .then(setData)
      .catch((err) => {
        setError(err);
        setData(mockData);
        setIsMock(true);
      })
      .finally(() => setIsLoading(false));
  }, []);

  return { data, isLoading, error, isMock };
}
```

**UI Indication**:
```tsx
{isMock && (
  <Alert variant="warning">
    Backend unavailable. Showing sample data.
  </Alert>
)}
```

## Component Architecture

### Shared Components to Create

1. **ChartContainer** - Wrapper with loading/error states, export button
2. **DataTable** - Virtual scrolling table with sort/filter
3. **GraphCanvas** - G6 wrapper with common interactions
4. **CodeEditor** - Monaco wrapper for Cypher/SQL
5. **TimeRangePicker** - Date range with presets

### Page Layout Patterns

**Dashboard Layout** (TimeSeriesAnalyzer, RiskAssessment):
```
┌─────────────────────────────────────────┐
│ Controls (filters, selectors)           │
├─────────────────────────────────────────┤
│                                         │
│           Main Chart Area               │
│                                         │
├──────────────────┬──────────────────────┤
│   Stats Panel    │   Details Panel      │
└──────────────────┴──────────────────────┘
```

**Explorer Layout** (KnowledgeGraphExplorer, TopologyViewer):
```
┌──────────┬──────────────────────────────┐
│          │                              │
│  Query   │      Graph Canvas            │
│  Panel   │                              │
│          ├──────────────────────────────┤
│          │      Detail Panel            │
└──────────┴──────────────────────────────┘
```

**List-Detail Layout** (SchedulingPanel, TicketManager):
```
┌─────────────────────────────────────────┐
│ Toolbar (create, filters, search)       │
├───────────────────┬─────────────────────┤
│                   │                     │
│    List Table     │   Detail/Preview    │
│                   │                     │
│                   │                     │
└───────────────────┴─────────────────────┘
```

## API Integration Patterns

### REST API Calls

Use existing `api` client from `frontend/src/api/client.ts`:

```typescript
import { timeSeriesApi } from '@/api/client';

// In component
const { data, error, isLoading } = useQuery({
  queryKey: ['timeSeries', variables, timeRange],
  queryFn: () => timeSeriesApi.analyze({ variables, timeRange }),
});
```

### WebSocket Subscriptions

```typescript
import { createWebSocket } from '@/api/websocket';

function useRealtimeData(topic: string) {
  const [data, setData] = useState(null);

  useEffect(() => {
    const ws = createWebSocket(topic, {
      onMessage: (msg) => setData(msg),
      onError: (err) => console.error(err),
    });
    return () => ws.close();
  }, [topic]);

  return data;
}
```

## Testing Strategy

### Unit Tests

- Component rendering with mock data
- Hook behavior testing
- Utility function testing

```typescript
// Example test
describe('TimeSeriesAnalyzer', () => {
  it('renders chart with data', () => {
    render(<TimeSeriesAnalyzer />);
    expect(screen.getByTestId('time-series-chart')).toBeInTheDocument();
  });

  it('handles API error gracefully', async () => {
    server.use(rest.get('/api/timeseries', (req, res, ctx) =>
      res(ctx.status(500))
    ));
    render(<TimeSeriesAnalyzer />);
    expect(await screen.findByText(/error/i)).toBeInTheDocument();
  });
});
```

### Integration Tests

- API integration with MSW (Mock Service Worker)
- User interaction flows

## Performance Targets

| Metric | Target | Measurement |
|--------|--------|-------------|
| Initial Load | < 2s | Lighthouse |
| Chart Render | < 500ms for 10k points | Performance API |
| Graph Layout | < 1s for 1000 nodes | Performance API |
| Memory Usage | < 200MB per page | DevTools |
| FPS during interaction | >= 60 | DevTools |

## Accessibility Considerations

- All charts have ARIA labels
- Keyboard navigation for graph exploration
- Screen reader announcements for data updates
- Color-blind friendly palettes
- Focus management for dialogs

## Internationalization

- Use existing `react-i18next` setup
- Add translations in `frontend/src/locales/`
- Date formatting with `date-fns` locale support
