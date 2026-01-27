/**
 * ErrorBoundary and ErrorFallbackPage Tests
 */

import { describe, it, expect, vi, beforeEach, afterEach } from 'vitest';
import { render, screen, fireEvent } from '@testing-library/react';
import { BrowserRouter } from 'react-router-dom';
import { ErrorBoundary } from '../../components/ui/ErrorBoundary';
import { ErrorFallbackPage } from '../../components/ui/ErrorFallbackPage';

// ============================================
// Test Utilities
// ============================================

// Component that throws an error
function ThrowingComponent({ shouldThrow = true }: { shouldThrow?: boolean }) {
  if (shouldThrow) {
    throw new Error('Test error message');
  }
  return <div data-testid="child-component">Child rendered successfully</div>;
}

// Wrapper for components that need Router
function RouterWrapper({ children }: { children: React.ReactNode }) {
  return <BrowserRouter>{children}</BrowserRouter>;
}

// ============================================
// ErrorBoundary Tests
// ============================================

describe('ErrorBoundary', () => {
  // Suppress console.error for expected errors during tests
  const originalError = console.error;

  beforeEach(() => {
    console.error = vi.fn();
  });

  afterEach(() => {
    console.error = originalError;
  });

  it('renders children when no error occurs', () => {
    render(
      <ErrorBoundary>
        <ThrowingComponent shouldThrow={false} />
      </ErrorBoundary>
    );

    expect(screen.getByTestId('child-component')).toBeInTheDocument();
  });

  it('renders fallback UI when error occurs', () => {
    render(
      <ErrorBoundary>
        <ThrowingComponent />
      </ErrorBoundary>
    );

    expect(screen.getByText('页面加载出错')).toBeInTheDocument();
  });

  it('calls onError callback when error occurs', () => {
    const onError = vi.fn();

    render(
      <ErrorBoundary onError={onError}>
        <ThrowingComponent />
      </ErrorBoundary>
    );

    expect(onError).toHaveBeenCalledTimes(1);
    expect(onError).toHaveBeenCalledWith(
      expect.any(Error),
      expect.objectContaining({
        componentStack: expect.any(String),
      })
    );
  });

  it('renders custom fallback component', () => {
    render(
      <ErrorBoundary fallback={<div data-testid="custom-fallback">Custom Error UI</div>}>
        <ThrowingComponent />
      </ErrorBoundary>
    );

    expect(screen.getByTestId('custom-fallback')).toBeInTheDocument();
    expect(screen.getByText('Custom Error UI')).toBeInTheDocument();
  });

  it('renders functional fallback with error info', () => {
    render(
      <ErrorBoundary
        fallback={(error) => (
          <div data-testid="functional-fallback">Error: {error.message}</div>
        )}
      >
        <ThrowingComponent />
      </ErrorBoundary>
    );

    expect(screen.getByTestId('functional-fallback')).toBeInTheDocument();
    expect(screen.getByText('Error: Test error message')).toBeInTheDocument();
  });

  it('allows resetting error state', () => {
    let shouldThrow = true;

    const TestComponent = () => {
      if (shouldThrow) {
        throw new Error('Test error');
      }
      return <div data-testid="success">Success</div>;
    };

    const { rerender } = render(
      <ErrorBoundary>
        <TestComponent />
      </ErrorBoundary>
    );

    expect(screen.getByText('页面加载出错')).toBeInTheDocument();

    // Disable throwing and click retry
    shouldThrow = false;
    fireEvent.click(screen.getByText('重试'));

    // After reset, component should try to render again
    rerender(
      <ErrorBoundary>
        <TestComponent />
      </ErrorBoundary>
    );
  });

  it('logs errors to console when logErrors is true', () => {
    render(
      <ErrorBoundary logErrors>
        <ThrowingComponent />
      </ErrorBoundary>
    );

    expect(console.error).toHaveBeenCalled();
  });

  it('does not log errors when logErrors is false', () => {
    render(
      <ErrorBoundary logErrors={false}>
        <ThrowingComponent />
      </ErrorBoundary>
    );

    // Only the React error should be logged, not our custom log
    expect(console.error).toHaveBeenCalledTimes(2); // React logs 2 errors
  });
});

// ============================================
// ErrorFallbackPage Tests
// ============================================

describe('ErrorFallbackPage', () => {
  it('renders error page with default content', () => {
    render(
      <RouterWrapper>
        <ErrorFallbackPage />
      </RouterWrapper>
    );

    expect(screen.getByText('页面加载失败')).toBeInTheDocument();
    expect(screen.getByText('重试')).toBeInTheDocument();
    expect(screen.getByText('返回首页')).toBeInTheDocument();
  });

  it('calls onReset when retry button is clicked', () => {
    const onReset = vi.fn();

    render(
      <RouterWrapper>
        <ErrorFallbackPage onReset={onReset} />
      </RouterWrapper>
    );

    fireEvent.click(screen.getByText('重试'));
    expect(onReset).toHaveBeenCalledTimes(1);
  });

  it('displays error details in development mode', () => {
    const testError = new Error('Test development error');
    testError.stack = 'Error stack trace';

    // Mock DEV environment
    const originalDev = import.meta.env.DEV;
    (import.meta.env as any).DEV = true;

    render(
      <RouterWrapper>
        <ErrorFallbackPage error={testError} />
      </RouterWrapper>
    );

    // Error details should be in a details element
    const details = screen.getByText('错误详情（开发环境）');
    expect(details).toBeInTheDocument();

    // Restore
    (import.meta.env as any).DEV = originalDev;
  });

  it('displays error message from error object', () => {
    const testError = new Error('Specific error message');

    // Mock DEV environment
    const originalDev = import.meta.env.DEV;
    (import.meta.env as any).DEV = true;

    render(
      <RouterWrapper>
        <ErrorFallbackPage error={testError} />
      </RouterWrapper>
    );

    expect(screen.getByText('Specific error message')).toBeInTheDocument();

    // Restore
    (import.meta.env as any).DEV = originalDev;
  });

  it('has accessible role="alert" attribute', () => {
    render(
      <ErrorBoundary>
        <ThrowingComponent />
      </ErrorBoundary>
    );

    // Default fallback should have role="alert"
    expect(screen.getByRole('alert')).toBeInTheDocument();
  });
});

// ============================================
// Integration Tests
// ============================================

describe('ErrorBoundary with ErrorFallbackPage', () => {
  const originalError = console.error;

  beforeEach(() => {
    console.error = vi.fn();
  });

  afterEach(() => {
    console.error = originalError;
  });

  it('integrates correctly as route-level error boundary', () => {
    render(
      <RouterWrapper>
        <ErrorBoundary
          fallback={(error, errorInfo, reset) => (
            <ErrorFallbackPage error={error} errorInfo={errorInfo} onReset={reset} />
          )}
        >
          <ThrowingComponent />
        </ErrorBoundary>
      </RouterWrapper>
    );

    expect(screen.getByText('页面加载失败')).toBeInTheDocument();
    expect(screen.getByText('重试')).toBeInTheDocument();
    expect(screen.getByText('返回上页')).toBeInTheDocument();
    expect(screen.getByText('返回首页')).toBeInTheDocument();
  });
});
