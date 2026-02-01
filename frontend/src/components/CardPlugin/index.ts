/**
 * Card Plugin System
 *
 * A flexible, extensible system for rendering custom card types in chat messages.
 *
 * ## Architecture
 *
 * The Card Plugin System follows a registry pattern where card types are registered
 * with their rendering logic, either as JSON templates or React components.
 *
 * ## Core Concepts
 *
 * 1. **Card Plugin**: A definition of how to render a specific card type
 *    - JSON mode: Uses a template component with predefined structure
 *    - React mode: Uses a custom React component for full control
 *
 * 2. **Registry**: Central store for all registered card plugins
 *    - Singleton pattern for global access
 *    - Supports lookup by card type or category
 *
 * 3. **Card Renderer**: Dynamic component that renders cards based on their type
 *    - Looks up the appropriate plugin from the registry
 *    - Falls back to GenericCard for unknown types
 *
 * ## Usage
 *
 * ### Registering a JSON-based card:
 *
 * ```tsx
 * import { cardPluginRegistry, CardCategory } from '@/components/CardPlugin';
 * import { KeyValueTemplate } from '@/components/CardPlugin/templates';
 *
 * cardPluginRegistry.register({
 *   id: 'system.status',
 *   version: '1.0.0',
 *   name: 'System Status',
 *   category: CardCategory.SYSTEM,
 *   mode: 'json',
 *   template: KeyValueTemplate,
 *   actions: [
 *     { id: 'refresh', label: 'Refresh', icon: 'RefreshCw' }
 *   ]
 * });
 * ```
 *
 * ### Registering a React-based card:
 *
 * ```tsx
 * import { cardPluginRegistry, CardCategory } from '@/components/CardPlugin';
 * import { MyCustomCard } from './MyCustomCard';
 *
 * cardPluginRegistry.register({
 *   id: 'custom.chart',
 *   version: '1.0.0',
 *   name: 'Custom Chart',
 *   category: CardCategory.VISUALIZATION,
 *   mode: 'react',
 *   component: MyCustomCard
 * });
 * ```
 *
 * ### Rendering cards:
 *
 * ```tsx
 * import { CardRenderer } from '@/components/CardPlugin';
 *
 * function MessageCard({ card }) {
 *   return (
 *     <CardRenderer
 *       card={card}
 *       onAction={(actionId, cardId) => console.log(actionId)}
 *       onArtifactOpen={(artifact) => console.log(artifact)}
 *     />
 *   );
 * }
 * ```
 */

// Core types
export type {
  CardPluginManifest,
  JsonCardPlugin,
  ReactCardPlugin,
  CardPlugin,
  CardPluginProps,
  CardAction,
  ArtifactData,
  Card,
  TemplateProps,
} from "./types";

// Re-export enum (value export, not type)
export { CardCategory } from "./types";

// Registry
export { CardPluginRegistry, cardPluginRegistry } from "./registry";

// Components
export { CardRenderer } from "./CardRenderer";
export { GenericCard } from "./GenericCard";
export { CardErrorBoundary } from "./CardErrorBoundary";

// Built-in templates
export { KeyValueTemplate, TableTemplate, ListTemplate } from "./templates";

// Plugin registration
export { registerAllCardPlugins } from "./registerAllPlugins";

// Re-export all plugins
export * from "./plugins";
