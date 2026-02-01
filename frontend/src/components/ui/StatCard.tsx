import React, { ReactNode } from "react";
import { TrendingUp, TrendingDown, Minus } from "lucide-react";

interface StatCardProps {
  icon?: ReactNode;
  label: string;
  value: string | number;
  unit?: string;
  trend?: {
    value: number;
    direction: "up" | "down" | "neutral";
  };
  variant?: "default" | "accent" | "success" | "warning" | "danger" | "info";
  size?: "sm" | "md" | "lg";
  className?: string;
}

const variantStyles = {
  default: {
    card: "bg-grid-panel/60",
    value: "text-grid-text",
    icon: "bg-grid-surface text-grid-muted",
  },
  accent: {
    card: "bg-cyan-500/10 border-cyan-500/20",
    value: "text-cyan-400",
    icon: "bg-cyan-500/20 text-cyan-400",
  },
  success: {
    card: "bg-green-500/10 border-green-500/20",
    value: "text-green-400",
    icon: "bg-green-500/20 text-green-400",
  },
  warning: {
    card: "bg-yellow-500/10 border-yellow-500/20",
    value: "text-yellow-400",
    icon: "bg-yellow-500/20 text-yellow-400",
  },
  danger: {
    card: "bg-red-500/10 border-red-500/20",
    value: "text-red-400",
    icon: "bg-red-500/20 text-red-400",
  },
  info: {
    card: "bg-blue-500/10 border-blue-500/20",
    value: "text-blue-400",
    icon: "bg-blue-500/20 text-blue-400",
  },
};

const sizeStyles = {
  sm: {
    card: "p-3",
    iconSize: "w-8 h-8",
    iconText: "text-sm",
    label: "text-2xs",
    value: "text-lg",
    unit: "text-xs",
  },
  md: {
    card: "p-4",
    iconSize: "w-10 h-10",
    iconText: "text-base",
    label: "text-xs",
    value: "text-xl",
    unit: "text-sm",
  },
  lg: {
    card: "p-5",
    iconSize: "w-12 h-12",
    iconText: "text-lg",
    label: "text-sm",
    value: "text-2xl",
    unit: "text-base",
  },
};

const trendColors = {
  up: "text-green-400",
  down: "text-red-400",
  neutral: "text-grid-muted",
};

export function StatCard({
  icon,
  label,
  value,
  unit,
  trend,
  variant = "default",
  size = "md",
  className = "",
}: StatCardProps) {
  const styles = variantStyles[variant];
  const sizes = sizeStyles[size];

  const TrendIcon = trend?.direction === "up"
    ? TrendingUp
    : trend?.direction === "down"
      ? TrendingDown
      : Minus;

  return (
    <div
      className={`
        panel rounded-xl border border-grid-border/50
        ${styles.card} ${sizes.card}
        transition-all duration-200 hover:border-grid-border
        ${className}
      `}
    >
      <div className="flex items-start gap-3">
        {icon && (
          <div
            className={`
              ${sizes.iconSize} rounded-lg flex items-center justify-center
              ${styles.icon} ${sizes.iconText}
            `}
          >
            {icon}
          </div>
        )}
        <div className="flex-1 min-w-0">
          <p
            className={`
              ${sizes.label} font-mono uppercase tracking-wider
              text-grid-muted mb-1
            `}
          >
            {label}
          </p>
          <div className="flex items-baseline gap-1.5">
            <span
              className={`
                font-display font-bold ${sizes.value} ${styles.value}
              `}
            >
              {value}
            </span>
            {unit && (
              <span className={`${sizes.unit} text-grid-muted font-mono`}>
                {unit}
              </span>
            )}
          </div>
          {trend && (
            <div
              className={`
                flex items-center gap-1 mt-1.5
                ${trendColors[trend.direction]}
              `}
            >
              <TrendIcon className="w-3.5 h-3.5" />
              <span className="text-xs font-mono">
                {trend.direction === "up" ? "+" : trend.direction === "down" ? "-" : ""}
                {Math.abs(trend.value)}%
              </span>
            </div>
          )}
        </div>
      </div>
    </div>
  );
}

// Grid wrapper for multiple stat cards
interface StatGridProps {
  children: ReactNode;
  columns?: 2 | 3 | 4 | 5 | 6;
  className?: string;
}

export function StatGrid({ children, columns = 4, className = "" }: StatGridProps) {
  const colClasses = {
    2: "grid-cols-1 sm:grid-cols-2",
    3: "grid-cols-1 sm:grid-cols-2 lg:grid-cols-3",
    4: "grid-cols-2 sm:grid-cols-2 lg:grid-cols-4",
    5: "grid-cols-2 sm:grid-cols-3 lg:grid-cols-5",
    6: "grid-cols-2 sm:grid-cols-3 lg:grid-cols-6",
  };

  return (
    <div className={`grid ${colClasses[columns]} gap-4 ${className}`}>
      {children}
    </div>
  );
}

export default StatCard;
