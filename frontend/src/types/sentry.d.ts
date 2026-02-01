/**
 * Type declarations for @sentry/react (optional dependency)
 *
 * These declarations allow TypeScript to compile even when
 * @sentry/react is not installed. The actual types will be
 * provided by the package when installed.
 */

declare module "@sentry/react" {
  interface SentryConfig {
    dsn: string;
    environment?: string;
    release?: string;
    sampleRate?: number;
    tracesSampleRate?: number;
    replaysSessionSampleRate?: number;
    replaysOnErrorSampleRate?: number;
    integrations?: unknown[];
    beforeSend?: (event: SentryEvent) => SentryEvent | null;
  }

  interface SentryEvent {
    request?: {
      cookies?: unknown;
      headers?: unknown;
    };
  }

  interface SentryScope {
    setTag(key: string, value: string): void;
    setUser(user: { id?: string; email?: string; username?: string } | null): void;
    setContext(name: string, context: Record<string, unknown>): void;
    setExtra(key: string, value: unknown): void;
    setLevel(level: "fatal" | "error" | "warning" | "info" | "debug"): void;
  }

  interface Transaction {
    finish(): void;
  }

  interface Breadcrumb {
    category?: string;
    message?: string;
    level?: string;
    data?: Record<string, unknown>;
  }

  export function init(config: SentryConfig): void;
  export function captureException(
    error: Error,
    context?: Record<string, unknown>
  ): string;
  export function captureMessage(message: string, level?: string): string;
  export function setUser(
    user: { id?: string; email?: string; username?: string } | null
  ): void;
  export function setTag(key: string, value: string): void;
  export function setContext(
    name: string,
    context: Record<string, unknown>
  ): void;
  export function addBreadcrumb(breadcrumb: Breadcrumb): void;
  export function withScope(callback: (scope: SentryScope) => void): void;
  export function startTransaction(options: {
    name: string;
    op: string;
    data?: Record<string, unknown>;
  }): Transaction;

  export function browserTracingIntegration(): unknown;
  export function replayIntegration(): unknown;

  export const ErrorBoundary: React.ComponentType<{
    children: React.ReactNode;
    fallback?: React.ReactNode;
    showDialog?: boolean;
  }>;
}
