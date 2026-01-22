import { CheckCircle2, Circle, AlertCircle, Info } from "lucide-react";
import { TemplateProps } from "../types";

/**
 * List item data structure
 */
interface ListItemData {
  text: string;
  status?: "default" | "success" | "warning" | "error" | "info";
  subtext?: string;
  badge?: string;
}

/**
 * List data structure
 */
interface ListData {
  title?: string;
  items: ListItemData[];
  ordered?: boolean;
  compact?: boolean;
}

/**
 * Template for displaying lists with optional status indicators
 * Supports ordered/unordered lists and item badges
 */
export function ListTemplate({ data, className = "" }: TemplateProps<ListData>) {
  const statusConfig = {
    default: {
      icon: Circle,
      color: "text-grid-muted",
      bg: "bg-grid-surface/30",
    },
    success: {
      icon: CheckCircle2,
      color: "text-green-400",
      bg: "bg-green-500/10",
    },
    warning: {
      icon: AlertCircle,
      color: "text-yellow-400",
      bg: "bg-yellow-500/10",
    },
    error: {
      icon: AlertCircle,
      color: "text-red-400",
      bg: "bg-red-500/10",
    },
    info: {
      icon: Info,
      color: "text-blue-400",
      bg: "bg-blue-500/10",
    },
  };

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

      {/* List */}
      <div className={data.compact ? "space-y-1" : "space-y-2"}>
        {data.items.map((item, index) => {
          const status = item.status || "default";
          const config = statusConfig[status];
          const Icon = config.icon;

          return (
            <div
              key={index}
              className={`
                flex items-start gap-3 p-2 rounded
                transition-colors duration-150
                ${config.bg} hover:opacity-90
              `}
            >
              {/* Icon or Number */}
              <div className={`flex-shrink-0 ${config.color} mt-0.5`}>
                {data.ordered ? (
                  <span className="text-sm font-mono font-medium">
                    {index + 1}.
                  </span>
                ) : (
                  <Icon className="w-4 h-4" />
                )}
              </div>

              {/* Content */}
              <div className="flex-1 min-w-0">
                <div className="flex items-center gap-2">
                  <p className="text-sm text-grid-text">{item.text}</p>
                  {item.badge && (
                    <span
                      className={`
                        px-1.5 py-0.5 rounded text-2xs font-mono uppercase
                        ${config.color} ${config.bg} border border-current/20
                      `}
                    >
                      {item.badge}
                    </span>
                  )}
                </div>
                {item.subtext && (
                  <p className="text-xs text-grid-muted font-mono mt-0.5">
                    {item.subtext}
                  </p>
                )}
              </div>
            </div>
          );
        })}
      </div>

      {/* Empty State */}
      {data.items.length === 0 && (
        <div className="py-8 text-center">
          <p className="text-sm text-grid-muted font-mono">No items</p>
        </div>
      )}
    </div>
  );
}

export default ListTemplate;
