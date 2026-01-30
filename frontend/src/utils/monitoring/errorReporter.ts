/**
 * errorReporter - 全局错误捕获和上报
 *
 * 捕获 JavaScript 错误、Promise 拒绝、资源加载失败等，并上报到后端。
 */

// ============================================
// Types
// ============================================

export type ErrorSeverity = "info" | "warning" | "error" | "fatal";
export type ErrorCategory = "javascript" | "promise" | "resource" | "api" | "react" | "custom";

export interface ErrorReport {
  /** Unique error ID */
  id: string;
  /** Error message */
  message: string;
  /** Error stack trace */
  stack?: string;
  /** Error category */
  category: ErrorCategory;
  /** Error severity */
  severity: ErrorSeverity;
  /** Timestamp */
  timestamp: number;
  /** Page URL */
  url: string;
  /** User agent */
  userAgent: string;
  /** Additional context */
  context?: Record<string, unknown>;
  /** User ID if available */
  userId?: string;
  /** Session ID */
  sessionId: string;
  /** Error fingerprint for deduplication */
  fingerprint: string;
}

export interface ErrorReporterOptions {
  /** API endpoint for error reports */
  endpoint?: string;
  /** Whether to enable console logging */
  enableConsoleLog?: boolean;
  /** Maximum errors to buffer before sending */
  bufferSize?: number;
  /** Flush interval in ms */
  flushInterval?: number;
  /** Sample rate (0-1) */
  sampleRate?: number;
  /** Errors to ignore (by message regex) */
  ignorePatterns?: RegExp[];
  /** Custom context provider */
  getContext?: () => Record<string, unknown>;
  /** User ID provider */
  getUserId?: () => string | undefined;
  /** Before send hook */
  beforeSend?: (report: ErrorReport) => ErrorReport | null;
}

// ============================================
// Constants
// ============================================

const DEFAULT_OPTIONS: Required<Omit<ErrorReporterOptions, "endpoint" | "getContext" | "getUserId" | "beforeSend">> = {
  enableConsoleLog: true,
  bufferSize: 10,
  flushInterval: 30000,
  sampleRate: 1,
  ignorePatterns: [
    /ResizeObserver loop/i,
    /Script error/i,
    /Loading chunk/i,
    /ChunkLoadError/i,
  ],
};

// ============================================
// Helpers
// ============================================

function generateId(): string {
  return `${Date.now()}-${Math.random().toString(36).slice(2, 11)}`;
}

function generateFingerprint(error: Error | string): string {
  const message = typeof error === "string" ? error : error.message;
  const stack = typeof error === "string" ? "" : error.stack?.split("\n")[1] || "";
  const input = `${message}:${stack}`;

  // Simple hash
  let hash = 0;
  for (let i = 0; i < input.length; i++) {
    const char = input.charCodeAt(i);
    hash = ((hash << 5) - hash) + char;
    hash = hash & hash;
  }
  return Math.abs(hash).toString(36);
}

function getSessionId(): string {
  let sessionId = sessionStorage.getItem("error_reporter_session");
  if (!sessionId) {
    sessionId = generateId();
    sessionStorage.setItem("error_reporter_session", sessionId);
  }
  return sessionId;
}

// ============================================
// Error Reporter Class
// ============================================

class ErrorReporter {
  private options: Required<Omit<ErrorReporterOptions, "endpoint" | "getContext" | "getUserId" | "beforeSend">> & ErrorReporterOptions;
  private buffer: ErrorReport[] = [];
  private flushTimer: ReturnType<typeof setInterval> | null = null;
  private isInitialized = false;
  private reportedFingerprints = new Set<string>();
  private sessionId: string;

  // Event listener references for cleanup
  private visibilityHandler: (() => void) | null = null;
  private pagehideHandler: (() => void) | null = null;

  constructor() {
    this.options = { ...DEFAULT_OPTIONS };
    this.sessionId = getSessionId();
  }

  /**
   * Initialize the error reporter
   */
  init(options?: ErrorReporterOptions): void {
    if (this.isInitialized) {
      console.warn("[ErrorReporter] Already initialized");
      return;
    }

    this.options = { ...DEFAULT_OPTIONS, ...options };
    this.setupGlobalHandlers();
    this.startFlushTimer();
    this.isInitialized = true;

    if (this.options.enableConsoleLog) {
      console.log("[ErrorReporter] Initialized");
    }
  }

