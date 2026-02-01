/**
 * Performance Monitoring Hook
 *
 * Monitors component render performance, measures key metrics,
 * and provides insights for optimization.
 *
 * Usage:
 * ```tsx
 * const perf = usePerformanceMonitor('ComponentName', {
 *   enabled: true,
 *   logThreshold: 16, // Log if render takes > 16ms
 * });
 *
 * // In component
 * perf.mark('operation-start');
 * // ... expensive operation
 * perf.measure('operation', 'operation-start');
 * ```
 */

import { useEffect, useRef, useCallback } from 'react';

interface PerformanceMetrics {
  renderCount: number;
  totalRenderTime: number;
  averageRenderTime: number;
  slowestRender: number;
  fastestRender: number;
  lastRenderTime: number;
}

interface PerformanceMonitorOptions {
  enabled?: boolean;
  logThreshold?: number; // Log warning if render exceeds this (ms)
  trackMemory?: boolean;
  onMetric?: (metric: PerformanceMetrics) => void;
}

interface PerformanceMark {
  name: string;
  timestamp: number;
}

interface PerformanceMeasurement {
  name: string;
  duration: number;
  timestamp: number;
}

export interface PerformanceMonitor {
  metrics: PerformanceMetrics;
  mark: (name: string) => void;
  measure: (name: string, startMark: string, endMark?: string) => number;
  clearMarks: () => void;
  getMeasurements: () => PerformanceMeasurement[];
  reset: () => void;
  getMemoryUsage: () => number | null;
}

/**
 * Hook to monitor component rendering performance
 */
export function usePerformanceMonitor(
  componentName: string,
  options: PerformanceMonitorOptions = {}
): PerformanceMonitor {
  const {
    enabled = process.env.NODE_ENV === 'development',
    logThreshold = 16, // Default: warn if render takes > 16ms (60fps)
    trackMemory = false,
    onMetric,
  } = options;

  const renderCountRef = useRef(0);
  const renderStartRef = useRef<number>(0);
  const metricsRef = useRef<PerformanceMetrics>({
    renderCount: 0,
    totalRenderTime: 0,
    averageRenderTime: 0,
    slowestRender: 0,
    fastestRender: Infinity,
    lastRenderTime: 0,
  });

  const marksRef = useRef<Map<string, PerformanceMark>>(new Map());
  const measurementsRef = useRef<PerformanceMeasurement[]>([]);

  // Track render start
  renderStartRef.current = performance.now();

  // Track render completion
  useEffect(() => {
    if (!enabled) return;

    const renderTime = performance.now() - renderStartRef.current;
    renderCountRef.current += 1;

    // Update metrics
    const metrics = metricsRef.current;
    metrics.renderCount = renderCountRef.current;
    metrics.totalRenderTime += renderTime;
    metrics.averageRenderTime = metrics.totalRenderTime / metrics.renderCount;
    metrics.lastRenderTime = renderTime;
    metrics.slowestRender = Math.max(metrics.slowestRender, renderTime);
    metrics.fastestRender = Math.min(metrics.fastestRender, renderTime);

    // Log if exceeds threshold
    if (renderTime > logThreshold) {
      console.warn(
        `[Performance] ${componentName} render took ${renderTime.toFixed(2)}ms (threshold: ${logThreshold}ms)`,
        {
          renderCount: metrics.renderCount,
          averageTime: metrics.averageRenderTime.toFixed(2),
        }
      );
    }

    // Log summary every 100 renders
    if (metrics.renderCount % 100 === 0) {
      console.log(`[Performance] ${componentName} Summary:`, {
        renders: metrics.renderCount,
        avgTime: `${metrics.averageRenderTime.toFixed(2)}ms`,
        slowest: `${metrics.slowestRender.toFixed(2)}ms`,
        fastest: `${metrics.fastestRender.toFixed(2)}ms`,
      });
    }

    // Track memory if enabled
    if (trackMemory && 'memory' in performance) {
      const memInfo = (performance as any).memory;
      if (memInfo && memInfo.usedJSHeapSize > 50 * 1024 * 1024) {
        // Warn if > 50MB
        console.warn(
          `[Performance] ${componentName} high memory usage:`,
          `${(memInfo.usedJSHeapSize / 1024 / 1024).toFixed(2)}MB`
        );
      }
    }

    // Call custom metric handler
    if (onMetric) {
      onMetric(metrics);
    }
  });

  // Custom performance marks
  const mark = useCallback(
    (name: string) => {
      if (!enabled) return;
      marksRef.current.set(name, {
        name,
        timestamp: performance.now(),
      });
    },
    [enabled]
  );

  // Measure between marks
  const measure = useCallback(
    (name: string, startMark: string, endMark?: string): number => {
      if (!enabled) return 0;

      const start = marksRef.current.get(startMark);
      if (!start) {
        console.warn(`[Performance] Start mark "${startMark}" not found`);
        return 0;
      }

      const endTime = endMark
        ? marksRef.current.get(endMark)?.timestamp
        : performance.now();

      if (endMark && !endTime) {
        console.warn(`[Performance] End mark "${endMark}" not found`);
        return 0;
      }

      const duration = (endTime || performance.now()) - start.timestamp;

      const measurement: PerformanceMeasurement = {
        name,
        duration,
        timestamp: start.timestamp,
      };

      measurementsRef.current.push(measurement);

      // Log measurement
      console.log(
        `[Performance] ${componentName}.${name}: ${duration.toFixed(2)}ms`
      );

      return duration;
    },
    [enabled, componentName]
  );

  // Clear all marks
  const clearMarks = useCallback(() => {
    marksRef.current.clear();
    measurementsRef.current = [];
  }, []);

  // Get all measurements
  const getMeasurements = useCallback((): PerformanceMeasurement[] => {
    return [...measurementsRef.current];
  }, []);

  // Reset all metrics
  const reset = useCallback(() => {
    renderCountRef.current = 0;
    metricsRef.current = {
      renderCount: 0,
      totalRenderTime: 0,
      averageRenderTime: 0,
      slowestRender: 0,
      fastestRender: Infinity,
      lastRenderTime: 0,
    };
    marksRef.current.clear();
    measurementsRef.current = [];
  }, []);

  // Get memory usage
  const getMemoryUsage = useCallback((): number | null => {
    if ('memory' in performance) {
      const memInfo = (performance as any).memory;
      return memInfo ? memInfo.usedJSHeapSize : null;
    }
    return null;
  }, []);

  return {
    metrics: metricsRef.current,
    mark,
    measure,
    clearMarks,
    getMeasurements,
    reset,
    getMemoryUsage,
  };
}

