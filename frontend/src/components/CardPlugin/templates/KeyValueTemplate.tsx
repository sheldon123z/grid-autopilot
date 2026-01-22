import { TemplateProps } from "../types";

/**
 * Key-value pair data structure
 */
interface KeyValueData {
  title?: string;
  items: Array<{
    key: string;
    value: string | number | boolean;
    unit?: string;
    highlight?: boolean;
  }>;
}

/**
 * Template for displaying key-value pairs
 * Useful for configuration, status, or metadata display
 */
export function KeyValueTemplate({
  data,
  className = "",
}: TemplateProps<KeyValueData>) {
  return (
    <div
      className={`
        panel rounded-lg border border-grid-border/50 p-4
        bg-grid-panel/60
        ${className}
      `}
    >
      {/* Title */}
      {data.title && (
        <h3 className="text-sm font-semibold text-grid-text mb-3">
          {data.title}
        </h3>
      )}

      {/* Key-Value List */}
      <div className="space-y-2">
        {data.items.map((item, index) => (
          <div
            key={index}
            className={`
              flex items-center justify-between py-1.5 px-2 rounded
              transition-colors duration-150
              ${
                item.highlight
                  ? "bg-cyan-500/10 border border-cyan-500/20"
                  : "hover:bg-grid-surface/30"
              }
            `}
          >
            {/* Key */}
            <span className="text-xs font-mono text-grid-muted uppercase tracking-wide">
              {item.key}
            </span>

            {/* Value */}
            <div className="flex items-baseline gap-1">
              <span
                className={`
                  text-sm font-mono font-medium
                  ${item.highlight ? "text-cyan-400" : "text-grid-text"}
                `}
              >
                {String(item.value)}
              </span>
              {item.unit && (
                <span className="text-xs text-grid-muted font-mono">
                  {item.unit}
                </span>
              )}
            </div>
          </div>
        ))}
      </div>
    </div>
  );
}

export default KeyValueTemplate;
