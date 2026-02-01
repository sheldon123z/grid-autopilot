# Card Plugin System

A flexible, extensible framework for rendering custom card types in chat messages.

## Architecture

```
CardPlugin/
├── types.ts              # TypeScript type definitions
├── registry.ts           # Plugin registration system
├── CardRenderer.tsx      # Dynamic card renderer
├── GenericCard.tsx       # Fallback for unknown types
├── templates/            # Built-in JSON templates
│   ├── KeyValueTemplate.tsx
│   ├── TableTemplate.tsx
│   ├── ListTemplate.tsx
│   └── index.ts
└── index.ts             # Public API exports
```

## Core Concepts

### 1. Card Plugin Types

**JSON Mode** - Template-based rendering:
- Uses predefined templates (KeyValue, Table, List)
- Simple data-driven approach
- Best for standard layouts

**React Mode** - Component-based rendering:
- Full custom React components
- Complete control over rendering
- Best for complex/interactive cards

### 2. Plugin Registry

Singleton registry for managing all card plugins:

```typescript
import { cardPluginRegistry } from '@/components/CardPlugin';

// Register a plugin
cardPluginRegistry.register({
  id: 'system.status',
  version: '1.0.0',
  name: 'System Status',
  category: CardCategory.SYSTEM,
  mode: 'json',
  template: KeyValueTemplate
});

// Lookup a plugin
const plugin = cardPluginRegistry.get('system.status');

// Get by category
const systemCards = cardPluginRegistry.getByCategory(CardCategory.SYSTEM);
```

### 3. Card Renderer

Dynamically renders cards based on their type:

```tsx
import { CardRenderer } from '@/components/CardPlugin';

<CardRenderer
  card={card}
  onAction={handleAction}
  onArtifactOpen={handleArtifact}
/>
```

## Usage Examples

### JSON-based Card (Simple)

```typescript
import { cardPluginRegistry, CardCategory } from '@/components/CardPlugin';
import { KeyValueTemplate } from '@/components/CardPlugin/templates';

cardPluginRegistry.register({
  id: 'device.info',
  version: '1.0.0',
  name: 'Device Information',
  description: 'Display device metadata',
  category: CardCategory.BUSINESS,
  mode: 'json',
  template: KeyValueTemplate,
  actions: [
    {
      id: 'refresh',
      label: 'Refresh',
      icon: 'RefreshCw',
      style: 'default'
    }
  ]
});

// Backend sends:
{
  "card_type": "device.info",
  "data": {
    "title": "Transformer #1",
    "items": [
      { "key": "Status", "value": "Online", "highlight": true },
      { "key": "Voltage", "value": "220", "unit": "kV" },
      { "key": "Load", "value": "85", "unit": "%" }
    ]
  }
}
```

### React-based Card (Advanced)

```typescript
import { cardPluginRegistry, CardCategory, CardPluginProps } from '@/components/CardPlugin';

// Custom React component
function TopologyCard({ data, onAction }: CardPluginProps<TopologyData>) {
  return (
    <div className="panel rounded-lg p-4">
      <h3>{data.title}</h3>
      <NetworkGraph nodes={data.nodes} edges={data.edges} />
      <button onClick={() => onAction?.('expand', data.id)}>
        Expand
      </button>
    </div>
  );
}

// Register
cardPluginRegistry.register({
  id: 'topology.network',
  version: '1.0.0',
  name: 'Network Topology',
  category: CardCategory.VISUALIZATION,
  mode: 'react',
  component: TopologyCard
});
```

### Batch Registration

```typescript
import { cardPluginRegistry } from '@/components/CardPlugin';
import * as myPlugins from './plugins';

// Register all at once
cardPluginRegistry.registerAll([
  myPlugins.deviceInfoPlugin,
  myPlugins.alarmListPlugin,
  myPlugins.topologyPlugin
]);
```

## Built-in Templates

### KeyValueTemplate

