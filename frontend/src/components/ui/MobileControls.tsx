// ============================================
// Grid AutoPilot - Mobile-Optimized Controls
// ============================================

import React, { forwardRef } from "react";
import { motion } from "framer-motion";
import { ChevronDown, X, Check } from "lucide-react";
import { useMobile } from "../../hooks/useMobile";

// ============================================
// Touch Button
// ============================================

// Omit conflicting drag event handlers that clash with Framer Motion
type ButtonBaseProps = Omit<
  React.ButtonHTMLAttributes<HTMLButtonElement>,
  "onDrag" | "onDragEnd" | "onDragStart" | "onAnimationStart" | "onAnimationEnd"
>;

interface TouchButtonProps extends ButtonBaseProps {
  variant?: "primary" | "secondary" | "ghost" | "danger";
  size?: "sm" | "md" | "lg";
  icon?: React.ReactNode;
  iconPosition?: "left" | "right";
  loading?: boolean;
  fullWidth?: boolean;
}

const variantClasses = {
  primary: `
    bg-gradient-to-r from-grid-accent to-cyan-500 text-grid-bg
    border border-grid-accent/50
    active:from-grid-accent/80 active:to-cyan-500/80
  `,
  secondary: `
    bg-grid-panel/60 text-grid-text
    border border-grid-border
    active:bg-grid-panel
  `,
  ghost: `
    bg-transparent text-grid-muted
    active:bg-grid-panel/60 active:text-grid-text
  `,
  danger: `
    bg-grid-danger/20 text-grid-danger
    border border-grid-danger/30
    active:bg-grid-danger/30
  `,
};

const sizeClasses = {
  sm: "px-3 py-2 text-xs min-h-[36px]",
  md: "px-4 py-2.5 text-sm min-h-[44px]",
  lg: "px-6 py-3 text-base min-h-[52px]",
};

/**
 * Touch-optimized button with minimum 44px tap target
 */
export const TouchButton = forwardRef<HTMLButtonElement, TouchButtonProps>(
  (
    {
      variant = "secondary",
      size = "md",
      icon,
      iconPosition = "left",
      loading,
      fullWidth,
      children,
      className = "",
      disabled,
      ...props
    },
    ref
  ) => {
    return (
      <motion.button
        ref={ref}
        className={`
          inline-flex items-center justify-center gap-2
          rounded-xl font-medium
          transition-colors duration-150
          disabled:opacity-50 disabled:pointer-events-none
          ${variantClasses[variant]}
          ${sizeClasses[size]}
          ${fullWidth ? "w-full" : ""}
          ${className}
        `}
        disabled={disabled || loading}
        whileTap={{ scale: 0.97 }}
        {...props}
      >
        {loading ? (
          <span className="w-4 h-4 border-2 border-current border-t-transparent rounded-full animate-spin" />
        ) : (
          <>
            {icon && iconPosition === "left" && <span className="flex-shrink-0">{icon}</span>}
            {children}
            {icon && iconPosition === "right" && <span className="flex-shrink-0">{icon}</span>}
          </>
        )}
      </motion.button>
    );
  }
);

TouchButton.displayName = "TouchButton";

// ============================================
// Touch Input
// ============================================

interface TouchInputProps extends Omit<React.InputHTMLAttributes<HTMLInputElement>, "size"> {
  label?: string;
  error?: string;
  helper?: string;
  leftIcon?: React.ReactNode;
  rightIcon?: React.ReactNode;
  size?: "sm" | "md" | "lg";
}

const inputSizeClasses = {
  sm: "px-3 py-2 text-sm min-h-[40px]",
  md: "px-4 py-3 text-base min-h-[48px]",
  lg: "px-4 py-4 text-lg min-h-[56px]",
};

/**
 * Touch-optimized input with proper sizing and font size (prevents zoom on iOS)
 */
