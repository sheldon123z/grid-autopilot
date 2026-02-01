/**
 * EChartsWrapper - Reusable wrapper for ECharts with loading/error states
 *
 * Features:
 * - Loading skeleton animation
 * - Error state with retry action
 * - Automatic resize handling
 * - Dark theme integration
 * - Event handlers support
 */

import { useRef, useEffect, useCallback, CSSProperties } from "react";
import ReactECharts from "echarts-for-react";
import type { EChartsOption, ECharts } from "echarts";
import { AlertCircle, RefreshCw } from "lucide-react";
import { SkeletonChart } from "./LoadingState";
import { useLocale } from "../../hooks/useLocale";

// Electric Control Room dark theme colors
const GRID_THEME = {
  backgroundColor: "transparent",
  textStyle: {
    color: "rgba(255, 255, 255, 0.7)",
    fontFamily: "'Exo 2', sans-serif",
  },
  title: {
    textStyle: {
      color: "rgba(255, 255, 255, 0.9)",
      fontFamily: "'Orbitron', sans-serif",
    },
  },
  legend: {
    textStyle: {
      color: "rgba(255, 255, 255, 0.7)",
    },
  },
  tooltip: {
    backgroundColor: "rgba(15, 23, 42, 0.95)",
    borderColor: "rgba(34, 211, 238, 0.3)",
    textStyle: {
      color: "rgba(255, 255, 255, 0.9)",
    },
  },
  axisLine: {
    lineStyle: {
      color: "rgba(255, 255, 255, 0.2)",
    },
  },
  splitLine: {
    lineStyle: {
      color: "rgba(255, 255, 255, 0.08)",
    },
  },
  // Accent colors
  color: [
    "#22d3ee", // cyan-400 (primary)
    "#a855f7", // purple-500
    "#f472b6", // pink-400
    "#4ade80", // green-400
    "#fbbf24", // amber-400
    "#f87171", // red-400
    "#60a5fa", // blue-400
    "#c084fc", // violet-400
  ],
};

interface EChartsWrapperProps {
  /** ECharts configuration options */
  option: EChartsOption;
  /** Loading state */
  loading?: boolean;
  /** Error message (if any) */
  error?: string | null;
  /** Retry callback when error occurs */
  onRetry?: () => void;
  /** Chart height (default: 300px) */
  height?: number | string;
  /** Chart width (default: 100%) */
  width?: number | string;
  /** Additional className */
  className?: string;
  /** Additional style */
  style?: CSSProperties;
  /** Show loading skeleton type */
  skeletonType?: "line" | "bar" | "pie";
  /** Callback when chart is ready */
  onChartReady?: (instance: ECharts) => void;
  /** Callback for chart events */
  onEvents?: Record<string, (params: unknown) => void>;
  /** Whether chart should auto-resize */
  autoResize?: boolean;
  /** Loading indicator options */
  showLoadingIndicator?: boolean;
  /** Additional ECharts initialization options */
  opts?: {
    renderer?: "canvas" | "svg";
    devicePixelRatio?: number;
    width?: number | "auto";
    height?: number | "auto";
    locale?: string;
  };
  /** Whether to merge option instead of replace */
  notMerge?: boolean;
  /** Lazy update for better performance */
  lazyUpdate?: boolean;
}

export function EChartsWrapper({
  option,
  loading = false,
  error = null,
  onRetry,
  height = 300,
  width = "100%",
  className = "",
  style,
  skeletonType = "line",
  onChartReady,
  onEvents,
  autoResize = true,
  showLoadingIndicator = true,
  opts = { renderer: "canvas" },
  notMerge = false,
  lazyUpdate = true,
}: EChartsWrapperProps) {
  const { t } = useLocale();
  const chartRef = useRef<ReactECharts>(null);
  const containerRef = useRef<HTMLDivElement>(null);

  // Apply dark theme to options
  const themedOption: EChartsOption = {
    ...GRID_THEME,
    ...option,
    backgroundColor: option.backgroundColor ?? "transparent",
  };

  // Handle chart ready
  const handleChartReady = useCallback(
    (instance: ECharts) => {
      onChartReady?.(instance);
    },
    [onChartReady]
  );

  // Manual resize handling for edge cases
  useEffect(() => {
    if (!autoResize || !chartRef.current) return;

    const resizeObserver = new ResizeObserver(() => {
      const instance = chartRef.current?.getEchartsInstance();
      if (instance) {
        instance.resize();
      }
    });

    if (containerRef.current) {
      resizeObserver.observe(containerRef.current);
    }

    return () => {
      resizeObserver.disconnect();
    };
  }, [autoResize]);

  // Loading state
  if (loading) {
    return (
      <div
        ref={containerRef}
        className={`relative ${className}`}
        style={{ height, width, ...style }}
      >
        <SkeletonChart type={skeletonType} className="h-full" />
        {showLoadingIndicator && (
          <div className="absolute inset-0 flex items-center justify-center bg-grid-bg/50 backdrop-blur-sm">
            <div className="flex items-center gap-3 px-4 py-2 rounded-lg bg-grid-panel border border-grid-border">
              <RefreshCw className="w-4 h-4 text-cyan-400 animate-spin" />
              <span className="text-sm text-grid-muted">
                {t("common.loading")}
              </span>
            </div>
          </div>
        )}
      </div>
    );
  }

  // Error state
  if (error) {
    return (
      <div
        ref={containerRef}
        className={`relative flex flex-col items-center justify-center ${className}`}
        style={{ height, width, ...style }}
      >
        <div className="flex flex-col items-center gap-4 p-6 text-center">
          <div className="p-3 rounded-xl bg-red-500/10 border border-red-500/20">
            <AlertCircle className="w-8 h-8 text-red-400" />
          </div>
          <div>
            <p className="text-sm font-medium text-grid-text mb-1">
              {t("common.chartError")}
            </p>
            <p className="text-xs text-grid-muted max-w-xs">{error}</p>
          </div>
          {onRetry && (
            <button
              onClick={onRetry}
              className="flex items-center gap-2 px-4 py-2 text-sm rounded-lg
                         bg-cyan-500/20 border border-cyan-500/30 text-cyan-400
                         hover:bg-cyan-500/30 transition-colors"
            >
              <RefreshCw className="w-4 h-4" />
              {t("common.retry")}
            </button>
          )}
        </div>
      </div>
    );
  }

  // Normal chart render
  return (
    <div
      ref={containerRef}
      className={`relative ${className}`}
      style={{ height, width, ...style }}
    >
      <ReactECharts
        ref={chartRef}
        option={themedOption}
        style={{ height: "100%", width: "100%" }}
        opts={opts}
        onChartReady={handleChartReady}
        onEvents={onEvents}
        notMerge={notMerge}
        lazyUpdate={lazyUpdate}
      />
    </div>
  );
}

// Export theme for external use
export { GRID_THEME };

export default EChartsWrapper;
