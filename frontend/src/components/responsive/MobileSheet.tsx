/**
 * MobileSheet - 增强版底部弹出抽屉组件
 *
 * 用于替代移动端的模态框
 * 特性：
 * - 高度档位 (25%, 50%, 75%, 100%)
 * - 拖拽调整高度
 * - 背景点击关闭
 * - 键盘规避
 * - 安全区适配
 * - 手势操作
 */

import { useState, useRef, useCallback, useEffect, useLayoutEffect } from "react";
import { motion, AnimatePresence, PanInfo, useMotionValue, useTransform } from "framer-motion";
import { X } from "lucide-react";

// ============================================
// Types
// ============================================

export type SheetHeight = "auto" | "quarter" | "half" | "threeQuarters" | "full";

export interface MobileSheetProps {
  /** 是否打开 */
  isOpen: boolean;
  /** 关闭回调 */
  onClose: () => void;
  /** 子内容 */
  children: React.ReactNode;
  /** 初始高度 */
  initialHeight?: SheetHeight;
  /** 可调节的高度档位 */
  snapPoints?: SheetHeight[];
  /** 是否显示关闭按钮 */
  showCloseButton?: boolean;
  /** 是否可拖拽 */
  draggable?: boolean;
  /** 标题 */
  title?: string;
  /** 点击背景关闭 */
  closeOnBackdrop?: boolean;
  /** 下滑关闭阈值 (0-1) */
  closeThreshold?: number;
  /** 类名 */
  className?: string;
  /** 内容区类名 */
  contentClassName?: string;
  /** 头部操作区 */
  headerAction?: React.ReactNode;
  /** 底部固定内容 */
  footer?: React.ReactNode;
}

// ============================================
// Height Mappings
// ============================================

const heightMap: Record<SheetHeight, string> = {
  auto: "auto",
  quarter: "25vh",
  half: "50vh",
  threeQuarters: "75vh",
  full: "100vh",
};

// ============================================
// Internal Content Component
// ============================================

interface MobileSheetContentProps {
  initialHeight: SheetHeight;
  snapPoints: SheetHeight[];
  showCloseButton: boolean;
  draggable: boolean;
  title?: string;
  closeOnBackdrop: boolean;
  closeThreshold: number;
  className: string;
  contentClassName: string;
  headerAction?: React.ReactNode;
  footer?: React.ReactNode;
  onClose: () => void;
  children: React.ReactNode;
}

// Internal component that gets remounted on each open
function MobileSheetContent({
  initialHeight,
  snapPoints,
  showCloseButton,
  draggable,
  title,
  closeOnBackdrop,
  closeThreshold,
  className,
  contentClassName,
  headerAction,
  footer,
  onClose,
  children,
}: MobileSheetContentProps) {
  const sheetRef = useRef<HTMLDivElement>(null);
  const [currentHeight, setCurrentHeight] = useState<SheetHeight>(initialHeight);

  // Motion values for drag
  const y = useMotionValue(0);
  const backdropOpacity = useTransform(y, [-100, 0, 300], [1, 1, 0]);

  // Calculate max height based on current snap point
  const maxHeight = heightMap[currentHeight];

  // Handle drag end
  const handleDragEnd = useCallback(
    (_event: MouseEvent | TouchEvent | PointerEvent, info: PanInfo) => {
      const velocity = info.velocity.y;
      const offset = info.offset.y;

      // If dragged down fast or past threshold, close
      if (velocity > 500 || offset > window.innerHeight * closeThreshold) {
        onClose();
        return;
      }

      // If dragged up, snap to higher point
      if (offset < -50 && snapPoints.length > 1) {
        const currentIndex = snapPoints.indexOf(currentHeight);
        const nextIndex = Math.min(currentIndex + 1, snapPoints.length - 1);
        setCurrentHeight(snapPoints[nextIndex]);
        return;
      }

      // If dragged down, snap to lower point or close
      if (offset > 50) {
        const currentIndex = snapPoints.indexOf(currentHeight);
        if (currentIndex === 0) {
          // Already at lowest point, close
          onClose();
        } else {
          setCurrentHeight(snapPoints[currentIndex - 1]);
        }
        return;
      }

      // Reset to current height
      y.set(0);
    },
    [currentHeight, snapPoints, closeThreshold, onClose, y]
  );

  // Handle backdrop click
  const handleBackdropClick = useCallback(() => {
    if (closeOnBackdrop) {
      onClose();
    }
  }, [closeOnBackdrop, onClose]);

  // Reset motion value on mount
  useLayoutEffect(() => {
    y.set(0);
  }, [y]);

  // Prevent body scroll when open
  useEffect(() => {
    document.body.style.overflow = "hidden";
    return () => {
      document.body.style.overflow = "";
    };
  }, []);

  return (
    <>
      {/* Backdrop */}
      <motion.div
        initial={{ opacity: 0 }}
        animate={{ opacity: 1 }}
        exit={{ opacity: 0 }}
        style={{ opacity: backdropOpacity }}
        onClick={handleBackdropClick}
        className="fixed inset-0 bg-black/50 z-40"
      />

      {/* Sheet */}
      <motion.div
        ref={sheetRef}
        initial={{ y: "100%" }}
        animate={{ y: 0 }}
        exit={{ y: "100%" }}
        transition={{ type: "spring", damping: 30, stiffness: 300 }}
        drag={draggable ? "y" : false}
        dragConstraints={{ top: 0, bottom: 0 }}
        dragElastic={{ top: 0.1, bottom: 0.5 }}
        onDragEnd={handleDragEnd}
        style={{ y }}
        className={`
          fixed bottom-0 left-0 right-0 z-50
          bg-grid-surface rounded-t-3xl
          border-t border-grid-border/60
          flex flex-col overflow-hidden
          ${className}
        `}
      >
        {/* Drag Handle */}
        {draggable && (
          <div className="flex justify-center py-3 flex-shrink-0 cursor-grab active:cursor-grabbing">
            <div className="w-10 h-1 bg-grid-border rounded-full" />
          </div>
        )}

        {/* Header */}
        {(title || showCloseButton || headerAction) && (
          <div className="flex items-center justify-between px-4 pb-3 flex-shrink-0">
            {title ? (
              <h2 className="text-lg font-semibold text-grid-text">{title}</h2>
            ) : (
              <div />
            )}
            <div className="flex items-center gap-2">
              {headerAction}
              {showCloseButton && (
                <button
                  onClick={onClose}
                  className="p-2 rounded-xl text-grid-muted active:text-grid-text active:bg-grid-panel"
                  aria-label="关闭"
                >
                  <X size={22} />
                </button>
              )}
            </div>
          </div>
        )}

        {/* Content */}
        <div
          className={`
            flex-1 overflow-y-auto overscroll-contain
            ${contentClassName}
          `}
          style={{
            maxHeight: currentHeight === "full"
              ? "calc(100vh - 100px)"
              : currentHeight === "auto"
                ? "70vh"
                : `calc(${maxHeight} - 80px)`,
          }}
        >
          {children}
        </div>

        {/* Footer */}
        {footer && (
          <div className="flex-shrink-0 border-t border-grid-border/40 safe-area-inset-bottom">
            {footer}
          </div>
        )}

        {/* Safe Area Bottom Padding (if no footer) */}
        {!footer && (
          <div className="safe-area-inset-bottom" />
        )}
      </motion.div>
    </>
  );
}

