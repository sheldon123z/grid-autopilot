import React, { ReactNode } from "react";
import { Inbox, Search, FileX, AlertCircle, Database, Wifi } from "lucide-react";

type EmptyStateType = "empty" | "no-results" | "error" | "no-data" | "offline";

interface EmptyStateProps {
  type?: EmptyStateType;
  icon?: ReactNode;
  title: string;
  description?: string;
  action?: {
    label: string;
    onClick: () => void;
  };
  className?: string;
}

const defaultIcons: Record<EmptyStateType, ReactNode> = {
  empty: <Inbox className="w-12 h-12" />,
  "no-results": <Search className="w-12 h-12" />,
  error: <AlertCircle className="w-12 h-12" />,
  "no-data": <Database className="w-12 h-12" />,
  offline: <Wifi className="w-12 h-12" />,
};

const typeStyles: Record<EmptyStateType, string> = {
  empty: "text-grid-muted",
  "no-results": "text-grid-muted",
  error: "text-red-400",
  "no-data": "text-grid-muted",
  offline: "text-yellow-400",
};

export function EmptyState({
  type = "empty",
  icon,
  title,
  description,
  action,
  className = "",
}: EmptyStateProps) {
  const IconComponent = icon || defaultIcons[type];

  return (
    <div
      className={`
        flex flex-col items-center justify-center
        py-16 px-8 text-center
        ${className}
      `}
    >
      <div
        className={`
          mb-6 p-4 rounded-2xl
          bg-grid-surface/50 border border-grid-border/50
          ${typeStyles[type]}
        `}
      >
        {IconComponent}
      </div>

      <h3 className="text-lg font-semibold text-grid-text mb-2">
        {title}
      </h3>

      {description && (
        <p className="text-sm text-grid-muted max-w-sm mb-6 leading-relaxed">
          {description}
        </p>
      )}

      {action && (
        <button
          onClick={action.onClick}
          className="
            px-5 py-2.5 rounded-lg
            bg-cyan-500/20 border border-cyan-500/30
            text-cyan-400 text-sm font-medium
            hover:bg-cyan-500/30 hover:border-cyan-500/50
            transition-all duration-200
          "
        >
          {action.label}
        </button>
      )}
    </div>
  );
}

// Compact inline empty state for smaller containers
interface InlineEmptyProps {
  message: string;
  icon?: ReactNode;
  className?: string;
}

export function InlineEmpty({ message, icon, className = "" }: InlineEmptyProps) {
  return (
    <div
      className={`
        flex items-center justify-center gap-2
        py-8 px-4 text-grid-muted text-sm
        ${className}
      `}
    >
      {icon || <FileX className="w-4 h-4" />}
      <span>{message}</span>
    </div>
  );
}

export default EmptyState;
