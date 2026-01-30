/**
 * HUDComponents - Sci-Fi HUD UI Components
 * Reusable glassmorphic panel components for GMCP/ISDP/FCDS pages
 */

import { useState, useEffect, useRef, memo, type ReactNode, type ComponentType } from "react";
import { motion, AnimatePresence } from "framer-motion";
import { ChevronDown } from "lucide-react";

// ============================================
// Theme Colors
// ============================================

export const THEME_COLORS = {
  gmcp: "#00ffd0",
  isdp: "#a78bfa",
  fcds: "#ff6b8a",
} as const;

export type ThemeVariant = keyof typeof THEME_COLORS;

// ============================================
// Animation Variants
// ============================================

export const panelVariants = {
  hidden: { opacity: 0, y: 20, scale: 0.95 },
  visible: {
    opacity: 1,
    y: 0,
    scale: 1,
    transition: {
      type: "spring",
      stiffness: 300,
      damping: 25,
    },
  },
  exit: {
    opacity: 0,
    y: -10,
    scale: 0.98,
    transition: { duration: 0.2 },
  },
};

export const slideInLeft = {
  hidden: { opacity: 0, x: -30 },
  visible: {
    opacity: 1,
    x: 0,
    transition: { type: "spring", stiffness: 260, damping: 20 },
  },
};

export const slideInRight = {
  hidden: { opacity: 0, x: 30 },
  visible: {
    opacity: 1,
    x: 0,
    transition: { type: "spring", stiffness: 260, damping: 20 },
  },
};

export const fadeInScale = {
  hidden: { opacity: 0, scale: 0.9 },
  visible: {
    opacity: 1,
    scale: 1,
    transition: { type: "spring", stiffness: 300, damping: 25 },
  },
};

// ============================================
// HUD Panel Component
// ============================================

interface HUDPanelProps {
  title: string;
  icon: ComponentType<{ className?: string }>;
  children: ReactNode;
  className?: string;
  collapsible?: boolean;
  defaultCollapsed?: boolean;
  theme?: ThemeVariant;
  accentColor?: string;
}

export const HUDPanel = memo(function HUDPanel({
  title,
  icon: Icon,
  children,
  className = "",
  collapsible = false,
  defaultCollapsed = false,
  theme = "gmcp",
  accentColor,
}: HUDPanelProps) {
  const [isCollapsed, setIsCollapsed] = useState(defaultCollapsed);
  const color = accentColor || THEME_COLORS[theme];

  return (
    <motion.div
      variants={panelVariants}
      className={`relative overflow-hidden rounded-xl ${className}`}
      style={{
        background: "linear-gradient(150deg, rgba(14, 20, 32, 0.95), rgba(10, 14, 24, 0.9))",
        border: `1px solid ${color}26`,
        backdropFilter: "blur(16px)",
        boxShadow: `
          0 4px 28px rgba(0, 0, 0, 0.35),
          inset 0 1px 0 rgba(255, 255, 255, 0.04),
          0 0 40px ${color}08
        `,
      }}
    >
      {/* Top accent line */}
      <div
        className="absolute top-0 left-[10%] right-[10%] h-px"
        style={{
          background: `linear-gradient(90deg, transparent, ${color}66, transparent)`,
        }}
      />

      {/* Header */}
      <div
        className={`flex items-center justify-between px-4 py-3 ${collapsible ? "cursor-pointer" : ""}`}
        onClick={collapsible ? () => setIsCollapsed(!isCollapsed) : undefined}
      >
        <div className="flex items-center gap-2">
          <motion.div
            className="w-8 h-8 rounded-lg flex items-center justify-center"
            style={{
              background: `linear-gradient(145deg, ${color}33, ${color}14)`,
              border: `1px solid ${color}4d`,
            }}
            whileHover={{ scale: 1.05, boxShadow: `0 0 15px ${color}66` }}
          >
            <Icon className="w-4 h-4" style={{ color }} />
          </motion.div>
          <h3
            className="font-display text-sm font-medium tracking-wide"
            style={{ color: "rgb(235, 245, 255)" }}
          >
            {title}
          </h3>
        </div>
        {collapsible && (
          <motion.div
            animate={{ rotate: isCollapsed ? 0 : 180 }}
            transition={{ duration: 0.2 }}
          >
            <ChevronDown className="w-4 h-4 text-grid-muted" />
          </motion.div>
        )}
      </div>

      {/* Content */}
      <AnimatePresence>
        {!isCollapsed && (
          <motion.div
            initial={{ height: 0, opacity: 0 }}
            animate={{ height: "auto", opacity: 1 }}
            exit={{ height: 0, opacity: 0 }}
            transition={{ duration: 0.25, ease: "easeInOut" }}
            className="overflow-hidden"
          >
            <div className="px-4 pb-4">{children}</div>
          </motion.div>
        )}
      </AnimatePresence>
    </motion.div>
  );
});

