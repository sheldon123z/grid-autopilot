/**
 * metricsCollector - 性能指标采集
 *
 * 采集 Core Web Vitals 和自定义业务指标，支持批量上报。
 */

// ============================================
// Types
// ============================================

export type MetricType =
  | "LCP"     // Largest Contentful Paint
  | "FID"     // First Input Delay
  | "CLS"     // Cumulative Layout Shift
  | "FCP"     // First Contentful Paint
  | "TTFB"    // Time to First Byte
  | "INP"     // Interaction to Next Paint
  | "custom"; // Custom metrics

export interface Metric {
  /** Metric name */
  name: string;
  /** Metric type */
  type: MetricType;
  /** Metric value */
  value: number;
  /** Metric unit (ms, score, etc.) */
  unit: string;
  /** Rating (good, needs-improvement, poor) */
  rating?: "good" | "needs-improvement" | "poor";
  /** Timestamp */
  timestamp: number;
  /** Additional context */
  context?: Record<string, unknown>;
  /** Page URL */
  url: string;
  /** Session ID */
  sessionId: string;
}

export interface MetricsCollectorOptions {
  /** API endpoint for metrics */
  endpoint?: string;
  /** Enable console logging */
  enableConsoleLog?: boolean;
  /** Buffer size before flush */
  bufferSize?: number;
  /** Flush interval in ms */
  flushInterval?: number;
  /** Sample rate (0-1) */
  sampleRate?: number;
  /** Custom context provider */
  getContext?: () => Record<string, unknown>;
}

// ============================================
// Constants
// ============================================

const DEFAULT_OPTIONS: Required<Omit<MetricsCollectorOptions, "endpoint" | "getContext">> = {
  enableConsoleLog: false,
  bufferSize: 20,
  flushInterval: 60000,
  sampleRate: 1,
};

// Core Web Vitals thresholds
const THRESHOLDS: Record<string, { good: number; poor: number }> = {
  LCP: { good: 2500, poor: 4000 },
  FID: { good: 100, poor: 300 },
  CLS: { good: 0.1, poor: 0.25 },
  FCP: { good: 1800, poor: 3000 },
  TTFB: { good: 800, poor: 1800 },
  INP: { good: 200, poor: 500 },
};

// ============================================
// Helpers
// ============================================

function getSessionId(): string {
  let sessionId = sessionStorage.getItem("metrics_session_id");
  if (!sessionId) {
    sessionId = `${Date.now()}-${Math.random().toString(36).slice(2, 11)}`;
    sessionStorage.setItem("metrics_session_id", sessionId);
  }
  return sessionId;
}

function getRating(name: string, value: number): "good" | "needs-improvement" | "poor" | undefined {
  const threshold = THRESHOLDS[name];
  if (!threshold) return undefined;

  if (value <= threshold.good) return "good";
  if (value >= threshold.poor) return "poor";
  return "needs-improvement";
}

// ============================================
// Metrics Collector Class
// ============================================

class MetricsCollector {
  private options: Required<Omit<MetricsCollectorOptions, "endpoint" | "getContext">> & MetricsCollectorOptions;
  private buffer: Metric[] = [];
  private flushTimer: ReturnType<typeof setInterval> | null = null;
  private sessionId: string;
  private isInitialized = false;

  // Event listener references for cleanup
  private clsVisibilityHandler: (() => void) | null = null;
  private flushVisibilityHandler: (() => void) | null = null;

  constructor() {
    this.options = { ...DEFAULT_OPTIONS };
    this.sessionId = getSessionId();
  }

  /**
   * Initialize the metrics collector
   */
  init(options?: MetricsCollectorOptions): void {
    if (this.isInitialized) {
      console.warn("[MetricsCollector] Already initialized");
      return;
    }

    this.options = { ...DEFAULT_OPTIONS, ...options };
    this.startFlushTimer();
    this.setupWebVitals();
    this.isInitialized = true;

    if (this.options.enableConsoleLog) {
      console.log("[MetricsCollector] Initialized");
    }
  }

  /**
   * Record a custom metric
   */
  record(
    name: string,
    value: number,
    options?: {
      type?: MetricType;
      unit?: string;
      context?: Record<string, unknown>;
    }
  ): void {
    // Check sample rate
    if (Math.random() > this.options.sampleRate) {
      return;
    }

    const metric: Metric = {
      name,
      type: options?.type || "custom",
      value,
      unit: options?.unit || "ms",
      rating: getRating(name, value),
      timestamp: Date.now(),
      context: {
        ...this.options.getContext?.(),
        ...options?.context,
      },
      url: window.location.href,
      sessionId: this.sessionId,
    };

    if (this.options.enableConsoleLog) {
      const ratingEmoji = metric.rating === "good" ? "✅" : metric.rating === "poor" ? "❌" : "⚠️";
      console.log(`[Metric] ${ratingEmoji} ${name}: ${value}${metric.unit}`);
    }

    this.buffer.push(metric);

    if (this.buffer.length >= this.options.bufferSize) {
      this.flush();
    }
  }

  /**
   * Record timing metric using Performance API
   */
  recordTiming(name: string, startMark: string, endMark?: string): void {
    try {
      if (endMark) {
        performance.measure(name, startMark, endMark);
      } else {
        performance.measure(name, startMark);
      }

      const entries = performance.getEntriesByName(name, "measure");
      const entry = entries[entries.length - 1];
      if (entry) {
        this.record(name, entry.duration, { unit: "ms" });
      }

      // Cleanup
      performance.clearMeasures(name);
    } catch (error) {
      console.warn("[MetricsCollector] Failed to record timing:", error);
    }
  }

