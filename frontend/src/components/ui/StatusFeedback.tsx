import React, { useEffect, useState } from "react";
import { motion, AnimatePresence } from "framer-motion";
import {
  CheckCircle2,
  XCircle,
  AlertCircle,
  Info,
  Loader2,
  X,
} from "lucide-react";

/**
 * 操作状态反馈组件
 * 用于显示操作的实时状态和结果
 */

export type FeedbackStatus = "idle" | "loading" | "success" | "error" | "warning" | "info";

interface StatusFeedbackProps {
  status: FeedbackStatus;
  message: string;
  description?: string;
  duration?: number;
  showIcon?: boolean;
  showClose?: boolean;
  onClose?: () => void;
  className?: string;
}

type StatusConfig = {
  icon: React.ComponentType<{ className?: string }> | null;
  color: string;
  bgColor: string;
  borderColor: string;
  iconClass?: string;
};

const statusConfig: Record<FeedbackStatus, StatusConfig> = {
  idle: {
    icon: null,
    color: "text-grid-muted",
    bgColor: "bg-grid-surface",
    borderColor: "border-grid-border",
  },
  loading: {
    icon: Loader2,
    color: "text-cyan-400",
    bgColor: "bg-cyan-500/10",
    borderColor: "border-cyan-500/30",
    iconClass: "animate-spin",
  },
  success: {
    icon: CheckCircle2,
    color: "text-green-400",
    bgColor: "bg-green-500/10",
    borderColor: "border-green-500/30",
  },
  error: {
    icon: XCircle,
    color: "text-red-400",
    bgColor: "bg-red-500/10",
    borderColor: "border-red-500/30",
  },
  warning: {
    icon: AlertCircle,
    color: "text-yellow-400",
    bgColor: "bg-yellow-500/10",
    borderColor: "border-yellow-500/30",
  },
  info: {
    icon: Info,
    color: "text-blue-400",
    bgColor: "bg-blue-500/10",
    borderColor: "border-blue-500/30",
  },
};

/**
 * 状态反馈卡片
 */
export function StatusFeedback({
  status,
  message,
  description,
  duration,
  showIcon = true,
  showClose = false,
  onClose,
  className = "",
}: StatusFeedbackProps) {
  const [isVisible, setIsVisible] = useState(true);
  const config = statusConfig[status];
  const Icon = config.icon;

  useEffect(() => {
    if (duration && duration > 0 && status !== "loading") {
      const timer = setTimeout(() => {
        setIsVisible(false);
        onClose?.();
      }, duration);
      return () => clearTimeout(timer);
    }
  }, [duration, status, onClose]);

  const handleClose = () => {
    setIsVisible(false);
    onClose?.();
  };

  return (
    <AnimatePresence>
      {isVisible && (
        <motion.div
          initial={{ opacity: 0, y: -10, scale: 0.95 }}
          animate={{ opacity: 1, y: 0, scale: 1 }}
          exit={{ opacity: 0, scale: 0.95 }}
          className={`
            ${config.bgColor} ${config.borderColor}
            border rounded-xl p-4
            ${className}
          `}
        >
          <div className="flex items-start gap-3">
            {showIcon && Icon && (
              <div className={`${config.color} flex-shrink-0 mt-0.5`}>
                <Icon className={`w-5 h-5 ${config.iconClass || ""}`} />
              </div>
            )}
            <div className="flex-1 min-w-0">
              <p className={`text-sm font-medium ${config.color}`}>
                {message}
              </p>
              {description && (
                <p className="text-sm text-grid-muted mt-1 leading-relaxed">
                  {description}
                </p>
              )}
            </div>
            {showClose && (
              <button
                onClick={handleClose}
                className="text-grid-muted hover:text-grid-text transition-colors flex-shrink-0"
              >
                <X className="w-4 h-4" />
              </button>
            )}
          </div>
        </motion.div>
      )}
    </AnimatePresence>
  );
}

/**
 * Toast通知组件
 */
interface ToastProps {
  status: FeedbackStatus;
  message: string;
  description?: string;
  duration?: number;
  position?: "top-right" | "top-left" | "bottom-right" | "bottom-left" | "top-center" | "bottom-center";
  onClose: () => void;
}

const positionClasses = {
  "top-right": "top-4 right-4",
  "top-left": "top-4 left-4",
  "bottom-right": "bottom-4 right-4",
  "bottom-left": "bottom-4 left-4",
  "top-center": "top-4 left-1/2 -translate-x-1/2",
  "bottom-center": "bottom-4 left-1/2 -translate-x-1/2",
};

export function Toast({
  status,
  message,
  description,
  duration = 3000,
  position = "top-right",
  onClose,
}: ToastProps) {
  useEffect(() => {
    if (duration > 0) {
      const timer = setTimeout(onClose, duration);
      return () => clearTimeout(timer);
    }
  }, [duration, onClose]);

  const config = statusConfig[status];
  const Icon = config.icon;

  return (
    <motion.div
      initial={{ opacity: 0, y: position.includes("top") ? -20 : 20, scale: 0.9 }}
      animate={{ opacity: 1, y: 0, scale: 1 }}
      exit={{ opacity: 0, scale: 0.9 }}
      className={`
        fixed ${positionClasses[position]} z-[10000]
        w-96 max-w-[calc(100vw-2rem)]
      `}
    >
      <div
        className={`
          ${config.bgColor} ${config.borderColor}
          border rounded-xl p-4 shadow-xl backdrop-blur-sm
        `}
      >
        <div className="flex items-start gap-3">
          {Icon && (
            <div className={`${config.color} flex-shrink-0`}>
              <Icon className={`w-5 h-5 ${config.iconClass || ""}`} />
            </div>
          )}
          <div className="flex-1 min-w-0">
            <p className={`text-sm font-medium ${config.color}`}>
              {message}
            </p>
            {description && (
              <p className="text-sm text-grid-muted mt-1 leading-relaxed">
                {description}
              </p>
            )}
          </div>
          <button
            onClick={onClose}
            className="text-grid-muted hover:text-grid-text transition-colors flex-shrink-0"
          >
            <X className="w-4 h-4" />
          </button>
        </div>
      </div>
    </motion.div>
  );
}

