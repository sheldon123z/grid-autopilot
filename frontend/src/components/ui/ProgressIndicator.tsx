import React, { useState, useEffect } from "react";
import { Loader2, CheckCircle2, XCircle, AlertCircle } from "lucide-react";

/**
 * 加载进度指示器组件
 * 用于显示操作进度和状态
 */

export type ProgressStatus = "idle" | "loading" | "success" | "error" | "warning";

interface ProgressIndicatorProps {
  status?: ProgressStatus;
  progress?: number; // 0-100
  message?: string;
  showPercentage?: boolean;
  size?: "sm" | "md" | "lg";
  className?: string;
}

const statusIcons = {
  idle: null,
  loading: Loader2,
  success: CheckCircle2,
  error: XCircle,
  warning: AlertCircle,
};

const statusColors = {
  idle: "text-grid-muted",
  loading: "text-cyan-400",
  success: "text-green-400",
  error: "text-red-400",
  warning: "text-yellow-400",
};

const sizes = {
  sm: "w-4 h-4",
  md: "w-5 h-5",
  lg: "w-6 h-6",
};

/**
 * 基础进度指示器
 */
export function ProgressIndicator({
  status = "loading",
  progress,
  message,
  showPercentage = false,
  size = "md",
  className = "",
}: ProgressIndicatorProps) {
  const Icon = statusIcons[status];
  const colorClass = statusColors[status];
  const sizeClass = sizes[size];

  return (
    <div className={`flex items-center gap-2 ${className}`}>
      {Icon && (
        <Icon
          className={`${sizeClass} ${colorClass} ${
            status === "loading" ? "animate-spin" : ""
          }`}
        />
      )}
      {message && (
        <span className={`text-sm ${colorClass}`}>{message}</span>
      )}
      {showPercentage && progress !== undefined && (
        <span className="text-sm text-grid-muted font-mono">
          {Math.round(progress)}%
        </span>
      )}
    </div>
  );
}

interface LinearProgressProps {
  progress?: number; // 0-100
  status?: ProgressStatus;
  showLabel?: boolean;
  label?: string;
  className?: string;
  indeterminate?: boolean;
}

/**
 * 线性进度条
 */
export function LinearProgress({
  progress = 0,
  status = "loading",
  showLabel = false,
  label,
  className = "",
  indeterminate = false,
}: LinearProgressProps) {
  const colorClass = {
    idle: "bg-grid-muted",
    loading: "bg-cyan-500",
    success: "bg-green-500",
    error: "bg-red-500",
    warning: "bg-yellow-500",
  }[status];

  return (
    <div className={`space-y-2 ${className}`}>
      {(showLabel || label) && (
        <div className="flex justify-between items-center text-sm">
          <span className="text-grid-text">{label || "Loading..."}</span>
          {!indeterminate && (
            <span className="text-grid-muted font-mono">
              {Math.round(progress)}%
            </span>
          )}
        </div>
      )}
      <div className="h-1.5 bg-grid-surface rounded-full overflow-hidden">
        <div
          className={`
            h-full rounded-full transition-all duration-300
            ${colorClass}
            ${indeterminate ? "animate-indeterminate" : ""}
          `}
          style={
            indeterminate
              ? undefined
              : { width: `${Math.min(100, Math.max(0, progress))}%` }
          }
        />
      </div>
    </div>
  );
}

interface CircularProgressProps {
  progress?: number; // 0-100
  size?: number;
  strokeWidth?: number;
  status?: ProgressStatus;
  showPercentage?: boolean;
  className?: string;
}

/**
 * 圆形进度指示器
 */
