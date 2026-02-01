/**
 * LazyComponent - 组件懒加载高阶组件
 *
 * 提供组件懒加载、加载状态、错误边界等功能。
 */

import React, { Suspense, ComponentType, ReactNode } from "react";

// ============================================
// Types
// ============================================

export interface LazyComponentProps {
  /** Fallback component to show while loading */
  fallback?: ReactNode;
  /** Error fallback component */
  errorFallback?: ReactNode;
  /** Minimum loading time in ms (to avoid flash) */
  minLoadingTime?: number;
}

export interface LazyLoadingFallbackProps {
  /** Custom message */
  message?: string;
  /** Show spinner */
  showSpinner?: boolean;
  /** Custom class name */
  className?: string;
}

// ============================================
// Loading Fallback Component
// ============================================

export function LazyLoadingFallback({
  message = "加载中...",
  showSpinner = true,
  className = "",
}: LazyLoadingFallbackProps) {
  return (
    <div className={`flex items-center justify-center p-8 ${className}`}>
      <div className="flex flex-col items-center gap-3 text-grid-text-secondary">
        {showSpinner && (
          <svg
            className="w-8 h-8 animate-spin"
            fill="none"
            viewBox="0 0 24 24"
          >
            <circle
              className="opacity-25"
              cx="12"
              cy="12"
              r="10"
              stroke="currentColor"
              strokeWidth="4"
            />
            <path
              className="opacity-75"
              fill="currentColor"
              d="M4 12a8 8 0 018-8V0C5.373 0 0 5.373 0 12h4zm2 5.291A7.962 7.962 0 014 12H0c0 3.042 1.135 5.824 3 7.938l3-2.647z"
            />
          </svg>
        )}
        <span className="text-sm">{message}</span>
      </div>
    </div>
  );
}

// ============================================
// Error Fallback Component
// ============================================

export function LazyErrorFallback({
  error,
  onRetry,
}: {
  error?: Error;
  onRetry?: () => void;
}) {
  return (
    <div className="flex items-center justify-center p-8">
      <div className="flex flex-col items-center gap-3 text-center">
        <span className="text-3xl">⚠️</span>
        <p className="text-sm text-grid-text-secondary">
          组件加载失败
        </p>
        {error && (
          <p className="text-xs text-red-500 max-w-xs truncate">
            {error.message}
          </p>
        )}
        {onRetry && (
          <button
            onClick={onRetry}
            className="px-3 py-1.5 text-sm text-grid-accent hover:bg-grid-accent/10 rounded-lg transition-colors"
          >
            重试
          </button>
        )}
      </div>
    </div>
  );
}

// ============================================
// Error Boundary
// ============================================

interface ErrorBoundaryState {
  hasError: boolean;
  error: Error | null;
}

class LazyErrorBoundary extends React.Component<
  { children: ReactNode; fallback?: ReactNode },
  ErrorBoundaryState
> {
  constructor(props: { children: ReactNode; fallback?: ReactNode }) {
    super(props);
    this.state = { hasError: false, error: null };
  }

  static getDerivedStateFromError(error: Error): ErrorBoundaryState {
    return { hasError: true, error };
  }

  componentDidCatch(error: Error, errorInfo: React.ErrorInfo): void {
    console.error("[LazyComponent] Error loading component:", error, errorInfo);
  }

  render(): ReactNode {
    if (this.state.hasError) {
      return (
        this.props.fallback || (
          <LazyErrorFallback
            error={this.state.error || undefined}
            onRetry={() => this.setState({ hasError: false, error: null })}
          />
        )
      );
    }

    return this.props.children;
  }
}

// ============================================
// Lazy Component Wrapper
// ============================================

/**
 * Wrap a lazy-loaded component with Suspense and ErrorBoundary
 *
 * @example
 * ```tsx
 * const LazyKnowledgeBasePanel = lazyWithFallback(
 *   () => import('./knowledge/KnowledgeBasePanel'),
 *   { fallback: <LoadingSkeleton /> }
 * );
 * ```
 */
export function lazyWithFallback<T extends ComponentType<unknown>>(
  factory: () => Promise<{ default: T }>,
  options?: LazyComponentProps
): React.FC<React.ComponentProps<T>> {
  const LazyComponent = React.lazy(factory);

  const WrappedComponent: React.FC<React.ComponentProps<T>> = (props) => {
    return (
      <LazyErrorBoundary fallback={options?.errorFallback}>
        <Suspense
          fallback={options?.fallback || <LazyLoadingFallback />}
        >
          <LazyComponent {...props} />
        </Suspense>
      </LazyErrorBoundary>
    );
  };

  WrappedComponent.displayName = `Lazy(${factory.name || "Component"})`;

  return WrappedComponent;
}

// ============================================
// Preload Helper
// ============================================

/**
 * Preload a lazy component
 *
 * @example
 * ```tsx
 * const KnowledgeBasePanelLoader = () => import('./knowledge/KnowledgeBasePanel');
 *
 * // Preload on hover
 * <button onMouseEnter={() => preloadComponent(KnowledgeBasePanelLoader)}>
 *   Open Panel
 * </button>
 * ```
 */
export function preloadComponent<T>(
  factory: () => Promise<{ default: T }>
): Promise<{ default: T }> {
  return factory();
}

// ============================================
// Intersection Observer Lazy Load
// ============================================

export interface LazyOnViewportProps {
  children: ReactNode;
  /** Fallback while not in viewport */
  placeholder?: ReactNode;
  /** Root margin for intersection observer */
  rootMargin?: string;
  /** Threshold for intersection observer */
  threshold?: number;
  /** Callback when component enters viewport */
  onVisible?: () => void;
  /** Custom class name */
  className?: string;
}

/**
 * Lazy load children when they enter the viewport
 */
export function LazyOnViewport({
  children,
  placeholder,
  rootMargin = "100px",
  threshold = 0,
  onVisible,
  className = "",
}: LazyOnViewportProps) {
  const [isVisible, setIsVisible] = React.useState(false);
  const ref = React.useRef<HTMLDivElement>(null);

  React.useEffect(() => {
    const element = ref.current;
    if (!element) return;

    const observer = new IntersectionObserver(
      ([entry]) => {
        if (entry.isIntersecting) {
          setIsVisible(true);
          onVisible?.();
          observer.disconnect();
        }
      },
      { rootMargin, threshold }
    );

    observer.observe(element);

    return () => observer.disconnect();
  }, [rootMargin, threshold, onVisible]);

  return (
    <div ref={ref} className={className}>
      {isVisible ? children : placeholder || <div style={{ minHeight: 100 }} />}
    </div>
  );
}

export default lazyWithFallback;
