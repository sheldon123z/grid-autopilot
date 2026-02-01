/**
 * Monitoring Utilities Index
 *
 * 监控相关工具导出
 */

export {
  metricsCollector,
  type Metric,
  type MetricType,
  type MetricsCollectorOptions,
} from "./metricsCollector";

export {
  errorReporter,
  type ErrorReport,
  type ErrorSeverity,
  type ErrorCategory,
  type ErrorReporterOptions,
} from "./errorReporter";

export {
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
  type SentryConfig,
} from "./sentryConfig";
