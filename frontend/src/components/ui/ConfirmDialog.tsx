import React, { useState, useEffect } from "react";
import { motion, AnimatePresence } from "framer-motion";
import {
  AlertTriangle,
  Info,
  CheckCircle,
  XCircle,
  Loader2,
} from "lucide-react";

/**
 * 确认对话框组件
 * 用于操作确认和危险操作警告
 */

export type ConfirmDialogType = "info" | "warning" | "danger" | "success";

interface ConfirmDialogProps {
  isOpen: boolean;
  type?: ConfirmDialogType;
  title: string;
  message: string;
  confirmText?: string;
  cancelText?: string;
  onConfirm: () => void | Promise<void>;
  onCancel: () => void;
  showIcon?: boolean;
  loading?: boolean;
  autoCloseDelay?: number;
  className?: string;
}

const dialogConfig = {
  info: {
    icon: Info,
    color: "text-cyan-400",
    bgColor: "bg-cyan-500/10",
    borderColor: "border-cyan-500/30",
    buttonColor: "bg-cyan-500/20 border-cyan-500/30 text-cyan-400 hover:bg-cyan-500/30",
  },
  warning: {
    icon: AlertTriangle,
    color: "text-yellow-400",
    bgColor: "bg-yellow-500/10",
    borderColor: "border-yellow-500/30",
    buttonColor: "bg-yellow-500/20 border-yellow-500/30 text-yellow-400 hover:bg-yellow-500/30",
  },
  danger: {
    icon: XCircle,
    color: "text-red-400",
    bgColor: "bg-red-500/10",
    borderColor: "border-red-500/30",
    buttonColor: "bg-red-500/20 border-red-500/30 text-red-400 hover:bg-red-500/30",
  },
  success: {
    icon: CheckCircle,
    color: "text-green-400",
    bgColor: "bg-green-500/10",
    borderColor: "border-green-500/30",
    buttonColor: "bg-green-500/20 border-green-500/30 text-green-400 hover:bg-green-500/30",
  },
};

/**
 * 确认对话框
 */
export function ConfirmDialog({
  isOpen,
  type = "info",
  title,
  message,
  confirmText = "确认",
  cancelText = "取消",
  onConfirm,
  onCancel,
  showIcon = true,
  loading = false,
  autoCloseDelay,
  className = "",
}: ConfirmDialogProps) {
  const [isConfirming, setIsConfirming] = useState(false);
  const config = dialogConfig[type];
  const Icon = config.icon;

  // 自动关闭
  useEffect(() => {
    if (isOpen && autoCloseDelay && autoCloseDelay > 0) {
      const timer = setTimeout(() => {
        onCancel();
      }, autoCloseDelay);
      return () => clearTimeout(timer);
    }
  }, [isOpen, autoCloseDelay, onCancel]);

  const handleConfirm = async () => {
    setIsConfirming(true);
    try {
      await onConfirm();
    } finally {
      setIsConfirming(false);
    }
  };

  const handleBackdropClick = (e: React.MouseEvent) => {
    if (e.target === e.currentTarget && !isConfirming && !loading) {
      onCancel();
    }
  };

  const isLoading = isConfirming || loading;

  return (
    <AnimatePresence>
      {isOpen && (
        <div
          className="fixed inset-0 z-[9999] flex items-center justify-center p-4"
          onClick={handleBackdropClick}
        >
          {/* Backdrop */}
          <motion.div
            initial={{ opacity: 0 }}
            animate={{ opacity: 1 }}
            exit={{ opacity: 0 }}
            className="absolute inset-0 bg-black/60 backdrop-blur-sm"
          />

          {/* Dialog */}
          <motion.div
            initial={{ opacity: 0, scale: 0.95, y: 20 }}
            animate={{ opacity: 1, scale: 1, y: 0 }}
            exit={{ opacity: 0, scale: 0.95, y: 20 }}
            className={`
              relative w-full max-w-md
              bg-grid-bg border border-grid-border
              rounded-2xl shadow-2xl overflow-hidden
              ${className}
            `}
          >
            {/* Header */}
            <div className={`${config.bgColor} ${config.borderColor} border-b p-6`}>
              <div className="flex items-start gap-4">
                {showIcon && (
                  <div className={`${config.color} flex-shrink-0`}>
                    <Icon className="w-6 h-6" />
                  </div>
                )}
                <div className="flex-1 min-w-0">
                  <h3 className="text-lg font-semibold text-grid-text">
                    {title}
                  </h3>
                  <p className="text-sm text-grid-muted mt-2 leading-relaxed">
                    {message}
                  </p>
                </div>
              </div>
            </div>

            {/* Actions */}
            <div className="flex gap-3 p-6 bg-grid-surface/50">
              <button
                onClick={onCancel}
                disabled={isLoading}
                className="
                  flex-1 px-4 py-2.5 rounded-lg text-sm font-medium
                  bg-grid-surface border border-grid-border
                  text-grid-text
                  hover:bg-grid-surface/80
                  disabled:opacity-50 disabled:cursor-not-allowed
                  transition-all duration-200
                "
              >
                {cancelText}
              </button>
              <button
                onClick={handleConfirm}
                disabled={isLoading}
                className={`
                  flex-1 px-4 py-2.5 rounded-lg text-sm font-medium
                  border
                  ${config.buttonColor}
                  disabled:opacity-50 disabled:cursor-not-allowed
                  transition-all duration-200
                  flex items-center justify-center gap-2
                `}
              >
                {isLoading && <Loader2 className="w-4 h-4 animate-spin" />}
                <span>{confirmText}</span>
              </button>
            </div>
          </motion.div>
        </div>
      )}
    </AnimatePresence>
  );
}

