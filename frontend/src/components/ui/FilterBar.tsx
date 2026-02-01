import React, { ReactNode } from "react";
import { Search, X, Filter, SlidersHorizontal } from "lucide-react";

interface FilterOption {
  value: string;
  label: string;
  labelZh?: string;
}

interface FilterBarProps {
  searchValue?: string;
  onSearchChange?: (value: string) => void;
  searchPlaceholder?: string;
  filters?: {
    key: string;
    label: string;
    options: FilterOption[];
    value: string;
    onChange: (value: string) => void;
  }[];
  actions?: ReactNode;
  className?: string;
}

export function FilterBar({
  searchValue = "",
  onSearchChange,
  searchPlaceholder = "Search...",
  filters = [],
  actions,
  className = "",
}: FilterBarProps) {
  return (
    <div
      className={`
        panel rounded-xl p-4 mb-4
        flex flex-col sm:flex-row items-stretch sm:items-center gap-4
        ${className}
      `}
    >
      {/* Search Input */}
      {onSearchChange && (
        <div className="relative flex-1 min-w-0 max-w-md">
          <Search className="absolute left-3 top-1/2 -translate-y-1/2 w-4 h-4 text-grid-muted" />
          <input
            type="text"
            value={searchValue}
            onChange={(e) => onSearchChange(e.target.value)}
            placeholder={searchPlaceholder}
            className="
              w-full pl-10 pr-10 py-2.5 rounded-lg
              bg-grid-surface border border-grid-border
              text-sm text-grid-text placeholder:text-grid-dim
              focus:outline-none focus:border-cyan-500/50 focus:ring-1 focus:ring-cyan-500/30
              transition-all duration-200
            "
          />
          {searchValue && (
            <button
              onClick={() => onSearchChange("")}
              className="
                absolute right-3 top-1/2 -translate-y-1/2
                p-1 rounded-md hover:bg-grid-panel
                text-grid-muted hover:text-grid-text
                transition-colors
              "
            >
              <X className="w-3.5 h-3.5" />
            </button>
          )}
        </div>
      )}

      {/* Filter Dropdowns */}
      {filters.length > 0 && (
        <div className="flex items-center gap-2 flex-wrap">
          <Filter className="w-4 h-4 text-grid-muted hidden sm:block" />
          {filters.map((filter) => (
            <select
              key={filter.key}
              value={filter.value}
              onChange={(e) => filter.onChange(e.target.value)}
              className="
                px-3 py-2 rounded-lg
                bg-grid-surface border border-grid-border
                text-sm text-grid-text
                focus:outline-none focus:border-cyan-500/50
                cursor-pointer transition-colors
                hover:border-grid-border-bright
              "
            >
              {filter.options.map((option) => (
                <option key={option.value} value={option.value}>
                  {option.label}
                </option>
              ))}
            </select>
          ))}
        </div>
      )}

      {/* Actions */}
      {actions && (
        <div className="flex items-center gap-2 sm:ml-auto">
          {actions}
        </div>
      )}
    </div>
  );
}

// Chip-style filter buttons
interface FilterChipProps {
  label: string;
  active?: boolean;
  onClick?: () => void;
  count?: number;
  icon?: React.ReactNode;
  variant?: "default" | "accent" | "success" | "warning" | "danger";
}

const chipVariants = {
  default: {
    inactive: "bg-grid-surface border-grid-border text-grid-muted hover:text-grid-text",
    active: "bg-grid-panel border-grid-border-bright text-grid-text",
  },
  accent: {
    inactive: "bg-grid-surface border-grid-border text-grid-muted hover:text-cyan-400",
    active: "bg-cyan-500/20 border-cyan-500/50 text-cyan-400",
  },
  success: {
    inactive: "bg-grid-surface border-grid-border text-grid-muted hover:text-green-400",
    active: "bg-green-500/20 border-green-500/50 text-green-400",
  },
  warning: {
    inactive: "bg-grid-surface border-grid-border text-grid-muted hover:text-yellow-400",
    active: "bg-yellow-500/20 border-yellow-500/50 text-yellow-400",
  },
  danger: {
    inactive: "bg-grid-surface border-grid-border text-grid-muted hover:text-red-400",
    active: "bg-red-500/20 border-red-500/50 text-red-400",
  },
};

export function FilterChip({
  label,
  active = false,
  onClick,
  count,
  icon,
  variant = "default",
}: FilterChipProps) {
  const styles = chipVariants[variant];

  return (
    <button
      onClick={onClick}
      className={`
        px-3 py-1.5 rounded-lg border
        text-xs font-medium
        transition-all duration-200
        flex items-center gap-1.5
        ${active ? styles.active : styles.inactive}
      `}
    >
      {icon}
      {label}
      {count !== undefined && (
        <span className="ml-1.5 px-1.5 py-0.5 rounded bg-white/10 text-2xs">
          {count}
        </span>
      )}
    </button>
  );
}

// Filter chip group wrapper
interface FilterChipGroupProps {
  children: ReactNode;
  label?: string;
  className?: string;
}

export function FilterChipGroup({ children, label, className = "" }: FilterChipGroupProps) {
  return (
    <div className={`flex items-center gap-2 flex-wrap ${className}`}>
      {label && (
        <span className="text-xs text-grid-muted mr-1 flex items-center gap-1.5">
          <SlidersHorizontal className="w-3.5 h-3.5" />
          {label}:
        </span>
      )}
      {children}
    </div>
  );
}

export default FilterBar;
