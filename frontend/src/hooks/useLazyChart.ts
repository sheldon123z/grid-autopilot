/**
 * useLazyChart Hook
 *
 * Uses IntersectionObserver to lazily render charts only when visible.
 * This improves performance by deferring heavy chart initialization.
 */

import { useState, useEffect, useRef, RefObject } from 'react';

// ============================================
// Types
// ============================================

export interface UseLazyChartOptions {
  /** Distance from viewport to start loading (default: '200px') */
  rootMargin?: string;
  /** Visibility threshold to trigger loading (default: 0) */
  threshold?: number;
  /** Whether to observe once or continuously (default: true - observe once) */
  once?: boolean;
  /** Initial value for shouldRender (default: false) */
  initialValue?: boolean;
}

export interface UseLazyChartResult {
  /** Whether the chart should be rendered */
  shouldRender: boolean;
  /** Ref to attach to the chart container */
  containerRef: RefObject<HTMLDivElement>;
  /** Manually trigger render (useful for programmatic control) */
  forceRender: () => void;
}

// ============================================
// Hook Implementation
// ============================================

/**
 * Hook for lazy loading charts based on viewport visibility
 *
 * @example
 * ```tsx
 * function ChartPanel({ data }) {
 *   const { shouldRender, containerRef } = useLazyChart();
 *
 *   return (
 *     <div ref={containerRef} style={{ minHeight: '400px' }}>
 *       {shouldRender ? (
 *         <ReactECharts option={getChartOptions(data)} />
 *       ) : (
 *         <ChartSkeleton />
 *       )}
 *     </div>
 *   );
 * }
 * ```
 */
export function useLazyChart(options: UseLazyChartOptions = {}): UseLazyChartResult {
  const {
    rootMargin = '200px',
    threshold = 0,
    once = true,
    initialValue = false,
  } = options;

  const [shouldRender, setShouldRender] = useState(initialValue);
  const containerRef = useRef<HTMLDivElement>(null);
  const observerRef = useRef<IntersectionObserver | null>(null);

  const forceRender = () => {
    setShouldRender(true);
    // Disconnect observer if we're forcing render and once is true
    if (once && observerRef.current) {
      observerRef.current.disconnect();
    }
  };

  useEffect(() => {
    // Skip if already rendered and once is true
    if (shouldRender && once) {
      return;
    }

    // Check for IntersectionObserver support
    if (typeof IntersectionObserver === 'undefined') {
      // Fallback: render immediately if IntersectionObserver not supported
      setShouldRender(true);
      return;
    }

    const element = containerRef.current;
    if (!element) {
      return;
    }

    observerRef.current = new IntersectionObserver(
      ([entry]) => {
        if (entry.isIntersecting) {
          setShouldRender(true);
          if (once) {
            observerRef.current?.disconnect();
          }
        } else if (!once) {
          // Only reset if continuous observation is enabled
          setShouldRender(false);
        }
      },
      {
        rootMargin,
        threshold,
      }
    );

    observerRef.current.observe(element);

    return () => {
      observerRef.current?.disconnect();
    };
  }, [rootMargin, threshold, once, shouldRender]);

  return {
    shouldRender,
    containerRef,
    forceRender,
  };
}

// ============================================
// Alternative: Using External Ref
// ============================================

/**
 * Alternative hook that accepts an external ref
 * Useful when you need to attach multiple refs to the same element
 */
export function useLazyChartWithRef(
  externalRef: RefObject<HTMLElement>,
  options: Omit<UseLazyChartOptions, 'initialValue'> & { initialValue?: boolean } = {}
): Omit<UseLazyChartResult, 'containerRef'> {
  const {
    rootMargin = '200px',
    threshold = 0,
    once = true,
    initialValue = false,
  } = options;

  const [shouldRender, setShouldRender] = useState(initialValue);
  const observerRef = useRef<IntersectionObserver | null>(null);

  const forceRender = () => {
    setShouldRender(true);
    if (once && observerRef.current) {
      observerRef.current.disconnect();
    }
  };

  useEffect(() => {
    if (shouldRender && once) {
      return;
    }

    if (typeof IntersectionObserver === 'undefined') {
      setShouldRender(true);
      return;
    }

    const element = externalRef.current;
    if (!element) {
      return;
    }

    observerRef.current = new IntersectionObserver(
      ([entry]) => {
        if (entry.isIntersecting) {
          setShouldRender(true);
          if (once) {
            observerRef.current?.disconnect();
          }
        } else if (!once) {
          setShouldRender(false);
        }
      },
      {
        rootMargin,
        threshold,
      }
    );

    observerRef.current.observe(element);

    return () => {
      observerRef.current?.disconnect();
    };
  }, [externalRef, rootMargin, threshold, once, shouldRender]);

  return {
    shouldRender,
    forceRender,
  };
}

export default useLazyChart;
