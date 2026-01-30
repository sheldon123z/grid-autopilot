/**
 * ThemedModal - Platform-themed modal component
 * Supports GMCP, ISDP, and FCDS color themes with animated borders
 */

import { memo, useEffect, type ReactNode } from "react";
import { motion, AnimatePresence } from "framer-motion";
import { X } from "lucide-react";
import { PLATFORM_COLORS, modalVariants, type PlatformType } from "../../utils/animations";

interface ThemedModalProps {
  isOpen: boolean;
  onClose: () => void;
  title: string;
  icon?: ReactNode;
  children: ReactNode;
  footer?: ReactNode;
  platform?: PlatformType;
  size?: "sm" | "md" | "lg" | "xl";
  closeOnOverlayClick?: boolean;
}

const sizeClasses = {
  sm: "max-w-md",
  md: "max-w-lg",
  lg: "max-w-2xl",
  xl: "max-w-4xl",
};

export const ThemedModal = memo(function ThemedModal({
  isOpen,
  onClose,
  title,
  icon,
  children,
  footer,
  platform = "isdp",
  size = "md",
  closeOnOverlayClick = true,
}: ThemedModalProps) {
  const colors = PLATFORM_COLORS[platform];

  useEffect(() => {
    if (isOpen) {
      document.body.style.overflow = "hidden";
    } else {
      document.body.style.overflow = "";
    }
    return () => {
      document.body.style.overflow = "";
    };
  }, [isOpen]);

  return (
    <AnimatePresence>
      {isOpen && (
        <div className="fixed inset-0 z-50 flex items-center justify-center p-4">
          {/* Backdrop */}
          <motion.div
            initial={{ opacity: 0 }}
            animate={{ opacity: 1 }}
            exit={{ opacity: 0 }}
            className="absolute inset-0 bg-grid-bg/80 backdrop-blur-sm"
            onClick={closeOnOverlayClick ? onClose : undefined}
          />

          {/* Modal */}
          <motion.div
            variants={modalVariants}
            initial="hidden"
            animate="visible"
            exit="exit"
            className={`relative w-full ${sizeClasses[size]} overflow-hidden`}
            onClick={(e) => e.stopPropagation()}
          >
            {/* Animated border */}
            <motion.div
              className="absolute -inset-px rounded-2xl pointer-events-none"
              style={{
                background: `linear-gradient(135deg, rgba(${colors.primaryRgb}, 0.3), transparent, rgba(${colors.primaryRgb}, 0.3))`,
                backgroundSize: "200% 200%",
              }}
              animate={{
                backgroundPosition: ["0% 0%", "100% 100%", "0% 0%"],
              }}
              transition={{ duration: 4, repeat: Infinity, ease: "linear" }}
            />

            {/* Content container */}
            <div
              className="relative rounded-2xl"
              style={{
                background: `linear-gradient(135deg, rgba(15, 23, 42, 0.98) 0%, rgba(30, 41, 59, 0.98) 100%)`,
                border: `1px solid rgba(${colors.primaryRgb}, 0.2)`,
              }}
            >
              {/* Header */}
              <div className="flex items-center justify-between p-6 border-b border-grid-border/30">
                <div className="flex items-center gap-3">
                  {icon && (
                    <div
                      className="p-2.5 rounded-xl"
                      style={{
                        background: `rgba(${colors.primaryRgb}, 0.15)`,
                        border: `1px solid rgba(${colors.primaryRgb}, 0.3)`,
                      }}
                    >
                      <div style={{ color: colors.primary }}>{icon}</div>
                    </div>
                  )}
                  <h2 className="text-lg font-semibold text-grid-text">{title}</h2>
                </div>
                <motion.button
                  whileHover={{ scale: 1.1 }}
                  whileTap={{ scale: 0.95 }}
                  onClick={onClose}
                  className="p-2 rounded-lg hover:bg-grid-panel/50 transition-colors"
                >
                  <X className="w-5 h-5 text-grid-muted" />
                </motion.button>
              </div>

              {/* Body */}
              <div className="p-6 max-h-[calc(90vh-200px)] overflow-y-auto">{children}</div>

              {/* Footer */}
              {footer && (
                <div className="flex items-center justify-end gap-3 p-6 pt-4 border-t border-grid-border/30">
                  {footer}
                </div>
              )}
            </div>
          </motion.div>
        </div>
      )}
    </AnimatePresence>
  );
});

interface ThemedButtonProps {
  onClick: () => void;
  children: ReactNode;
  variant?: "primary" | "secondary" | "danger";
  platform?: PlatformType;
  disabled?: boolean;
  loading?: boolean;
  icon?: ReactNode;
  className?: string;
}

export const ThemedButton = memo(function ThemedButton({
  onClick,
  children,
  variant = "primary",
  platform = "isdp",
  disabled = false,
  loading = false,
  icon,
  className = "",
}: ThemedButtonProps) {
  const colors = PLATFORM_COLORS[platform];

  if (variant === "secondary") {
    return (
      <motion.button
        whileHover={{ scale: 1.02 }}
        whileTap={{ scale: 0.98 }}
        onClick={onClick}
        disabled={disabled || loading}
        className={`px-4 py-2.5 rounded-xl text-sm font-medium text-grid-muted hover:text-grid-text transition-colors disabled:opacity-50 ${className}`}
      >
        {children}
      </motion.button>
    );
  }

  if (variant === "danger") {
    return (
      <motion.button
        whileHover={{ scale: 1.02 }}
        whileTap={{ scale: 0.98 }}
        onClick={onClick}
        disabled={disabled || loading}
        className={`px-6 py-2.5 rounded-xl text-sm font-semibold text-white transition-all flex items-center gap-2 disabled:opacity-50 bg-gradient-to-r from-red-500 to-red-600 ${className}`}
        style={{ boxShadow: "0 4px 15px rgba(239, 68, 68, 0.4)" }}
      >
        {icon}
        {children}
      </motion.button>
    );
  }

  return (
    <motion.button
      whileHover={{ scale: 1.02 }}
      whileTap={{ scale: 0.98 }}
      onClick={onClick}
      disabled={disabled || loading}
      className={`px-6 py-2.5 rounded-xl text-sm font-semibold text-white transition-all flex items-center gap-2 disabled:opacity-50 ${className}`}
      style={{
        background: `linear-gradient(135deg, ${colors.primary} 0%, ${colors.dim} 100%)`,
        boxShadow: `0 4px 15px ${colors.glow}`,
      }}
    >
      {loading ? (
        <div className="w-4 h-4 border-2 border-white/30 border-t-white rounded-full animate-spin" />
      ) : (
        icon
      )}
      {children}
    </motion.button>
  );
});

export default ThemedModal;
