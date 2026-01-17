import { useState, useCallback, useRef } from "react";
import { ErrorType, type ErrorInfo } from "../components/ui/ErrorHandler";

/**
 * 智能重试Hook
 * 提供指数退避、条件重试和自动恢复功能
 */

interface RetryConfig {
  maxAttempts?: number;
  initialDelay?: number;
  maxDelay?: number;
  backoffMultiplier?: number;
  shouldRetry?: (error: ErrorInfo, attempt: number) => boolean;
  onRetryAttempt?: (attempt: number, nextDelay: number) => void;
  onMaxAttemptsReached?: () => void;
}

interface RetryState {
  isRetrying: boolean;
  attemptCount: number;
  nextRetryDelay: number;
  error: ErrorInfo | null;
}

const DEFAULT_CONFIG: Required<RetryConfig> = {
  maxAttempts: 3,
  initialDelay: 1000,
  maxDelay: 30000,
  backoffMultiplier: 2,
  shouldRetry: (error: ErrorInfo) => error.retryable !== false,
  onRetryAttempt: () => {},
  onMaxAttemptsReached: () => {},
};

/**
 * 指数退避计算
 */
function calculateBackoffDelay(
  attempt: number,
  initialDelay: number,
  maxDelay: number,
  multiplier: number
): number {
  const delay = initialDelay * Math.pow(multiplier, attempt - 1);
  const jitter = Math.random() * 0.3 * delay; // 添加抖动避免雷鸣群
  return Math.min(delay + jitter, maxDelay);
}

/**
 * 默认重试条件判断
 */
function shouldRetryByDefault(error: ErrorInfo, attempt: number): boolean {
  // 超过最大尝试次数
  if (attempt >= DEFAULT_CONFIG.maxAttempts) {
    return false;
  }

  // 不可重试的错误类型
  const nonRetryableTypes = [ErrorType.VALIDATION, ErrorType.AUTH];
  if (nonRetryableTypes.includes(error.type)) {
    return false;
  }

  // 显式标记为不可重试
  if (error.retryable === false) {
    return false;
  }

  return true;
}

export function useSmartRetry<T>(
  asyncFn: () => Promise<T>,
  config: RetryConfig = {}
) {
  const fullConfig = { ...DEFAULT_CONFIG, ...config };

  const [state, setState] = useState<RetryState>({
    isRetrying: false,
    attemptCount: 0,
    nextRetryDelay: fullConfig.initialDelay,
    error: null,
  });

  const timeoutRef = useRef<NodeJS.Timeout>();
  const abortControllerRef = useRef<AbortController>();

  /**
   * 清理资源
   */
  const cleanup = useCallback(() => {
    if (timeoutRef.current) {
      clearTimeout(timeoutRef.current);
      timeoutRef.current = undefined;
    }
    if (abortControllerRef.current) {
      abortControllerRef.current.abort();
      abortControllerRef.current = undefined;
    }
  }, []);

  /**
   * 执行重试
   */
  const executeWithRetry = useCallback(
    async (currentAttempt: number = 1): Promise<T> => {
      try {
        // 创建新的 AbortController
        abortControllerRef.current = new AbortController();

        // 执行异步函数
        const result = await asyncFn();

        // 成功：重置状态
        setState({
          isRetrying: false,
          attemptCount: 0,
          nextRetryDelay: fullConfig.initialDelay,
          error: null,
        });

        return result;
      } catch (error) {
        const errorInfo: ErrorInfo = {
          type: ErrorType.UNKNOWN,
          message: error instanceof Error ? error.message : String(error),
          retryable: true,
          timestamp: Date.now(),
        };

        // 判断是否应该重试
        const shouldRetry =
          fullConfig.shouldRetry(errorInfo, currentAttempt) &&
          shouldRetryByDefault(errorInfo, currentAttempt);

        if (!shouldRetry) {
          // 不重试：设置错误状态
          setState({
            isRetrying: false,
            attemptCount: currentAttempt,
            nextRetryDelay: 0,
            error: errorInfo,
          });

          if (currentAttempt >= fullConfig.maxAttempts) {
            fullConfig.onMaxAttemptsReached();
          }

          throw error;
        }

        // 计算下次重试延迟
        const nextDelay = calculateBackoffDelay(
          currentAttempt,
          fullConfig.initialDelay,
          fullConfig.maxDelay,
          fullConfig.backoffMultiplier
        );

        // 更新状态
        setState({
          isRetrying: true,
          attemptCount: currentAttempt,
          nextRetryDelay: nextDelay,
          error: errorInfo,
        });

        // 通知重试尝试
        fullConfig.onRetryAttempt(currentAttempt, nextDelay);

        // 等待后重试
        await new Promise((resolve) => {
          timeoutRef.current = setTimeout(resolve, nextDelay);
        });

        // 递归重试
        return executeWithRetry(currentAttempt + 1);
      }
    },
    [asyncFn, fullConfig]
  );

  /**
   * 手动触发重试
   */
  const retry = useCallback(async (): Promise<T> => {
    cleanup();
    setState({
      isRetrying: true,
      attemptCount: 0,
      nextRetryDelay: fullConfig.initialDelay,
      error: null,
    });
    return executeWithRetry(1);
  }, [executeWithRetry, cleanup, fullConfig.initialDelay]);

  /**
   * 取消重试
   */
  const cancel = useCallback(() => {
    cleanup();
    setState((prev) => ({
      ...prev,
      isRetrying: false,
    }));
  }, [cleanup]);

  /**
   * 重置状态
   */
  const reset = useCallback(() => {
    cleanup();
    setState({
      isRetrying: false,
      attemptCount: 0,
      nextRetryDelay: fullConfig.initialDelay,
      error: null,
    });
  }, [cleanup, fullConfig.initialDelay]);

  return {
    execute: executeWithRetry,
    retry,
    cancel,
    reset,
    state,
  };
}

/**
 * 简化版重试Hook
 * 用于快速集成
 */
export function useRetry<T>(
  asyncFn: () => Promise<T>,
  maxAttempts: number = 3
) {
  return useSmartRetry(asyncFn, { maxAttempts });
}

/**
 * 带条件的重试Hook
 */
export function useConditionalRetry<T>(
  asyncFn: () => Promise<T>,
  condition: (error: ErrorInfo) => boolean
) {
  return useSmartRetry(asyncFn, {
    shouldRetry: (error) => condition(error),
  });
}

/**
 * 网络请求重试Hook
 * 专门用于API调用
 */
export function useApiRetry<T>(apiCall: () => Promise<T>) {
  return useSmartRetry(apiCall, {
    maxAttempts: 3,
    initialDelay: 1000,
    backoffMultiplier: 2,
    shouldRetry: (error) => {
      // 只重试网络错误、超时和5xx错误
      return [ErrorType.NETWORK, ErrorType.TIMEOUT, ErrorType.API].includes(
        error.type
      );
    },
  });
}

/**
 * 轮询重试Hook
 * 用于等待某个条件满足
 */
export function usePollingRetry<T>(
  asyncFn: () => Promise<T>,
  config: {
    interval?: number;
    maxAttempts?: number;
    condition?: (result: T) => boolean;
  } = {}
) {
  const { interval = 3000, maxAttempts = 10, condition } = config;

  return useSmartRetry(
    async () => {
      const result = await asyncFn();
      if (condition && !condition(result)) {
        throw new Error("Condition not met");
      }
      return result;
    },
    {
      maxAttempts,
      initialDelay: interval,
      backoffMultiplier: 1, // 固定间隔
      shouldRetry: () => true,
    }
  );
}

/**
 * 导出类型
 */
export type { RetryConfig, RetryState };