export const TouchInput = forwardRef<HTMLInputElement, TouchInputProps>(
  (
    {
      label,
      error,
      helper,
      leftIcon,
      rightIcon,
      size = "md",
      className = "",
      ...props
    },
    ref
  ) => {
    const hasError = Boolean(error);

    return (
      <div className="w-full">
        {label && (
          <label className="block text-sm font-medium text-grid-text mb-1.5">
            {label}
          </label>
        )}
        <div className="relative">
          {leftIcon && (
            <div className="absolute left-3 top-1/2 -translate-y-1/2 text-grid-muted">
              {leftIcon}
            </div>
          )}
          <input
            ref={ref}
            className={`
              w-full rounded-xl
              bg-grid-panel/60 border
              text-grid-text placeholder:text-grid-dim
              focus:outline-none focus:ring-2 focus:ring-grid-accent/50
              transition-colors
              ${hasError ? "border-grid-danger" : "border-grid-border focus:border-grid-accent"}
              ${leftIcon ? "pl-10" : ""}
              ${rightIcon ? "pr-10" : ""}
              ${inputSizeClasses[size]}
              ${className}
            `}
            // Prevent zoom on iOS by using 16px minimum font
            style={{ fontSize: "16px" }}
            {...props}
          />
          {rightIcon && (
            <div className="absolute right-3 top-1/2 -translate-y-1/2 text-grid-muted">
              {rightIcon}
            </div>
          )}
        </div>
        {(error || helper) && (
          <p
            className={`mt-1.5 text-xs ${hasError ? "text-grid-danger" : "text-grid-muted"}`}
          >
            {error || helper}
          </p>
        )}
      </div>
    );
  }
);

TouchInput.displayName = "TouchInput";

// ============================================
// Touch Select
// ============================================

interface TouchSelectProps {
  label?: string;
  value: string;
  onChange: (value: string) => void;
  options: Array<{ value: string; label: string }>;
  placeholder?: string;
  error?: string;
  disabled?: boolean;
  size?: "sm" | "md" | "lg";
}

/**
 * Touch-optimized select dropdown
 */
export function TouchSelect({
  label,
  value,
  onChange,
  options,
  placeholder = "Select...",
  error,
  disabled,
  size = "md",
}: TouchSelectProps) {
  const selectedOption = options.find((opt) => opt.value === value);
  const hasError = Boolean(error);

  return (
    <div className="w-full">
      {label && (
        <label className="block text-sm font-medium text-grid-text mb-1.5">
          {label}
        </label>
      )}
      <div className="relative">
        <select
          value={value}
          onChange={(e) => onChange(e.target.value)}
          disabled={disabled}
          className={`
            w-full appearance-none rounded-xl
            bg-grid-panel/60 border
            text-grid-text
            focus:outline-none focus:ring-2 focus:ring-grid-accent/50
            disabled:opacity-50 disabled:cursor-not-allowed
            transition-colors cursor-pointer
            ${hasError ? "border-grid-danger" : "border-grid-border focus:border-grid-accent"}
            ${inputSizeClasses[size]}
            pr-10
          `}
          style={{ fontSize: "16px" }}
        >
          {placeholder && (
            <option value="" disabled>
              {placeholder}
            </option>
          )}
          {options.map((opt) => (
            <option key={opt.value} value={opt.value}>
              {opt.label}
            </option>
          ))}
        </select>
        <div className="absolute right-3 top-1/2 -translate-y-1/2 pointer-events-none text-grid-muted">
          <ChevronDown size={20} />
        </div>
      </div>
      {error && <p className="mt-1.5 text-xs text-grid-danger">{error}</p>}
    </div>
  );
}

// ============================================
// Touch Chip / Tag
// ============================================

interface TouchChipProps {
  label: string;
  selected?: boolean;
  onSelect?: () => void;
  onRemove?: () => void;
  color?: "default" | "success" | "warning" | "danger" | "accent";
  size?: "sm" | "md";
}

const chipColorClasses = {
  default: "bg-grid-panel/60 text-grid-text border-grid-border",
  success: "bg-grid-success/20 text-grid-success border-grid-success/30",
  warning: "bg-grid-warning/20 text-grid-warning border-grid-warning/30",
  danger: "bg-grid-danger/20 text-grid-danger border-grid-danger/30",
  accent: "bg-grid-accent/20 text-grid-accent border-grid-accent/30",
};

const chipSizeClasses = {
  sm: "px-2.5 py-1 text-xs min-h-[28px]",
  md: "px-3 py-1.5 text-sm min-h-[36px]",
};

