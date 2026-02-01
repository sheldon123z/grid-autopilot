/**
 * ChartSkeleton Component
 *
 * Loading placeholder for chart components.
 * Provides visual feedback while charts are loading.
 */

import { memo } from 'react';

// ============================================
// Types
// ============================================

export interface ChartSkeletonProps {
  /** Height of the skeleton (default: '100%') */
  height?: string | number;
  /** Width of the skeleton (default: '100%') */
  width?: string | number;
  /** Type of chart to simulate */
  type?: 'line' | 'bar' | 'heatmap' | 'generic';
  /** Show loading text */
  showText?: boolean;
  /** Custom loading text */
  loadingText?: string;
  /** Additional CSS classes */
  className?: string;
}

// ============================================
// Component
// ============================================

export const ChartSkeleton = memo(function ChartSkeleton({
  height = '100%',
  width = '100%',
  type = 'generic',
  showText = true,
  loadingText = '加载图表中...',
  className = '',
}: ChartSkeletonProps) {
  const style = {
    height: typeof height === 'number' ? `${height}px` : height,
    width: typeof width === 'number' ? `${width}px` : width,
  };

  return (
    <div
      className={`relative overflow-hidden bg-grid-panel/30 rounded-lg ${className}`}
      style={style}
    >
      {/* Animated shimmer effect */}
      <div className="absolute inset-0 bg-gradient-to-r from-transparent via-grid-border/10 to-transparent animate-shimmer" />

      {/* Chart skeleton based on type */}
      <div className="absolute inset-0 p-4">
        {type === 'line' && <LineChartSkeleton />}
        {type === 'bar' && <BarChartSkeleton />}
        {type === 'heatmap' && <HeatmapSkeleton />}
        {type === 'generic' && <GenericChartSkeleton />}
      </div>

      {/* Loading indicator */}
      {showText && (
        <div className="absolute inset-0 flex items-center justify-center">
          <div className="flex items-center gap-2 px-4 py-2 rounded-lg bg-grid-bg/80 backdrop-blur-sm">
            <div className="w-4 h-4 border-2 border-grid-accent/30 border-t-grid-accent rounded-full animate-spin" />
            <span className="text-sm text-grid-muted">{loadingText}</span>
          </div>
        </div>
      )}
    </div>
  );
});

// ============================================
// Skeleton Variants
// ============================================

const LineChartSkeleton = memo(function LineChartSkeleton() {
  return (
    <svg className="w-full h-full" viewBox="0 0 400 200" preserveAspectRatio="none">
      {/* Y-axis */}
      <line x1="40" y1="10" x2="40" y2="170" stroke="currentColor" className="text-grid-border/30" strokeWidth="1" />
      {/* X-axis */}
      <line x1="40" y1="170" x2="390" y2="170" stroke="currentColor" className="text-grid-border/30" strokeWidth="1" />
      {/* Grid lines */}
      {[30, 60, 90, 120, 150].map((y) => (
        <line key={y} x1="40" y1={y} x2="390" y2={y} stroke="currentColor" className="text-grid-border/20" strokeWidth="1" strokeDasharray="4,4" />
      ))}
      {/* Placeholder line */}
      <path
        d="M 40 120 Q 100 80, 160 100 T 280 90 T 390 110"
        fill="none"
        stroke="currentColor"
        className="text-grid-border/40"
        strokeWidth="2"
      />
      {/* Area under line */}
      <path
        d="M 40 120 Q 100 80, 160 100 T 280 90 T 390 110 L 390 170 L 40 170 Z"
        fill="currentColor"
        className="text-grid-accent/5"
      />
    </svg>
  );
});

const BarChartSkeleton = memo(function BarChartSkeleton() {
  const bars = [60, 80, 45, 90, 55, 75, 40, 85, 65, 70];
  const barWidth = 30;
  const gap = 5;

  return (
    <svg className="w-full h-full" viewBox="0 0 400 200" preserveAspectRatio="none">
      {/* Y-axis */}
      <line x1="40" y1="10" x2="40" y2="170" stroke="currentColor" className="text-grid-border/30" strokeWidth="1" />
      {/* X-axis */}
      <line x1="40" y1="170" x2="390" y2="170" stroke="currentColor" className="text-grid-border/30" strokeWidth="1" />
      {/* Bars */}
      {bars.map((height, i) => (
        <rect
          key={i}
          x={50 + i * (barWidth + gap)}
          y={170 - height}
          width={barWidth}
          height={height}
          fill="currentColor"
          className="text-grid-border/30"
          rx="2"
        />
      ))}
    </svg>
  );
});

const HeatmapSkeleton = memo(function HeatmapSkeleton() {
  const cells = Array.from({ length: 36 }, (_, i) => ({
    x: (i % 6) * 50 + 50,
    y: Math.floor(i / 6) * 30 + 20,
    opacity: Math.random() * 0.3 + 0.1,
  }));

  return (
    <svg className="w-full h-full" viewBox="0 0 400 200" preserveAspectRatio="none">
      {cells.map((cell, i) => (
        <rect
          key={i}
          x={cell.x}
          y={cell.y}
          width="45"
          height="25"
          fill="currentColor"
          className="text-grid-accent"
          opacity={cell.opacity}
          rx="2"
        />
      ))}
    </svg>
  );
});

const GenericChartSkeleton = memo(function GenericChartSkeleton() {
  return (
    <div className="w-full h-full flex flex-col gap-3 p-4">
      {/* Fake axis labels */}
      <div className="flex justify-between px-8">
        {[1, 2, 3, 4, 5].map((i) => (
          <div key={i} className="w-8 h-2 bg-grid-border/20 rounded" />
        ))}
      </div>
      {/* Fake chart area */}
      <div className="flex-1 flex items-end gap-2 px-4">
        {[40, 65, 50, 80, 55, 70, 45, 75, 60, 85].map((h, i) => (
          <div
            key={i}
            className="flex-1 bg-grid-border/20 rounded-t"
            style={{ height: `${h}%` }}
          />
        ))}
      </div>
    </div>
  );
});

// ============================================
// Lazy Chart Wrapper
// ============================================

export interface LazyChartProps {
  /** Whether the chart should render */
  shouldRender: boolean;
  /** The chart component to render when visible */
  children: React.ReactNode;
  /** Skeleton props */
  skeletonProps?: Omit<ChartSkeletonProps, 'height' | 'width'>;
  /** Height of the container */
  height?: string | number;
  /** Width of the container */
  width?: string | number;
  /** Additional CSS classes */
  className?: string;
}

/**
 * Wrapper that shows skeleton until chart is ready to render
 */
export const LazyChart = memo(function LazyChart({
  shouldRender,
  children,
  skeletonProps = {},
  height = '100%',
  width = '100%',
  className = '',
}: LazyChartProps) {
  const style = {
    height: typeof height === 'number' ? `${height}px` : height,
    width: typeof width === 'number' ? `${width}px` : width,
  };

  return (
    <div className={className} style={style}>
      {shouldRender ? children : <ChartSkeleton {...skeletonProps} height={height} width={width} />}
    </div>
  );
});

export default ChartSkeleton;
