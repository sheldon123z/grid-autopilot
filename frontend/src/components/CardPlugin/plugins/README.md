# Card Plugins

This directory contains React-based card plugins for the CardPlugin system.

## Available Plugins

### Visualization Cards

| Plugin ID | Component | Description |
|-----------|-----------|-------------|
| `topology_locate` | TopologyLocateCardPlugin | Displays topology localization with fault node highlighting |

### Business Cards

| Plugin ID | Component | Description |
|-----------|-----------|-------------|
| `ticket_draft` | TicketDraftCardPlugin | Displays work ticket drafts with preview and actions |
| `task_card` | TaskCardPlugin | Displays task information with status and actions |
| `plan_card` | PlanCardPlugin | Displays execution plans with steps and progress |
| `alarm_cluster` | AlarmClusterCardPlugin | Displays alarm clusters with severity and filtering |
| `execution_log` | ExecutionLogCardPlugin | Displays execution logs with filtering and details |
| `cruise_report` | CruiseReportCardPlugin | Displays autonomous cruise reports |
| `risk_assessment` | RiskAssessmentCardPlugin | Displays risk assessment data |

## Plugin Structure

Each plugin file exports:
1. **Data Interface** - TypeScript interface for card data
2. **Component** - React component for rendering
3. **Plugin Definition** - Plugin metadata and registration info
4. **Default Export** - Plugin definition for easy importing

### Example Structure

```typescript
// Data interface
export interface MyCardData {
  field1: string;
  field2: number;
}

// Component
export function MyCardComponent({ data: rawData }: CardPluginProps) {
  const data = rawData as MyCardData;
  return <div>...</div>;
}

// Plugin definition
export const myCardPlugin: ReactCardPlugin = {
  id: 'my_card',
  version: '1.0.0',
  name: 'My Card',
  category: CardCategory.BUSINESS,
  mode: 'react',
  component: MyCardComponent,
};

// Default export
export default myCardPlugin;
```

## Adding New Plugins

1. Create a new file in this directory: `MyCardPlugin.tsx`
2. Follow the structure shown above
3. Add exports to `index.ts`
4. Register the plugin in the main application

## Migration from Legacy Cards

See [MIGRATION_SUMMARY.md](./MIGRATION_SUMMARY.md) for details on migrating legacy chat cards to the plugin system.

## Usage

```typescript
import { cardPluginRegistry } from '@/components/CardPlugin';
import { topologyLocateCardPlugin } from '@/components/CardPlugin/plugins';

// Register plugin
cardPluginRegistry.register(topologyLocateCardPlugin);

// Use in CardRenderer
<CardRenderer
  card={{
    card_type: 'topology_locate',
    data: { /* card data */ }
  }}
/>
```

## Type Safety

All plugins use type casting from `CardPluginProps` to maintain type safety:

```typescript
export function MyComponent({ data: rawData }: CardPluginProps) {
  const data = rawData as MyCardData;
  // Now 'data' is properly typed
}
```

This pattern ensures compatibility with the plugin system while maintaining strong typing within components.