export function CircularProgress({
  progress = 0,
  size = 48,
  strokeWidth = 4,
  status = "loading",
  showPercentage = true,
  className = "",
}: CircularProgressProps) {
  const radius = (size - strokeWidth) / 2;
  const circumference = radius * 2 * Math.PI;
  const offset = circumference - (progress / 100) * circumference;

  const colorClass = {
    idle: "stroke-grid-muted",
    loading: "stroke-cyan-500",
    success: "stroke-green-500",
    error: "stroke-red-500",
    warning: "stroke-yellow-500",
  }[status];

  return (
    <div className={`relative inline-flex items-center justify-center ${className}`}>
      <svg width={size} height={size} className="transform -rotate-90">
        {/* Background circle */}
        <circle
          cx={size / 2}
          cy={size / 2}
          r={radius}
          strokeWidth={strokeWidth}
          className="stroke-grid-surface fill-none"
        />
        {/* Progress circle */}
        <circle
          cx={size / 2}
          cy={size / 2}
          r={radius}
          strokeWidth={strokeWidth}
          strokeDasharray={circumference}
          strokeDashoffset={offset}
          strokeLinecap="round"
          className={`fill-none transition-all duration-300 ${colorClass}`}
        />
      </svg>
      {showPercentage && (
        <span className="absolute text-xs font-mono text-grid-text">
          {Math.round(progress)}%
        </span>
      )}
    </div>
  );
}

interface StepProgressProps {
  steps: Array<{
    label: string;
    status: ProgressStatus;
    description?: string;
  }>;
  currentStep: number;
  className?: string;
}

/**
 * 步骤进度指示器
 */
export function StepProgress({
  steps,
  currentStep,
  className = "",
}: StepProgressProps) {
  return (
    <div className={`space-y-4 ${className}`}>
      {steps.map((step, index) => {
        const Icon = statusIcons[step.status];
        const colorClass = statusColors[step.status];
        const isActive = index === currentStep;
        const isCompleted = step.status === "success";

        return (
          <div key={index} className="flex gap-3">
            {/* Step indicator */}
            <div className="flex flex-col items-center">
              <div
                className={`
                  w-8 h-8 rounded-full flex items-center justify-center
                  border-2 transition-all duration-200
                  ${isActive
                    ? "border-cyan-500 bg-cyan-500/20"
                    : isCompleted
                    ? "border-green-500 bg-green-500/20"
                    : "border-grid-border bg-grid-surface"
                  }
                `}
              >
                {Icon ? (
                  <Icon
                    className={`w-4 h-4 ${colorClass} ${
                      step.status === "loading" ? "animate-spin" : ""
                    }`}
                  />
                ) : (
                  <span className="text-xs font-semibold text-grid-muted">
                    {index + 1}
                  </span>
                )}
              </div>
              {/* Connector line */}
              {index < steps.length - 1 && (
                <div
                  className={`
                    w-0.5 h-8 mt-1
                    ${isCompleted ? "bg-green-500/30" : "bg-grid-border"}
                  `}
                />
              )}
            </div>

            {/* Step content */}
            <div className="flex-1 pb-6">
              <div
                className={`
                  text-sm font-medium
                  ${isActive ? "text-cyan-400" : "text-grid-text"}
                `}
              >
                {step.label}
              </div>
              {step.description && (
                <div className="text-xs text-grid-muted mt-1">
                  {step.description}
                </div>
              )}
            </div>
          </div>
        );
      })}
    </div>
  );
}

/**
 * 智能加载指示器
 * 根据加载时间自动显示不同的提示信息
 */
export function SmartLoadingIndicator({
  startTime,
  className = "",
}: {
  startTime?: number;
  className?: string;
}) {
  const [elapsedTime, setElapsedTime] = useState(0);
  const [message, setMessage] = useState("Loading...");

  useEffect(() => {
    if (!startTime) return;

    const interval = setInterval(() => {
      const elapsed = Date.now() - startTime;
      setElapsedTime(elapsed);

      // 根据经过时间更新提示信息
      if (elapsed < 3000) {
        setMessage("Loading...");
      } else if (elapsed < 10000) {
        setMessage("This is taking longer than usual...");
      } else if (elapsed < 30000) {
        setMessage("Still processing, please wait...");
      } else {
        setMessage("This is taking quite a while. Please check your connection.");
      }
    }, 1000);

    return () => clearInterval(interval);
  }, [startTime]);

  return (
    <ProgressIndicator
      status={elapsedTime > 30000 ? "warning" : "loading"}
      message={message}
      className={className}
    />
  );
}

// 导出类型
export type { ProgressIndicatorProps, LinearProgressProps, CircularProgressProps, StepProgressProps };