  /**
   * Start a timing measurement
   */
  startTiming(name: string): () => void {
    const startTime = performance.now();

    return () => {
      const duration = performance.now() - startTime;
      this.record(name, duration, { unit: "ms" });
    };
  }

  /**
   * Record API call metrics
   */
  recordApiCall(
    endpoint: string,
    duration: number,
    status: number,
    success: boolean
  ): void {
    this.record(`api_${success ? "success" : "error"}`, duration, {
      unit: "ms",
      context: {
        endpoint,
        status,
        success,
      },
    });
  }

  /**
   * Flush metrics to server
   */
  async flush(): Promise<void> {
    if (this.buffer.length === 0) return;

    const metrics = [...this.buffer];
    this.buffer = [];

    if (!this.options.endpoint) {
      return;
    }

    try {
      const data = JSON.stringify({ metrics });
      const sent = navigator.sendBeacon(this.options.endpoint, data);

      if (!sent) {
        await fetch(this.options.endpoint, {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: data,
          keepalive: true,
        });
      }
    } catch (error) {
      // Re-buffer on failure
      this.buffer.unshift(...metrics);
      console.error("[MetricsCollector] Failed to send metrics:", error);
    }
  }

  /**
   * Get summary of collected metrics
   */
  getSummary(): Record<string, { count: number; avg: number; min: number; max: number }> {
    const summary: Record<string, { values: number[] }> = {};

    for (const metric of this.buffer) {
      if (!summary[metric.name]) {
        summary[metric.name] = { values: [] };
      }
      summary[metric.name].values.push(metric.value);
    }

    const result: Record<string, { count: number; avg: number; min: number; max: number }> = {};
    for (const [name, data] of Object.entries(summary)) {
      const values = data.values;
      result[name] = {
        count: values.length,
        avg: values.reduce((a, b) => a + b, 0) / values.length,
        min: Math.min(...values),
        max: Math.max(...values),
      };
    }

    return result;
  }

  /**
   * Destroy the collector and cleanup all resources
   * Call this when the collector is no longer needed (e.g., HMR, tests)
   */
  destroy(): void {
    // Flush any remaining metrics first
    this.flush();

    // Clear flush timer
    if (this.flushTimer) {
      clearInterval(this.flushTimer);
      this.flushTimer = null;
    }

    // Remove event listeners to prevent memory leaks
    if (this.clsVisibilityHandler) {
      document.removeEventListener("visibilitychange", this.clsVisibilityHandler);
      this.clsVisibilityHandler = null;
    }

    if (this.flushVisibilityHandler) {
      window.removeEventListener("visibilitychange", this.flushVisibilityHandler);
      this.flushVisibilityHandler = null;
    }

    // Reset state
    this.buffer = [];
    this.isInitialized = false;

    if (this.options.enableConsoleLog) {
      console.log("[MetricsCollector] Destroyed");
    }
  }

  // ============================================
  // Private Methods
  // ============================================

  private setupWebVitals(): void {
    if (typeof window === "undefined") return;

    // Use web-vitals library if available, otherwise use PerformanceObserver
    this.observePerformance();
  }

  private observePerformance(): void {
    // LCP
    this.observeEntry("largest-contentful-paint", (entry) => {
      this.record("LCP", entry.startTime, { type: "LCP", unit: "ms" });
    });

    // FID
    this.observeEntry("first-input", (entry) => {
      const fidEntry = entry as PerformanceEventTiming;
      this.record("FID", fidEntry.processingStart - fidEntry.startTime, { type: "FID", unit: "ms" });
    });

    // CLS
    let clsValue = 0;
    this.observeEntry("layout-shift", (entry) => {
      const lsEntry = entry as PerformanceEntry & { hadRecentInput: boolean; value: number };
      if (!lsEntry.hadRecentInput) {
        clsValue += lsEntry.value;
      }
    });

    // Report CLS on visibilitychange
    this.clsVisibilityHandler = () => {
      if (document.visibilityState === "hidden" && clsValue > 0) {
        this.record("CLS", clsValue, { type: "CLS", unit: "score" });
      }
    };
    document.addEventListener("visibilitychange", this.clsVisibilityHandler);

    // FCP
    this.observeEntry("paint", (entry) => {
      if (entry.name === "first-contentful-paint") {
        this.record("FCP", entry.startTime, { type: "FCP", unit: "ms" });
      }
    });

    // TTFB
    if (performance.getEntriesByType) {
      const navEntry = performance.getEntriesByType("navigation")[0] as PerformanceNavigationTiming;
      if (navEntry) {
        this.record("TTFB", navEntry.responseStart, { type: "TTFB", unit: "ms" });
      }
    }
  }

  private observeEntry(
    type: string,
    callback: (entry: PerformanceEntry) => void
  ): void {
    try {
      const observer = new PerformanceObserver((list) => {
        for (const entry of list.getEntries()) {
          callback(entry);
        }
      });
      observer.observe({ type, buffered: true });
    } catch (error) {
      // Observer not supported for this type
    }
  }

  private startFlushTimer(): void {
    this.flushTimer = setInterval(() => {
      this.flush();
    }, this.options.flushInterval);

    // Flush on page unload
    if (typeof window !== "undefined") {
      this.flushVisibilityHandler = () => {
        if (document.visibilityState === "hidden") {
          this.flush();
        }
      };
      window.addEventListener("visibilitychange", this.flushVisibilityHandler);
    }
  }
}

// ============================================
// Singleton Export
// ============================================

export const metricsCollector = new MetricsCollector();

export default metricsCollector;
