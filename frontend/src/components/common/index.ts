/**
 * Common Components Index
 *
 * 通用组件导出
 */

export {
  ErrorBoundary,
  withErrorBoundary,
  useErrorHandler,
  type ErrorBoundaryProps,
  type WithErrorBoundaryOptions,
} from "./ErrorBoundary";

export {
  lazyWithFallback,
  preloadComponent,
  LazyLoadingFallback,
  LazyErrorFallback,
  LazyOnViewport,
  type LazyComponentProps,
  type LazyLoadingFallbackProps,
  type LazyOnViewportProps,
} from "./LazyComponent";

export {
  LazyImage,
  useLazyImage,
  type LazyImageProps,
  type UseLazyImageOptions,
  type UseLazyImageResult,
} from "./LazyImage";

export {
  TruncatedText,
  TruncatedMarkdown,
  useTruncation,
  type TruncatedTextProps,
  type TruncatedMarkdownProps,
  type UseTruncationOptions,
  type UseTruncationResult,
} from "./TruncatedText";

export { NetworkStatus, type NetworkStatusProps } from "./NetworkStatus";
