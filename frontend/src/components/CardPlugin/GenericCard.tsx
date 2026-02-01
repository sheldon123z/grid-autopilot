import { Card } from "./types";

/**
 * Generic fallback card component for unknown card types
 * Displays card type and raw JSON data
 */
interface GenericCardProps {
  card: Card;
  className?: string;
}

export function GenericCard({ card, className = "" }: GenericCardProps) {
  return (
    <div
      className={`
        panel rounded-lg border border-grid-border/50 p-4
        bg-grid-panel/60
        ${className}
      `}
    >
      {/* Header */}
      <div className="flex items-center gap-2 mb-3 pb-2 border-b border-grid-border/30">
        <div className="w-2 h-2 rounded-full bg-yellow-500/60" />
        <span className="text-xs font-mono text-grid-muted uppercase tracking-wider">
          Unknown Card Type
        </span>
      </div>

      {/* Card Type Badge */}
      <div className="mb-3">
        <span className="text-xs text-grid-muted font-mono">Type:</span>
        <code className="ml-2 px-2 py-0.5 rounded bg-grid-surface/50 text-yellow-400 text-sm font-mono">
          {card.card_type}
        </code>
      </div>

      {/* Data Display */}
      <div>
        <div className="text-xs text-grid-muted font-mono mb-2">Data:</div>
        <pre className="text-xs text-grid-text/80 font-mono bg-grid-surface/30 rounded p-3 overflow-auto max-h-64">
          {JSON.stringify(card.data, null, 2)}
        </pre>
      </div>

      {/* Helper Text */}
      <div className="mt-3 pt-3 border-t border-grid-border/30">
        <p className="text-2xs text-grid-muted/70 font-mono">
          No plugin registered for this card type. Register a plugin using{" "}
          <code className="text-cyan-400">cardPluginRegistry.register()</code>
        </p>
      </div>
    </div>
  );
}

export default GenericCard;
