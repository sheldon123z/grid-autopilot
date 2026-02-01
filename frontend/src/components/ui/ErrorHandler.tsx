import React, { useState } from "react";
import {
  AlertCircle,
  WifiOff,
  ServerCrash,
  ShieldAlert,
  Clock,
  RefreshCw,
  XCircle,
  Info,
  CheckCircle2,
} from "lucide-react";
import { motion, AnimatePresence } from "framer-motion";

/**
 * 错误分类系统
 * 提供统一的错误处理和展示
 */

export enum ErrorType {
  NETWORK = "network",
  API = "api",
  VALIDATION = "validation",
  AUTH = "auth",
  TIMEOUT = "timeout",
  UNKNOWN = "unknown",
}

export interface ErrorInfo {
  type: ErrorType;
  message: string;
  details?: string;
  code?: string | number;
  retryable?: boolean;
  timestamp?: number;
}

interface ErrorConfig {
  icon: React.ElementType;
  color: string;
  bgColor: string;
  borderColor: string;
  title: string;
  defaultMessage: string;
  suggestions: string[];
}

/**
 * 错误类型配置
 */
const errorConfigs: Record<ErrorType, ErrorConfig> = {
  [ErrorType.NETWORK]: {
    icon: WifiOff,
    color: "text-yellow-400",
    bgColor: "bg-yellow-500/10",
    borderColor: "border-yellow-500/30",
    title: "网络连接错误",
    defaultMessage: "无法连接到服务器",
    suggestions: [
      "检查您的网络连接",
      "确认网络防火墙设置",
      "尝试刷新页面",
      "稍后再试",
    ],
  },
  [ErrorType.API]: {
    icon: ServerCrash,
    color: "text-red-400",
    bgColor: "bg-red-500/10",
    borderColor: "border-red-500/30",
    title: "服务器错误",
    defaultMessage: "服务器处理请求时出错",
    suggestions: [
      "稍后再试",
      "如果问题持续，请联系支持团队",
      "检查您的请求参数是否正确",
    ],
  },
  [ErrorType.VALIDATION]: {
    icon: AlertCircle,
    color: "text-orange-400",
    bgColor: "bg-orange-500/10",
    borderColor: "border-orange-500/30",
    title: "输入验证错误",
    defaultMessage: "提交的数据不符合要求",
    suggestions: [
      "检查所有必填字段是否已填写",
      "确认输入格式是否正确",
      "查看具体的错误提示信息",
    ],
  },
  [ErrorType.AUTH]: {
    icon: ShieldAlert,
    color: "text-purple-400",
    bgColor: "bg-purple-500/10",
    borderColor: "border-purple-500/30",
    title: "认证错误",
    defaultMessage: "您没有权限执行此操作",
    suggestions: [
      "请先登录",
      "确认您的登录状态",
      "检查您的权限设置",
      "联系管理员获取访问权限",
    ],
  },
  [ErrorType.TIMEOUT]: {
    icon: Clock,
    color: "text-yellow-400",
    bgColor: "bg-yellow-500/10",
    borderColor: "border-yellow-500/30",
    title: "请求超时",
    defaultMessage: "服务器响应时间过长",
    suggestions: [
      "检查网络连接速度",
      "稍后再试",
      "如果是大量数据操作，请耐心等待",
    ],
  },
  [ErrorType.UNKNOWN]: {
    icon: XCircle,
    color: "text-red-400",
    bgColor: "bg-red-500/10",
    borderColor: "border-red-500/30",
    title: "未知错误",
    defaultMessage: "发生了一个未预期的错误",
    suggestions: [
      "刷新页面重试",
      "清除浏览器缓存",
      "联系技术支持",
    ],
  },
};

interface ErrorDisplayProps {
  error: ErrorInfo;
  onRetry?: () => void;
  onDismiss?: () => void;
  showDetails?: boolean;
  showSuggestions?: boolean;
  className?: string;
}

/**
 * 错误展示组件
 */