/**
 * 简单确认对话框Hook
 */
interface UseConfirmOptions {
  type?: ConfirmDialogType;
  title: string;
  message: string;
  confirmText?: string;
  cancelText?: string;
}

export function useConfirm() {
  const [config, setConfig] = useState<UseConfirmOptions | null>(null);
  const [isOpen, setIsOpen] = useState(false);
  const [resolvePromise, setResolvePromise] = useState<
    ((value: boolean) => void) | null
  >(null);

  const confirm = (options: UseConfirmOptions): Promise<boolean> => {
    setConfig(options);
    setIsOpen(true);

    return new Promise<boolean>((resolve) => {
      setResolvePromise(() => resolve);
    });
  };

  const handleConfirm = () => {
    setIsOpen(false);
    if (resolvePromise) {
      resolvePromise(true);
      setResolvePromise(null);
    }
  };

  const handleCancel = () => {
    setIsOpen(false);
    if (resolvePromise) {
      resolvePromise(false);
      setResolvePromise(null);
    }
  };

  const Dialog = config ? (
    <ConfirmDialog
      isOpen={isOpen}
      type={config.type}
      title={config.title}
      message={config.message}
      confirmText={config.confirmText}
      cancelText={config.cancelText}
      onConfirm={handleConfirm}
      onCancel={handleCancel}
    />
  ) : null;

  return { confirm, Dialog };
}

/**
 * 快捷确认对话框
 */
export function confirmDelete(itemName: string): Promise<boolean> {
  const { confirm } = useConfirm();
  return confirm({
    type: "danger",
    title: "确认删除",
    message: `您确定要删除"${itemName}"吗？此操作无法撤销。`,
    confirmText: "删除",
    cancelText: "取消",
  });
}

/**
 * 可取消的操作组件
 */
interface CancellableActionProps {
  isActive: boolean;
  message: string;
  progress?: number;
  onCancel: () => void;
  className?: string;
}