/**
 * Toast管理Hook
 */
interface ToastOptions {
  status: FeedbackStatus;
  message: string;
  description?: string;
  duration?: number;
  position?: "top-right" | "top-left" | "bottom-right" | "bottom-left" | "top-center" | "bottom-center";
}

interface ToastItem extends ToastOptions {
  id: string;
}

export function useToast() {
  const [toasts, setToasts] = useState<ToastItem[]>([]);

  const showToast = (options: ToastOptions) => {
    const id = Math.random().toString(36).substring(7);
    setToasts((prev) => [...prev, { ...options, id }]);
  };

  const removeToast = (id: string) => {
    setToasts((prev) => prev.filter((toast) => toast.id !== id));
  };

  const success = (message: string, description?: string, duration?: number) => {
    showToast({ status: "success", message, description, duration });
  };

  const error = (message: string, description?: string, duration?: number) => {
    showToast({ status: "error", message, description, duration });
  };

  const warning = (message: string, description?: string, duration?: number) => {
    showToast({ status: "warning", message, description, duration });
  };

  const info = (message: string, description?: string, duration?: number) => {
    showToast({ status: "info", message, description, duration });
  };

  const loading = (message: string, description?: string) => {
    showToast({ status: "loading", message, description, duration: 0 });
  };

  const ToastContainer = (
    <div className="fixed inset-0 pointer-events-none z-[10000]">
      <AnimatePresence>
        {toasts.map((toast) => (
          <div key={toast.id} className="pointer-events-auto">
            <Toast
              {...toast}
              onClose={() => removeToast(toast.id)}
            />
          </div>
        ))}
      </AnimatePresence>
    </div>
  );

  return {
    success,
    error,
    warning,
    info,
    loading,
    ToastContainer,
  };
}

/**
 * 内联状态指示器
 */
interface InlineStatusProps {
  status: FeedbackStatus;
  text?: string;
  size?: "sm" | "md" | "lg";
  className?: string;
}

const sizeClasses = {
  sm: "text-xs gap-1.5",
  md: "text-sm gap-2",
  lg: "text-base gap-2.5",
};

const iconSizes = {
  sm: "w-3 h-3",
  md: "w-4 h-4",
  lg: "w-5 h-5",
};

export function InlineStatus({
  status,
  text,
  size = "md",
  className = "",
}: InlineStatusProps) {
  const config = statusConfig[status];
  const Icon = config.icon;

  if (!Icon && !text) return null;

  return (
    <div
      className={`
        inline-flex items-center
        ${sizeClasses[size]}
        ${config.color}
        ${className}
      `}
    >
      {Icon && (
        <Icon className={`${iconSizes[size]} ${config.iconClass || ""}`} />
      )}
      {text && <span>{text}</span>}
    </div>
  );
}

/**
 * 批量状态列表
 */
interface StatusListItem {
  id: string;
  label: string;
  status: FeedbackStatus;
  description?: string;
}

interface StatusListProps {
  items: StatusListItem[];
  className?: string;
}

export function StatusList({ items, className = "" }: StatusListProps) {
  return (
    <div className={`space-y-2 ${className}`}>
      {items.map((item) => {
        const config = statusConfig[item.status];
        const Icon = config.icon;

        return (
          <motion.div
            key={item.id}
            initial={{ opacity: 0, x: -10 }}
            animate={{ opacity: 1, x: 0 }}
            className={`
              flex items-start gap-3 p-3 rounded-lg
              ${config.bgColor} ${config.borderColor} border
            `}
          >
            {Icon && (
              <div className={`${config.color} flex-shrink-0 mt-0.5`}>
                <Icon className={`w-4 h-4 ${config.iconClass || ""}`} />
              </div>
            )}
            <div className="flex-1 min-w-0">
              <p className="text-sm font-medium text-grid-text">
                {item.label}
              </p>
              {item.description && (
                <p className="text-xs text-grid-muted mt-1">
                  {item.description}
                </p>
              )}
            </div>
          </motion.div>
        );
      })}
    </div>
  );
}

/**
 * 操作按钮状态反馈
 */
interface ActionButtonProps {
  status: FeedbackStatus;
  onClick?: () => void;
  children: React.ReactNode;
  disabled?: boolean;
  className?: string;
}

export function ActionButton({
  status,
  onClick,
  children,
  disabled = false,
  className = "",
}: ActionButtonProps) {
  const config = statusConfig[status];
  const Icon = config.icon;
  const isLoading = status === "loading";

  return (
    <button
      onClick={onClick}
      disabled={disabled || isLoading}
      className={`
        px-4 py-2.5 rounded-lg text-sm font-medium
        border transition-all duration-200
        disabled:opacity-50 disabled:cursor-not-allowed
        flex items-center justify-center gap-2
        ${config.bgColor} ${config.borderColor} ${config.color}
        ${className}
      `}
    >
      {Icon && <Icon className={`w-4 h-4 ${config.iconClass || ""}`} />}
      <span>{children}</span>
    </button>
  );
}