/**
 * Hook to monitor a specific async operation
 */
export function useOperationMonitor(operationName: string) {
  const startTimeRef = useRef<number>(0);

  const start = useCallback(() => {
    startTimeRef.current = performance.now();
  }, []);

  const end = useCallback(
    (logResult: boolean = true) => {
      const duration = performance.now() - startTimeRef.current;

      if (logResult) {
        console.log(`[Operation] ${operationName}: ${duration.toFixed(2)}ms`);
      }

      return duration;
    },
    [operationName]
  );

  return { start, end };
}

/**
 * Hook to track long tasks (> 50ms)
 */
export function useLongTaskMonitor(componentName: string) {
  useEffect(() => {
    if (!('PerformanceObserver' in window)) return;

    const observer = new PerformanceObserver((list) => {
      for (const entry of list.getEntries()) {
        if (entry.duration > 50) {
          console.warn(
            `[LongTask] ${componentName}: ${entry.duration.toFixed(2)}ms`,
            entry
          );
        }
      }
    });

    try {
      observer.observe({ entryTypes: ['longtask'] });
    } catch (e) {
      // longtask may not be supported
    }

    return () => observer.disconnect();
  }, [componentName]);
}

/**
 * Utility to create a performance logger for a function
 */
export function withPerformanceLog<T extends (...args: any[]) => any>(
  fn: T,
  name: string
): T {
  return ((...args: any[]) => {
    const start = performance.now();
    const result = fn(...args);

    if (result instanceof Promise) {
      return result.then((value) => {
        const duration = performance.now() - start;
        console.log(`[Performance] ${name}: ${duration.toFixed(2)}ms`);
        return value;
      });
    }

    const duration = performance.now() - start;
    console.log(`[Performance] ${name}: ${duration.toFixed(2)}ms`);
    return result;
  }) as T;
}

/**
 * Hook to track component mount/unmount times
 */
export function useComponentLifecycle(componentName: string) {
  const mountTimeRef = useRef<number>(0);

  useEffect(() => {
    mountTimeRef.current = performance.now();
    console.log(`[Lifecycle] ${componentName} mounted`);

    return () => {
      const lifetime = performance.now() - mountTimeRef.current;
      console.log(
        `[Lifecycle] ${componentName} unmounted after ${lifetime.toFixed(2)}ms`
      );
    };
  }, [componentName]);
}
