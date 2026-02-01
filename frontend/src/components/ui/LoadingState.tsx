import React, { CSSProperties } from "react";

// Skeleton shimmer animation styles are in globals.css

interface SkeletonProps {
  className?: string;
  animate?: boolean;
  style?: CSSProperties;
}

export function Skeleton({ className = "", animate = true, style }: SkeletonProps) {
  return (
    <div
      className={`
        bg-grid-surface rounded-lg
        ${animate ? "animate-pulse" : ""}
        ${className}
      `}
      style={style}
    />
  );
}

// Common skeleton patterns
interface SkeletonTextProps {
  lines?: number;
  className?: string;
}

export function SkeletonText({ lines = 3, className = "" }: SkeletonTextProps) {
  return (
    <div className={`space-y-2 ${className}`}>
      {Array.from({ length: lines }).map((_, i) => (
        <Skeleton
          key={i}
          className={`h-4 ${i === lines - 1 ? "w-2/3" : "w-full"}`}
        />
      ))}
    </div>
  );
}

interface SkeletonCardProps {
  hasImage?: boolean;
  className?: string;
}

export function SkeletonCard({ hasImage = false, className = "" }: SkeletonCardProps) {
  return (
    <div className={`panel rounded-xl p-4 space-y-3 ${className}`}>
      {hasImage && <Skeleton className="h-32 w-full rounded-lg" />}
      <Skeleton className="h-5 w-3/4" />
      <div className="space-y-2">
        <Skeleton className="h-3 w-full" />
        <Skeleton className="h-3 w-5/6" />
      </div>
      <div className="flex gap-2 pt-2">
        <Skeleton className="h-6 w-16 rounded-md" />
        <Skeleton className="h-6 w-16 rounded-md" />
      </div>
    </div>
  );
}

interface SkeletonTableProps {
  rows?: number;
  columns?: number;
  className?: string;
}

export function SkeletonTable({
  rows = 5,
  columns = 4,
  className = "",
}: SkeletonTableProps) {
  return (
    <div className={`panel rounded-xl overflow-hidden ${className}`}>
      {/* Header */}
      <div className="flex gap-4 p-4 border-b border-grid-border">
        {Array.from({ length: columns }).map((_, i) => (
          <Skeleton key={i} className="h-4 flex-1" />
        ))}
      </div>
      {/* Rows */}
      {Array.from({ length: rows }).map((_, rowIndex) => (
        <div
          key={rowIndex}
          className="flex gap-4 p-4 border-b border-grid-border/50 last:border-0"
        >
          {Array.from({ length: columns }).map((_, colIndex) => (
            <Skeleton
              key={colIndex}
              className={`h-4 flex-1 ${colIndex === 0 ? "w-1/4" : ""}`}
            />
          ))}
        </div>
      ))}
    </div>
  );
}

interface SkeletonChartProps {
  type?: "line" | "bar" | "pie";
  className?: string;
}

export function SkeletonChart({ type = "line", className = "" }: SkeletonChartProps) {
  return (
    <div className={`panel rounded-xl p-4 ${className}`}>
      {/* Chart header */}
      <div className="flex justify-between items-center mb-4">
        <Skeleton className="h-5 w-32" />
        <div className="flex gap-2">
          <Skeleton className="h-6 w-20 rounded-md" />
          <Skeleton className="h-6 w-20 rounded-md" />
        </div>
      </div>
      {/* Chart area */}
      <div className="relative h-64 flex items-end gap-1">
        {type === "bar" &&
          Array.from({ length: 12 }).map((_, i) => (
            <Skeleton
              key={i}
              className="flex-1"
              style={{ height: `${Math.random() * 60 + 40}%` }}
            />
          ))}
        {type === "line" && (
          <div className="absolute inset-0 flex items-center justify-center">
            <Skeleton className="h-full w-full opacity-30" />
            <svg
              className="absolute inset-0 w-full h-full"
              viewBox="0 0 400 200"
            >
              <path
                d="M0,150 Q100,50 200,100 T400,80"
                fill="none"
                stroke="currentColor"
                strokeWidth="2"
                className="text-grid-surface animate-pulse"
              />
            </svg>
          </div>
        )}
        {type === "pie" && (
          <div className="absolute inset-0 flex items-center justify-center">
            <Skeleton className="h-40 w-40 rounded-full" />
          </div>
        )}
      </div>
    </div>
  );
}

// Full page loading state
interface LoadingPageProps {
  message?: string;
}

export function LoadingPage({ message }: LoadingPageProps) {
  return (
    <div className="flex flex-col items-center justify-center min-h-[400px] gap-4">
      <div className="relative">
        <div className="w-12 h-12 rounded-full border-2 border-grid-border animate-spin">
          <div className="absolute top-0 left-1/2 w-1 h-3 -translate-x-1/2 bg-cyan-400 rounded-full" />
        </div>
      </div>
      {message && (
        <p className="text-sm text-grid-muted animate-pulse">{message}</p>
      )}
    </div>
  );
}

// Inline spinner
interface SpinnerProps {
  size?: "sm" | "md" | "lg";
  className?: string;
}

const spinnerSizes = {
  sm: "w-4 h-4 border",
  md: "w-6 h-6 border-2",
  lg: "w-8 h-8 border-2",
};

export function Spinner({ size = "md", className = "" }: SpinnerProps) {
  return (
    <div
      className={`
        ${spinnerSizes[size]}
        rounded-full border-grid-border border-t-cyan-400
        animate-spin ${className}
      `}
    />
  );
}

export default LoadingPage;
