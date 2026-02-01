// ============================================
// Grid AutoPilot - Responsive Chart Components
// ============================================

import React, { useMemo } from "react";
import { ResponsiveContainer } from "recharts";
import { useMobile } from "../../hooks/useMobile";

// ============================================
// Types
// ============================================

interface ResponsiveChartContainerProps {
  children: React.ReactNode;
  /** Height on mobile (default: 200) */
  mobileHeight?: number;
  /** Height on tablet (default: 280) */
  tabletHeight?: number;
  /** Height on desktop (default: 350) */
  desktopHeight?: number;
  /** Aspect ratio alternative (width/height) */
  aspectRatio?: number;
  /** Minimum height */
  minHeight?: number;
  className?: string;
}

// ============================================
// Responsive Chart Container
// ============================================

/**
 * Container that adjusts chart height based on screen size
 */
export function ResponsiveChartContainer({
  children,
  mobileHeight = 200,
  tabletHeight = 280,
  desktopHeight = 350,
  aspectRatio,
  minHeight = 150,
  className = "",
}: ResponsiveChartContainerProps) {
  const { isMobile, isTablet, screenWidth } = useMobile();

  const height = useMemo(() => {
    if (aspectRatio && screenWidth > 0) {
      // Calculate height from aspect ratio, but respect min/max
      const calculatedHeight = screenWidth / aspectRatio;
      return Math.max(minHeight, Math.min(calculatedHeight, desktopHeight));
    }

    if (isMobile) return mobileHeight;
    if (isTablet) return tabletHeight;
    return desktopHeight;
  }, [isMobile, isTablet, screenWidth, aspectRatio, mobileHeight, tabletHeight, desktopHeight, minHeight]);

  return (
    <div className={`w-full ${className}`} style={{ height }}>
      <ResponsiveContainer width="100%" height="100%">
        {children as React.ReactElement}
      </ResponsiveContainer>
    </div>
  );
}

// ============================================
// Chart Margin Presets
// ============================================

export interface ChartMargins {
  top: number;
  right: number;
  bottom: number;
  left: number;
}

/**
 * Get responsive chart margins based on screen size
 */
export function useChartMargins(
  customMobile?: Partial<ChartMargins>,
  customDesktop?: Partial<ChartMargins>
): ChartMargins {
  const { isMobile, isTablet } = useMobile();

  return useMemo(() => {
    const mobileDefaults: ChartMargins = {
      top: 10,
      right: 10,
      bottom: 20,
      left: 10,
    };

    const tabletDefaults: ChartMargins = {
      top: 15,
      right: 15,
      bottom: 25,
      left: 15,
    };

    const desktopDefaults: ChartMargins = {
      top: 20,
      right: 30,
      bottom: 30,
      left: 20,
    };

    if (isMobile) {
      return { ...mobileDefaults, ...customMobile };
    }
    if (isTablet) {
      return { ...tabletDefaults, ...customMobile };
    }
    return { ...desktopDefaults, ...customDesktop };
  }, [isMobile, isTablet, customMobile, customDesktop]);
}

// ============================================
// Chart Font Sizes
// ============================================

export interface ChartFontSizes {
  axis: number;
  tick: number;
  label: number;
  legend: number;
  tooltip: number;
}

/**
 * Get responsive font sizes for chart elements
 */
export function useChartFontSizes(): ChartFontSizes {
  const { isMobile, isTablet } = useMobile();

  return useMemo(() => {
    if (isMobile) {
      return {
        axis: 10,
        tick: 9,
        label: 10,
        legend: 10,
        tooltip: 11,
      };
    }
    if (isTablet) {
      return {
        axis: 11,
        tick: 10,
        label: 11,
        legend: 11,
        tooltip: 12,
      };
    }
    return {
      axis: 12,
      tick: 11,
      label: 12,
      legend: 12,
      tooltip: 13,
    };
  }, [isMobile, isTablet]);
}

// ============================================
// Chart Axis Props Generator
// ============================================

interface AxisPropsOptions {
  hideOnMobile?: boolean;
  tickCount?: number;
  mobileTickCount?: number;
}

/**
 * Generate responsive axis props
 */
