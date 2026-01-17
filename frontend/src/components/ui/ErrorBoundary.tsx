/**
 * ErrorBoundary Component
 *
 * React error boundary for catching and handling errors in component tree.
 * Provides fallback UI and error reporting capabilities.
 */

import React, { Component, ErrorInfo, ReactNode } from 'react';
import { ApiError } from '../../core/http/types';

// ============================================
// Types
// ============================================

export interface ErrorBoundaryProps {
  /** Child components to wrap */
  children: ReactNode;

  /** Custom fallback UI when error occurs */
  fallback?: ReactNode | ((error: Error, errorInfo: ErrorInfo, reset: () => void) => ReactNode);

  /** Callback when error is caught */
  onError?: (error: Error, errorInfo: ErrorInfo) => void;

  /** Whether to log errors to console (default: true) */
  logErrors?: boolean;

  /** Custom error message */
  errorMessage?: string;

  /** Whether to show error details in fallback UI (default: development only) */
  showDetails?: boolean;

  /** Custom CSS class for fallback container */
  className?: string;
}

interface ErrorBoundaryState {
  hasError: boolean;
  error: Error | null;
  errorInfo: ErrorInfo | null;
}

// ============================================
// Component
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
    return {
      hasError: true,
      error,
    };
  }

  componentDidCatch(error: Error, errorInfo: ErrorInfo): void {
    const { onError, logErrors = true } = this.props;

    // Log error to console if enabled
    if (logErrors) {
      console.error('ErrorBoundary caught an error:', error);
      console.error('Error details:', errorInfo);
    }

    // Store error info in state
    this.setState({ errorInfo });

    // Call custom error handler
    onError?.(error, errorInfo);
  }

  resetError = (): void => {
    this.setState({
      hasError: false,
      error: null,
      errorInfo: null,
    });
  };

  render(): ReactNode {
    const { children, fallback, errorMessage, showDetails, className } = this.props;
    const { hasError, error, errorInfo } = this.state;

    if (hasError && error) {
      // Use custom fallback if provided
      if (fallback) {
        return typeof fallback === 'function'
          ? fallback(error, errorInfo!, this.resetError)
          : fallback;
      }

      // Default fallback UI
      return (
        <DefaultErrorFallback
          error={error}
          errorInfo={errorInfo}
          errorMessage={errorMessage}
          showDetails={showDetails}
          className={className}
          onReset={this.resetError}
        />
      );
    }

    return children;
  }
}

// ============================================
// Default Fallback UI
// ============================================

interface DefaultErrorFallbackProps {
  error: Error;
  errorInfo: ErrorInfo | null;
  errorMessage?: string;
  showDetails?: boolean;
  className?: string;
  onReset: () => void;
}