  /**
   * Report a custom error
   */
  report(
    error: Error | string,
    options?: {
      category?: ErrorCategory;
      severity?: ErrorSeverity;
      context?: Record<string, unknown>;
    }
  ): void {
    const message = typeof error === "string" ? error : error.message;
    const stack = typeof error === "string" ? undefined : error.stack;

    // Check ignore patterns
    if (this.shouldIgnore(message)) {
      return;
    }

    // Check sample rate
    if (Math.random() > this.options.sampleRate) {
      return;
    }

    const fingerprint = generateFingerprint(error);

    // Deduplicate
    if (this.reportedFingerprints.has(fingerprint)) {
      return;
    }
    this.reportedFingerprints.add(fingerprint);

    // Limit fingerprint set size
    if (this.reportedFingerprints.size > 100) {
      const entries = Array.from(this.reportedFingerprints);
      this.reportedFingerprints = new Set(entries.slice(-50));
    }

    let report: ErrorReport | null = {
      id: generateId(),
      message,
      stack,
      category: options?.category || "custom",
      severity: options?.severity || "error",
      timestamp: Date.now(),
      url: window.location.href,
      userAgent: navigator.userAgent,
      context: {
        ...this.options.getContext?.(),
        ...options?.context,
      },
      userId: this.options.getUserId?.(),
      sessionId: this.sessionId,
      fingerprint,
    };

    // Before send hook
    if (this.options.beforeSend) {
      report = this.options.beforeSend(report);
      if (!report) return;
    }

    // Console log
    if (this.options.enableConsoleLog) {
      console.error("[ErrorReporter]", report.category, report.message, report);
    }

    // Buffer
    this.buffer.push(report);

    // Flush if buffer is full
    if (this.buffer.length >= this.options.bufferSize) {
      this.flush();
    }
  }

  /**
   * Report a React error
   */
  reportReactError(error: Error, componentStack?: string): void {
    this.report(error, {
      category: "react",
      severity: "error",
      context: { componentStack },
    });
  }

  /**
   * Report an API error
   */
  reportApiError(
    error: Error | string,
    endpoint: string,
    status?: number,
    response?: unknown
  ): void {
    this.report(error, {
      category: "api",
      severity: status && status >= 500 ? "error" : "warning",
      context: { endpoint, status, response },
    });
  }

  /**
   * Flush buffered errors to the server
   */
  async flush(): Promise<void> {
    if (this.buffer.length === 0) return;

    const reports = [...this.buffer];
    this.buffer = [];

    if (!this.options.endpoint) {
      return;
    }

    try {
      // Use sendBeacon for reliability
      const data = JSON.stringify({ errors: reports });
      const sent = navigator.sendBeacon(this.options.endpoint, data);

      if (!sent) {
        // Fallback to fetch
        await fetch(this.options.endpoint, {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: data,
          keepalive: true,
        });
      }
    } catch (err) {
      // Re-buffer on failure
      this.buffer.unshift(...reports);
      console.error("[ErrorReporter] Failed to send reports:", err);
    }
  }

  /**
   * Destroy the reporter and cleanup all resources
   */
  destroy(): void {
    this.flush();

    // Clear flush timer
    if (this.flushTimer) {
      clearInterval(this.flushTimer);
      this.flushTimer = null;
    }

    // Remove global error handlers
    this.removeGlobalHandlers();

    // Remove flush-related event listeners
    if (this.visibilityHandler) {
      window.removeEventListener("visibilitychange", this.visibilityHandler);
      this.visibilityHandler = null;
    }
    if (this.pagehideHandler) {
      window.removeEventListener("pagehide", this.pagehideHandler);
      this.pagehideHandler = null;
    }

    this.isInitialized = false;
  }

  // ============================================
  // Private Methods
  // ============================================

  private shouldIgnore(message: string): boolean {
    return this.options.ignorePatterns.some((pattern) => pattern.test(message));
  }

  private setupGlobalHandlers(): void {
    if (typeof window === "undefined") return;

    // JavaScript errors
    window.addEventListener("error", this.handleError);

    // Promise rejections
    window.addEventListener("unhandledrejection", this.handleRejection);
  }

  private removeGlobalHandlers(): void {
    if (typeof window === "undefined") return;

    window.removeEventListener("error", this.handleError);
    window.removeEventListener("unhandledrejection", this.handleRejection);
  }

  private handleError = (event: ErrorEvent): void => {
    // Resource loading error
    if (event.target && (event.target as HTMLElement).tagName) {
      const element = event.target as HTMLElement;
      this.report(`Failed to load ${element.tagName}: ${(element as HTMLImageElement).src || (element as HTMLScriptElement).href}`, {
        category: "resource",
        severity: "warning",
        context: { tagName: element.tagName },
      });
      return;
    }

    // JavaScript error
    if (event.error) {
      this.report(event.error, {
        category: "javascript",
        severity: "error",
        context: {
          filename: event.filename,
          lineno: event.lineno,
          colno: event.colno,
        },
      });
    } else {
      this.report(event.message, {
        category: "javascript",
        severity: "error",
      });
    }
  };

  private handleRejection = (event: PromiseRejectionEvent): void => {
    const error = event.reason instanceof Error ? event.reason : new Error(String(event.reason));
    this.report(error, {
      category: "promise",
      severity: "error",
    });
  };

  private startFlushTimer(): void {
    this.flushTimer = setInterval(() => {
      this.flush();
    }, this.options.flushInterval);

    // Flush on page unload
    if (typeof window !== "undefined") {
      this.visibilityHandler = () => {
        if (document.visibilityState === "hidden") {
          this.flush();
        }
      };
      window.addEventListener("visibilitychange", this.visibilityHandler);

      this.pagehideHandler = () => {
        this.flush();
      };
      window.addEventListener("pagehide", this.pagehideHandler);
    }
  }
}

// ============================================
// Singleton Export
// ============================================

export const errorReporter = new ErrorReporter();

export default errorReporter;
