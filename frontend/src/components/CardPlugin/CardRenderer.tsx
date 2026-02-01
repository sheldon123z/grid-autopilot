import { Card, CardPluginProps, ArtifactData } from "./types";
import { cardPluginRegistry } from "./registry";
import { GenericCard } from "./GenericCard";
import { CardErrorBoundary } from "./CardErrorBoundary";

/**
 * Props for the CardRenderer component
 */
interface CardRendererProps {
  /** Card data from backend */
  card: Card;
  /** Callback when an action is triggered */
  onAction?: (actionId: string, cardId: string, data?: unknown) => void;
  /** Callback to open artifact viewer */
  onArtifactOpen?: (artifact: ArtifactData) => void;
  /** Additional CSS classes */
  className?: string;
}

/**
 * CardRenderer - Dynamically renders cards based on their type
 *
 * Workflow:
 * 1. Look up the plugin for card.card_type in the registry
 * 2. If plugin exists:
 *    - JSON mode: render using the template component
 *    - React mode: render using the react component
 * 3. If no plugin found: render GenericCard as fallback
 */
export function CardRenderer({
  card,
  onAction,
  onArtifactOpen,
  className = "",
}: CardRendererProps) {
  // Look up plugin in registry
  const plugin = cardPluginRegistry.get(card.card_type);

  // If no plugin found, use generic fallback
  if (!plugin) {
    console.warn(
      `[CardRenderer] No plugin found for card type: ${card.card_type}`
    );
    return <GenericCard card={card} className={className} />;
  }

  // Prepare common props - use card_type as fallback ID since card.id should always exist in practice
  const cardId = card.id || card.card_type;
  const commonProps: CardPluginProps = {
    cardId,
    data: card.data,
    actions: plugin.mode === "json" ? plugin.actions : undefined,
    onAction,
    onArtifactOpen,
  };

  // Render based on plugin mode, wrapped in error boundary
  if (plugin.mode === "json") {
    // JSON mode: use template component
    const TemplateComponent = plugin.template;
    return (
      <CardErrorBoundary card={card} className={className}>
        <div className={className}>
          <TemplateComponent {...commonProps} />
        </div>
      </CardErrorBoundary>
    );
  } else {
    // React mode: use component
    const Component = plugin.component;
    return (
      <CardErrorBoundary card={card} className={className}>
        <div className={className}>
          <Component {...commonProps} />
        </div>
      </CardErrorBoundary>
    );
  }
}

export default CardRenderer;