export function ErrorDisplay({
  error,
  onRetry,
  onDismiss,
  showDetails = true,
  showSuggestions = true,
  className = "",
}: ErrorDisplayProps) {
  const [isExpanded, setIsExpanded] = useState(false);
  const config = errorConfigs[error.type] || errorConfigs[ErrorType.UNKNOWN];
  const Icon = config.icon;

  return (
    <motion.div
      initial={{ opacity: 0, y: -10 }}
      animate={{ opacity: 1, y: 0 }}
      exit={{ opacity: 0, scale: 0.95 }}
      className={`
        ${config.bgColor} ${config.borderColor}
        border rounded-xl p-4
        ${className}
      `}
    >
      <div className="flex gap-3">
        {/* Error icon */}
        <div className={`${config.color} flex-shrink-0 mt-0.5`}>
          <Icon className="w-5 h-5" />
        </div>

        {/* Error content */}
        <div className="flex-1 min-w-0">
          {/* Title and message */}
          <div className="flex items-start justify-between gap-2 mb-2">
            <div>
              <h4 className={`text-sm font-semibold ${config.color}`}>
                {config.title}
              </h4>
              <p className="text-sm text-grid-text mt-1">
                {error.message || config.defaultMessage}
              </p>
            </div>
            {onDismiss && (
              <button
                onClick={onDismiss}
                className="text-grid-muted hover:text-grid-text transition-colors"
              >
                <XCircle className="w-4 h-4" />
              </button>
            )}
          </div>

          {/* Error code and details */}
          {showDetails && (error.code || error.details) && (
            <div className="space-y-1 mb-3">
              {error.code && (
                <div className="text-xs text-grid-muted font-mono">
                  错误代码: {error.code}
                </div>
              )}
              {error.details && (
                <button
                  onClick={() => setIsExpanded(!isExpanded)}
                  className="text-xs text-cyan-400 hover:text-cyan-300 transition-colors"
                >
                  {isExpanded ? "隐藏" : "显示"}详细信息
                </button>
              )}
              <AnimatePresence>
                {isExpanded && error.details && (
                  <motion.div
                    initial={{ height: 0, opacity: 0 }}
                    animate={{ height: "auto", opacity: 1 }}
                    exit={{ height: 0, opacity: 0 }}
                    className="text-xs text-grid-muted bg-grid-bg/50 rounded p-2 mt-2 overflow-hidden"
                  >
                    {error.details}
                  </motion.div>
                )}
              </AnimatePresence>
            </div>
          )}

          {/* Suggestions */}
          {showSuggestions && config.suggestions.length > 0 && (
            <div className="mb-3">
              <div className="text-xs text-grid-muted mb-2 flex items-center gap-1">
                <Info className="w-3 h-3" />
                <span>建议的解决方案:</span>
              </div>
              <ul className="space-y-1">
                {config.suggestions.map((suggestion, index) => (
                  <li
                    key={index}
                    className="text-xs text-grid-text flex items-start gap-2"
                  >
                    <span className="text-cyan-400 mt-0.5">•</span>
                    <span>{suggestion}</span>
                  </li>
                ))}
              </ul>
            </div>
          )}

          {/* Actions */}
          {(onRetry || error.retryable) && (
            <div className="flex gap-2">
              {onRetry && (
                <button
                  onClick={onRetry}
                  className="
                    px-3 py-1.5 rounded-lg text-xs font-medium
                    bg-cyan-500/20 border border-cyan-500/30 text-cyan-400
                    hover:bg-cyan-500/30 hover:border-cyan-500/50
                    transition-all duration-200
                    flex items-center gap-1.5
                  "
                >
                  <RefreshCw className="w-3 h-3" />
                  <span>重试</span>
                </button>
              )}
            </div>
          )}

          {/* Timestamp */}
          {error.timestamp && (
            <div className="text-xs text-grid-muted/60 mt-2">
              {new Date(error.timestamp).toLocaleTimeString()}
            </div>
          )}
        </div>
      </div>
    </motion.div>
  );
}

/**
 * 内联错误提示
 * 用于表单字段等小型错误提示
 */
interface InlineErrorProps {
  message: string;
  className?: string;
}

export function InlineError({ message, className = "" }: InlineErrorProps) {
  return (
    <motion.div
      initial={{ opacity: 0, height: 0 }}
      animate={{ opacity: 1, height: "auto" }}
      exit={{ opacity: 0, height: 0 }}
      className={`flex items-center gap-2 text-red-400 text-xs mt-1 ${className}`}
    >
      <AlertCircle className="w-3 h-3 flex-shrink-0" />
      <span>{message}</span>
    </motion.div>
  );
}

/**
 * Toast错误通知
 */
interface ErrorToastProps {
  error: ErrorInfo;
  onClose: () => void;
  duration?: number;
  position?: "top" | "bottom";
}

