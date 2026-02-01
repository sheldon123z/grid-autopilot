/**
 * useMemoryMonitor - Memory monitoring hook for performance optimization
 *
 * Provides real-time memory usage tracking and alerts when memory exceeds thresholds.
 * Used to trigger message cleanup in chat components.
 */

import { useState, useEffect, useCallback, useRef } from "react";

export interface MemoryStats {
  /** Total JS heap size in bytes */
  totalJSHeapSize: number;
  /** Used JS heap size in bytes */
  usedJSHeapSize: number;
  /** JS heap size limit in bytes */
  jsHeapSizeLimit: number;
  /** Memory usage percentage (0-100) */
  usagePercent: number;
  /** Whether memory is available (Chrome only) */
  isAvailable: boolean;
  /** Timestamp of last measurement */
  timestamp: number;
}

export interface UseMemoryMonitorOptions {
  /** Polling interval in milliseconds (default: 5000ms) */
  interval?: number;
  /** Warning threshold as percentage (default: 70) */
  warningThreshold?: number;
  /** Critical threshold as percentage (default: 85) */
  criticalThreshold?: number;
  /** Enable automatic monitoring (default: true) */
  enabled?: boolean;
  /** Callback when warning threshold exceeded */
  onWarning?: (stats: MemoryStats) => void;
  /** Callback when critical threshold exceeded */
  onCritical?: (stats: MemoryStats) => void;
}

export interface UseMemoryMonitorReturn {
  /** Current memory statistics */
  stats: MemoryStats | null;
  /** Whether memory usage is above warning threshold */
  isWarning: boolean;
  /** Whether memory usage is above critical threshold */
  isCritical: boolean;
  /** Manually trigger a memory check */
  checkMemory: () => MemoryStats | null;
  /** Start monitoring */
  startMonitoring: () => void;
  /** Stop monitoring */
  stopMonitoring: () => void;
  /** Whether monitoring is active */
  isMonitoring: boolean;
}

const DEFAULT_OPTIONS: Required<Omit<UseMemoryMonitorOptions, "onWarning" | "onCritical">> = {
  interval: 5000,
  warningThreshold: 70,
  criticalThreshold: 85,
  enabled: true,
};

/**
 * Get memory performance data from browser (Chrome only)
 */
function getMemoryStats(): MemoryStats | null {
  // Check if performance.memory is available (Chrome only)
  const memory = (performance as any).memory;

  if (!memory) {
    return {
      totalJSHeapSize: 0,
      usedJSHeapSize: 0,
      jsHeapSizeLimit: 0,
      usagePercent: 0,
      isAvailable: false,
      timestamp: Date.now(),
    };
  }

  const usagePercent = memory.jsHeapSizeLimit > 0
    ? (memory.usedJSHeapSize / memory.jsHeapSizeLimit) * 100
    : 0;

  return {
    totalJSHeapSize: memory.totalJSHeapSize,
    usedJSHeapSize: memory.usedJSHeapSize,
    jsHeapSizeLimit: memory.jsHeapSizeLimit,
    usagePercent: Math.round(usagePercent * 100) / 100,
    isAvailable: true,
    timestamp: Date.now(),
  };
}

/**
 * Format bytes to human-readable string
 */
export function formatBytes(bytes: number): string {
  if (bytes === 0) return "0 B";

  const units = ["B", "KB", "MB", "GB"];
  const k = 1024;
  const i = Math.floor(Math.log(bytes) / Math.log(k));

  return `${parseFloat((bytes / Math.pow(k, i)).toFixed(2))} ${units[i]}`;
}

/**
 * Hook to monitor memory usage and trigger cleanup when thresholds are exceeded
 */
export function useMemoryMonitor(options: UseMemoryMonitorOptions = {}): UseMemoryMonitorReturn {
  const {
    interval = DEFAULT_OPTIONS.interval,
    warningThreshold = DEFAULT_OPTIONS.warningThreshold,
    criticalThreshold = DEFAULT_OPTIONS.criticalThreshold,
    enabled = DEFAULT_OPTIONS.enabled,
    onWarning,
    onCritical,
  } = options;

  const [stats, setStats] = useState<MemoryStats | null>(null);
  const [isMonitoring, setIsMonitoring] = useState(enabled);
  const intervalRef = useRef<ReturnType<typeof setInterval> | null>(null);
  const lastWarningRef = useRef<number>(0);
  const lastCriticalRef = useRef<number>(0);

  // Debounce threshold to avoid spamming callbacks (minimum 10 seconds between calls)
  const CALLBACK_DEBOUNCE = 10000;

  const checkMemory = useCallback((): MemoryStats | null => {
    const newStats = getMemoryStats();
    setStats(newStats);

    if (newStats && newStats.isAvailable) {
      const now = Date.now();

      // Check critical threshold
      if (newStats.usagePercent >= criticalThreshold) {
        if (now - lastCriticalRef.current > CALLBACK_DEBOUNCE) {
          lastCriticalRef.current = now;
          onCritical?.(newStats);
        }
      }
      // Check warning threshold
      else if (newStats.usagePercent >= warningThreshold) {
        if (now - lastWarningRef.current > CALLBACK_DEBOUNCE) {
          lastWarningRef.current = now;
          onWarning?.(newStats);
        }
      }
    }

    return newStats;
  }, [warningThreshold, criticalThreshold, onWarning, onCritical]);

  const startMonitoring = useCallback(() => {
    if (intervalRef.current) {
      clearInterval(intervalRef.current);
    }

    setIsMonitoring(true);
    checkMemory(); // Initial check

    intervalRef.current = setInterval(() => {
      checkMemory();
    }, interval);
  }, [interval, checkMemory]);

  const stopMonitoring = useCallback(() => {
    if (intervalRef.current) {
      clearInterval(intervalRef.current);
      intervalRef.current = null;
    }
    setIsMonitoring(false);
  }, []);

  // Setup monitoring on mount
  useEffect(() => {
    if (enabled) {
      startMonitoring();
    }

    return () => {
      if (intervalRef.current) {
        clearInterval(intervalRef.current);
      }
    };
  }, [enabled, startMonitoring]);

  // Computed values
  const isWarning = stats?.isAvailable
    ? stats.usagePercent >= warningThreshold && stats.usagePercent < criticalThreshold
    : false;

  const isCritical = stats?.isAvailable
    ? stats.usagePercent >= criticalThreshold
    : false;

  return {
    stats,
    isWarning,
    isCritical,
    checkMemory,
    startMonitoring,
    stopMonitoring,
    isMonitoring,
  };
}

export default useMemoryMonitor;
