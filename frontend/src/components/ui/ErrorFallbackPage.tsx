/**
 * ErrorFallbackPage Component
 *
 * Full-page error fallback for route-level error boundaries.
 * Provides user-friendly error display with retry and navigation options.
 */

import { useNavigate } from 'react-router-dom';
import { ErrorInfo } from 'react';

// ============================================
// Types
// ============================================

export interface ErrorFallbackPageProps {
  /** The error that occurred */
  error?: Error;
  /** Error info from React error boundary */
  errorInfo?: ErrorInfo;
  /** Callback to reset the error state */
  onReset?: () => void;
}

// ============================================
// Component
// ============================================

export function ErrorFallbackPage({
  error,
  errorInfo,
  onReset,
}: ErrorFallbackPageProps) {
  const navigate = useNavigate();
  const isDev = import.meta.env.DEV;

  const handleRetry = () => {
    if (onReset) {
      onReset();
    } else {
      window.location.reload();
    }
  };

  const handleGoHome = () => {
    navigate('/');
    // Also trigger reset if available
    onReset?.();
  };

  const handleGoBack = () => {
    navigate(-1);
    onReset?.();
  };

  return (
    <div className="flex flex-col items-center justify-center min-h-[60vh] p-8">
      <div className="max-w-lg w-full text-center">
        {/* Error Icon */}
        <div className="flex items-center justify-center w-20 h-20 mx-auto mb-6 bg-red-100 dark:bg-red-900/30 rounded-full">
          <svg
            className="w-10 h-10 text-red-600 dark:text-red-400"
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
        <h1 className="text-2xl font-bold text-grid-text mb-3">
          页面加载失败
        </h1>

        {/* Error Description */}
        <p className="text-grid-muted mb-6">
          抱歉，页面遇到了一些问题无法正常显示。您可以尝试刷新页面或返回首页。
        </p>

        {/* Error Details (Development Only) */}
        {isDev && error && (
          <details className="mb-6 p-4 bg-grid-panel border border-grid-border rounded-lg text-left">
            <summary className="cursor-pointer text-sm font-medium text-grid-text mb-2">
              错误详情（开发环境）
            </summary>
            <div className="mt-3 space-y-2 text-xs text-grid-muted">
              <div>
                <span className="font-semibold text-red-500">错误类型:</span>{' '}
                {error.name}
              </div>
              <div>
                <span className="font-semibold text-red-500">错误信息:</span>{' '}
                {error.message}
              </div>
              {error.stack && (
                <div>
                  <span className="font-semibold text-red-500">堆栈跟踪:</span>
                  <pre className="mt-1 p-2 bg-grid-bg rounded text-xs overflow-auto max-h-32 whitespace-pre-wrap">
                    {error.stack}
                  </pre>
                </div>
              )}
              {errorInfo?.componentStack && (
                <div>
                  <span className="font-semibold text-red-500">组件堆栈:</span>
                  <pre className="mt-1 p-2 bg-grid-bg rounded text-xs overflow-auto max-h-32 whitespace-pre-wrap">
                    {errorInfo.componentStack}
                  </pre>
                </div>
              )}
            </div>
          </details>
        )}

        {/* Action Buttons */}
        <div className="flex gap-3 justify-center">
          <button
            onClick={handleRetry}
            className="px-5 py-2.5 bg-grid-accent hover:bg-grid-accent/90 text-white rounded-lg font-medium transition-colors"
          >
            重试
          </button>
          <button
            onClick={handleGoBack}
            className="px-5 py-2.5 bg-grid-panel hover:bg-grid-border text-grid-text rounded-lg font-medium transition-colors border border-grid-border"
          >
            返回上页
          </button>
          <button
            onClick={handleGoHome}
            className="px-5 py-2.5 bg-grid-panel hover:bg-grid-border text-grid-text rounded-lg font-medium transition-colors border border-grid-border"
          >
            返回首页
          </button>
        </div>
      </div>
    </div>
  );
}

export default ErrorFallbackPage;