// ============================================
// Main Component
// ============================================

export function MobileSheet({
  isOpen,
  onClose,
  children,
  initialHeight = "half",
  snapPoints = ["half", "threeQuarters"],
  showCloseButton = true,
  draggable = true,
  title,
  closeOnBackdrop = true,
  closeThreshold = 0.3,
  className = "",
  contentClassName = "",
  headerAction,
  footer,
}: MobileSheetProps) {
  // Since AnimatePresence unmounts when !isOpen, MobileSheetContent will reinitialize
  // with initialHeight on each open. No need for effect-based reset.
  return (
    <AnimatePresence>
      {isOpen && (
        <MobileSheetContent
          initialHeight={initialHeight}
          snapPoints={snapPoints}
          showCloseButton={showCloseButton}
          draggable={draggable}
          title={title}
          closeOnBackdrop={closeOnBackdrop}
          closeThreshold={closeThreshold}
          className={className}
          contentClassName={contentClassName}
          headerAction={headerAction}
          footer={footer}
          onClose={onClose}
        >
          {children}
        </MobileSheetContent>
      )}
    </AnimatePresence>
  );
}

// ============================================
// Action Sheet Variant
// ============================================

export interface ActionSheetOption {
  id: string;
  label: string;
  icon?: React.ElementType;
  destructive?: boolean;
  disabled?: boolean;
  onClick: () => void;
}

export interface MobileActionSheetProps {
  isOpen: boolean;
  onClose: () => void;
  title?: string;
  options: ActionSheetOption[];
  showCancel?: boolean;
  cancelLabel?: string;
}

export function MobileActionSheet({
  isOpen,
  onClose,
  title,
  options,
  showCancel = true,
  cancelLabel = "取消",
}: MobileActionSheetProps) {
  const handleOptionClick = useCallback(
    (option: ActionSheetOption) => {
      if (option.disabled) return;
      option.onClick();
      onClose();
    },
    [onClose]
  );

  return (
    <MobileSheet
      isOpen={isOpen}
      onClose={onClose}
      initialHeight="auto"
      showCloseButton={false}
      draggable={false}
      contentClassName="px-4 pb-4"
    >
      {/* Title */}
      {title && (
        <div className="text-center py-3 border-b border-grid-border/40 mb-2">
          <p className="text-sm text-grid-muted">{title}</p>
        </div>
      )}

      {/* Options */}
      <div className="space-y-1">
        {options.map((option) => {
          const Icon = option.icon;
          return (
            <button
              key={option.id}
              onClick={() => handleOptionClick(option)}
              disabled={option.disabled}
              className={`
                flex items-center gap-3 w-full p-4 rounded-xl
                transition-colors
                ${option.disabled
                  ? "opacity-50 cursor-not-allowed"
                  : "active:bg-grid-panel"
                }
                ${option.destructive
                  ? "text-grid-danger"
                  : "text-grid-text"
                }
              `}
            >
              {Icon && <Icon size={22} />}
              <span className="text-base font-medium">{option.label}</span>
            </button>
          );
        })}
      </div>

      {/* Cancel Button */}
      {showCancel && (
        <button
          onClick={onClose}
          className="w-full mt-2 p-4 rounded-xl bg-grid-panel text-grid-muted font-medium active:bg-grid-elevated"
        >
          {cancelLabel}
        </button>
      )}
    </MobileSheet>
  );
}

export default MobileSheet;
