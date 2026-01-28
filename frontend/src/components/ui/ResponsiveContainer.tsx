// ============================================
// Grid AutoPilot - Responsive Container Components
// ============================================

import React from "react";
import { motion } from "framer-motion";
import { useMobile } from "../../hooks/useMobile";

// ============================================
// Mobile Page Container
// ============================================

interface MobilePageContainerProps {
  children: React.ReactNode;
  title?: string;
  titleZh?: string;
  className?: string;
  /** Add extra padding at bottom for bottom nav */
  hasBottomNav?: boolean;
}

/**
 * Page container that adapts padding and layout for mobile
 */
export function MobilePageContainer({
  children,
  title,
  titleZh,
  className = "",
  hasBottomNav = true,
}: MobilePageContainerProps) {
  const { isMobile } = useMobile();

  return (
    <div
      className={`
        ${isMobile ? "px-3 py-2" : "px-6 py-4"}
        ${hasBottomNav && isMobile ? "pb-20" : ""}
        ${className}
      `}
    >
      {(title || titleZh) && (
        <h1
          className={`
            font-display font-bold text-grid-text mb-4
            ${isMobile ? "text-xl" : "text-2xl lg:text-3xl"}
          `}
        >
          {titleZh || title}
        </h1>
      )}
      {children}
    </div>
  );
}

// ============================================
// Responsive Grid
// ============================================

interface ResponsiveGridProps {
  children: React.ReactNode;
  /** Columns on mobile (default: 1) */
  cols?: 1 | 2;
  /** Columns on tablet (default: 2) */
  colsMd?: 1 | 2 | 3 | 4;
  /** Columns on desktop (default: 3) */
  colsLg?: 1 | 2 | 3 | 4 | 5 | 6;
  /** Columns on large desktop */
  colsXl?: 1 | 2 | 3 | 4 | 5 | 6;
  /** Gap size */
  gap?: "sm" | "md" | "lg";
  className?: string;
}

const gapClasses = {
  sm: "gap-2 sm:gap-3",
  md: "gap-3 sm:gap-4 lg:gap-5",
  lg: "gap-4 sm:gap-5 lg:gap-6",
};

/**
 * Responsive grid that adapts columns based on screen size
 */
export function ResponsiveGrid({
  children,
  cols = 1,
  colsMd = 2,
  colsLg = 3,
  colsXl,
  gap = "md",
  className = "",
}: ResponsiveGridProps) {
  const colsClass = `grid-cols-${cols}`;
  const colsMdClass = `md:grid-cols-${colsMd}`;
  const colsLgClass = `lg:grid-cols-${colsLg}`;
  const colsXlClass = colsXl ? `xl:grid-cols-${colsXl}` : "";

  return (
    <div
      className={`
        grid ${colsClass} ${colsMdClass} ${colsLgClass} ${colsXlClass}
        ${gapClasses[gap]}
        ${className}
      `}
    >
      {children}
    </div>
  );
}

// ============================================
// Responsive Card
// ============================================

interface ResponsiveCardProps {
  children: React.ReactNode;
  className?: string;
  /** Enable hover effects (disabled on mobile) */
  hover?: boolean;
  /** Card padding size */
  padding?: "sm" | "md" | "lg";
  /** Add tap feedback on mobile */
  tapFeedback?: boolean;
  onClick?: () => void;
}

const paddingClasses = {
  sm: "p-3 sm:p-4",
  md: "p-4 sm:p-5 lg:p-6",
  lg: "p-5 sm:p-6 lg:p-8",
};

/**
 * Card component with responsive padding and mobile-optimized interactions
 */
export function ResponsiveCard({
  children,
  className = "",
  hover = false,
  padding = "md",
  tapFeedback = false,
  onClick,
}: ResponsiveCardProps) {
  const { isMobile, isTouchDevice } = useMobile();
  const isInteractive = onClick || tapFeedback;

  const baseClasses = `
    bg-grid-panel/60 border border-grid-border rounded-xl
    backdrop-blur-sm
    ${paddingClasses[padding]}
    ${className}
  `;

  const interactiveClasses = isInteractive
    ? isTouchDevice
      ? "active:scale-[0.98] active:bg-grid-panel/80 transition-all duration-150"
      : hover
      ? "hover:bg-grid-panel/80 hover:border-grid-border-bright hover:shadow-panel transition-all duration-300"
      : ""
    : "";

  if (isInteractive) {
    return (
      <motion.div
        className={`${baseClasses} ${interactiveClasses} cursor-pointer`}
        onClick={onClick}
        whileTap={isTouchDevice ? { scale: 0.98 } : undefined}
      >
        {children}
      </motion.div>
    );
  }

  return <div className={baseClasses}>{children}</div>;
}