// ============================================
// Toggle Switch Component
// ============================================

interface ToggleSwitchProps {
  active: boolean;
  onChange: () => void;
  label: string;
  icon: ComponentType<{ className?: string }>;
  theme?: ThemeVariant;
  accentColor?: string;
}

export const ToggleSwitch = memo(function ToggleSwitch({
  active,
  onChange,
  label,
  icon: Icon,
  theme = "gmcp",
  accentColor,
}: ToggleSwitchProps) {
  const color = accentColor || THEME_COLORS[theme];

  return (
    <motion.button
      type="button"
      onClick={onChange}
      className="flex items-center gap-3 w-full px-3 py-2.5 rounded-lg text-sm transition-all cursor-pointer group"
      style={{
        background: active
          ? `linear-gradient(135deg, ${color}26, ${color}0d)`
          : "rgba(32, 45, 68, 0.3)",
        border: active
          ? `1px solid ${color}4d`
          : "1px solid transparent",
      }}
      whileHover={{
        scale: 1.02,
        background: active
          ? `linear-gradient(135deg, ${color}33, ${color}14)`
          : "rgba(32, 45, 68, 0.5)",
      }}
      whileTap={{ scale: 0.98 }}
    >
      <Icon
        className="w-4 h-4 transition-colors"
        style={{ color: active ? color : "rgb(120, 140, 165)" }}
      />
      <span
        className="flex-1 text-left font-body transition-colors"
        style={{ color: active ? "rgb(235, 245, 255)" : "rgb(120, 140, 165)" }}
      >
        {label}
      </span>

      {/* Toggle indicator */}
      <div
        className="w-10 h-5 rounded-full relative transition-all"
        style={{
          background: active
            ? `linear-gradient(90deg, ${color}4d, ${color}80)`
            : "rgba(60, 75, 100, 0.5)",
          boxShadow: active ? `0 0 10px ${color}4d` : "none",
        }}
      >
        <motion.div
          className="absolute top-0.5 w-4 h-4 rounded-full"
          style={{
            background: active
              ? `linear-gradient(145deg, ${color}, ${color}cc)`
              : "rgb(100, 120, 140)",
            boxShadow: active ? `0 0 8px ${color}80` : "none",
          }}
          animate={{ left: active ? "calc(100% - 18px)" : "2px" }}
          transition={{ type: "spring", stiffness: 500, damping: 30 }}
        />
      </div>
    </motion.button>
  );
});

// ============================================
// Control Button Component
// ============================================

interface ControlButtonProps {
  onClick: () => void;
  icon: ComponentType<{ className?: string }>;
  label?: string;
  active?: boolean;
  disabled?: boolean;
  theme?: ThemeVariant;
  accentColor?: string;
  size?: "sm" | "md" | "lg";
  className?: string;
}

export const ControlButton = memo(function ControlButton({
  onClick,
  icon: Icon,
  label,
  active = false,
  disabled = false,
  theme = "gmcp",
  accentColor,
  size = "md",
  className = "",
}: ControlButtonProps) {
  const color = accentColor || THEME_COLORS[theme];

  const sizeClasses = {
    sm: "p-1.5",
    md: "p-2",
    lg: "p-3",
  };

  const iconSizes = {
    sm: "w-3 h-3",
    md: "w-4 h-4",
    lg: "w-5 h-5",
  };

  return (
    <motion.button
      onClick={onClick}
      disabled={disabled}
      className={`rounded-lg transition-all ${sizeClasses[size]} ${className}`}
      style={{
        background: active
          ? `linear-gradient(135deg, ${color}33, ${color}14)`
          : "rgba(32, 45, 68, 0.4)",
        border: active
          ? `1px solid ${color}66`
          : "1px solid rgba(48, 68, 100, 0.3)",
        opacity: disabled ? 0.5 : 1,
        cursor: disabled ? "not-allowed" : "pointer",
      }}
      whileHover={
        disabled
          ? {}
          : {
              scale: 1.05,
              background: active
                ? `linear-gradient(135deg, ${color}4d, ${color}26)`
                : `${color}1a`,
              borderColor: `${color}4d`,
            }
      }
      whileTap={disabled ? {} : { scale: 0.95 }}
    >
      <div className="flex items-center gap-2">
        <Icon
          className={`${iconSizes[size]} ${active ? "" : "text-grid-muted"}`}
          style={{ color: active ? color : undefined }}
        />
        {label && (
          <span
            className="text-xs font-body"
            style={{ color: active ? color : "rgb(120, 140, 165)" }}
          >
            {label}
          </span>
        )}
      </div>
    </motion.button>
  );
});

