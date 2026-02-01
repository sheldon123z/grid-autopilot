/**
 * ErrorBoundary - React 错误边界组件
 *
 * 捕获子组件的 JavaScript 错误，显示降级 UI，并上报错误。
 */

import React, { Component, ErrorInfo, ReactNode } from "react";

// ============================================
// Types
// ============================================

export interface ErrorBoundaryProps {
  children: ReactNode;
  /** Custom fallback UI */
  fallback?: ReactNode | ((error: Error, resetError: () => void) => ReactNode);
  /** Called when an error is caught */
  onError?: (error: Error, errorInfo: ErrorInfo) => void;
  /** Called when reset is triggered */
  onReset?: () => void;
  /** Key to force reset the boundary */
  resetKey?: string | number;
  /** Show error details (development only) */
  showDetails?: boolean;
}

interface ErrorBoundaryState {
  hasError: boolean;
  error: Error | null;
  errorInfo: ErrorInfo | null;
}

// ============================================
// Default Error Fallback
// ============================================

interface DefaultErrorFallbackProps {
  error: Error;
  errorInfo: ErrorInfo | null;
  onReset: () => void;
  showDetails?: boolean;
}

function DefaultErrorFallback({
  error,
  errorInfo,
  onReset,
  showDetails = false,
}: DefaultErrorFallbackProps) {
  const isDev = process.env.NODE_ENV === "development";

  return (
    <div className="min-h-[200px] flex items-center justify-center p-6">
      <div className="max-w-md w-full text-center">
        {/* Icon */}
        <div className="w-16 h-16 mx-auto mb-4 rounded-full bg-red-100 flex items-center justify-center">
          <svg
            className="w-8 h-8 text-red-500"
            fill="none"
            viewBox="0 0 24 24"
            stroke="currentColor"
          >
            <path
              strokeLinecap="round"
              strokeLinejoin="round"
              strokeWidth={2}
              d="M12 9v2m0 4h.01m-6.938 4h13.856c1.54 0 2.502-1.667 1.732-3L13.732 4c-.77-1.333-2.694-1.333-3.464 0L3.34 16c-.77 1.333.192 3 1.732 3z"
            />
          </svg>
        </div>

        {/* Title */}
        <h2 className="text-lg font-semibold text-grid-text mb-2">
          出现了一些问题
        </h2>

        {/* Description */}
        <p className="text-sm text-grid-text-secondary mb-4">
          应用遇到了意外错误，请尝试刷新页面或联系技术支持。
        </p>

        {/* Error Details (Dev Only) */}
        {(isDev || showDetails) && (
          <details className="mb-4 text-left">
            <summary className="text-sm text-grid-accent cursor-pointer hover:underline">
              查看错误详情
            </summary>
            <div className="mt-2 p-3 bg-gray-100 rounded-lg overflow-auto max-h-48">
              <p className="text-xs font-mono text-red-600 mb-2">
                {error.name}: {error.message}
              </p>
              {errorInfo?.componentStack && (
                <pre className="text-xs font-mono text-gray-600 whitespace-pre-wrap">
                  {errorInfo.componentStack}
                </pre>
              )}
            </div>
          </details>
        )}

        {/* Actions */}
        <div className="flex items-center justify-center gap-3">
          <button
            onClick={onReset}
            className="px-4 py-2 text-sm font-medium text-white bg-grid-accent hover:bg-grid-accent-hover rounded-lg transition-colors"
          >
            重试
          </button>
          <button
            onClick={() => window.location.reload()}
            className="px-4 py-2 text-sm font-medium text-grid-text-secondary hover:text-grid-text hover:bg-grid-hover rounded-lg transition-colors"
          >
            刷新页面
          </button>
        </div>
      </div>
    </div>
  );
}

// ============================================
// ErrorBoundary Component
// ============================================

export class ErrorBoundary extends Component<ErrorBoundaryProps, ErrorBoundaryState> {
  constructor(props: ErrorBoundaryProps) {
    super(props);
    this.state = {
      hasError: false,
      error: null,
      errorInfo: null,
    };
  }

  static getDerivedStateFromError(error: Error): Partial<ErrorBoundaryState> {
    return { hasError: true, error };
  }

  componentDidCatch(error: Error, errorInfo: ErrorInfo): void {
    this.setState({ errorInfo });

    // Call onError callback
    this.props.onError?.(error, errorInfo);

    // Log to console in development
    if (process.env.NODE_ENV === "development") {
      console.error("[ErrorBoundary] Caught error:", error);
      console.error("[ErrorBoundary] Component stack:", errorInfo.componentStack);
    }
  }

  componentDidUpdate(prevProps: ErrorBoundaryProps): void {
    // Reset error state when resetKey changes
    if (
      this.state.hasError &&
      prevProps.resetKey !== this.props.resetKey
    ) {
      this.resetError();
    }
  }

  resetError = (): void => {
    this.props.onReset?.();
    this.setState({
      hasError: false,
      error: null,
      errorInfo: null,
    });
  };

  render(): ReactNode {
    const { hasError, error, errorInfo } = this.state;
    const { children, fallback, showDetails } = this.props;

    if (hasError && error) {
      // Custom fallback function
      if (typeof fallback === "function") {
        return fallback(error, this.resetError);
      }

      // Custom fallback element
      if (fallback) {
        return fallback;
      }

      // Default fallback
      return (
        <DefaultErrorFallback
          error={error}
          errorInfo={errorInfo}
          onReset={this.resetError}
          showDetails={showDetails}
        />
      );
    }

    return children;
  }
}

// ============================================
// withErrorBoundary HOC
// ============================================

export interface WithErrorBoundaryOptions {
  fallback?: ErrorBoundaryProps["fallback"];
  onError?: ErrorBoundaryProps["onError"];
  showDetails?: boolean;
}

/**
 * HOC to wrap a component with ErrorBoundary
 *
 * @example
 * ```tsx
 * const SafeComponent = withErrorBoundary(MyComponent, {
 *   fallback: <CustomFallback />,
 *   onError: (error) => reportError(error),
 * });
 * ```
 */
export function withErrorBoundary<P extends object>(
  WrappedComponent: React.ComponentType<P>,
  options?: WithErrorBoundaryOptions
): React.FC<P> {
  const WithErrorBoundary: React.FC<P> = (props) => (
    <ErrorBoundary
      fallback={options?.fallback}
      onError={options?.onError}
      showDetails={options?.showDetails}
    >
      <WrappedComponent {...props} />
    </ErrorBoundary>
  );

  WithErrorBoundary.displayName = `WithErrorBoundary(${
    WrappedComponent.displayName || WrappedComponent.name || "Component"
  })`;

  return WithErrorBoundary;
}

// ============================================
// useErrorHandler Hook
// ============================================

/**
 * Hook to programmatically trigger error boundary
 *
 * @example
 * ```tsx
 * function MyComponent() {
 *   const throwError = useErrorHandler();
 *
 *   const handleClick = async () => {
 *     try {
 *       await riskyOperation();
 *     } catch (error) {
 *       throwError(error);
 *     }
 *   };
 * }
 * ```
 */
export function useErrorHandler(): (error: Error) => void {
  const [, setError] = React.useState<Error | null>(null);

  return React.useCallback((error: Error) => {
    setError(() => {
      throw error;
    });
  }, []);
}

export default ErrorBoundary;