/**
 * Touch-friendly chip/tag component
 */
export function TouchChip({
  label,
  selected,
  onSelect,
  onRemove,
  color = "default",
  size = "md",
}: TouchChipProps) {
  const isInteractive = onSelect || onRemove;

  return (
    <motion.div
      className={`
        inline-flex items-center gap-1.5
        rounded-full border
        ${chipColorClasses[color]}
        ${chipSizeClasses[size]}
        ${isInteractive ? "cursor-pointer active:opacity-80" : ""}
        ${selected ? "ring-2 ring-grid-accent/50" : ""}
      `}
      onClick={onSelect}
      whileTap={isInteractive ? { scale: 0.95 } : undefined}
    >
      {selected && <Check size={14} className="flex-shrink-0" />}
      <span>{label}</span>
      {onRemove && (
        <button
          onClick={(e) => {
            e.stopPropagation();
            onRemove();
          }}
          className="flex-shrink-0 p-0.5 rounded-full hover:bg-grid-bg/30 active:bg-grid-bg/50"
        >
          <X size={14} />
        </button>
      )}
    </motion.div>
  );
}

// ============================================
// Touch Toggle / Switch
// ============================================

interface TouchToggleProps {
  checked: boolean;
  onChange: (checked: boolean) => void;
  label?: string;
  disabled?: boolean;
  size?: "sm" | "md";
}

/**
 * Touch-friendly toggle switch
 */
export function TouchToggle({
  checked,
  onChange,
  label,
  disabled,
  size = "md",
}: TouchToggleProps) {
  const trackSize = size === "sm" ? "w-10 h-6" : "w-12 h-7";
  const thumbSize = size === "sm" ? "w-4 h-4" : "w-5 h-5";
  const thumbTranslate = size === "sm" ? "translate-x-5" : "translate-x-6";

  return (
    <label
      className={`
        inline-flex items-center gap-3 cursor-pointer
        ${disabled ? "opacity-50 pointer-events-none" : ""}
      `}
    >
      <div
        className={`
          relative rounded-full transition-colors
          ${trackSize}
          ${checked ? "bg-grid-accent" : "bg-grid-panel border border-grid-border"}
        `}
        onClick={() => onChange(!checked)}
      >
        <motion.div
          className={`
            absolute top-1 left-1
            ${thumbSize}
            bg-white rounded-full shadow-sm
          `}
          animate={{
            x: checked ? (size === "sm" ? 16 : 20) : 0,
          }}
          transition={{ type: "spring", stiffness: 500, damping: 30 }}
        />
      </div>
      {label && (
        <span className="text-sm text-grid-text">{label}</span>
      )}
    </label>
  );
}

// ============================================
// Touch Action Sheet Item
// ============================================

interface ActionSheetItemProps {
  icon?: React.ReactNode;
  label: string;
  description?: string;
  onClick: () => void;
  destructive?: boolean;
  disabled?: boolean;
}

/**
 * Action sheet item for mobile bottom sheets
 */
export function ActionSheetItem({
  icon,
  label,
  description,
  onClick,
  destructive,
  disabled,
}: ActionSheetItemProps) {
  return (
    <motion.button
      className={`
        w-full flex items-center gap-4 px-4 py-3.5
        text-left
        active:bg-grid-panel/60
        disabled:opacity-50 disabled:pointer-events-none
        ${destructive ? "text-grid-danger" : "text-grid-text"}
      `}
      onClick={onClick}
      disabled={disabled}
      whileTap={{ scale: 0.98 }}
    >
      {icon && (
        <span
          className={`flex-shrink-0 ${destructive ? "text-grid-danger" : "text-grid-muted"}`}
        >
          {icon}
        </span>
      )}
      <div className="flex-1 min-w-0">
        <div className="font-medium">{label}</div>
        {description && (
          <div className="text-sm text-grid-muted truncate">{description}</div>
        )}
      </div>
    </motion.button>
  );
}

// ============================================
// Exports
// ============================================

export default {
  TouchButton,
  TouchInput,
  TouchSelect,
  TouchChip,
  TouchToggle,
  ActionSheetItem,
};
