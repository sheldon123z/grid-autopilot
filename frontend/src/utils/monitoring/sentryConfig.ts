/**
 * Sentry Integration Configuration (Optional)
 *
 * This module provides optional Sentry integration for error tracking and
 * performance monitoring. It's designed to work without Sentry installed,
 * falling back to the existing error reporter.
 *
 * To enable Sentry:
 * 1. Install: npm install @sentry/react @sentry/vite-plugin
 * 2. Set environment variables: VITE_SENTRY_DSN, VITE_SENTRY_ENVIRONMENT
 * 3. Call initSentry() in your app entry point
 */

import type { ErrorContext, ErrorSeverity } from "./errorReporter";

// ============ Types ============

export interface SentryConfig {
  /** Sentry DSN (Data Source Name) */
  dsn: string;
  /** Environment name (development, staging, production) */
  environment: string;
  /** Release version (typically from package.json or git commit) */
  release?: string;
  /** Sample rate for error events (0.0 - 1.0) */
  sampleRate?: number;
  /** Sample rate for performance tracing (0.0 - 1.0) */
  tracesSampleRate?: number;
  /** Enable session replay (resource intensive) */
  enableReplay?: boolean;
  /** Replay session sample rate (0.0 - 1.0) */
  replaysSessionSampleRate?: number;
  /** Replay on error sample rate (0.0 - 1.0) */
  replaysOnErrorSampleRate?: number;
  /** Tags to add to all events */
  tags?: Record<string, string>;
  /** User context */
  user?: {
    id?: string;
    email?: string;
    username?: string;
  };
}

export interface SentryScope {
  setTag: (key: string, value: string) => void;
  setUser: (user: { id?: string; email?: string; username?: string } | null) => void;
  setContext: (name: string, context: Record<string, unknown>) => void;
  setExtra: (key: string, value: unknown) => void;
  setLevel: (level: "fatal" | "error" | "warning" | "info" | "debug") => void;
}

// ============ State ============

let sentryInstance: SentryAPI | null = null;
let isInitialized = false;

// Sentry API interface (simplified for optional import)
interface SentryAPI {
  init: (config: Record<string, unknown>) => void;
  captureException: (error: Error, context?: Record<string, unknown>) => string;
  captureMessage: (message: string, level?: string) => string;
  setUser: (user: { id?: string; email?: string; username?: string } | null) => void;
  setTag: (key: string, value: string) => void;
  setContext: (name: string, context: Record<string, unknown>) => void;
  addBreadcrumb: (breadcrumb: {
    category?: string;
    message?: string;
    level?: string;
    data?: Record<string, unknown>;
  }) => void;
  withScope: (callback: (scope: SentryScope) => void) => void;
  startTransaction: (options: {
    name: string;
    op: string;
    data?: Record<string, unknown>;
  }) => { finish: () => void };
}

// ============ Default Config ============

const defaultConfig: Partial<SentryConfig> = {
  environment: import.meta.env.MODE || "development",
  sampleRate: 1.0,
  tracesSampleRate: 0.1,
  enableReplay: false,
  replaysSessionSampleRate: 0.0,
  replaysOnErrorSampleRate: 1.0,
};

// ============ Public API ============

/**
 * Check if Sentry is available and configured
 */
export function isSentryEnabled(): boolean {
  return isInitialized && sentryInstance !== null;
}

/**
 * Initialize Sentry integration
 *
 * @param config - Sentry configuration options
 * @returns Promise that resolves to true if initialized successfully
 */
export async function initSentry(
  config?: Partial<SentryConfig>
): Promise<boolean> {
  if (isInitialized) {
    console.warn("[Sentry] Already initialized");
    return isSentryEnabled();
  }

  // Get DSN from config or environment
  const dsn = config?.dsn || import.meta.env.VITE_SENTRY_DSN;

  if (!dsn) {
    console.info("[Sentry] No DSN configured, skipping initialization");
    isInitialized = true;
    return false;
  }

  try {
    // Dynamic import Sentry (optional dependency)
    const Sentry = await import("@sentry/react").catch(() => null);

    if (!Sentry) {
      console.info("[Sentry] @sentry/react not installed, skipping initialization");
      isInitialized = true;
      return false;
    }

    // Merge config with defaults
    const finalConfig: SentryConfig = {
      ...defaultConfig,
      ...config,
      dsn,
      environment:
        config?.environment ||
        import.meta.env.VITE_SENTRY_ENVIRONMENT ||
        defaultConfig.environment!,
      release: config?.release || import.meta.env.VITE_APP_VERSION,
    };

    // Initialize Sentry
    Sentry.init({
      dsn: finalConfig.dsn,
      environment: finalConfig.environment,
      release: finalConfig.release,
      sampleRate: finalConfig.sampleRate,
      tracesSampleRate: finalConfig.tracesSampleRate,
      replaysSessionSampleRate: finalConfig.replaysSessionSampleRate,
      replaysOnErrorSampleRate: finalConfig.replaysOnErrorSampleRate,
      // Enable automatic instrumentation
      integrations: [
        // Browser tracing for performance monitoring
        Sentry.browserTracingIntegration(),
        // Replay for session recordings (if enabled)
        ...(finalConfig.enableReplay ? [Sentry.replayIntegration()] : []),
      ],
      // Filter sensitive data
      beforeSend(event) {
        // Remove sensitive data from events
        if (event.request?.cookies) {
          delete event.request.cookies;
        }
        // Scrub authorization headers
        if (event.request?.headers) {
          const headers = event.request.headers as Record<string, string>;
          if (headers.Authorization) {
            headers.Authorization = "[Filtered]";
          }
        }
        return event;
      },
    });

    // Set initial tags
    if (finalConfig.tags) {
      Object.entries(finalConfig.tags).forEach(([key, value]) => {
        Sentry.setTag(key, value);
      });
    }

    // Set initial user context
    if (finalConfig.user) {
      Sentry.setUser(finalConfig.user);
    }

    // Store reference
    sentryInstance = Sentry as unknown as SentryAPI;
    isInitialized = true;

    console.info("[Sentry] Initialized successfully", {
      environment: finalConfig.environment,
      release: finalConfig.release,
    });

    return true;
  } catch (error) {
    console.warn("[Sentry] Failed to initialize:", error);
    isInitialized = true;
    return false;
  }
}

