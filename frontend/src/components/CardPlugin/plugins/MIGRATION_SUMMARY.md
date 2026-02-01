# Card Migration Summary

## Overview

This document summarizes the migration of two card components from the legacy Chat cards system to the new CardPlugin architecture.

## Migrated Cards

### 1. TopologyLocateCardPlugin

**Original Location:** `frontend/src/components/Chat/cards/TopologyLocateCard.tsx`
**New Location:** `frontend/src/components/CardPlugin/plugins/TopologyLocateCardPlugin.tsx`

**Properties:**
- **Plugin ID:** `topology_locate`
- **Category:** `VISUALIZATION`
- **Mode:** `react`
- **Version:** `1.0.0`

**Features:**
- Displays fault location with confidence level
- Shows topology summary (total nodes, affected count)
- Visual topology representation with highlighted fault nodes
- Propagation path visualization
- Recommended isolation points

**Data Structure:**
```typescript
interface TopologyLocateData {
  fault_location?: string;
  confidence?: number;
  affected_nodes?: string[];
  propagation_path?: string[];
  isolation_points?: string[];
  topology_summary?: {
    total_nodes?: number;
    affected_count?: number;
  };
}
```

### 2. TicketDraftCardPlugin

**Original Location:** `frontend/src/components/Chat/cards/TicketDraftCard.tsx`
**New Location:** `frontend/src/components/CardPlugin/plugins/TicketDraftCardPlugin.tsx`

**Properties:**
- **Plugin ID:** `ticket_draft`
- **Category:** `BUSINESS`
- **Mode:** `react`
- **Version:** `1.0.0`

**Features:**
- Ticket header with ID, priority, and status badges
- Ticket title and description
- Equipment list with tags
- Risk assessment display
- Metadata (created_at, source, diagnosis_id)
- Quick action buttons (Edit, Submit, Export)

**Data Structure:**
```typescript
interface TicketDraftData {
  ticket_id?: string;
  title?: string;
  description?: string;
  priority?: 'high' | 'medium' | 'low';
  status?: 'draft' | 'pending' | 'submitted';
  equipment_ids?: string[];
  created_at?: string;
  source?: string;
  diagnosis_id?: string;
  risk_assessment?: {
    risk_level?: string;
    risk_score?: number;
    risk_factors?: string[];
  };
}
```

## Key Changes

### 1. Component Structure
- **Old:** Used `CardBase` wrapper component
- **New:** Direct component rendering within plugin system

### 2. Props Interface
- **Old:** Custom props interface with `CardData`
- **New:** Standard `CardPluginProps<T>` interface with type casting

### 3. Action Handling
- **Old:** `onAction(actionId: string, payload?: Record<string, unknown>)`
- **New:** `onAction(actionId: string, cardId: string, data?: unknown)`

### 4. Type Safety
- Components now properly cast `rawData as SpecificDataType` to maintain type safety
- Follows the pattern established by other plugins in the system

## Usage

### Registering the Plugins

```typescript
import { cardPluginRegistry } from '@/components/CardPlugin';
import { topologyLocateCardPlugin, ticketDraftCardPlugin } from '@/components/CardPlugin/plugins';

// Register plugins
cardPluginRegistry.register(topologyLocateCardPlugin);
cardPluginRegistry.register(ticketDraftCardPlugin);
```

### Using in Card Renderer

```typescript
import { CardRenderer } from '@/components/CardPlugin';

// Render topology locate card
<CardRenderer
  card={{
    card_type: 'topology_locate',
    data: {
      fault_location: 'Node-A',
      confidence: 0.85,
      affected_nodes: ['Node-A', 'Node-B', 'Node-C']
    }
  }}
  onAction={handleAction}
/>

// Render ticket draft card
<CardRenderer
  card={{
    card_type: 'ticket_draft',
    data: {
      ticket_id: 'TK-20260122-001',
      title: 'Equipment Maintenance',
      priority: 'high',
      status: 'draft'
    }
  }}
  onAction={handleAction}
/>
```

## Files Created

1. `TopologyLocateCardPlugin.tsx` - Plugin implementation
2. `TicketDraftCardPlugin.tsx` - Plugin implementation
3. `index.ts` - Export file for all plugins
4. `MIGRATION_SUMMARY.md` - This document

## Next Steps

1. **Register Plugins:** Add the new plugins to the global registry
2. **Update Backend:** Ensure backend sends `card_type` values matching plugin IDs
3. **Test Integration:** Verify cards render correctly in the chat interface
4. **Remove Legacy:** Once confirmed working, remove old card components
5. **Update Documentation:** Update main CardPlugin documentation with new plugins

## Migration Notes

- All UI styling preserved from original components
- All icons from lucide-react maintained
- Dark mode support intact
- Accessibility features preserved
- No breaking changes to data structures expected
