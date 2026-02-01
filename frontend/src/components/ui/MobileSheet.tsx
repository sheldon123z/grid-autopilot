// ============================================
// Grid AutoPilot - Mobile Bottom Sheet
// ============================================

import React, { useRef, useEffect } from "react";
import { motion, AnimatePresence, PanInfo } from "framer-motion";
import { X } from "lucide-react";
import { useMobile } from "../../hooks/useMobile";

// ============================================
// Types
// ============================================

interface MobileSheetProps {
  isOpen: boolean;
  onClose: () => void;
  title?: string;
  titleZh?: string;
  children: React.ReactNode;
  /** Height preset */
  size?: "sm" | "md" | "lg" | "full";
  /** Show close button */
  showCloseButton?: boolean;
  /** Enable swipe to close */
  swipeToClose?: boolean;
  /** Show drag handle indicator */
  showHandle?: boolean;
}

const sizeClasses = {
  sm: "max-h-[40vh]",
  md: "max-h-[60vh]",
  lg: "max-h-[80vh]",
  full: "max-h-[95vh]",
};

// ============================================
// Mobile Sheet Component
// ============================================

export function MobileSheet({
  isOpen,
  onClose,
  title,
  titleZh,
  children,
  size = "md",
  showCloseButton = true,
  swipeToClose = true,
  showHandle = true,
}: MobileSheetProps) {
  const sheetRef = useRef<HTMLDivElement>(null);
  const displayTitle = titleZh || title;

  // Lock body scroll when open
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

  // Handle swipe down to close
  const handleDragEnd = (_: MouseEvent | TouchEvent | PointerEvent, info: PanInfo) => {
    if (swipeToClose && info.offset.y > 100 && info.velocity.y > 0) {
      onClose();
    }
  };

  return (
    <AnimatePresence>
      {isOpen && (
        <>
          {/* Backdrop */}
          <motion.div
            initial={{ opacity: 0 }}
            animate={{ opacity: 1 }}
            exit={{ opacity: 0 }}
            transition={{ duration: 0.2 }}
            onClick={onClose}
            className="fixed inset-0 bg-black/60 backdrop-blur-sm z-50"
          />

          {/* Sheet */}
          <motion.div
            ref={sheetRef}
            initial={{ y: "100%" }}
            animate={{ y: 0 }}
            exit={{ y: "100%" }}
            transition={{ type: "spring", damping: 30, stiffness: 300 }}
            drag={swipeToClose ? "y" : false}
            dragConstraints={{ top: 0, bottom: 0 }}
            dragElastic={{ top: 0, bottom: 0.5 }}
            onDragEnd={handleDragEnd}
            className={`
              fixed left-0 right-0 bottom-0 z-50
              bg-gradient-to-b from-grid-elevated to-grid-surface
              border-t border-grid-border/60
              rounded-t-2xl
              flex flex-col
              ${sizeClasses[size]}
              safe-area-inset-bottom
            `}
          >
            {/* Handle */}
            {showHandle && (
              <div className="flex justify-center pt-3 pb-2">
                <div className="w-10 h-1 rounded-full bg-grid-border" />
              </div>
            )}

            {/* Header */}
            {(displayTitle || showCloseButton) && (
              <div className="flex items-center justify-between px-4 py-3 border-b border-grid-border/50">
                <h3 className="text-base font-semibold text-grid-text">
                  {displayTitle}
                </h3>
                {showCloseButton && (
                  <button
                    onClick={onClose}
                    className="
                      p-2 -mr-2 rounded-xl text-grid-muted
                      active:text-grid-text active:bg-grid-panel/60
                      transition-colors
                    "
                    aria-label="Close"
                  >
                    <X size={20} />
                  </button>
                )}
              </div>
            )}

            {/* Content */}
            <div className="flex-1 overflow-y-auto overscroll-contain">
              {children}
            </div>
          </motion.div>
        </>
      )}
    </AnimatePresence>
  );
}

// ============================================
// Mobile Confirm Sheet
// ============================================

interface MobileConfirmSheetProps {
  isOpen: boolean;
  onClose: () => void;
  onConfirm: () => void;
  title: string;
  titleZh?: string;
  message?: string;
  messageZh?: string;
  confirmLabel?: string;
  confirmLabelZh?: string;
  cancelLabel?: string;
  cancelLabelZh?: string;
  destructive?: boolean;
  loading?: boolean;
}