// ============================================
// Responsive Stat Card
// ============================================

interface ResponsiveStatCardProps {
  icon: React.ReactNode;
  label: string;
  value: string | number;
  trend?: {
    value: number;
    direction: "up" | "down" | "neutral";
  };
  color?: "default" | "success" | "warning" | "danger" | "accent";
  className?: string;
}

const colorClasses = {
  default: "text-grid-text",
  success: "text-grid-success",
  warning: "text-grid-warning",
  danger: "text-grid-danger",
  accent: "text-grid-accent",
};

/**
 * Stat card with responsive sizing
 */
export function ResponsiveStatCard({
  icon,
  label,
  value,
  trend,
  color = "default",
  className = "",
}: ResponsiveStatCardProps) {
  const { isMobile } = useMobile();

  return (
    <ResponsiveCard className={className} padding="sm">
      <div className="flex items-start justify-between">
        <div
          className={`
            flex items-center justify-center rounded-lg
            bg-grid-surface/60 border border-grid-border/50
            ${isMobile ? "w-9 h-9" : "w-10 h-10"}
          `}
        >
          {icon}
        </div>
        {trend && (
          <span
            className={`
              text-2xs font-medium px-1.5 py-0.5 rounded
              ${
                trend.direction === "up"
                  ? "text-grid-success bg-grid-success/10"
                  : trend.direction === "down"
                  ? "text-grid-danger bg-grid-danger/10"
                  : "text-grid-muted bg-grid-panel"
              }
            `}
          >
            {trend.direction === "up" ? "+" : trend.direction === "down" ? "-" : ""}
            {Math.abs(trend.value)}%
          </span>
        )}
      </div>
      <div className="mt-3">
        <p className="text-xs text-grid-muted mb-1">{label}</p>
        <p
          className={`
            font-display font-bold ${colorClasses[color]}
            ${isMobile ? "text-xl" : "text-2xl lg:text-3xl"}
          `}
        >
          {value}
        </p>
      </div>
    </ResponsiveCard>
  );
}

// ============================================
// Responsive Section
// ============================================

interface ResponsiveSectionProps {
  children: React.ReactNode;
  title?: string;
  titleZh?: string;
  action?: React.ReactNode;
  className?: string;
}

/**
 * Section with responsive title and optional action button
 */
export function ResponsiveSection({
  children,
  title,
  titleZh,
  action,
  className = "",
}: ResponsiveSectionProps) {
  const { isMobile } = useMobile();
  const displayTitle = titleZh || title;

  return (
    <section className={`mb-6 ${className}`}>
      {displayTitle && (
        <div className="flex items-center justify-between mb-4">
          <h2
            className={`
              font-display font-semibold text-grid-text
              ${isMobile ? "text-base" : "text-lg"}
            `}
          >
            {displayTitle}
          </h2>
          {action && <div className="flex-shrink-0">{action}</div>}
        </div>
      )}
      {children}
    </section>
  );
}

// ============================================
// Responsive Empty State
// ============================================

interface ResponsiveEmptyStateProps {
  icon: React.ReactNode;
  title: string;
  description?: string;
  action?: React.ReactNode;
}

/**
 * Empty state with responsive sizing
 */
export function ResponsiveEmptyState({
  icon,
  title,
  description,
  action,
}: ResponsiveEmptyStateProps) {
  const { isMobile } = useMobile();

  return (
    <div
      className={`
        flex flex-col items-center justify-center text-center
        ${isMobile ? "py-8 px-4" : "py-16 px-8"}
      `}
    >
      <div
        className={`
          text-grid-muted mb-4
          ${isMobile ? "w-12 h-12" : "w-16 h-16"}
        `}
      >
        {icon}
      </div>
      <h3
        className={`
          font-medium text-grid-text mb-2
          ${isMobile ? "text-base" : "text-lg"}
        `}
      >
        {title}
      </h3>
      {description && (
        <p
          className={`
            text-grid-muted max-w-md
            ${isMobile ? "text-sm" : "text-base"}
          `}
        >
          {description}
        </p>
      )}
      {action && <div className="mt-4">{action}</div>}
    </div>
  );
}

// ============================================
// Exports
// ============================================

export default {
  MobilePageContainer,
  ResponsiveGrid,
  ResponsiveCard,
  ResponsiveStatCard,
  ResponsiveSection,
  ResponsiveEmptyState,
};
