# Card Migration Guide

This guide documents the migration of existing Chat cards to the new CardPlugin system.

## Overview

The CardPlugin system provides a unified, extensible architecture for rendering cards in the chat interface. Two cards have been migrated:

1. **ExecutionLogCard** → **ExecutionLogCardPlugin**
2. **AlarmClusterCard** → **AlarmClusterCardPlugin**

## Migrated Cards

### 1. ExecutionLogCardPlugin

**Plugin ID:** `execution_log`
**Category:** `CardCategory.SYSTEM`
**Mode:** `react`

**Data Structure:**
```typescript
interface ExecutionLogData {
  logs?: Array<{
    trace_id: string;
    tool_name: string;
    status: 'pending' | 'running' | 'success' | 'failure' | 'timeout' | 'cancelled';
    duration_ms?: number;
    started_at?: string;
    error?: string;
    output_summary?: string;
  }>;
  step_id?: number;
  step_title?: string;
  total_tools?: number;
  successful?: number;
  failed?: number;
  title?: string;
  expandable?: boolean;
  expanded?: boolean;
}
```

**Features:**
- Real-time execution log display
- Status indicators with icons and colors
- Progress tracking with success/failure counts
- Expandable/collapsible card layout
- Action bar support
- Accessibility (ARIA labels, keyboard navigation)

**Usage:**
```typescript
import { cardPluginRegistry } from '@/components/CardPlugin';
import { executionLogCardPlugin } from '@/components/CardPlugin/plugins';

// Register the plugin
cardPluginRegistry.register(executionLogCardPlugin);

// Render with CardRenderer
<CardRenderer
  card={{
    card_type: 'execution_log',
    data: {
      logs: [...],
      title: 'Tool Execution Log',
      expandable: true,
      expanded: true
    }
  }}
  onAction={(actionId, cardId) => console.log(actionId)}
/>
```

---

### 2. AlarmClusterCardPlugin

**Plugin ID:** `alarm_cluster`
**Category:** `CardCategory.SYSTEM`
**Mode:** `react`

**Data Structure:**
```typescript
interface AlarmClusterData {
  clusters?: Array<{
    cluster_id: string;
    root_cause?: string;
    severity: 'critical' | 'high' | 'warning' | 'info';
    alarm_count: number;
    source?: string;
    first_alarm_time?: string;
    alarms?: Array<{
      alarm_id: string;
      message: string;
      level: string;
      timestamp: string;
    }>;
  }>;
  total_alarms?: number;
  noise_rate?: number;
  analysis_summary?: string;
  title?: string;
  expandable?: boolean;
  expanded?: boolean;
}
```

**Features:**
- Clustered alarm visualization
- Severity-based color coding
- Noise rate calculation display
- Per-cluster actions (mark false positive, add to whitelist)
- Expandable alarm details
- Action bar support
- Accessibility (ARIA labels, keyboard navigation)

**Usage:**
```typescript
import { cardPluginRegistry } from '@/components/CardPlugin';
import { alarmClusterCardPlugin } from '@/components/CardPlugin/plugins';

// Register the plugin
cardPluginRegistry.register(alarmClusterCardPlugin);

// Render with CardRenderer
<CardRenderer
  card={{
    card_type: 'alarm_cluster',
    data: {
      clusters: [...],
      total_alarms: 42,
      noise_rate: 0.15,
      title: 'Alarm Analysis',
      expandable: true,
      expanded: true
    }
  }}
  onAction={(actionId, cardId, data) => {
    if (actionId.startsWith('cluster_')) {
      console.log('Cluster action:', actionId, data);
    }
  }}
/>
```

---

## Migration Changes

### Key Differences from Old System

1. **Props Interface**
   - Old: `{ data: CardData, onAction?: (actionId, payload?) => void }`
   - New: `{ cardId, data, actions?, onAction, onArtifactOpen? }`

2. **Action Handling**
   - Old: `onAction(actionId, payload?)`
   - New: `onAction(actionId, cardId, data?)`
   - Cluster-specific actions now include `cluster_` prefix

3. **Card Wrapper**
   - Old: Uses `CardBase` component
   - New: Self-contained with built-in expand/collapse logic

4. **Type Safety**
   - Old: Generic `CardData` with content casting
   - New: Strongly-typed data interfaces per plugin

5. **Registration**
   - Old: Context-based `CardRegistry`
   - New: Singleton `cardPluginRegistry`

### Preserved Features

- ✅ Expandable/collapsible behavior
- ✅ Action bar with buttons
- ✅ Variant styling (success, error, warning, info)
- ✅ Dark mode support
- ✅ Accessibility (ARIA, keyboard navigation)
- ✅ All visual styling and layouts
- ✅ Icon usage and animations

---

## Registration Example

To use these plugins in your application, register them during app initialization:

```typescript
// src/plugins/index.ts
import { cardPluginRegistry } from '@/components/CardPlugin';
import {
  executionLogCardPlugin,
  alarmClusterCardPlugin,
  taskCardPlugin,
  planCardPlugin,
  // ... other plugins
} from '@/components/CardPlugin/plugins';

export function registerCardPlugins() {
  cardPluginRegistry.registerAll([
    executionLogCardPlugin,
    alarmClusterCardPlugin,
    taskCardPlugin,
    planCardPlugin,
    // ... add more plugins
  ]);
}
```

Then call it in your app entry point:

```typescript
// src/App.tsx or src/main.tsx
import { registerCardPlugins } from './plugins';

registerCardPlugins();

// ... rest of app initialization
```

---

## Testing

Both plugins have been type-checked and follow the same patterns as existing plugins in the system:

```bash
# Run type checking
npm run type-check

# Run tests (if applicable)
npm test
```

---

## File Locations

- **ExecutionLogCardPlugin:** `frontend/src/components/CardPlugin/plugins/ExecutionLogCardPlugin.tsx`
- **AlarmClusterCardPlugin:** `frontend/src/components/CardPlugin/plugins/AlarmClusterCardPlugin.tsx`
- **Plugin Exports:** `frontend/src/components/CardPlugin/plugins/index.ts`
- **Original Cards:** `frontend/src/components/Chat/cards/` (preserved for reference)

---

## Next Steps

1. ✅ Create plugin files with React mode
2. ✅ Export plugins from index.ts
3. ✅ Type-check for errors
4. ⏳ Register plugins in application initialization
5. ⏳ Update chat components to use CardRenderer instead of CardRegistry
6. ⏳ Test plugins with real data
7. ⏳ Deprecate old CardRegistry system (after migration complete)

---

## Support

For questions or issues with the migration, refer to:
- [CardPlugin README](/frontend/src/components/CardPlugin/README.md)
- [CardPlugin Architecture](/frontend/src/components/CardPlugin/ARCHITECTURE.md)
- [CardPlugin Quickstart](/frontend/src/components/CardPlugin/QUICKSTART.md)