export function MobileConfirmSheet({
  isOpen,
  onClose,
  onConfirm,
  title,
  titleZh,
  message,
  messageZh,
  confirmLabel = "Confirm",
  confirmLabelZh = "确认",
  cancelLabel = "Cancel",
  cancelLabelZh = "取消",
  destructive = false,
  loading = false,
}: MobileConfirmSheetProps) {
  const { language } = useMobile() as { language?: string };
  const isZh = language === "zh";

  const displayTitle = isZh && titleZh ? titleZh : title;
  const displayMessage = isZh && messageZh ? messageZh : message;
  const displayConfirm = isZh ? confirmLabelZh : confirmLabel;
  const displayCancel = isZh ? cancelLabelZh : cancelLabel;

  return (
    <MobileSheet
      isOpen={isOpen}
      onClose={onClose}
      size="sm"
      showCloseButton={false}
      swipeToClose={false}
    >
      <div className="p-4">
        <h3 className="text-lg font-semibold text-grid-text text-center mb-2">
          {displayTitle}
        </h3>
        {displayMessage && (
          <p className="text-sm text-grid-muted text-center mb-6">
            {displayMessage}
          </p>
        )}

        <div className="flex gap-3">
          <button
            onClick={onClose}
            disabled={loading}
            className="
              flex-1 py-3 rounded-xl
              bg-grid-panel/60 border border-grid-border
              text-grid-text font-medium
              active:bg-grid-panel
              disabled:opacity-50
              transition-colors
            "
          >
            {displayCancel}
          </button>
          <button
            onClick={onConfirm}
            disabled={loading}
            className={`
              flex-1 py-3 rounded-xl font-medium
              disabled:opacity-50
              transition-colors
              ${
                destructive
                  ? "bg-grid-danger text-white active:bg-grid-danger/80"
                  : "bg-grid-accent text-grid-bg active:bg-grid-accent/80"
              }
            `}
          >
            {loading ? (
              <span className="inline-block w-4 h-4 border-2 border-current border-t-transparent rounded-full animate-spin" />
            ) : (
              displayConfirm
            )}
          </button>
        </div>
      </div>
    </MobileSheet>
  );
}

// ============================================
// Mobile Action Sheet
// ============================================

interface ActionItem {
  id: string;
  label: string;
  labelZh?: string;
  icon?: React.ReactNode;
  destructive?: boolean;
  disabled?: boolean;
}

interface MobileActionSheetProps {
  isOpen: boolean;
  onClose: () => void;
  onSelect: (id: string) => void;
  title?: string;
  titleZh?: string;
  actions: ActionItem[];
  showCancel?: boolean;
  cancelLabel?: string;
  cancelLabelZh?: string;
}

export function MobileActionSheet({
  isOpen,
  onClose,
  onSelect,
  title,
  titleZh,
  actions,
  showCancel = true,
  cancelLabel = "Cancel",
  cancelLabelZh = "取消",
}: MobileActionSheetProps) {
  const displayTitle = titleZh || title;
  const displayCancel = cancelLabelZh || cancelLabel;

  const handleSelect = (id: string) => {
    onSelect(id);
    onClose();
  };

  return (
    <MobileSheet
      isOpen={isOpen}
      onClose={onClose}
      title={displayTitle}
      size="sm"
      showCloseButton={false}
    >
      <div className="py-2">
        {actions.map((action) => (
          <motion.button
            key={action.id}
            onClick={() => handleSelect(action.id)}
            disabled={action.disabled}
            className={`
              w-full flex items-center gap-4 px-4 py-3.5
              text-left
              active:bg-grid-panel/60
              disabled:opacity-50 disabled:pointer-events-none
              ${action.destructive ? "text-grid-danger" : "text-grid-text"}
            `}
            whileTap={{ scale: 0.98 }}
          >
            {action.icon && (
              <span
                className={`flex-shrink-0 ${
                  action.destructive ? "text-grid-danger" : "text-grid-muted"
                }`}
              >
                {action.icon}
              </span>
            )}
            <span className="font-medium">
              {action.labelZh || action.label}
            </span>
          </motion.button>
        ))}

        {showCancel && (
          <>
            <div className="h-px bg-grid-border/50 my-2" />
            <button
              onClick={onClose}
              className="
                w-full px-4 py-3.5 text-center
                text-grid-muted font-medium
                active:bg-grid-panel/60
              "
            >
              {displayCancel}
            </button>
          </>
        )}
      </div>
    </MobileSheet>
  );
}

// ============================================
// Exports
// ============================================

export default MobileSheet;