function DefaultErrorFallback({
  error,
  errorInfo,
  errorMessage,
  showDetails = import.meta.env.DEV,
  className = '',
  onReset,
}: DefaultErrorFallbackProps) {
  // Check if it's an API error
  const isApiError = error instanceof ApiError;

  return (
    <div
      className={`flex flex-col items-center justify-center min-h-[400px] p-8 ${className}`}
      role="alert"
    >
      <div className="max-w-2xl w-full bg-red-50 dark:bg-red-900/20 border border-red-200 dark:border-red-800 rounded-lg p-6">
        {/* Error Icon */}
        <div className="flex items-center justify-center w-16 h-16 mx-auto mb-4 bg-red-100 dark:bg-red-900/40 rounded-full">
          <svg
            className="w-8 h-8 text-red-600 dark:text-red-400"
            fill="none"
            stroke="currentColor"
            viewBox="0 0 24 24"
          >
            <path
              strokeLinecap="round"
              strokeLinejoin="round"
              strokeWidth={2}
              d="M12 9v2m0 4h.01m-6.938 4h13.856c1.54 0 2.502-1.667 1.732-3L13.732 4c-.77-1.333-2.694-1.333-3.464 0L3.34 16c-.77 1.333.192 3 1.732 3z"
            />
          </svg>
        </div>

        {/* Error Title */}
        <h2 className="text-xl font-semibold text-red-900 dark:text-red-100 text-center mb-2">
          {isApiError ? '网络请求错误' : '页面加载出错'}
        </h2>

        {/* Error Message */}
        <p className="text-red-700 dark:text-red-300 text-center mb-4">
          {errorMessage ||
            (isApiError
              ? `请求失败: ${error.message}`
              : '抱歉，页面遇到了一些问题。请尝试刷新页面或联系技术支持。')}
        </p>

        {/* Error Details (Development Only) */}
        {showDetails && (
          <details className="mt-4 p-4 bg-white dark:bg-gray-800 rounded border border-red-200 dark:border-red-700">
            <summary className="cursor-pointer text-sm font-medium text-red-900 dark:text-red-100 mb-2">
              错误详情（开发环境）
            </summary>

            <div className="mt-2 space-y-2 text-xs text-gray-700 dark:text-gray-300">
              {/* Error Name and Message */}
              <div>
                <strong className="text-red-600 dark:text-red-400">错误类型:</strong>{' '}
                {error.name}
              </div>
              <div>
                <strong className="text-red-600 dark:text-red-400">错误信息:</strong>{' '}
                {error.message}
              </div>

              {/* API Error Details */}
              {isApiError && (
                <>
                  <div>
                    <strong className="text-red-600 dark:text-red-400">HTTP状态码:</strong>{' '}
                    {error.status}
                  </div>
                  {error.statusText && (
                    <div>
                      <strong className="text-red-600 dark:text-red-400">状态文本:</strong>{' '}
                      {error.statusText}
                    </div>
                  )}
                </>
              )}

              {/* Stack Trace */}
              {error.stack && (
                <div>
                  <strong className="text-red-600 dark:text-red-400">堆栈跟踪:</strong>
                  <pre className="mt-1 p-2 bg-gray-100 dark:bg-gray-900 rounded text-xs overflow-auto max-h-40">
                    {error.stack}
                  </pre>
                </div>
              )}

              {/* Component Stack */}
              {errorInfo?.componentStack && (
                <div>
                  <strong className="text-red-600 dark:text-red-400">组件堆栈:</strong>
                  <pre className="mt-1 p-2 bg-gray-100 dark:bg-gray-900 rounded text-xs overflow-auto max-h-40">
                    {errorInfo.componentStack}
                  </pre>
                </div>
              )}
            </div>
          </details>
        )}

        {/* Action Buttons */}
        <div className="flex gap-3 justify-center mt-6">
          <button
            onClick={onReset}
            className="px-4 py-2 bg-red-600 hover:bg-red-700 text-white rounded-lg font-medium transition-colors"
          >
            重试
          </button>
          <button
            onClick={() => window.location.reload()}
            className="px-4 py-2 bg-gray-200 hover:bg-gray-300 dark:bg-gray-700 dark:hover:bg-gray-600 text-gray-900 dark:text-gray-100 rounded-lg font-medium transition-colors"
          >
            刷新页面
          </button>
        </div>
      </div>
    </div>
  );
}

// ============================================
// Utility Function
// ============================================

/**
 * HOC to wrap component with error boundary
 */
export function withErrorBoundary<P extends object>(
  Component: React.ComponentType<P>,
  errorBoundaryProps?: Omit<ErrorBoundaryProps, 'children'>
): React.FC<P> {
  const WrappedComponent: React.FC<P> = (props) => (
    <ErrorBoundary {...errorBoundaryProps}>
      <Component {...props} />
    </ErrorBoundary>
  );

  WrappedComponent.displayName = `withErrorBoundary(${
    Component.displayName || Component.name || 'Component'
  })`;

  return WrappedComponent;
}

// ============================================
// Exports
// ============================================

export default ErrorBoundary;