// ============================================
// Measurement Row Component
// ============================================

interface MeasurementRowProps {
  label: string;
  value: number | string;
  unit?: string;
  icon: ComponentType<{ className?: string }>;
  warning?: boolean;
  theme?: ThemeVariant;
  accentColor?: string;
}

export const MeasurementRow = memo(function MeasurementRow({
  label,
  value,
  unit,
  icon: Icon,
  warning = false,
  theme = "gmcp",
  accentColor,
}: MeasurementRowProps) {
  const color = accentColor || THEME_COLORS[theme];

  return (
    <motion.div
      className="flex items-center justify-between px-3 py-2 rounded-lg"
      style={{
        background: warning
          ? "rgba(255, 200, 0, 0.08)"
          : "rgba(10, 14, 24, 0.5)",
        border: warning
          ? "1px solid rgba(255, 200, 0, 0.25)"
          : "1px solid rgba(32, 45, 68, 0.4)",
      }}
      whileHover={{ scale: 1.02 }}
    >
      <div className="flex items-center gap-2">
        <Icon
          className="w-3.5 h-3.5"
          style={{ color: warning ? "rgb(255, 200, 0)" : color }}
        />
        <span className="text-xs text-grid-muted font-body">{label}</span>
      </div>
      <span
        className="text-sm font-display font-medium tabular-nums"
        style={{ color: warning ? "rgb(255, 200, 0)" : "rgb(235, 245, 255)" }}
      >
        {value}
        {unit && <span className="ml-1 text-xs text-grid-muted">{unit}</span>}
      </span>
    </motion.div>
  );
});

// ============================================
// Animated Number Component
// ============================================

interface AnimatedNumberProps {
  value: number;
  suffix?: string;
  decimals?: number;
  duration?: number;
  className?: string;
}

export const AnimatedNumber = memo(function AnimatedNumber({
  value,
  suffix = "",
  decimals = 0,
  duration = 500,
  className = "",
}: AnimatedNumberProps) {
  const [displayValue, setDisplayValue] = useState(value);
  const prevValueRef = useRef(value);

  useEffect(() => {
    const startValue = prevValueRef.current;
    const startTime = Date.now();
    let animationId: number;

    function animate() {
      const elapsed = Date.now() - startTime;
      const progress = Math.min(elapsed / duration, 1);
      const easeOut = 1 - Math.pow(1 - progress, 3);
      setDisplayValue(startValue + (value - startValue) * easeOut);

      if (progress < 1) {
        animationId = requestAnimationFrame(animate);
      } else {
        prevValueRef.current = value;
      }
    }

    animationId = requestAnimationFrame(animate);

    return () => {
      cancelAnimationFrame(animationId);
    };
  }, [value, duration]);

  return (
    <span className={`font-display tabular-nums ${className}`}>
      {displayValue.toFixed(decimals)}
      {suffix}
    </span>
  );
});

// ============================================
// Stat Card (HUD Style)
// ============================================

interface HUDStatCardProps {
  icon: ComponentType<{ className?: string }>;
  label: string;
  value: string | number;
  unit?: string;
  status?: "normal" | "warning" | "danger" | "success";
  theme?: ThemeVariant;
  accentColor?: string;
  className?: string;
}

