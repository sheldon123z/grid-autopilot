# Card Plugin System - Quick Start Guide

## 5-Minute Setup

### Step 1: Import and Register (30 seconds)

In your app initialization file (e.g., `App.tsx` or `main.tsx`):

```typescript
import { cardPluginRegistry, CardCategory } from '@/components/CardPlugin';
import { KeyValueTemplate } from '@/components/CardPlugin/templates';

// Register a simple card type
cardPluginRegistry.register({
  id: 'device.status',
  version: '1.0.0',
  name: 'Device Status',
  category: CardCategory.BUSINESS,
  mode: 'json',
  template: KeyValueTemplate
});
```

### Step 2: Render Cards (30 seconds)

In your chat message component:

```typescript
import { CardRenderer } from '@/components/CardPlugin';

function ChatMessage({ message }) {
  return (
    <div>
      <p>{message.text}</p>
      {message.cards?.map((card, idx) => (
        <CardRenderer key={idx} card={card} />
      ))}
    </div>
  );
}
```

### Step 3: Backend Integration (1 minute)

Your backend should send cards in this format:

```python
# Python example
{
    "card_type": "device.status",
    "data": {
        "title": "Transformer #1",
        "items": [
            {"key": "Status", "value": "Online", "highlight": True},
            {"key": "Voltage", "value": 220, "unit": "kV"}
        ]
    }
}
```

That's it! Your cards will now render automatically.

---

## Common Use Cases

### Use Case 1: Simple Key-Value Display

**Backend**:
```json
{
  "card_type": "device.status",
  "data": {
    "title": "Device Info",
    "items": [
      {"key": "ID", "value": "T001"},
      {"key": "Status", "value": "Online", "highlight": true}
    ]
  }
}
```

**Registration**:
```typescript
import { KeyValueTemplate } from '@/components/CardPlugin/templates';

cardPluginRegistry.register({
  id: 'device.status',
  mode: 'json',
  template: KeyValueTemplate,
  // ... other fields
});
```

### Use Case 2: Table Display

**Backend**:
```json
{
  "card_type": "alarm.list",
  "data": {
    "title": "Recent Alarms",
    "columns": [
      {"key": "time", "label": "Time"},
      {"key": "message", "label": "Message"}
    ],
    "rows": [
      {"time": "14:23", "message": "High voltage"}
    ]
  }
}
```

**Registration**:
```typescript
import { TableTemplate } from '@/components/CardPlugin/templates';

cardPluginRegistry.register({
  id: 'alarm.list',
  mode: 'json',
  template: TableTemplate,
  // ... other fields
});
```

### Use Case 3: Action List

**Backend**:
```json
{
  "card_type": "action.items",
  "data": {
    "title": "Tasks",
    "items": [
      {
        "text": "Check T001",
        "status": "success",
        "badge": "Done"
      }
    ]
  }
}
```

**Registration**:
```typescript
import { ListTemplate } from '@/components/CardPlugin/templates';

cardPluginRegistry.register({
  id: 'action.items',
  mode: 'json',
  template: ListTemplate,
  // ... other fields
});
```

---

## Adding Actions

Want clickable buttons on your cards?

**Registration with actions**:
```typescript
cardPluginRegistry.register({
  id: 'device.status',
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
```

**Handle action clicks**:
```typescript
<CardRenderer
  card={card}
  onAction={(actionId, cardId) => {
    if (actionId === 'refresh') {
      // Your refresh logic here
      console.log('Refreshing card:', cardId);
    }
  }}
/>
```

---

## Creating Custom Cards

Need something beyond the built-in templates?

### Option 1: Create a .tsx component

```typescript
// MyCard.tsx
import { CardPluginProps } from '@/components/CardPlugin';

interface MyData {
  title: string;
  value: number;
}

export function MyCard({ data }: CardPluginProps<MyData>) {
  return (
    <div className="panel rounded-lg p-4 bg-grid-panel/60">
      <h3>{data.title}</h3>
      <p className="text-2xl">{data.value}</p>
    </div>
  );
}
```

### Option 2: Register as React plugin

```typescript
import { MyCard } from './MyCard';

cardPluginRegistry.register({
  id: 'my.custom.card',
  version: '1.0.0',
  name: 'My Card',
  category: CardCategory.VISUALIZATION,
  mode: 'react',
  component: MyCard
});
```

---

## Troubleshooting

### Card not rendering?

1. **Check registration**:
   ```typescript
   console.log(cardPluginRegistry.has('your.card.type'));
   // Should be true
   ```

2. **Check card_type match**:
   ```typescript
   // Backend card_type must exactly match plugin id
   card.card_type === plugin.id
   ```

3. **Check data structure**:
   ```typescript
   // Make sure data matches template expectations
   console.log(card.data);
   ```

### Seeing GenericCard instead?

This means no plugin is registered for that `card_type`. Register it:
```typescript
cardPluginRegistry.register({
  id: card.card_type, // Match exactly
  // ... rest of config
});
```

### TypeScript errors?

For templates, use type assertion:
```typescript
template: KeyValueTemplate as any
```

---

## Tips & Tricks

1. **Register early** - Do it in app initialization, not in components
2. **Use categories** - Organize plugins by category for easier management
3. **Version plugins** - Use semver (1.0.0) for tracking changes
4. **Check stats** - Use `cardPluginRegistry.getStats()` to debug
5. **Test fallback** - GenericCard shows you exactly what data backend sent

---

## Common Patterns

### Pattern 1: Batch Registration

```typescript
const plugins = [
  { id: 'device.status', template: KeyValueTemplate, ... },
  { id: 'alarm.list', template: TableTemplate, ... },
  { id: 'action.items', template: ListTemplate, ... }
];

cardPluginRegistry.registerAll(plugins);
```

### Pattern 2: Conditional Actions

```typescript
<CardRenderer
  card={card}
  onAction={(actionId, cardId, data) => {
    switch (actionId) {
      case 'refresh': return refetch(cardId);
      case 'delete': return confirm() && remove(cardId);
      case 'export': return download(data);
    }
  }}
/>
```

### Pattern 3: Plugin Factory

```typescript
function createDevicePlugin(deviceType: string) {
  return {
    id: `device.${deviceType}`,
    name: `${deviceType} Device`,
    category: CardCategory.BUSINESS,
    mode: 'json',
    template: KeyValueTemplate
  };
}

cardPluginRegistry.register(createDevicePlugin('transformer'));
cardPluginRegistry.register(createDevicePlugin('breaker'));
```

---

## Performance Tips

- Registry lookup is O(1) - don't worry about performance
- Templates are lightweight - use them for simple cases
- React components for complex logic only
- GenericCard is fast fallback - not a performance concern

---

## Next Steps

1. ✅ Register your first plugin
2. ✅ Test with backend data
3. ✅ Add actions if needed
4. ✅ Create custom components for complex cases
5. ✅ Add more plugins as you go

See `README.md` for full documentation.
See `example.ts` for complete code examples.
See `SUMMARY.md` for implementation details.

---

**Need help?** Check the example file or README for more details.