export function CancellableAction({
  isActive,
  message,
  progress,
  onCancel,
  className = "",
}: CancellableActionProps) {
  return (
    <AnimatePresence>
      {isActive && (
        <motion.div
          initial={{ opacity: 0, y: 10 }}
          animate={{ opacity: 1, y: 0 }}
          exit={{ opacity: 0, y: 10 }}
          className={`
            bg-grid-surface border border-grid-border
            rounded-xl p-4 shadow-lg
            ${className}
          `}
        >
          <div className="flex items-center gap-3">
            <Loader2 className="w-5 h-5 text-cyan-400 animate-spin flex-shrink-0" />
            <div className="flex-1 min-w-0">
              <p className="text-sm text-grid-text">{message}</p>
              {progress !== undefined && (
                <div className="mt-2 h-1 bg-grid-bg rounded-full overflow-hidden">
                  <motion.div
                    initial={{ width: 0 }}
                    animate={{ width: `${progress}%` }}
                    className="h-full bg-cyan-500 rounded-full"
                  />
                </div>
              )}
            </div>
            <button
              onClick={onCancel}
              className="
                px-3 py-1.5 rounded-lg text-xs font-medium
                bg-red-500/20 border border-red-500/30 text-red-400
                hover:bg-red-500/30 hover:border-red-500/50
                transition-all duration-200
                flex-shrink-0
              "
            >
              取消
            </button>
          </div>
        </motion.div>
      )}
    </AnimatePresence>
  );
}

/**
 * 操作进度对话框
 */
interface ProgressDialogProps {
  isOpen: boolean;
  title: string;
  message: string;
  progress?: number;
  canCancel?: boolean;
  onCancel?: () => void;
  className?: string;
}

export function ProgressDialog({
  isOpen,
  title,
  message,
  progress,
  canCancel = true,
  onCancel,
  className = "",
}: ProgressDialogProps) {
  return (
    <AnimatePresence>
      {isOpen && (
        <div className="fixed inset-0 z-[9999] flex items-center justify-center p-4">
          {/* Backdrop */}
          <motion.div
            initial={{ opacity: 0 }}
            animate={{ opacity: 1 }}
            exit={{ opacity: 0 }}
            className="absolute inset-0 bg-black/60 backdrop-blur-sm"
          />

          {/* Dialog */}
          <motion.div
            initial={{ opacity: 0, scale: 0.95 }}
            animate={{ opacity: 1, scale: 1 }}
            exit={{ opacity: 0, scale: 0.95 }}
            className={`
              relative w-full max-w-md
              bg-grid-bg border border-grid-border
              rounded-2xl shadow-2xl p-6
              ${className}
            `}
          >
            <div className="flex items-start gap-4 mb-6">
              <Loader2 className="w-6 h-6 text-cyan-400 animate-spin flex-shrink-0 mt-0.5" />
              <div className="flex-1 min-w-0">
                <h3 className="text-lg font-semibold text-grid-text mb-2">
                  {title}
                </h3>
                <p className="text-sm text-grid-muted leading-relaxed">
                  {message}
                </p>
              </div>
            </div>

            {progress !== undefined && (
              <div className="mb-6">
                <div className="flex justify-between items-center mb-2">
                  <span className="text-xs text-grid-muted">进度</span>
                  <span className="text-xs text-grid-text font-mono">
                    {Math.round(progress)}%
                  </span>
                </div>
                <div className="h-2 bg-grid-surface rounded-full overflow-hidden">
                  <motion.div
                    initial={{ width: 0 }}
                    animate={{ width: `${progress}%` }}
                    transition={{ duration: 0.3 }}
                    className="h-full bg-gradient-to-r from-cyan-500 to-blue-500 rounded-full"
                  />
                </div>
              </div>
            )}

            {canCancel && onCancel && (
              <button
                onClick={onCancel}
                className="
                  w-full px-4 py-2.5 rounded-lg text-sm font-medium
                  bg-red-500/20 border border-red-500/30 text-red-400
                  hover:bg-red-500/30 hover:border-red-500/50
                  transition-all duration-200
                "
              >
                取消操作
              </button>
            )}
          </motion.div>
        </div>
      )}
    </AnimatePresence>
  );
}