export const HUDStatCard = memo(function HUDStatCard({
  icon: Icon,
  label,
  value,
  unit,
  status = "normal",
  theme = "gmcp",
  accentColor,
  className = "",
}: HUDStatCardProps) {
  const color = accentColor || THEME_COLORS[theme];

  const statusColors = {
    normal: color,
    warning: "#f59e0b",
    danger: "#ef4444",
    success: "#22c55e",
  };

  const statusColor = statusColors[status];

  return (
    <motion.div
      className={`relative overflow-hidden rounded-xl p-4 ${className}`}
      style={{
        background: `linear-gradient(150deg, rgba(14, 20, 32, 0.95), rgba(10, 14, 24, 0.9))`,
        border: `1px solid ${statusColor}33`,
        boxShadow: `0 0 20px ${statusColor}1a`,
      }}
      whileHover={{ scale: 1.02, boxShadow: `0 0 30px ${statusColor}33` }}
    >
      {/* Corner glow */}
      <div
        className="absolute top-0 right-0 w-16 h-16 blur-2xl opacity-50"
        style={{ background: statusColor }}
      />

      <div className="relative z-10">
        <div className="flex items-center gap-2 mb-2">
          <motion.div
            className="w-8 h-8 rounded-lg flex items-center justify-center"
            style={{
              background: `${statusColor}1a`,
              border: `1px solid ${statusColor}33`,
            }}
            animate={{ rotate: [0, 5, -5, 0] }}
            transition={{ duration: 4, repeat: Infinity }}
          >
            <Icon className="w-4 h-4" style={{ color: statusColor }} />
          </motion.div>
          <span className="text-xs text-grid-muted font-body">{label}</span>
        </div>
        <div className="flex items-baseline gap-1">
          <span
            className="text-2xl font-display font-bold"
            style={{ color: statusColor }}
          >
            {typeof value === "number" ? (
              <AnimatedNumber value={value} decimals={unit === "%" ? 1 : 0} />
            ) : (
              value
            )}
          </span>
          {unit && (
            <span className="text-sm text-grid-muted font-mono">{unit}</span>
          )}
        </div>
      </div>

      {/* Scanning line effect */}
      <motion.div
        className="absolute left-0 right-0 h-px"
        style={{
          background: `linear-gradient(90deg, transparent, ${statusColor}, transparent)`,
        }}
        animate={{ top: ["0%", "100%"] }}
        transition={{ duration: 3, repeat: Infinity, ease: "linear" }}
      />
    </motion.div>
  );
});

// ============================================
// Divider Component
// ============================================

interface HUDDividerProps {
  theme?: ThemeVariant;
  accentColor?: string;
  className?: string;
}

export const HUDDivider = memo(function HUDDivider({
  theme = "gmcp",
  accentColor,
  className = "",
}: HUDDividerProps) {
  const color = accentColor || THEME_COLORS[theme];

  return (
    <div
      className={`h-px my-4 ${className}`}
      style={{
        background: `linear-gradient(90deg, transparent, ${color}33, transparent)`,
      }}
    />
  );
});

// ============================================
// Section Label Component
// ============================================

interface SectionLabelProps {
  children: ReactNode;
  className?: string;
}

export const SectionLabel = memo(function SectionLabel({
  children,
  className = "",
}: SectionLabelProps) {
  return (
    <label
      className={`text-2xs uppercase tracking-widest font-mono text-grid-muted mb-2 block ${className}`}
    >
      {children}
    </label>
  );
});

// ============================================
// Mode Button Group Component
// ============================================

interface ModeOption<T extends string> {
  id: T;
  label: string;
  icon?: ComponentType<{ className?: string }>;
}

interface ModeButtonGroupProps<T extends string> {
  options: ModeOption<T>[];
  value: T;
  onChange: (value: T) => void;
  theme?: ThemeVariant;
  accentColor?: string;
  columns?: 2 | 3 | 4;
  className?: string;
}