/**
 * Capture an exception with optional context
 */
export function captureException(
  error: Error,
  context?: ErrorContext
): string | null {
  if (!sentryInstance) {
    return null;
  }

  const eventId = sentryInstance.captureException(error, {
    extra: context,
  });

  return eventId;
}

/**
 * Capture a message with optional level
 */
export function captureMessage(
  message: string,
  level: ErrorSeverity = "info"
): string | null {
  if (!sentryInstance) {
    return null;
  }

  const sentryLevel = mapSeverityToSentryLevel(level);
  return sentryInstance.captureMessage(message, sentryLevel);
}

/**
 * Set user context for all subsequent events
 */
export function setUser(user: {
  id?: string;
  email?: string;
  username?: string;
} | null): void {
  if (!sentryInstance) return;
  sentryInstance.setUser(user);
}

/**
 * Set a tag on all subsequent events
 */
export function setTag(key: string, value: string): void {
  if (!sentryInstance) return;
  sentryInstance.setTag(key, value);
}

/**
 * Set additional context
 */
export function setContext(
  name: string,
  context: Record<string, unknown>
): void {
  if (!sentryInstance) return;
  sentryInstance.setContext(name, context);
}

/**
 * Add a breadcrumb for debugging
 */
export function addBreadcrumb(breadcrumb: {
  category?: string;
  message?: string;
  level?: "debug" | "info" | "warning" | "error";
  data?: Record<string, unknown>;
}): void {
  if (!sentryInstance) return;
  sentryInstance.addBreadcrumb(breadcrumb);
}

/**
 * Start a performance transaction
 */
export function startTransaction(options: {
  name: string;
  op: string;
  data?: Record<string, unknown>;
}): { finish: () => void } | null {
  if (!sentryInstance) {
    return null;
  }

  return sentryInstance.startTransaction(options);
}

/**
 * Execute a callback with a scoped context
 */
export function withScope(callback: (scope: SentryScope) => void): void {
  if (!sentryInstance) return;
  sentryInstance.withScope(callback);
}

// ============ React Integration ============

/**
 * Create an error boundary wrapper component
 *
 * Usage:
 * ```tsx
 * import { createSentryErrorBoundary } from '@/utils/monitoring/sentryConfig';
 *
 * const ErrorBoundary = createSentryErrorBoundary({
 *   fallback: <ErrorFallback />,
 *   showDialog: true,
 * });
 *
 * <ErrorBoundary>
 *   <App />
 * </ErrorBoundary>
 * ```
 */
export async function createSentryErrorBoundary(options?: {
  fallback?: React.ReactNode;
  showDialog?: boolean;
}): Promise<React.ComponentType<{ children: React.ReactNode }> | null> {
  if (!sentryInstance) {
    return null;
  }

  try {
    const Sentry = await import("@sentry/react");
    return Sentry.ErrorBoundary as unknown as React.ComponentType<{
      children: React.ReactNode;
    }>;
  } catch {
    return null;
  }
}

// ============ Utility Functions ============

function mapSeverityToSentryLevel(
  severity: ErrorSeverity
): "fatal" | "error" | "warning" | "info" | "debug" {
  switch (severity) {
    case "critical":
      return "fatal";
    case "error":
      return "error";
    case "warning":
      return "warning";
    case "info":
      return "info";
    default:
      return "info";
  }
}

// ============ Integration with Error Reporter ============

/**
 * Create a Sentry transport for the error reporter
 *
 * This allows the existing error reporter to send errors to Sentry
 * in addition to any other configured endpoints.
 *
 * Usage:
 * ```ts
 * import { ErrorReporter } from './errorReporter';
 * import { createSentryTransport } from './sentryConfig';
 *
 * const reporter = new ErrorReporter();
 * reporter.addTransport(createSentryTransport());
 * ```
 */
export function createSentryTransport() {
  return {
    name: "sentry",
    send: async (errors: Array<{ error: Error; context?: ErrorContext }>) => {
      if (!sentryInstance) return;

      for (const { error, context } of errors) {
        captureException(error, context);
      }
    },
    isAvailable: () => isSentryEnabled(),
  };
}

export default {
  initSentry,
  isSentryEnabled,
  captureException,
  captureMessage,
  setUser,
  setTag,
  setContext,
  addBreadcrumb,
  startTransaction,
  withScope,
  createSentryErrorBoundary,
  createSentryTransport,
};