Display key-value pairs with optional highlighting:

```typescript
{
  "title": "Device Status",
  "items": [
    { "key": "ID", "value": "T001" },
    { "key": "Voltage", "value": "220", "unit": "kV" },
    { "key": "Status", "value": "Online", "highlight": true }
  ]
}
```

### TableTemplate

Display tabular data with column configuration:

```typescript
{
  "title": "Recent Alarms",
  "columns": [
    { "key": "time", "label": "Time", "align": "left" },
    { "key": "level", "label": "Level", "align": "center" },
    { "key": "message", "label": "Message", "align": "left" }
  ],
  "rows": [
    { "time": "14:23", "level": "High", "message": "Voltage spike" }
  ],
  "striped": true
}
```

### ListTemplate

Display lists with status indicators:

```typescript
{
  "title": "Action Items",
  "items": [
    {
      "text": "Check transformer T001",
      "status": "success",
      "badge": "Done"
    },
    {
      "text": "Review alarm logs",
      "status": "warning",
      "subtext": "High priority"
    }
  ],
  "ordered": false
}
```

## Actions and Interactions

### Define Actions

```typescript
actions: [
  {
    id: 'refresh',
    label: 'Refresh Data',
    icon: 'RefreshCw',
    style: 'default'
  },
  {
    id: 'delete',
    label: 'Delete',
    icon: 'Trash2',
    style: 'danger',
    confirm: {
      title: 'Confirm Deletion',
      description: 'Are you sure you want to delete this item?'
    }
  },
  {
    id: 'analyze',
    label: 'Analyze',
    icon: 'TrendingUp',
    style: 'primary',
    agentAction: {
      type: 'analyze_device',
      payload: { deviceId: 'T001' }
    }
  }
]
```

### Handle Actions

```typescript
<CardRenderer
  card={card}
  onAction={(actionId, cardId, data) => {
    if (actionId === 'refresh') {
      refetchData(cardId);
    }
  }}
/>
```

## Opening Artifacts

```typescript
<CardRenderer
  card={card}
  onArtifactOpen={(artifact) => {
    if (artifact.type === 'chart') {
      openChartViewer(artifact);
    }
  }}
/>
```

## Best Practices

1. **Use JSON mode for simple layouts** - Templates are faster to implement
2. **Use React mode for complex interactions** - Full control when needed
3. **Follow naming conventions** - `category.specific_type` (e.g., `system.status`)
4. **Version your plugins** - Use semver for tracking changes
5. **Provide schemas** - Help validate data structure
6. **Include descriptions** - Document what each card type does
7. **Handle errors gracefully** - System falls back to GenericCard

## Plugin Categories

- `CardCategory.VISUALIZATION` - Charts, graphs, topology views
- `CardCategory.BUSINESS` - Domain-specific business cards
- `CardCategory.SYSTEM` - System status, logs, diagnostics

## Type Safety

All types are fully typed with TypeScript:

```typescript
import type {
  CardPlugin,
  CardPluginProps,
  CardAction
} from '@/components/CardPlugin';

// Type-safe plugin definition
const myPlugin: CardPlugin = { ... };

// Type-safe component props
function MyCard(props: CardPluginProps<MyDataType>) { ... }
```

## Testing

```typescript
import { cardPluginRegistry } from '@/components/CardPlugin';

// In tests
beforeEach(() => {
  cardPluginRegistry.clear();
});

test('renders custom card', () => {
  cardPluginRegistry.register(testPlugin);
  // ... test code
});
```

## Migration Guide

When adding new card types:

1. Define your data structure
2. Choose JSON or React mode
3. Implement the template/component
4. Register the plugin on app initialization
5. Backend sends `card_type` matching plugin `id`

## Performance Notes

- Registry lookups are O(1) via Map
- Template cards are lighter than React components
- GenericCard is the performance fallback
- No re-registration overhead (single registry instance)