export function ModeButtonGroup<T extends string>({
  options,
  value,
  onChange,
  theme = "gmcp",
  accentColor,
  columns = 2,
  className = "",
}: ModeButtonGroupProps<T>) {
  const color = accentColor || THEME_COLORS[theme];

  const colClasses = {
    2: "grid-cols-2",
    3: "grid-cols-3",
    4: "grid-cols-4",
  };

  return (
    <div className={`grid ${colClasses[columns]} gap-2 ${className}`}>
      {options.map((option, index) => {
        const isActive = value === option.id;
        const IconComponent = option.icon;

        return (
          <motion.button
            key={option.id}
            onClick={() => onChange(option.id)}
            className="flex items-center gap-1.5 px-3 py-2 rounded-lg text-xs transition-all font-body"
            style={{
              background: isActive
                ? `linear-gradient(135deg, ${color}33, ${color}14)`
                : "rgba(32, 45, 68, 0.4)",
              border: isActive
                ? `1px solid ${color}66`
                : "1px solid rgba(48, 68, 100, 0.3)",
              color: isActive ? color : "rgb(120, 140, 165)",
            }}
            whileHover={{
              scale: 1.03,
              boxShadow: isActive ? `0 0 15px ${color}4d` : "none",
            }}
            whileTap={{ scale: 0.97 }}
            initial={{ opacity: 0, y: 10 }}
            animate={{ opacity: 1, y: 0 }}
            transition={{ delay: index * 0.05 }}
          >
            {IconComponent && <IconComponent className="w-3 h-3" />}
            {option.label}
          </motion.button>
        );
      })}
    </div>
  );
}

// ============================================
// Dropdown Component
// ============================================

interface DropdownOption {
  id: string;
  name: string;
  description?: string;
}

interface HUDDropdownProps {
  options: DropdownOption[];
  value: string | null;
  onChange: (id: string) => void;
  placeholder?: string;
  theme?: ThemeVariant;
  accentColor?: string;
  className?: string;
}

export const HUDDropdown = memo(function HUDDropdown({
  options,
  value,
  onChange,
  placeholder = "Select...",
  theme = "gmcp",
  accentColor,
  className = "",
}: HUDDropdownProps) {
  const [isOpen, setIsOpen] = useState(false);
  const color = accentColor || THEME_COLORS[theme];
  const selectedOption = options.find((o) => o.id === value);

  return (
    <div className={`relative ${className}`}>
      <motion.button
        onClick={() => setIsOpen(!isOpen)}
        className="w-full flex items-center justify-between px-3 py-2.5 rounded-lg text-sm font-body transition-all"
        style={{
          background: "rgba(32, 45, 68, 0.5)",
          border: "1px solid rgba(48, 68, 100, 0.4)",
          color: selectedOption ? "rgb(235, 245, 255)" : "rgb(120, 140, 165)",
        }}
        whileHover={{
          background: "rgba(32, 45, 68, 0.7)",
          borderColor: `${color}4d`,
        }}
      >
        <span>{selectedOption?.name || placeholder}</span>
        <motion.div animate={{ rotate: isOpen ? 180 : 0 }}>
          <ChevronDown className="w-4 h-4" />
        </motion.div>
      </motion.button>

      <AnimatePresence>
        {isOpen && (
          <motion.div
            initial={{ opacity: 0, y: -10, scale: 0.95 }}
            animate={{ opacity: 1, y: 0, scale: 1 }}
            exit={{ opacity: 0, y: -10, scale: 0.95 }}
            transition={{ duration: 0.15 }}
            className="absolute top-full left-0 right-0 mt-1 rounded-lg overflow-hidden z-20 max-h-48 overflow-y-auto"
            style={{
              background: "linear-gradient(150deg, rgba(20, 28, 44, 0.98), rgba(14, 20, 32, 0.95))",
              border: `1px solid ${color}33`,
              backdropFilter: "blur(16px)",
              boxShadow: "0 10px 40px rgba(0, 0, 0, 0.4)",
            }}
          >
            {options.map((option, index) => (
              <motion.button
                key={option.id}
                onClick={() => {
                  onChange(option.id);
                  setIsOpen(false);
                }}
                className="w-full text-left px-3 py-2.5 transition-all"
                style={{
                  background: option.id === value ? `${color}1a` : "transparent",
                }}
                initial={{ opacity: 0, x: -10 }}
                animate={{ opacity: 1, x: 0 }}
                transition={{ delay: index * 0.03 }}
                whileHover={{ background: `${color}14` }}
              >
                <div className="text-grid-text text-sm font-body">{option.name}</div>
                {option.description && (
                  <div className="text-grid-muted text-2xs font-body">{option.description}</div>
                )}
              </motion.button>
            ))}
          </motion.div>
        )}
      </AnimatePresence>
    </div>
  );
});

// ============================================
// Exports
// ============================================

export default HUDPanel;