export function useAxisProps(options: AxisPropsOptions = {}) {
  const { isMobile, isTablet } = useMobile();
  const fontSizes = useChartFontSizes();

  const { hideOnMobile = false, tickCount = 5, mobileTickCount = 3 } = options;

  return useMemo(() => {
    const hidden = hideOnMobile && isMobile;

    return {
      hide: hidden,
      tick: {
        fontSize: fontSizes.tick,
        fill: "rgb(var(--grid-muted-rgb))",
      },
      axisLine: {
        stroke: "rgb(var(--grid-border-rgb))",
        strokeWidth: 1,
      },
      tickLine: false,
      tickCount: isMobile ? mobileTickCount : tickCount,
      tickMargin: isMobile ? 5 : 8,
    };
  }, [isMobile, isTablet, fontSizes, hideOnMobile, tickCount, mobileTickCount]);
}

// ============================================
// Responsive Legend
// ============================================

interface ResponsiveLegendProps {
  items: Array<{
    name: string;
    color: string;
    value?: string | number;
  }>;
  /** Layout direction */
  layout?: "horizontal" | "vertical";
  /** Position */
  position?: "top" | "bottom" | "left" | "right";
  className?: string;
}

export function ResponsiveLegend({
  items,
  layout = "horizontal",
  position = "bottom",
  className = "",
}: ResponsiveLegendProps) {
  const { isMobile } = useMobile();

  // Force horizontal layout on mobile for bottom/top position
  const effectiveLayout = isMobile && (position === "bottom" || position === "top")
    ? "horizontal"
    : layout;

  const isHorizontal = effectiveLayout === "horizontal";

  return (
    <div
      className={`
        flex ${isHorizontal ? "flex-wrap gap-x-4 gap-y-2 justify-center" : "flex-col gap-2"}
        ${className}
      `}
    >
      {items.map((item) => (
        <div
          key={item.name}
          className="flex items-center gap-2"
        >
          <div
            className="w-3 h-3 rounded-sm flex-shrink-0"
            style={{ backgroundColor: item.color }}
          />
          <span
            className={`
              text-grid-muted
              ${isMobile ? "text-2xs" : "text-xs"}
            `}
          >
            {item.name}
            {item.value !== undefined && (
              <span className="ml-1 text-grid-text font-medium">
                {item.value}
              </span>
            )}
          </span>
        </div>
      ))}
    </div>
  );
}

// ============================================
// Mobile Chart Placeholder
// ============================================

interface MobileChartPlaceholderProps {
  title?: string;
  message?: string;
  icon?: React.ReactNode;
}

/**
 * Placeholder for complex charts that don't work well on mobile
 */
export function MobileChartPlaceholder({
  title = "Chart",
  message = "View on larger screen for best experience",
  icon,
}: MobileChartPlaceholderProps) {
  return (
    <div className="flex flex-col items-center justify-center py-8 px-4 text-center bg-grid-panel/30 rounded-xl border border-grid-border/30">
      {icon && <div className="text-grid-muted mb-3 opacity-50">{icon}</div>}
      <p className="text-sm font-medium text-grid-text mb-1">{title}</p>
      <p className="text-xs text-grid-muted">{message}</p>
    </div>
  );
}

// ============================================
// Chart Tooltip Theme
// ============================================

/**
 * Get consistent tooltip styles for charts
 */
export function useChartTooltipStyle() {
  const { isMobile } = useMobile();
  const fontSizes = useChartFontSizes();

  return useMemo(
    () => ({
      contentStyle: {
        backgroundColor: "rgb(var(--grid-elevated-rgb))",
        border: "1px solid rgb(var(--grid-border-rgb))",
        borderRadius: "8px",
        padding: isMobile ? "8px 12px" : "12px 16px",
        boxShadow: "0 8px 32px rgba(0, 0, 0, 0.3)",
      },
      labelStyle: {
        color: "rgb(var(--grid-text-rgb))",
        fontSize: fontSizes.tooltip,
        fontWeight: 600,
        marginBottom: "4px",
      },
      itemStyle: {
        color: "rgb(var(--grid-muted-rgb))",
        fontSize: fontSizes.tooltip - 1,
        padding: "2px 0",
      },
    }),
    [isMobile, fontSizes]
  );
}

// ============================================
// Exports
// ============================================

export default ResponsiveChartContainer;