export function ErrorToast({
  error,
  onClose,
  duration = 5000,
  position = "top",
}: ErrorToastProps) {
  const config = errorConfigs[error.type] || errorConfigs[ErrorType.UNKNOWN];
  const Icon = config.icon;

  React.useEffect(() => {
    if (duration > 0) {
      const timer = setTimeout(onClose, duration);
      return () => clearTimeout(timer);
    }
  }, [duration, onClose]);

  return (
    <motion.div
      initial={{ opacity: 0, x: 300 }}
      animate={{ opacity: 1, x: 0 }}
      exit={{ opacity: 0, x: 300 }}
      className={`
        fixed right-4 z-50 w-96 max-w-[calc(100vw-2rem)]
        ${position === "top" ? "top-4" : "bottom-4"}
      `}
    >
      <div
        className={`
          ${config.bgColor} ${config.borderColor}
          border rounded-xl p-4 shadow-xl
          backdrop-blur-sm
        `}
      >
        <div className="flex gap-3">
          <div className={`${config.color} flex-shrink-0`}>
            <Icon className="w-5 h-5" />
          </div>
          <div className="flex-1 min-w-0">
            <h4 className={`text-sm font-semibold ${config.color}`}>
              {config.title}
            </h4>
            <p className="text-sm text-grid-text mt-1 line-clamp-2">
              {error.message || config.defaultMessage}
            </p>
          </div>
          <button
            onClick={onClose}
            className="text-grid-muted hover:text-grid-text transition-colors flex-shrink-0"
          >
            <XCircle className="w-4 h-4" />
          </button>
        </div>
      </div>
    </motion.div>
  );
}

/**
 * 错误边界后备UI
 */
interface ErrorBoundaryFallbackProps {
  error: Error;
  resetError: () => void;
}

export function ErrorBoundaryFallback({
  error,
  resetError,
}: ErrorBoundaryFallbackProps) {
  return (
    <div className="min-h-[400px] flex items-center justify-center p-8">
      <div className="max-w-md w-full">
        <ErrorDisplay
          error={{
            type: ErrorType.UNKNOWN,
            message: "应用程序遇到意外错误",
            details: error.message,
            retryable: true,
          }}
          onRetry={resetError}
          showSuggestions={true}
        />
      </div>
    </div>
  );
}

/**
 * 成功消息组件
 */
interface SuccessMessageProps {
  message: string;
  onDismiss?: () => void;
  className?: string;
}

export function SuccessMessage({
  message,
  onDismiss,
  className = "",
}: SuccessMessageProps) {
  return (
    <motion.div
      initial={{ opacity: 0, y: -10 }}
      animate={{ opacity: 1, y: 0 }}
      exit={{ opacity: 0, scale: 0.95 }}
      className={`
        bg-green-500/10 border border-green-500/30
        rounded-xl p-4 flex items-center gap-3
        ${className}
      `}
    >
      <CheckCircle2 className="w-5 h-5 text-green-400 flex-shrink-0" />
      <span className="text-sm text-grid-text flex-1">{message}</span>
      {onDismiss && (
        <button
          onClick={onDismiss}
          className="text-grid-muted hover:text-grid-text transition-colors"
        >
          <XCircle className="w-4 h-4" />
        </button>
      )}
    </motion.div>
  );
}

/**
 * 工具函数：从HTTP错误创建ErrorInfo
 */
export function createErrorFromResponse(
  response: Response,
  message?: string
): ErrorInfo {
  const status = response.status;

  if (status === 401 || status === 403) {
    return {
      type: ErrorType.AUTH,
      message: message || "认证失败，请重新登录",
      code: status,
      retryable: false,
      timestamp: Date.now(),
    };
  }

  if (status === 400) {
    return {
      type: ErrorType.VALIDATION,
      message: message || "请求参数不正确",
      code: status,
      retryable: false,
      timestamp: Date.now(),
    };
  }

  if (status >= 500) {
    return {
      type: ErrorType.API,
      message: message || "服务器错误，请稍后重试",
      code: status,
      retryable: true,
      timestamp: Date.now(),
    };
  }

  return {
    type: ErrorType.UNKNOWN,
    message: message || "请求失败",
    code: status,
    retryable: true,
    timestamp: Date.now(),
  };
}

/**
 * 工具函数：从Error对象创建ErrorInfo
 */
export function createErrorFromException(error: Error): ErrorInfo {
  // 网络错误
  if (
    error.message.includes("fetch") ||
    error.message.includes("network") ||
    error.message.includes("NetworkError")
  ) {
    return {
      type: ErrorType.NETWORK,
      message: "网络连接失败",
      details: error.message,
      retryable: true,
      timestamp: Date.now(),
    };
  }

  // 超时错误
  if (error.message.includes("timeout") || error.message.includes("timed out")) {
    return {
      type: ErrorType.TIMEOUT,
      message: "请求超时",
      details: error.message,
      retryable: true,
      timestamp: Date.now(),
    };
  }

  return {
    type: ErrorType.UNKNOWN,
    message: error.message || "发生未知错误",
    details: error.stack,
    retryable: true,
    timestamp: Date.now(),
  };
}
